// Services for things this PC doesn't have, answered so that a menu reaching them reports the
// feature unavailable instead of the game stopping:
// - ac:u (internet connection): connected while online play is on (net/online.h), offline otherwise
// - HTTP, NFC (medals, amiibo), the Circle Pad Pro and head
//   tracking: Initialize succeeds, everything else fails
// Each call is logged, to see when a game reaches one.
#include "service.h"
#include "memory.h"
#include <cstdlib>

#include "kernel/kernel.h"
#include "log.h"
#include "net/online.h"

#include <algorithm>
#include <string>

namespace hle {
namespace {

constexpr uint32_t ERR_UNAVAILABLE = 0xC8A12402; // a "not available" failure; games treat it as offline

std::string args_of(const Request &req) {
    std::string args;
    for (uint32_t i = 0; i < std::min<uint32_t>(req.normal_count(), 6); i++) {
        char buf[12];
        std::snprintf(buf, sizeof buf, " %08x", req.arg(int(i)));
        args += buf;
    }
    return args;
}

// the first handle the game passed (not its process id), after the normal words
uint32_t passed_handle(const Request &req) {
    uint32_t at = 1 + req.normal_count(), end = at + (req.header() & 0x3F);
    while (at < end && at < 63) {
        uint32_t d = req.in[at];
        if ((d & 0xE) != 0) { // a buffer: descriptor and address
            at += 2;
            continue;
        }
        if (d & 0x20) { // the calling process's id
            at += 2;
            continue;
        }
        return req.in[at + 1];
    }
    return 0;
}

struct Ac : Service {
    Ac() : Service("ac:u") {}

    void handle(Request &req) override {
        switch (req.id()) {
        case 0x0001: { // CreateDefaultConfig -> 0x200-byte config, static buffer
            static const uint8_t config[0x200] = {};
            auto r = req.reply(1, 2);
            req.push_static_buffer(r, 0, config, sizeof config);
            break;
        }
        case 0x0004: // ConnectAsync(process, event, config): done at once; the event reports it
            if (auto e = kernel::get<kernel::Event>(passed_handle(req))) e->signal();
            req.reply(1, 0);
            break;
        case 0x0005: // GetConnectResult
        case 0x0007: // GetCloseResult
            req.reply(1, 0, online::enabled() || req.id() == 0x0007 ? kernel::RESULT_OK : ERR_UNAVAILABLE);
            break;
        case 0x0008: // CloseAsync(process, event)
            if (auto e = kernel::get<kernel::Event>(passed_handle(req))) e->signal();
            req.reply(1, 0);
            break;
        case 0x000C: { // GetWifiStatus -> 1 (connected to an access point) or 0
            auto r = req.reply(2, 0);
            r.push(online::enabled() ? 1 : 0);
            break;
        }
        case 0x000D: { // GetInfraPriority -> 0 (the internet, not a local network)
            auto r = req.reply(2, 0);
            r.push(0);
            break;
        }
        case 0x003E: { // IsConnected
            auto r = req.reply(2, 0);
            r.push(online::enabled() ? 1 : 0);
            break;
        }
        case 0x0040: // SetClientVersion
            req.reply(1, 0);
            break;
        default:
            LOG("ac: command %#06x%s", req.id(), args_of(req).c_str());
            req.reply(1, 0);
        }
    }
};

// No physical camera. The scanner still needs its asynchronous completion
// events to process B. Never access a webcam or supply a QR payload.
struct Camera : Service {
    Camera() : Service("cam:u") {}
    uint32_t transfer = 8192;
    void handle(Request &req) override {
        switch (req.id()) {
        case 6: // Buffer error. No error is pending.
        case 7: { // The scanner requests a 512 x 384 YUYV frame.
            if (req.id()==7) {
                constexpr uint32_t bytes=512*384*2;
                const uint32_t addr=req.arg(0);
                if (req.normal_count()<4 || req.arg(2)!=bytes || addr<mem::LINEAR_BASE ||
                    addr>mem::VRAM_BASE-bytes) {
                    req.reply(1,0,ERR_UNAVAILABLE);
                    return;
                }
                for(uint32_t p=mem::page_down(addr);p<addr+bytes;p+=mem::PAGE) {
                    if(!mem::is_committed(p)) {
                        req.reply(1,0,ERR_UNAVAILABLE);
                        return;
                    }
                }
                auto *frame=mem::ptr(addr);
                for(uint32_t i=0;i<bytes;i+=2) {
                    frame[i]=16;
                    frame[i+1]=128;
                }
            }
            auto event=std::make_shared<kernel::Event>(kernel::ResetType::OneShot,"Camera");
            // Synchronous delivery starves the guest input thread. Do not retain
            // the guest buffer or session beyond this request.
            if(req.id()==7) kernel::schedule_timer(33333333,[event]{event->signal();});
            auto r=req.reply(1,2);
            r.push_handles({kernel::add_handle(event)});
            break;
        }
        case 3: case 0x19: case 0x1B: case 0x36:
            req.reply(2,0).push(0);
            break;
        case 0x2B: {
            auto r=req.reply(17,0);
            for(int i=0;i<16;i++)r.push(0);
            break;
        }
        case 0xB: transfer=req.arg(1); req.reply(1,0); break;
        case 0xC: req.reply(2,0).push(transfer); break;
        case 0xD: req.reply(2,0).push(8192); break;
        case 0x39: case 0x3A:
            transfer=8192;
            if(std::getenv("YKW3_TEST_DATA")) LOG("camera: %s",req.id()==0x39?"open":"closed");
            req.reply(1,0);
            break;
        case 1: case 2: case 4: case 9: case 0xE: case 0x13: case 0x14:
        case 0x15: case 0x18: case 0x1F: case 0x20: case 0x21: case 0x26:
        case 0x27: case 0x28:
            req.reply(1,0);
            break;
        default: req.reply(1,0,ERR_UNAVAILABLE); break;
        }
    }
};

struct Unavailable : Service {
    using Service::Service;
    void handle(Request &req) override {
        LOG("%s: command %#06x%s (not available here)", name.c_str(), req.id(), args_of(req).c_str());
        if (req.id() == 0x0001) req.reply(1, 0); // Initialize
        else req.reply(1, 0, ERR_UNAVAILABLE);
    }
};

} // namespace

void register_offline() {
    register_service({"ac:u", "ac:i"}, std::make_shared<Ac>());
    register_service({"cam:u"}, std::make_shared<Camera>());
    for (const char *name : {"http:C", "nfc:u", "ir:USER", "hid:QTM", "gsp::Lcd", "boss:M"})
        register_service({name}, std::make_shared<Unavailable>(name));
}

} // namespace hle

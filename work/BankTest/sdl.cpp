#include "Link.h"
// SDL3 frontend: the launcher, then one window with both screens (stacked or one large),
// keyboard, controller and mouse-as-touch input with the user's bindings, and audio output.
//
// The Full HD path composes native SDL_GPU targets directly. Software rendering
// still uploads the two LCD images when the hardware path is unavailable.
#include "dump.h"
#include "edition.h"
#include <cctype>
#ifndef YKW_EDITION_MASK
#define YKW_EDITION_MASK 1
#endif
extern "C" unsigned ykw3_edition_index(void) {return edition::selected;}
#include "game_code.h"
#include "frontend.h"
#include "handoff.h"

#include "launcher.h"
#include "kernel/kernel.h"
#include "log.h"
#include "settings.h"
#include "fusion.h"
#include "PadTransition.h"
#include "battle_drag.h"
#include "Pacing.h"
#include "battle_pad.h"
#include "video/gpu/gpu.h"
#include "video/pica.h"
#include "video/composition.h"
#include "video/remaster.h"
#include "video/upscale.h"
#include "platform.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <mutex>
#include <string>
#include <vector>

#include "gift.h"
#include "shop.h"
namespace frontend {
namespace {

constexpr int WIDTHS[2] = {TOP_WIDTH, BOTTOM_WIDTH};
constexpr int CIRCLE_MAX = 156;

std::mutex frame_lock;
std::vector<uint8_t> frames[2] = {std::vector<uint8_t>(TOP_WIDTH * SCREEN_HEIGHT * 4),
                                  std::vector<uint8_t>(BOTTOM_WIDTH * SCREEN_HEIGHT * 4)};
int frame_width[2] = {TOP_WIDTH, BOTTOM_WIDTH}, frame_height[2] = {SCREEN_HEIGHT, SCREEN_HEIGHT};
// frames rendered on the GPU: the texture to show instead of `frames`
SDL_GPUTexture *gpu_frame[2] = {nullptr, nullptr};
composition::Frame frame_scene[2];
bool frame_dirty[2] = {false, false};

std::mutex input_lock;
Input current_input;
bool horizontal_answers=false;
BattlePad battlePad;

// YW3 normally uses the lower LCD as a relative trackpad when aiming.
// Map both the watch lens and the pin to the point on the visible scene.
// Send an ordinary stylus stroke, followed by A only for a deliberate
// click. A drag remains a preview, with the original stick and A/B/Y live.
// Read and written only while holding input_lock.
struct AimPointer {
    bool enabled=false,pin=false,armed=false,dragged=false,stroke=false;
    int start=-1,release=-1,fire=-1,firstX=0,firstY=0,lastX=0,lastY=0,fromX=0,fromY=0;
    int moved=0,settled=-1;
    float x=214,y=120;
    void view(bool active,bool throwPin,float px,float py){
        if(!active || pin!=throwPin)*this={};
        if(active){enabled=true;pin=throwPin;x=px;y=py;}
    }
    void apply(Input& in,int frame){
        if(!enabled)return;
        const bool held=in.touching;
        in.touching=false;
        if((in.buttons & (BTN_A|BTN_B|BTN_Y|BTN_START)) ||
           std::abs(in.circle_x)>30 || std::abs(in.circle_y)>30){
            start=release=fire=-1;armed=!held;return;
        }
        if(!armed){
            // Do not re-use the press that opened Target.
            if(!held)armed=true;
            return;
        }
        if(fire>=0){
            if(frame<fire+5)in.buttons|=BTN_A;
            else {fire=-1;armed=!held;}
            return;
        }
        if(start<0){
            if(!held)return;
            start=frame;release=-1;dragged=stroke=false;
            moved=frame;settled=-1;
            firstX=lastX=in.touch_x;firstY=lastY=in.touch_y;
            fromX=std::clamp(int(160.5f+(x-214.f)*Fusion::stylus),1,318);
            fromY=std::clamp(int(96.5f+(y-120.f)*Fusion::stylus),1,204);
        }
        if(held && release<0){
            if(lastX!=in.touch_x || lastY!=in.touch_y){moved=frame;settled=-1;}
            lastX=in.touch_x;lastY=in.touch_y;
            dragged|=std::abs(lastX-firstX)>3 || std::abs(lastY-firstY)>3;
        }
        if(!stroke && (std::abs(lastX-fromX)>3 || std::abs(lastY-fromY)>3)){
            start=frame;stroke=true;
        }
        // For a drag only, the first few samples can be coalesced by
        // HID. Check its endpoint *once*, after the last motion has
        // reached this frame. Clicks use the known gain without feedback.
        bool pending=false;
        if(!held && stroke && dragged && release<0){
            int dx=lastX-int(160.5f+(x-214.f)*Fusion::stylus);
            int dy=lastY-int(96.5f+(y-120.f)*Fusion::stylus);
            if(settled<0 && (std::abs(dx)>1 || std::abs(dy)>1)){
                if(frame<std::max(start+4,moved)+(pin?10:14))pending=true;
                else {
                    lastX=std::clamp(lastX+std::clamp(dx,-32,32),1,318);
                    lastY=std::clamp(lastY+std::clamp(dy,-25,25),1,184);
                    settled=frame;
                }
            }
            pending|=settled>=0 && frame<settled+5;
        }
        if(stroke && release<0 && (held || pending || frame<start+9)){
            // Keep the first sample until the game has seen the pen.
            // Absolute deltas avoid accumulation of roundoff on long
            // drags. A late presentation must not add movement twice.
            in.touching=true;
            in.touch_x=uint16_t(frame<start+4?fromX:lastX);
            in.touch_y=uint16_t(frame<start+4?fromY:lastY);
            return;
        }
        if(!held && release<0)release=frame;
        if(release>=0 && (!stroke || frame>=release+4)){
            start=release=-1;
            if(pin && !dragged){fire=frame;in.buttons|=BTN_A;}
        }
    }
} aim_pointer;

// The fishing game reads stylus motion around (160,120). Do not apply
// watch aiming gain to the reel. Native mouse samples have priority.
struct FishingReel {
    bool active=false;
    int start=-1;
    void apply(Input& in,int frame){
        if(!active || in.touching || (in.buttons&BTN_B)){start=-1;return;}
        float x=float(in.circle_x), y=-float(in.circle_y);
        const float radius=std::sqrt(x*x+y*y);
        if(radius>48.f){
            start=-1;
            x/=radius;y/=radius;
        }else if(in.buttons&BTN_A){
            if(start<0 || frame<start)start=frame;
            // Timed against emulated frames. Release A to ease tension.
            constexpr float turn=6.28318530718f;
            const float angle=((frame-start)%28)*(turn/28.f);
            x=std::cos(angle);y=std::sin(angle);
        }else{ start=-1;return; }
        in.circle_x=in.circle_y=0;
        in.buttons&=~BTN_A;
        in.touching=true;
        in.touch_x=uint16_t(std::lround(160+88*x));
        in.touch_y=uint16_t(std::lround(120+88*y));
    }
} fishingReel;


void (*game_start)(const char *dump);
std::string gpu_description; // the GPU in use, for the log and the launcher
std::string game_path;

// YW2_DUMP_FRAMES=<dir>[:every]: saves screens as PNG (for headless testing)
struct FrameDump {
    std::string dir;
    int every = 60;
    int count[2] = {0, 0};

    FrameDump() {
        const char *env = std::getenv("YW2_DUMP_FRAMES");
        if (!env || !*env) return;
        dir = env;
        if (auto colon = dir.rfind(':'); colon != std::string::npos && colon > 1) {
            every = std::max(1, std::atoi(dir.c_str() + colon + 1));
            dir.resize(colon);
        }
    }

    void frame(int screen, const uint8_t *rgba, int width, int height) {
        if (dir.empty()) return;
        int n = count[screen]++;
        if (n % every) return;
        SDL_Surface *s = SDL_CreateSurfaceFrom(width, height, SDL_PIXELFORMAT_RGBA32,
                                               const_cast<uint8_t *>(rgba), width * 4);
        if (!s) return;
        std::string path = dir + "/" + (screen ? "bottom_" : "top_") + std::to_string(n / every) + ".png";
        if (!SDL_SavePNG(s, path.c_str())) LOG("frame dump: %s", SDL_GetError());
        SDL_DestroySurface(s);
    }
} frame_dump;

// YW2_CAPTURE_TITLE=<file.png> (headless): finds the game's title screen and saves it, for the
// launcher's cards. The games open with logos (plain) and then their opening movie (colourful),
// which a press skips to the title screen. So: wait until the screen has been colourful for a
// second, press A once, and save the first colourful frame 6 s later (the title, its logo landed). A game
// that shows its title before any movie opens the title's menu with that press, below the title.
// Exit status 2 if nothing colourful showed up in 90 s
struct TitleCapture {
    static constexpr int EVERY = 30, SETTLE = 360, GIVE_UP = 90 * 60;
    std::string path;
    int colourful_for = 0;  // samples in a row
    int pressed_at = -1;    // the frame A went down
    TitleCapture() {
        if (const char *env = std::getenv("YW2_CAPTURE_TITLE")) path = env;
    }
    bool on() const { return !path.empty(); }

    void press(int frame, Input &in) const {
        if (on() && pressed_at >= 0 && frame < pressed_at + 10) in.buttons |= BTN_A;
    }

    // colourful and not plain: enough saturation and contrast over a sample of pixels
    static bool colourful(const uint8_t *rgba, size_t pixels) {
        double sat = 0, lum = 0, lum2 = 0;
        size_t n = 0;
        for (size_t i = 0; i < pixels; i += 7, n++) {
            const uint8_t *p = rgba + i * 4;
            int hi = std::max({p[0], p[1], p[2]}), lo = std::min({p[0], p[1], p[2]});
            double l = (p[0] * 0.3 + p[1] * 0.59 + p[2] * 0.11) / 255.0;
            sat += hi ? double(hi - lo) / hi : 0, lum += l, lum2 += l * l;
        }
        double mean = lum / double(n), var = lum2 / double(n) - mean * mean;
        return sat / double(n) > 0.25 && var > 0.01;
    }

    void frame(int top_frame, const uint8_t *rgba, int width, int height) {
        if (!on()) return;
        if (top_frame > GIVE_UP) {
            LOG("title capture: no title screen found");
            std::fflush(nullptr);
            std::_Exit(2);
        }
        if (top_frame % EVERY) return;
        bool bright = colourful(rgba, size_t(width) * height);
        if (pressed_at < 0) { // waiting for the movie
            colourful_for = bright ? colourful_for + 1 : 0;
            if (colourful_for >= 2) pressed_at = top_frame;
            return;
        }
        if (top_frame < pressed_at + SETTLE || !bright) return;
        SDL_Surface *s = SDL_CreateSurfaceFrom(width, height, SDL_PIXELFORMAT_RGBA32, const_cast<uint8_t *>(rgba), width * 4);
        bool saved = s && SDL_SavePNG(s, path.c_str());
        if (s) SDL_DestroySurface(s);
        LOG("title capture: %s at frame %d %s", saved ? "saved" : "couldn't save", top_frame, saved ? "" : SDL_GetError());
        std::fflush(nullptr);
        std::_Exit(saved ? 0 : 1);
    }
} title_capture;

// YW2_PRESS=<button>@<frame>[,...]: holds a button for 10 frames at a top-screen frame
// number (buttons: a b x y l r start select up down left right, cup cdown cleft cright for the
// circle pad, or touch:X:Y for a tap on the bottom screen), for unattended testing
struct InputScript {
    struct Press {
        uint32_t button;
        int frame;
        int touch_x = -1, touch_y = -1;
        int16_t cx = 0, cy = 0; // circle pad
    };
    std::vector<Press> presses;

    InputScript() {
        const char *env = std::getenv("YW2_PRESS");
        if (!env) return;
        static const std::pair<const char *, uint32_t> names[] = {
            {"a", BTN_A},       {"b", BTN_B},         {"x", BTN_X},       {"y", BTN_Y},
            {"l", BTN_L},       {"r", BTN_R},         {"start", BTN_START}, {"select", BTN_SELECT},
            {"up", BTN_UP},     {"down", BTN_DOWN},   {"left", BTN_LEFT}, {"right", BTN_RIGHT},
        };
        std::string spec = env;
        size_t pos = 0;
        while (pos < spec.size()) {
            size_t end = spec.find(',', pos);
            if (end == std::string::npos) end = spec.size();
            std::string item = spec.substr(pos, end - pos);
            pos = end + 1;
            size_t at = item.find('@');
            if (at == std::string::npos) continue;
            std::string name = item.substr(0, at);
            int frame = std::atoi(item.c_str() + at + 1);
            if (name.rfind("touch:", 0) == 0) {
                int x = 0, y = 0;
                if (std::sscanf(name.c_str() + 6, "%d:%d", &x, &y) == 2) presses.push_back({0, frame, x, y});
                continue;
            }
            static const std::pair<const char *, std::pair<int, int>> circle[] = {
                {"cup", {0, 1}}, {"cdown", {0, -1}}, {"cleft", {-1, 0}}, {"cright", {1, 0}}};
            for (auto &[n, d] : circle)
                if (name == n) presses.push_back({0, frame, -1, -1, int16_t(d.first * CIRCLE_MAX), int16_t(d.second * CIRCLE_MAX)});
            for (auto &[n, bit] : names)
                if (name == n) presses.push_back({bit, frame});
        }
    }

    void apply(int frame, Input &in) const {
        for (const Press &p : presses) {
            if (frame < p.frame || frame >= p.frame + 10) continue;
            in.buttons |= p.button;
            if (p.cx || p.cy) in.circle_x = p.cx, in.circle_y = p.cy;
            if (p.touch_x >= 0) in.touching = true, in.touch_x = uint16_t(p.touch_x), in.touch_y = uint16_t(p.touch_y);
        }
    }
} input_script;

Fusion fusion;
bool show_touch=false;
bool unified=false;

// YW2_CONTROL=<dir>: input driven step by step from outside, for unattended play. Lines appended to
// <dir>/cmd run in order: "hold <buttons> <frames>" (buttons joined by +: a b x y l r start select
// up down left right, cup cdown cleft cright), "tap <x> <y> <frames>" (bottom screen), "wait <frames>",
// "shot <name>" (the window, as <dir>/<name>.png) and "log <text>" (a marker in the log).
// <dir>/status says how many lines are done.
void finish_test_audio();

struct Control {
    std::filesystem::path dir;
    std::mutex lock;
    Input held;
    std::vector<std::string> lines;
    size_t next = 0, read_bytes = 0;
    int until = -1; // the frame the current hold or wait ends at
    std::future<void> previous_capture;
    // Time only observed changes of the rotating main GPU buffers. A hidden
    // renderer can submit repeated frames much faster than the game runs.
    std::vector<char> display_buffer;
    std::ofstream timing;
    const bool log_layers=std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_TEST_RECTS");
    std::ofstream transitions;
    uint64_t last_top=0,last_bottom=0;
    void layers(const composition::View &v,const char *mode) {
        if(!log_layers || (v.top_id==last_top && v.bottom_id==last_bottom))return;
        last_top=v.top_id; last_bottom=v.bottom_id;
        if(!transitions.is_open()){
            transitions.open(dir/"plans.tsv",std::ios::out|std::ios::binary);
            if(!transitions.is_open())return;
            transitions<<"haut\tbas\tecran\tcombat\tcharge\tpurification\tconsigne\tniveau\tmasque\ttemps_ns\n";
        }
        bool combat=false,charge=false,purify=false,label=false,level=false;
        for(auto& a:v.bottom){
            combat|=a.hash==0xe0a19bcd9134d166ULL;
            charge|=a.hash==0x7ebea3b3af44c633ULL;
            purify|=a.hash==composition::purify;
            label|=composition::spell_label(a);
            level|=composition::clean_level(a);
        }
        transitions<<last_top<<'\t'<<last_bottom<<'\t'<<mode<<'\t'<<combat<<'\t'<<charge<<'\t'<<purify<<'\t'
            <<label<<'\t'<<level<<'\t'<<(v.foreground!=nullptr)<<'\t'<<SDL_GetTicksNS()<<'\n';
    }
    const bool audio_clock=std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_TEST_SOUND");
    void record_swap(Uint64 consumed, Uint64 completed, const char* mode, bool rendered, Uint64 plane) {
        if(!timing.is_open()) {
            display_buffer.resize(std::getenv("YKW3_TIMED_VIDEO")?2*1024*1024:256*1024);
            timing.rdbuf()->pubsetbuf(display_buffer.data(),display_buffer.size());
            timing.open(dir/"ecran.tsv",std::ios::out|std::ios::binary);
            if(!timing.is_open())return;
            timing<<"consomme_ns\tpresente_ns\tecran\tsucces\timage_rgb\n";
        }
        timing<<consumed<<'\t'<<completed<<'\t'<<mode<<'\t'<<int(rendered)<<'\t'<<plane<<'\n';
    }
    int deadline=-1;
    // Hidden test processes can exercise the same mappings as physical input.
    // The test gamepad only exists inside this SDL instance.
    SDL_Joystick *virtual_pad=nullptr;
    SDL_JoystickID pad_id=0;
    SDL_Scancode fake_key=SDL_SCANCODE_UNKNOWN;
    int pad_button=-1,pad_axis=-1;
    bool test_click=false;
    float click_x=0,click_y=0;
    bool test_pad(){
        if(virtual_pad)return true;
        SDL_VirtualJoystickDesc spec;
        SDL_INIT_INTERFACE(&spec);
        spec.type=SDL_JOYSTICK_TYPE_GAMEPAD;
        spec.name="YKW3 SDL local test";
        spec.naxes=SDL_GAMEPAD_AXIS_COUNT;
        spec.nbuttons=SDL_GAMEPAD_BUTTON_COUNT;
        pad_id=SDL_AttachVirtualJoystick(&spec);
        virtual_pad=pad_id?SDL_OpenJoystick(pad_id):nullptr;
        if(!virtual_pad){LOG("controle: pas de manette virtuelle (%s)",SDL_GetError());return false;}
        LOG("controle: manette SDL id=%u reconnue=%d",pad_id,int(SDL_IsGamepad(pad_id)));
        return true;
    }
    void release_test_input(){
        if(virtual_pad && pad_button>=0)SDL_SetJoystickVirtualButton(virtual_pad,pad_button,false);
        if(virtual_pad && pad_axis>=0)SDL_SetJoystickVirtualAxis(virtual_pad,pad_axis,pad_axis>=4?-32768:0);
        pad_button=pad_axis=-1;fake_key=SDL_SCANCODE_UNKNOWN;test_click=false;
    }
    // A continuous held mouse gesture in real window pixels, only in a
    // controlled run. Feed the ordinary SDL coordinate and stylus path.
    int first_orbit=-1,orbit_period=0;
    float orbit_cx=0,orbit_cy=0,orbit_radius=0;
    std::string orbit_mode;
    void orbit(int frame){
        float rad=6.28318530718f*float(frame-first_orbit)/float(orbit_period);
        click_x=orbit_cx+orbit_radius*std::cos(rad);
        click_y=orbit_cy+orbit_radius*std::sin(rad);
        test_click=true;
    }
    int first_swipe=-1,duration=0;
    float x0=0,y0=0,x1=0,y1=0;
    void finish_capture(){if(previous_capture.valid())previous_capture.get();}
    frontend::BattleDrag swipe;
    void touch(float x,float y,bool first=false) {
        float tx=0,ty=0;
        held={};
        if(unified && swipe.hit(fusion,first,x,y,tx,ty,held.buttons)){
            held.touching=!held.buttons;held.touch_x=uint16_t(tx);held.touch_y=uint16_t(ty);
        }
    }

    Control() {
        if (const char *env = std::getenv("YW2_CONTROL")) dir = env;
    }
    explicit operator bool() const { return !dir.empty(); }

    static Input parse_buttons(const std::string &spec) {
        static const std::pair<const char *, uint32_t> names[] = {
            {"a", BTN_A},       {"b", BTN_B},         {"x", BTN_X},       {"y", BTN_Y},
            {"l", BTN_L},       {"r", BTN_R},         {"start", BTN_START}, {"select", BTN_SELECT},
            {"up", BTN_UP},     {"down", BTN_DOWN},   {"left", BTN_LEFT}, {"right", BTN_RIGHT},
        };
        Input in;
        size_t pos = 0;
        while (pos <= spec.size()) {
            size_t end = spec.find('+', pos);
            if (end == std::string::npos) end = spec.size();
            std::string n = spec.substr(pos, end - pos);
            pos = end + 1;
            for (auto &[name, bit] : names)
                if (n == name) in.buttons |= bit;
            if (n == "cup") in.circle_y = CIRCLE_MAX;
            if (n == "cdown") in.circle_y = -CIRCLE_MAX;
            if (n == "cleft") in.circle_x = -CIRCLE_MAX;
            if (n == "cright") in.circle_x = CIRCLE_MAX;
        }
        return in;
    }

    void apply(Input &in) {
        std::lock_guard lk(lock);
        in.buttons |= held.buttons;
        if (held.circle_x || held.circle_y) in.circle_x = held.circle_x, in.circle_y = held.circle_y;
        if (held.touching) in.touching = true, in.touch_x = held.touch_x, in.touch_y = held.touch_y;
    }

    // render thread, each window frame: reads new commands, advances them, takes a due screenshot
    void tick(int frame, SDL_Renderer *renderer) {
        if (std::ifstream f{dir / "cmd", std::ios::binary}) {
            f.seekg(0, std::ios::end);
            size_t size = size_t(f.tellg());
            if (size > read_bytes) {
                std::string text(size - read_bytes, '\0');
                f.seekg(std::streamoff(read_bytes));
                f.read(text.data(), std::streamsize(text.size()));
                size_t last = text.rfind('\n');
                if (last != std::string::npos) {
                    read_bytes += last + 1;
                    size_t pos = 0;
                    while (pos <= last) {
                        size_t end = text.find('\n', pos);
                        lines.push_back(text.substr(pos, end - pos));
                        pos = end + 1;
                    }
                }
            }
        }
        bool changed = false;
        while (true) {
            if(first_orbit>=0 && (!unified || orbit_mode!=fusion.mode ||
                (orbit_mode=="charge" && std::none_of(fusion.targets.begin(),fusion.targets.end(),[](const auto& t){
                    return std::strcmp(t.role,"progression")==0;
                }))))until=frame;
            if (until >= 0 && frame < until) {
                if(first_orbit>=0)orbit(frame);
                if(first_swipe>=0) {
                    float t=std::min(1.f,(frame-first_swipe)/float(duration));
                    std::lock_guard lk(lock);
                    touch(x0+t*(x1-x0),y0+t*(y1-y0));
                }
                break;
            }
            first_swipe=-1;
            if(first_orbit>=0)LOG("controle: fin cercle souris a %d apres %d trames",frame,frame-first_orbit);
            first_orbit=-1;
            if (until >= 0) {
                std::lock_guard lk(lock);
                release_test_input();
                held = {}, until = -1, changed = true;
            }
            if (next >= lines.size()) break;
            std::string line = lines[next++];
            changed = true;
            char word[16] = {}, arg[64] = {};
            int a = 0, b = 0, c = 0;
            if (std::sscanf(line.c_str(), "%15s", word) != 1) continue;
            std::string w = word;
            if (w == "hold" && std::sscanf(line.c_str(), "%*s %63s %d", arg, &a) == 2) {
                std::lock_guard lk(lock);
                held = parse_buttons(arg), until = frame + a;
            } else if (w=="key" && std::getenv("YKW3_TEST_DATA") && std::sscanf(line.c_str(),"%*s %63s %d",arg,&a)==2) {
                fake_key=SDL_GetScancodeFromName(arg);
                if(!fake_key)LOG("controle: touche inconnue %s",arg);
                until=frame+a;
            } else if(w=="pixel" && std::getenv("YKW3_TEST_DATA") &&
                    std::sscanf(line.c_str(),"%*s %f %f %d",&click_x,&click_y,&a)==3){
                test_click=true;until=frame+a;
            } else if(w=="joy" && std::getenv("YKW3_TEST_DATA") && std::sscanf(line.c_str(),"%*s %63s %d",arg,&a)==2 && test_pad()){
                pad_button=int(SDL_GetGamepadButtonFromString(arg));
                if(pad_button<0 || !SDL_SetJoystickVirtualButton(virtual_pad,pad_button,true))LOG("controle: echec bouton %s",arg);
                until=frame+a;
            } else if(w=="axis" && std::getenv("YKW3_TEST_DATA") && std::sscanf(line.c_str(),"%*s %63s %d %d",arg,&a,&b)==3 && test_pad()){
                pad_axis=int(SDL_GetGamepadAxisFromString(arg));
                if(pad_axis<0||!SDL_SetJoystickVirtualAxis(virtual_pad,pad_axis,Sint16(a)))LOG("controle: echec axe %s",arg);
                until=frame+b;
            } else if (w=="orbit" && std::getenv("YKW3_TEST_DATA") &&
                    std::sscanf(line.c_str(),"%*s %f %f %f %d %d",&orbit_cx,&orbit_cy,&orbit_radius,&a,&b)==5 &&
                    a>=6 && a<=360 && b>=1 && b<=120 && orbit_radius>0 && orbit_radius<=1080) {
                orbit_mode=fusion.mode;
                first_orbit=frame;orbit_period=a;until=frame+a*b;
                orbit(frame);
                LOG("controle: cercle souris %s %d tours de %d trames, debut %d",fusion.mode,b,a,frame);
            } else if ((w=="sprite" || w=="advance") && std::getenv("YKW3_TEST_DATA")) {
                // A game-drawn status icon can appear at any point in a battle.
                // Observe the existing geometry instead of changing the clock or RNG.
                float left=0,top=0,width=0,height=0;
                if(std::sscanf(line.c_str(),"%*s %d %63s %f %f %f %f %d",
                               &b,arg,&left,&top,&width,&height,&a)!=7 || (b!=0&&b!=1) || a<1){
                    LOG("controle: syntaxe sprite incorrecte");
                    continue;
                }
                if(deadline<0)deadline=frame+a;
                auto id=std::strtoull(arg,nullptr,16);
                auto state=composition::visible();
                auto &list=b?state.bottom:state.top;
                const bool found=id && std::any_of(list.begin(),list.end(),[&](const auto& layer){
                    return layer.hash==id && !layer.perspective && std::fabs(layer.x0-left)<1.9f &&
                        std::fabs(layer.y0-top)<1.9f && std::fabs(layer.x1-layer.x0-width)<1.9f &&
                        std::fabs(layer.y1-layer.y0-height)<1.9f;
                });
                if(w=="advance"){
                    // A normal, short confirmation at most once per 80 frames.
                    // Release on the first frame of the requested reward.
                    const bool press=!found && frame<deadline && (frame-(deadline-a))%80<10;
                    std::lock_guard lk(lock);
                    held=press?parse_buttons("a"):Input{};
                }
                if(!found){
                    if(frame<deadline){--next;changed=false;break;}
                    LOG("controle: delai depasse sprite %s (actuel %s)",arg,fusion.mode);
                }else LOG("controle: sprite %s a %d",arg,frame);
                deadline=-1;
            } else if(w=="image" && std::getenv("YKW3_TEST_DATA") &&
                      std::sscanf(line.c_str(),"%*s %63s %d",arg,&a)==2) {
                // Capture matching original/HD movie frames by the underlying
                // texture signature, which is taken before HD replacement.
                if(deadline<0)deadline=frame+a;
                auto id=std::strtoull(arg,nullptr,16);
                auto state=composition::visible();
                const bool found=id && std::any_of(state.top.begin(),state.top.end(),[&](const auto& layer){
                    return layer.hash==id && layer.format==1 && layer.width==512;
                });
                if(!found){
                    if(frame<deadline){--next;changed=false;break;}
                    LOG("controle: delai depasse image %s (actuel %s)",arg,fusion.mode);
                }else LOG("controle: image %s a %d",arg,frame);
                deadline=-1;
            } else if ((w=="until" || (w=="target" && std::getenv("YKW3_TEST_DATA"))) &&
                       std::sscanf(line.c_str(),"%*s %63s %d",arg,&a)==2) {
                if(deadline<0)deadline=frame+a;
                const bool found=w=="until"?std::strcmp(fusion.mode,arg)==0:
                    std::any_of(fusion.targets.begin(),fusion.targets.end(),[&](const auto& t){
                        return std::strcmp(t.role,arg)==0;
                    });
                if(!found){
                    if(frame<deadline){--next;changed=false;break;}
                    LOG("controle: delai depasse %s (actuel %s)",arg,fusion.mode);
                }else LOG("controle: atteint %s a %d",arg,frame);
                deadline=-1;
            } else if (w=="drag" && std::sscanf(line.c_str(),"%*s %f %f %f %f %d",&x0,&y0,&x1,&y1,&a)==5 && a>0) {
                std::lock_guard lk(lock);
                duration=a;first_swipe=frame;until=frame+a+2;
                touch(x0,y0,true);
            } else if (w=="expand") {
                show_touch=!show_touch;
                LOG("controle: tactile de secours %d",int(show_touch));
            } else if (w=="click" && std::sscanf(line.c_str(),"%*s %d %d %d",&a,&b,&c)==3) {
                std::lock_guard lk(lock);
                held={};
                float tx=0,ty=0;
                if(unified && fusion.hit(float(a),float(b),tx,ty,held.buttons)){
                    held.touching=!held.buttons;held.touch_x=uint16_t(tx);held.touch_y=uint16_t(ty);
                    LOG("clic: %d,%d -> %d,%d / %u",a,b,int(tx),int(ty),held.buttons);
                }else LOG("clic sans cible: %d,%d",a,b);
                until=frame+c;
            } else if (w == "tap" && std::sscanf(line.c_str(), "%*s %d %d %d", &a, &b, &c) == 3) {
                std::lock_guard lk(lock);
                held = {}, held.touching = true, held.touch_x = uint16_t(a), held.touch_y = uint16_t(b);
                until = frame + c;
            } else if (w == "wait" && std::sscanf(line.c_str(), "%*s %d", &a) == 1) {
                until = frame + a;
            } else if (w == "threads" && std::sscanf(line.c_str(), "%*s %63s", arg) == 1) {
                if(FILE *f=std::fopen((dir/(std::string(arg)+".txt")).string().c_str(),"w")){
                    kernel::dump_threads(f);std::fclose(f);
                }
                log_cfg::save_recent((dir/(std::string(arg)+".log")).string().c_str());
            } else if (w == "quit") {
                finish_capture();
                finish_test_audio();
                if(timing.is_open())timing.flush();
                if(transitions.is_open())transitions.flush();
                remaster::stats();
                std::fflush(nullptr);
                std::_Exit(0);
            } else if (w == "log") {
                LOG("control: %s", line.c_str() + std::min<size_t>(line.size(), 4));
            } else if (w == "shot" && std::sscanf(line.c_str(), "%*s %63s", arg) == 1) {
                finish_capture();
                if(std::strpbrk(arg, "/\\:")||std::strstr(arg,".."))continue;
                SDL_Surface *surface = SDL_RenderReadPixels(renderer, nullptr);
                std::string file = (dir / (std::string(arg) + ".png")).string();
                composition::dump(dir / (std::string(arg) + ".tsv"));
                if(unified)fusion.record(dir/(std::string(arg)+".zones"));
                if(unified && std::strncmp(arg,"feuille_",8)==0 && std::getenv("YKW3_TEST_DATA"))
                    fusion.inspect_sheet(dir/(std::string(arg)+".plan.png"));
                // The GPU copy is complete. Encode the owned CPU surface without
                // holding the window thread while combat and audio continue.
                previous_capture=std::async(std::launch::async,[surface,file]{
                    const auto tmp=file+".part";
                    std::error_code ec;
                    if(!surface || !SDL_SavePNG(surface,tmp.c_str())) LOG("control shot %s: %s",file.c_str(),SDL_GetError());
                    else std::filesystem::rename(tmp,file,ec);
                    if(ec)LOG("capture: %s",ec.message().c_str());
                    if(surface)SDL_DestroySurface(surface);
                });
                break;
            }
        }
        static int last_frame = -1000;
        if (changed || frame - last_frame >= 60) {
            last_frame = frame;
            std::ofstream st{dir / "status.tmp"};
            st << "done " << next << " of " << lines.size() << " frame " << frame << "\n";
            st.close();
            std::error_code ec;
            std::filesystem::rename(dir / "status.tmp", dir / "status", ec);
        }
    }
} control;
std::atomic<int> top_frames{0};

// audio: an SDL stream that resamples the DSP's 32728 Hz output to the device rate
SDL_AudioStream *audio_stream = nullptr;
constexpr int AUDIO_RATE = 32728;
// jitter buffer: play once some is queued (~50 ms at normal latency), refill after running dry (a
// short gap instead of crackling), and drop frames beyond three times that so latency stays low
int start_queued_bytes = AUDIO_RATE / 20 * 4;
int max_queued_bytes = AUDIO_RATE * 3 / 20 * 4;
bool audio_mono = false;
bool audio_playing = false;
std::mutex audio_lock;

// YW2_DUMP_AUDIO=<file.wav>: also writes everything played to a WAV file
struct WavDump {
    std::FILE *f = nullptr;
    std::FILE *observations = nullptr;
    std::vector<char> wav_buffer,events_buffer;
    uint32_t bytes = 0;

    WavDump() {
        const char *path = std::getenv("YW2_DUMP_AUDIO");
        if (!path || !*path || !(f = std::fopen(path, "wb"))) return;
        if(std::getenv("YW2_CONTROL") && std::getenv("YKW3_TEST_DATA")){
            // The longest reference movie fits in 24 MiB of stereo PCM.
            // Retain the dump until quit, not on the DSP dispatch thread.
            wav_buffer.resize(std::getenv("YKW3_TIMED_VIDEO")?24*1024*1024:256*1024);
            std::setvbuf(f,wav_buffer.data(),_IOFBF,wav_buffer.size());
        }
        header();
        if(std::getenv("YW2_CONTROL") && std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_TEST_SOUND")){
            observations=std::fopen((std::string(path)+".tsv").c_str(),"wb");
            if(observations){
                events_buffer.resize(2*1024*1024);
                std::setvbuf(observations,events_buffer.data(),_IOFBF,events_buffer.size());
            }
            if(observations)std::fputs("temps_ns\tpremier\ttaille\tfile\tactif\tinsertion\n",observations);
        }
    }
    void sample(Uint64 stamp,int frames,int queued,bool playing,int sent){
        if(observations)
            std::fprintf(observations,"%llu\t%u\t%d\t%d\t%d\t%d\n",
                         (unsigned long long)stamp,bytes/4-unsigned(frames),frames,queued/4,int(playing),sent);
    }
    void header() {
        auto u32 = [&](uint32_t v) { std::fwrite(&v, 4, 1, f); };
        auto u16 = [&](uint16_t v) { std::fwrite(&v, 2, 1, f); };
        std::fseek(f, 0, SEEK_SET);
        std::fwrite("RIFF", 1, 4, f), u32(36 + bytes), std::fwrite("WAVEfmt ", 1, 8, f);
        u32(16), u16(1), u16(2), u32(AUDIO_RATE), u32(AUDIO_RATE * 4), u16(4), u16(16);
        std::fwrite("data", 1, 4, f), u32(bytes);
        std::fseek(f, 0, SEEK_END);
    }
    void write(const int16_t *s, int frames) {
        if (!f) return;
        std::fwrite(s, 4, size_t(frames), f);
        bytes += uint32_t(frames) * 4;
        const int interval=wav_buffer.empty()?AUDIO_RATE/2:AUDIO_RATE*5;
        if (wav_buffer.size()<=256*1024 && (bytes / 4) % interval < uint32_t(frames)) header(); // keep interrupted captures usable
    }
} wav_dump;

void finish_test_audio(){
    // The test runner exits without invoking destructors. Include the last
    // audio packet in both files, and stop the writer before updating RIFF.
    std::lock_guard lk(audio_lock);
    if(wav_dump.f){
        wav_dump.header();
        std::fclose(wav_dump.f);
        wav_dump.f=nullptr;
    }
    if(wav_dump.observations){
        std::fclose(wav_dump.observations);
        wav_dump.observations=nullptr;
    }
}

void open_audio() {
    const Settings &s = settings();
    static const int START_MS[3] = {25, 50, 100}; // low, normal, high latency
    start_queued_bytes = AUDIO_RATE * START_MS[std::clamp(s.audio_latency, 0, 2)] / 1000 * 4;
    max_queued_bytes = start_queued_bytes * 3;
    audio_mono = s.mono;
    // the chosen device, by name, if it's there
    SDL_AudioDeviceID device = SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK;
    if (!s.audio_device.empty()) {
        int n = 0;
        if (SDL_AudioDeviceID *ids = SDL_GetAudioPlaybackDevices(&n)) {
            for (int i = 0; i < n; i++)
                if (const char *name = SDL_GetAudioDeviceName(ids[i]); name && s.audio_device == name) device = ids[i];
            SDL_free(ids);
        }
        if (device == SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK) LOG("audio: %s isn't there; using the default", s.audio_device.c_str());
    }
    SDL_AudioSpec spec = {SDL_AUDIO_S16, 2, AUDIO_RATE};
    audio_stream = SDL_OpenAudioDeviceStream(device, &spec, nullptr, nullptr);
    if (!audio_stream) {
        LOG("no audio output (%s)", SDL_GetError());
        return;
    }
}

// Screen layout from the settings: both screens stacked like the console, or one large
// screen with the other as a picture-in-picture.
// What the game is showing, from its draw statistics (see pica::SceneInfo), for the smart
// one-screen layout
enum Context { CTX_OTHER, CTX_FIELD, CTX_SCENE, CTX_MENU, CTX_BATTLE, CTX_DUAL, CTX_COUNT };
const char *const CONTEXT_NAMES[] = {"other", "field", "scene", "menu", "battle", "dual"};
// as the F5 message names them
const char *const CONTEXT_LABELS[] = {"Other screens", "Exploring", "Scenes", "Menus", "Battles",
                                      "Both screens busy"};

Context classify(const pica::SceneInfo &s) {
    // nothing on the bottom screen (item fanfares, movies): no inset covering the top screen
    if (s.bottom_draws <= 1) return CTX_SCENE;
    // 3D on top: exploring (the map below), a cutscene or dialogue (little or nothing below),
    // or a battle (busy controls below). The map draws each Yo-kai and NPC marker on its own, so
    // a crowded map reaches battle-like draw counts (15) from few textures (5); battle controls
    // need many different ones too
    if (s.top_3d_draws > 0) {
        if (s.bottom_draws > 14 && s.bottom_textures.size() >= 8) return CTX_BATTLE;
        return s.bottom_draws >= 4 ? CTX_FIELD : CTX_SCENE;
    }
    // a menu (Yo-kai Pad and friends): just a backdrop on top, the menu below
    if (s.top_draws <= 3 && s.bottom_draws >= 4) return CTX_MENU;
    // 2D on both: a menu whose top screen shows something too (Blasters' team beside the Yo-kai Pad)
    if (s.bottom_draws >= 4) return CTX_DUAL;
    return CTX_OTHER;
}

// How one screen is arranged for a kind of scene. DEFAULT is the plain one-screen layout from the
// settings (the other screen in a corner, if picture-in-picture is on).
enum LayoutKind { L_DEFAULT, L_TOP_ONLY, L_MINIMAP, L_CONTROLS, L_CONTROLS_TOP, L_MENU, L_SIDE, LAYOUT_COUNT };
const char *const LAYOUT_IDS[] = {"default", "top", "minimap", "controls", "controls_top", "menu", "side"};
const char *const LAYOUT_LABELS[] = {"Other screen in a corner", "Top screen only", "Bottom screen as a small map",
                                     "Bottom screen large, bottom right", "Bottom screen large, top right",
                                     "Bottom screen over the top", "Side by side"};

// Each game's layouts, by what it shows: its screens are set up differently. Changed with F5 and
// remembered per game (Settings::layouts). The games share one so far; a game whose screens work
// differently gets its own entry.
struct LayoutProfile {
    const char *game; // GameInfo::id
    LayoutKind for_context[CTX_COUNT];
};
// Menus keep the field's layout (the bottom screen small in the corner) instead of zooming in on
// it (L_MENU): switching back and forth as menus open and close was distracting. F5 still picks
// L_MENU for a game's menus
//                                     other      field       scene        menu    battle      dual
constexpr LayoutProfile YW2_PROFILE = {"yw2", {L_DEFAULT, L_MINIMAP, L_TOP_ONLY, L_MINIMAP, L_CONTROLS, L_DEFAULT}};
constexpr LayoutProfile PROFILES[] = {
    YW2_PROFILE,
    // Blasters' bottom screen is always its map: a busy one reads as battle controls, but stays small
    {"blasters", {L_DEFAULT, L_MINIMAP, L_TOP_ONLY, L_MINIMAP, L_MINIMAP, L_DEFAULT}},
    // Yo-kai Watch 3's battles: the controls top right, where its map is, so the bottom screen
    // stays put when a battle's bottom screen briefly looks like the map
    {"yw3", {L_DEFAULT, L_MINIMAP, L_TOP_ONLY, L_MINIMAP, L_CONTROLS_TOP, L_DEFAULT}},
};

LayoutKind profile_layout(const std::string &game, Context c) {
    for (const LayoutProfile &p : PROFILES)
        if (game == p.game) return p.for_context[c];
    return YW2_PROFILE.for_context[c];
}

// the layout for a kind of scene in a game: the player's choice (F5), or the game's profile
LayoutKind layout_for(const std::string &game, Context c) {
    const Settings &s = settings();
    if (auto it = s.layouts.find(game + "." + CONTEXT_NAMES[c]); it != s.layouts.end())
        for (int k = 0; k < LAYOUT_COUNT; k++)
            if (it->second == LAYOUT_IDS[k]) return LayoutKind(k);
    return profile_layout(game, c);
}

struct Layout {
    float top_width = TOP_WIDTH; // the top screen's current width (wider in widescreen)
    Context context = CTX_OTHER;
    std::string game; // GameInfo::id, for its layout profile

    // logical canvas size and where each screen goes; computed by update()
    float w = 0, h = 0;
    SDL_FRect rect[2]{};
    SDL_FRect src[2]{}; // the part of each screen shown, in native pixels (all of it by default)
    float alpha[2] = {1, 1};
    bool shown[2] = {true, true};
    bool framed = false; // outline the inset
    int first = 0; // drawn first (the large screen in single mode)

    void update() {
        const Settings &s = settings();
        const float W[2] = {top_width, float(BOTTOM_WIDTH)}, H = float(SCREEN_HEIGHT);
        src[0] = {0, 0, W[0], H}, src[1] = {0, 0, W[1], H};
        alpha[0] = alpha[1] = 1;
        framed = false;
        LayoutKind kind = s.single_screen && s.smart_layout && !s.swap_screens ? layout_for(game, context) : L_DEFAULT;
        if (kind != L_DEFAULT) {
            w = W[0], h = H;
            shown[0] = shown[1] = true;
            if (kind == L_SIDE) { // both whole, side by side at the same height, centered
                float gap = 4, k = std::min(1.0f, (w - gap * 3) / (W[0] + W[1]));
                float total = (W[0] + W[1]) * k + gap, x = (w - total) / 2, y = (h - H * k) / 2;
                rect[0] = {x, y, W[0] * k, H * k};
                rect[1] = {x + W[0] * k + gap, y, W[1] * k, H * k};
                first = 0;
                return;
            }
            if (kind == L_MENU) { // the menu fills the height, over the top screen's backdrop
                rect[0] = {0, 0, w, h};
                rect[1] = {(w - W[1]) / 2, 0, W[1], H};
                first = 0;
                return;
            }
            rect[0] = {0, 0, w, h};
            first = 0;
            if (kind == L_TOP_ONLY) { // nothing worth showing below
                shown[1] = false;
                return;
            }
            if (kind == L_MINIMAP) { // the map as a minimap in the corner (Main Menu is on X)
                // all of the bottom screen: other screens with 3D on top (e.g. name entry) look
                // the same to classify(), and cropping them hides controls from the touch screen
                float mh = H * 0.3f, mw = mh * W[1] / H;
                const bool left = s.minimap_corner & 1, bottom = s.minimap_corner & 2;
                rect[1] = {left ? 6 : w - mw - 6, bottom ? h - mh - 6 : 6, mw, mh};
                alpha[1] = 0.9f;
            } else { // L_CONTROLS(_TOP) (battles): the controls large in the corner
                float bh = H * 0.5f, bw = bh * W[1] / H;
                rect[1] = {w - bw - 6, kind == L_CONTROLS_TOP ? 6 : h - bh - 6, bw, bh};
                alpha[1] = 0.92f;
            }
            framed = true;
            return;
        }
        if (!s.single_screen) {
            w = W[0], h = 2 * H;
            rect[0] = {0, 0, W[0], H};
            rect[1] = {(W[0] - W[1]) / 2, H, W[1], H};
            shown[0] = shown[1] = true;
            first = 0;
            return;
        }
        int big = s.swap_screens ? 1 : 0, small = 1 - big;
        w = W[0], h = H;
        rect[big] = {(w - W[big]) / 2, 0, W[big], H};
        float k = big == 0 ? 0.35f : 0.3f, margin = 4;
        rect[small] = {w - W[small] * k - margin, h - H * k - margin, W[small] * k, H * k};
        shown[big] = true, shown[small] = s.picture_in_picture;
        first = big;
        framed = true;
    }

    // a window point to bottom-screen coordinates; false if it isn't on the bottom screen
    bool touch_at(float lx, float ly, float &tx, float &ty) const {
        const SDL_FRect &r = rect[1], &c = src[1];
        if (!shown[1] || lx < r.x || ly < r.y || lx >= r.x + r.w || ly >= r.y + r.h) return false;
        tx = c.x + (lx - r.x) * c.w / r.w, ty = c.y + (ly - r.y) * c.h / r.h;
        return tx >= 0 && ty >= 0 && tx < BOTTOM_WIDTH && ty < SCREEN_HEIGHT;
    }
};

int SDLCALL game_thread(void *) {
    game_start(game_path.c_str());
    return 0;
}

constexpr int TRIGGER_THRESHOLD = 16000;

uint32_t keyboard_buttons(const bool *k, int16_t &cx, int16_t &cy) {
    const Settings &s = settings();
    uint32_t b = 0;
    bool dir[4] = {};
    for (int i = 0; i < CONTROL_COUNT; i++) {
        int sc = s.keys[i];
        if (sc <= SDL_SCANCODE_UNKNOWN || sc >= SDL_SCANCODE_COUNT || !k[sc]) continue;
        if (CONTROLS[i].button) b |= CONTROLS[i].button;
        else dir[i - C_CIRCLE_UP] = true;
    }
    int x = (dir[3] ? 1 : 0) - (dir[2] ? 1 : 0), y = (dir[0] ? 1 : 0) - (dir[1] ? 1 : 0);
    if (x || y) cx = int16_t(x * CIRCLE_MAX), cy = int16_t(y * CIRCLE_MAX);
    return b;
}

bool pad_pressed(SDL_Gamepad *g, int code) {
    if (code == PAD_LEFT_TRIGGER) return SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_LEFT_TRIGGER) > TRIGGER_THRESHOLD;
    if (code == PAD_RIGHT_TRIGGER) return SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_RIGHT_TRIGGER) > TRIGGER_THRESHOLD;
    return code >= 0 && SDL_GetGamepadButton(g, SDL_GamepadButton(code));
}

uint32_t gamepad_buttons(SDL_Gamepad *g, int16_t &cx, int16_t &cy) {
    const Settings &s = settings();
    uint32_t b = 0;
    bool dir[4] = {};
    for (int i = 0; i < CONTROL_COUNT; i++) {
        if (!pad_pressed(g, s.pad[i])) continue;
        if (CONTROLS[i].button) b |= CONTROLS[i].button;
        else dir[i - C_CIRCLE_UP] = true;
    }
    // the left stick is always the circle pad
    int ax = SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_LEFTX), ay = SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_LEFTY);
    constexpr int DEADZONE = 6000;
    if (std::abs(ax) > DEADZONE || std::abs(ay) > DEADZONE) {
        cx = int16_t(ax * CIRCLE_MAX / 32767);
        cy = int16_t(-ay * CIRCLE_MAX / 32767);
    }
    int x = (dir[3] ? 1 : 0) - (dir[2] ? 1 : 0), y = (dir[0] ? 1 : 0) - (dir[1] ? 1 : 0);
    if (x || y) cx = int16_t(x * CIRCLE_MAX), cy = int16_t(y * CIRCLE_MAX);
    return b;
}

SDL_ScaleMode scale_mode() {
    switch (settings().filter) {
    case FILTER_SMOOTH: return SDL_SCALEMODE_LINEAR;
    case FILTER_NEAREST: return SDL_SCALEMODE_NEAREST;
    default: return SDL_SCALEMODE_PIXELART;
    }
}

SDL_Window *fatal_window = nullptr;
std::string fatal_title = "Clockwork stopped";
void show_fatal(const char *message) {
    if (std::getenv("YKW3_TEST_DATA")) return;
    if (!SDL_WasInit(SDL_INIT_VIDEO)) return;
    if (SDL_IsMainThread()) {
        SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, fatal_title.c_str(), message, fatal_window);
        return;
    }
    // SDL_ShowSimpleMessageBox with a parent window (and AppKit on macOS) must run on the main thread.
    // Use a timed handshake so a worker thread never hangs forever if the main loop stopped pumping.
    struct Args {
        std::string title, message;
        SDL_Semaphore *started;
        SDL_Semaphore *done;
    };
    auto *args = new Args{fatal_title, message, SDL_CreateSemaphore(0), SDL_CreateSemaphore(0)};
    if (!SDL_RunOnMainThread(
            [](void *p) {
                auto *a = static_cast<Args *>(p);
                SDL_SignalSemaphore(a->started);
                SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, a->title.c_str(), a->message.c_str(), fatal_window);
                SDL_SignalSemaphore(a->done);
            },
            args, false)) {
        SDL_DestroySemaphore(args->started);
        SDL_DestroySemaphore(args->done);
        delete args;
        return;
    }
    if (SDL_WaitSemaphoreTimeout(args->started, 2000)) {
        SDL_WaitSemaphore(args->done);
        SDL_DestroySemaphore(args->started);
        SDL_DestroySemaphore(args->done);
        delete args;
    }
}

} // namespace

#include "Choices.h"
// Both the main thread and HID sampler access this under input_lock.
// With a native GO already visible, leave the original A press untouched.
static struct CampInteraction {
    bool camp=false, nearby=false, ready=false, held=false;
    int start=-1, pulse=-1;
    int16_t x=0,y=0;
    void view(const Fusion& ui,bool singleScreen){
        camp=singleScreen && !std::strcmp(ui.mode,"blasters_camp");
        nearby=ready=false;
        if(!camp){start=pulse=-1;return;}
        for(const auto& z:ui.targets){
            if(!std::strcmp(z.role,"coach_go"))ready=true;
            if(std::strcmp(z.role,"coach_face"))continue;
            const auto& d=z.to;
            const float dx=d.x+.5f*d.w-214.f, dy=(140.f-d.y-d.h)*1.4f;
            float dist=std::hypot(dx,dy);
            if(!(dist>6.f && dist<57.f))continue;
            nearby=true;
            x=int16_t(dx*CIRCLE_MAX/dist);
            y=int16_t(dy*CIRCLE_MAX/dist);
        }
    }
    void apply(Input& in,int frame){
        const bool a=(in.buttons&BTN_A)!=0;
        const bool press=a && !held;
        held=a;
        if(!camp || (in.buttons&~BTN_A) || in.touching ||
           std::abs(in.circle_x)>30 || std::abs(in.circle_y)>30){
            start=pulse=-1;return;
        }
        if(press && nearby && start<0)start=frame;
        if(start<0)return;
        if(pulse<0 && ready)pulse=frame;
        if(pulse>=0){
            if(frame-pulse<4)in.buttons|=BTN_A;
            else start=pulse=-1;
            return;
        }
        if(!nearby || frame-start>=20){start=-1;return;}
        in.buttons&=~BTN_A;
        if(frame-start<13){in.circle_x=x;in.circle_y=y;}
    }
} campInteraction;
Input input() {
    std::lock_guard lk(input_lock);
    Input in = current_input;
    input_script.apply(top_frames, in);
    control.apply(in);
    title_capture.press(top_frames, in);
    fishingReel.apply(in,top_frames.load(std::memory_order_relaxed));
    aim_pointer.apply(in,top_frames.load(std::memory_order_relaxed));
    battlePad.apply(in,top_frames.load(std::memory_order_relaxed));
    if(battlePad.focus>=0 && std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_TRACE_BATTLE_PAD")){
        LOG("battlepad t%d focus%d goal%d held%u next%d out%d,%d",
            top_frames.load(std::memory_order_relaxed),battlePad.focus,battlePad.goal,battlePad.held,battlePad.next,int(in.circle_x),int(in.circle_y));
    }
    if(horizontal_answers){
        // The game still presents a vertical list to its input handler.
        // Accept both original directions and screen-relative navigation.
        const uint32_t sides=in.buttons&(BTN_LEFT|BTN_RIGHT);
        in.buttons&=~(BTN_LEFT|BTN_RIGHT);
        if(!(in.buttons&(BTN_UP|BTN_DOWN))){
            if(sides==BTN_LEFT)in.buttons|=BTN_UP;
            if(sides==BTN_RIGHT)in.buttons|=BTN_DOWN;
        }
        if(std::abs(in.circle_x)>std::abs(in.circle_y)){
            // This dialog listens to D-pad edges, not the Circle Pad.
            // Keep a dead zone so the selected row cannot drift.
            if(!(in.buttons&(BTN_UP|BTN_DOWN)) && std::abs(in.circle_x)>=90)
                in.buttons|=in.circle_x>0?BTN_DOWN:BTN_UP;
            in.circle_x=in.circle_y=0;
        }
    }
    campInteraction.apply(in,top_frames.load(std::memory_order_relaxed));
    netChoice.apply(in,top_frames.load(std::memory_order_relaxed));
    if(gift::panel!=0 || SDL_GetTicks()<gift::quiet.load())return {};
    return in;
}

void play_audio(const int16_t *samples, int frames) {
    std::lock_guard lk(audio_lock);
    wav_dump.write(samples, frames);
    if (!audio_stream) return;
    int queued = SDL_GetAudioStreamQueued(audio_stream);
    const Uint64 stamp=wav_dump.observations?SDL_GetTicksNS():0;
    const bool playing=audio_playing;
    if (queued > max_queued_bytes) {
        wav_dump.sample(stamp,frames,queued,playing,-1);
        return;
    }
    std::vector<int16_t> mixed;
    if (audio_mono) { // both sides the average
        mixed.assign(samples, samples + frames * 2);
        for (int i = 0; i < frames; i++)
            mixed[i * 2] = mixed[i * 2 + 1] = int16_t((int(mixed[i * 2]) + int(mixed[i * 2 + 1])) / 2);
        samples = mixed.data();
    }
    if (audio_playing && queued == 0) { // ran dry: refill before resuming
        SDL_PauseAudioStreamDevice(audio_stream);
        audio_playing = false;
    }
    const bool sent=SDL_PutAudioStreamData(audio_stream, samples, frames * 4);
    wav_dump.sample(stamp,frames,queued,playing,int(sent));
    if (!audio_playing && queued + frames * 4 >= start_queued_bytes) {
        SDL_ResumeAudioStreamDevice(audio_stream);
        audio_playing = true;
    }
}

void present(int screen, const uint8_t *rgba, int width, int height) {
    if (screen == 0) {
        // YW2_TRACE_FROM=<frame>: turns on GPU draw tracing at a frame (to inspect one scene)
        static const int trace_from = std::getenv("YW2_TRACE_FROM") ? std::atoi(std::getenv("YW2_TRACE_FROM")) : -1;
        if (++top_frames == trace_from) log_cfg::gpu = true;
        if (trace_from >= 0 && top_frames == trace_from + 12) log_cfg::gpu = false;
    }
    frame_dump.frame(screen, rgba, width, height);
    if (screen == 0) title_capture.frame(top_frames, rgba, width, height);
    std::lock_guard lk(frame_lock);
    frames[screen].assign(rgba, rgba + size_t(width) * height * 4);
    frame_width[screen] = width, frame_height[screen] = height;
    gpu_frame[screen] = nullptr;
    frame_scene[screen].reset();
    frame_dirty[screen] = true;
}

void present_gpu(int screen, SDL_GPUTexture *texture, int width, int height, const composition::Frame &scene) {
    if (screen == 0) {
        static const int trace_from = std::getenv("YW2_TRACE_FROM") ? std::atoi(std::getenv("YW2_TRACE_FROM")) : -1;
        if (++top_frames == trace_from) log_cfg::gpu = true;
        if (trace_from >= 0 && top_frames == trace_from + 12) log_cfg::gpu = false;
    }
    std::lock_guard lk(frame_lock);
    gpu_frame[screen] = texture;
    frame_scene[screen] = scene;
    frame_width[screen] = width, frame_height[screen] = height;
    frame_dirty[screen] = true;
}

// a dump this executable can't play: hand it to the one that can, or say why not (false)
bool hand_off_or_explain(const std::string &dump_path, std::string *problem) {
    Route r = route(dump_path);
    if (r.kind == Route::HERE) return true;
    if (r.kind == Route::OTHER) {
        play_in(r.binary.c_str(), dump_path); // returns only on failure
        *problem = "Could not start " + r.binary + ".";
        return false;
    }
    *problem = route_problem(r);
    return false;
}

void run(void (*start)(const char *dump), const char *cli_dump, bool force_launcher, bool play) {
    game_start = start;
    // SDL's internal checks (on in some distributions' builds of SDL) go to the log instead of
    // stopping everything with a dialog: the window's renderer trips one for a frame whenever the
    // window is resized under it ("Viewport size exceeds current render target dimensions")
    SDL_SetAssertionHandler(
        [](const SDL_AssertData *d, void *) {
            LOG("SDL assertion: %s (%s:%d, %s)", d->condition, d->filename, d->linenum, d->function);
            return SDL_ASSERTION_ALWAYS_IGNORE;
        },
        nullptr);
    Settings &s = settings();
    if (std::getenv("YW2_HEADLESS")) {
        if (!cli_dump) fatal("headless mode needs the dump path on the command line");
        if (std::string problem; !hand_off_or_explain(cli_dump, &problem)) fatal("%s", problem.c_str());
        if (std::getenv("YW2_WIDESCREEN")) pica::set_widescreen(true);
        if (const char *scale = std::getenv("YW2_SCALE")) pica::set_resolution_scale(std::atoi(scale));
        start(cli_dump);
        std::_Exit(0);
    }
    SDL_SetAppMetadata("Yo-kai Watch 3", nullptr, "local.ykw3.pc");
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMEPAD | SDL_INIT_AUDIO)) {
        LOG("no window (%s); running headless", SDL_GetError());
        if (!cli_dump) fatal("no window and no dump path given");
        start(cli_dump);
        std::_Exit(0);
    }
    s.load();
    const bool test = std::getenv("YW2_CONTROL") != nullptr;
    if(test)SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
    // Resolve only the correct European cartridge in the portable folder or its parent.
    if (!cli_dump) {
        namespace fs = std::filesystem;
        auto compatible=[](uint64_t id){
            int index=edition::number(id);
            return index>=0 && ((1u<<index) & YKW_EDITION_MASK)!=0;
        };
        std::error_code ec;
        auto inspect=[&](const fs::path& p)->uint64_t{
            if(!fs::is_regular_file(p,ec))return 0;
            auto id=peek_program_id(p.string());
            return id && compatible(*id)?*id:0;
        };
        fs::path base = fs::path(SDL_GetBasePath()).parent_path();
        auto chosen=inspect(s.game_path);
        if (!chosen) {
            s.game_path.clear();
            // The configured edition takes precedence. Without a prior
            // selection keep the original English default when present.
            for(const auto& release:edition::releases){
                auto it=s.dumps.find(release.id);
                if(it!=s.dumps.end() && inspect(it->second)==release.id) {
                    s.game_path=it->second;chosen=release.id;break;
                }
            }
        }
        if(!chosen) {
            for (const auto& folder : {base, base.parent_path()}) {
                for (auto it=fs::directory_iterator(folder,ec);!ec && it!=fs::directory_iterator();it.increment(ec)) {
                    const fs::path p=it->path();
                    std::string ext=p.extension().string();
                    std::transform(ext.begin(),ext.end(),ext.begin(),[](unsigned char ch){return char(std::tolower(ch));});
                    if(ext!=".3ds" && ext!=".cci" && ext!=".cxi")continue;
                    auto id=inspect(p);
                    if(id && (!chosen || id<chosen)){
                        s.game_path=p.string();chosen=id;
                    }
                }
            }
        }
        if(chosen)s.dumps[chosen]=s.game_path;
    }
    if (cli_dump) {
        std::error_code ec;
        auto absolute = std::filesystem::absolute(cli_dump, ec);
        s.game_path = ec ? cli_dump : absolute.string();
    }

    Layout layout;
    layout.update();
    // Resolve the 5x raster to a 1080p 16:9 canvas, including for old auto profiles.
    constexpr int window_w=1920,window_h=1080;
    s.window_height=window_h;
    s.resolution=5;
    float scale = 4.5f;
    SDL_Rect usable{0, 0, window_w, window_h};
    SDL_GetDisplayUsableBounds(SDL_GetPrimaryDisplay(), &usable);
    SDL_Window *window = SDL_CreateWindow("Yo-kai Watch 3", window_w, window_h,
                                          SDL_WINDOW_RESIZABLE | SDL_WINDOW_HIGH_PIXEL_DENSITY |
                                          (test ? SDL_WINDOW_HIDDEN : 0));
    if (!window) fatal("cannot create window: %s", SDL_GetError());
    // with the GPU renderer, the window's renderer shares its device, so GPU-rendered frames are
    // shown without copies
    SDL_Renderer *renderer = nullptr;
    SDL_GPUDevice *device = nullptr;
    auto create_renderer = [&] {
        if (s.gpu_renderer) {
            SDL_PropertiesID props = SDL_CreateProperties();
            SDL_SetBooleanProperty(props, SDL_PROP_GPU_DEVICE_CREATE_SHADERS_SPIRV_BOOLEAN, true);
            // SDL's debug checks (on unless asked otherwise) keep the current target's size on the
            // device, not the command buffer. The game thread and this one share the device, so the
            // window's viewport was now and then refused as larger than a target the game was drawing,
            // and that frame filled the whole window, stretched
            SDL_SetBooleanProperty(props, SDL_PROP_GPU_DEVICE_CREATE_DEBUGMODE_BOOLEAN, false);
            SDL_SetBooleanProperty(props, SDL_PROP_GPU_DEVICE_CREATE_PREFERLOWPOWER_BOOLEAN, s.prefer_integrated_gpu);
            device = SDL_CreateGPUDeviceWithProperties(props);
            SDL_DestroyProperties(props);
            if (device) { // which GPU and driver: the first thing to check when it runs slowly
                SDL_PropertiesID p = SDL_GetGPUDeviceProperties(device);
                const char *name = SDL_GetStringProperty(p, SDL_PROP_GPU_DEVICE_NAME_STRING, "unknown GPU");
                const char *driver = SDL_GetStringProperty(p, SDL_PROP_GPU_DEVICE_DRIVER_NAME_STRING, "");
                const char *version = SDL_GetStringProperty(p, SDL_PROP_GPU_DEVICE_DRIVER_VERSION_STRING, "");
                gpu_description = std::string(name) + " (" + driver + (*version ? " " : "") + version + ")";
                LOG("gpu: %s", gpu_description.c_str());
            }
            if (device && !(renderer = SDL_CreateGPURenderer(device, window))) {
                SDL_DestroyGPUDevice(device);
                device = nullptr;
            }
            if (!device) {
                // the shaders are SPIR-V, which only SDL's Vulkan backend takes: an SDL built
                // without Vulkan (vcpkg's sdl3 without [vulkan]) has no backend for them at all
                bool vulkan = false;
                for (int i = 0; i < SDL_GetNumGPUDrivers(); i++)
                    vulkan |= std::string_view(SDL_GetGPUDriver(i)) == "vulkan";
                LOG("no GPU device for the GPU renderer (%s%s); drawing on the CPU", SDL_GetError(),
                    vulkan ? "" : "; this SDL3 was built without Vulkan, which the GPU renderer needs");
            }
        }
        if (!renderer && !(renderer = SDL_CreateRenderer(window, nullptr)))
            fatal("cannot create a renderer: %s", SDL_GetError());
    };
    create_renderer();
    fatal_window = window;
    fatal_hook = show_fatal;
    SDL_SetRenderVSync(renderer, 1);

    // the launcher, unless turned off (Shift at startup or --launcher brings it back)
    bool shift = SDL_GetModState() & SDL_KMOD_SHIFT;
    std::error_code dump_ec;
    bool have_dump = !s.game_path.empty() && std::filesystem::is_regular_file(s.game_path, dump_ec);
    bool no_launcher = play || std::getenv("YW2_NO_LAUNCHER") != nullptr; // --play, unattended test runs
    if(!have_dump && !force_launcher && !cli_dump && !shift && !test){
        SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_INFORMATION,"Yo-kai Watch 3",
           "No compatible cartridge found. Open Builder.exe "
           "and select your .3ds file.",window);
        std::_Exit(2);
    }
    bool launcher = !no_launcher && (s.show_launcher || force_launcher || shift || !have_dump);
    for (;;) { // until a dump this executable plays is chosen
        if (launcher && !run_launcher(window, renderer, gpu_description)) std::_Exit(0);
        std::string problem;
        if (hand_off_or_explain(s.game_path, &problem)) break;
        LOG("%s", problem.c_str());
        SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_WARNING, "Clockwork", problem.c_str(), window);
        if (no_launcher) std::_Exit(1);
        launcher = true;
    }
    game_path = s.game_path;
    // Temporary overrides. Never persist these on F11 or layout changes.
    const bool safeStart=std::getenv("YKW3_SAFE_START")!=nullptr;
    if(safeStart){
        s.fullscreen=false;
        s.resolution=3;
        s.smooth_edges=false;
        s.frame_interpolation=false;
        s.hd_movies=false;
        s.vsync=true;
        LOG("startup: compatibility session, windowed, 3x, native movies, texturesHD=%d",int(s.hd_textures));
    }

    if (std::string_view(clockwork_binary)=="yw3_eur") {
        auto id=peek_program_id(game_path);
        int index=id ? edition::number(*id) : -1;
        if(index<0 || ((1u<<index)&YKW_EDITION_MASK)==0)
            fatal("This edition is not installed.");
        edition::selected=unsigned(index);
        auto &version=edition::current();
        s.language=int(version.console);
        s.dumps[version.id]=game_path;
        if(!test && (s.hd_textures || s.hd_movies)) {
            const auto dir=remaster::directory();
            const auto local=dir/"Languages"/version.code;
            const auto opening=std::string{"yw3_evop_0103_"}+version.code;
            std::error_code ec;
            const auto present=[&](const std::string& n){return std::filesystem::is_regular_file(local/n,ec);};
            if(std::filesystem::is_directory(dir/"Common",ec) &&
               ((s.hd_textures && (!present("Translation.yhd") || !present("Graphics.yhp"))) ||
                (s.hd_movies && (!present(opening+".yhv") || !present(opening+".yht") || !present(opening+".yvc"))))) {
                const auto message=std::string{"The HD pack for this edition ("}+version.label+
                    ") is incomplete. Open Builder.exe and rebuild the HD files.";
                SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_INFORMATION,"Yo-kai Watch 3",message.c_str(),window);
                std::_Exit(2);
            }
        }
        LOG("edition: %s %s id=%016llx console=%d",version.code,version.product,
            (unsigned long long)version.id,s.language);
    }
    std::string game_id; // for its layouts
    if (auto id = peek_program_id(game_path))
        if (const KnownDump *d = find_dump(*id)) {
            game_id = d->game;
            if (const GameInfo *g = find_game(d->game)) {
                std::string title = std::string(g->title) + "  |  Edition PC  ·  " + edition::current().label;
                SDL_SetWindowTitle(window, title.c_str());
                fatal_title = std::string("Clockwork: ") + g->title + " stopped";
            }
        }
    if (s.gpu_renderer != (device != nullptr)) { // changed in the launcher
        SDL_DestroyRenderer(renderer);
        renderer = nullptr;
        if (device) SDL_DestroyGPUDevice(device), device = nullptr;
        create_renderer();
    }
    if (device && !pica::gpu::init(device)) LOG("GPU renderer unavailable; drawing on the CPU");

    // apply the settings
    const bool pacedByDisplay=SDL_SetRenderVSync(renderer,s.vsync ? 1 : 0) && s.vsync;
    // Keep the native borderless path on a 1080p display. Only request a
    // different fullscreen mode on hardware offering the exact Full HD size.
    if(!test){
        auto id=SDL_GetDisplayForWindow(window);
        const auto *desktop=SDL_GetDesktopDisplayMode(id);
        SDL_DisplayMode fullHD{};
        if(!safeStart && desktop && (desktop->w!=1920 || desktop->h!=1080) &&
            SDL_GetClosestFullscreenDisplayMode(id,1920,1080,desktop->refresh_rate,false,&fullHD) &&
            fullHD.w==1920 && fullHD.h==1080) SDL_SetWindowFullscreenMode(window,&fullHD);
    }
    SDL_SetWindowFullscreen(window, !test && s.fullscreen); // keep automated runs off the desktop
    if (!s.fullscreen && !test && (window_w > usable.w || window_h+48 > usable.h)) {
        float fit = std::min(float(usable.w)/window_w, float(usable.h-48)/window_h);
        SDL_SetWindowSize(window, int(window_w*fit), int(window_h*fit));
        SDL_SetWindowPosition(window, SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED);
    }
    pica::set_widescreen(s.widescreen);
    pica::set_resolution_scale(device ? s.resolution : std::min(2,s.resolution));
    pica::set_hud_scale(float(s.hud_size) / 100.0f);
    pica::set_camera_zoom(float(s.camera_zoom) / 100.0f);
    pica::set_frame_interpolation(s.frame_interpolation);
    bool ai = s.ai_upscale;
    if (const char *e = std::getenv("YW2_AI_UPSCALE")) ai = std::atoi(e) != 0; // test override
    upscale::configure(ai && pica::gpu::active(), s.ai_upscale_factor);
    if (const char *e = std::getenv("YW2_INTERP")) pica::set_frame_interpolation(std::atoi(e) != 0);
    if (const char *e = std::getenv("YW2_ZOOM")) pica::set_camera_zoom(float(std::atoi(e)) / 100.0f);
    if (const char *e = std::getenv("YW2_HUD")) pica::set_hud_scale(float(std::atoi(e)) / 100.0f);
    if (const char *e = std::getenv("YW2_SCALE")) pica::set_resolution_scale(std::atoi(e)); // test overrides
    if (const char *e = std::getenv("YW2_WIDESCREEN")) pica::set_widescreen(std::atoi(e) != 0);
    open_audio();
    if (audio_stream) SDL_SetAudioStreamGain(audio_stream, test?0.f:float(s.volume) / 100.0f);
    layout.game = game_id;
    layout.update();
    SDL_SetRenderLogicalPresentation(renderer, int(layout.w), int(layout.h), SDL_LOGICAL_PRESENTATION_LETTERBOX);
    LOG("window: %s renderer, %.2fx scale", SDL_GetRendererName(renderer), double(scale));
    int outw=0, outh=0;
    SDL_GetRenderOutputSize(renderer, &outw, &outh);
    LOG("YKW3 native: linked=%d functions=%zu output=%dx%d scale=%d dual=%d widescreen=%d locale=%d interpolation=%d focus=%d",
        int(game_code::linked()), game_code::function_count(), outw, outh, s.resolution, int(!s.single_screen),
        int(s.widescreen), s.language, int(s.frame_interpolation), int(s.hd_focus));
    // a line of text over the game for a moment (F5 says which layout it chose)
    std::string message;
    uint64_t message_until = 0;
    auto show_message = [&](std::string text) { message = std::move(text), message_until = SDL_GetTicks() + 2500; };
    // applies a layout change, keeping the window's width and fitting its height to the new shape
    auto relayout = [&](bool persist = true) {
        float old_h = layout.h;
        layout.update();
        unified = s.fusion && s.single_screen && s.widescreen && s.smart_layout && device;
        composition::enable(unified);
        if (unified) layout.w=428,layout.h=240;
        if (persist && !safeStart) s.save();
        SDL_SetRenderLogicalPresentation(renderer, int(layout.w), int(layout.h),
            unified?SDL_LOGICAL_PRESENTATION_STRETCH:SDL_LOGICAL_PRESENTATION_LETTERBOX);
        if (old_h != layout.h && !test && !(SDL_GetWindowFlags(window) & SDL_WINDOW_FULLSCREEN)) {
            int ww, wh;
            SDL_GetWindowSize(window, &ww, &wh);
            SDL_SetWindowSize(window, ww, int(float(ww) * layout.h / layout.w));
        }
    };
    layout.top_width = s.widescreen ? 428.0f : float(TOP_WIDTH);
    relayout(false);

    SDL_Texture *textures[2];
    for (int i = 0; i < 2; i++) {
        textures[i] = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_RGBA32, SDL_TEXTUREACCESS_STREAMING, WIDTHS[i],
                                        SCREEN_HEIGHT);
        if (!textures[i]) fatal("cannot create screen texture: %s", SDL_GetError());
        SDL_SetTextureScaleMode(textures[i], scale_mode());
    }

    // the game gets a large host stack: recompiled code nests as deeply as the guest's calls
    SDL_PropertiesID props = SDL_CreateProperties();
    SDL_SetPointerProperty(props, SDL_PROP_THREAD_CREATE_ENTRY_FUNCTION_POINTER, reinterpret_cast<void *>(game_thread));
    SDL_SetStringProperty(props, SDL_PROP_THREAD_CREATE_NAME_STRING, "game");
    SDL_SetNumberProperty(props, SDL_PROP_THREAD_CREATE_STACKSIZE_NUMBER, 64 << 20);
    if (!SDL_CreateThreadWithProperties(props)) fatal("cannot start the game thread: %s", SDL_GetError());
    SDL_DestroyProperties(props);

    bool capture_requested = false;
    int burst_left = 0; // Shift+F12: frames still to save, one after another
    std::filesystem::path burst_dir;
    // renderer textures wrapping the GPU renderer's frame textures
    // and the size each was made for: the GPU renderer remakes its frame textures when a frame's
    // size changes, and a new one can come back at a freed one's address; shown with the old
    // size, only its top-left part filled the screen
    struct Wrapped {
        SDL_Texture *tex = nullptr;
        int w = 0, h = 0;
    };
    std::map<SDL_GPUTexture *, Wrapped> wrapped;
    SDL_Texture *shown_gpu[2] = {nullptr, nullptr};
    SDL_GPUTexture *shown_gpu_raw[2] = {nullptr, nullptr};
    auto gpu_texture = [&](SDL_GPUTexture *t, int w, int h) {
        Wrapped &wr = wrapped[t];
        if (wr.tex && (wr.w != w || wr.h != h)) SDL_DestroyTexture(wr.tex), wr.tex = nullptr;
        SDL_Texture *&tex = wr.tex;
        if (!tex) {
            wr.w = w, wr.h = h;
            SDL_PropertiesID p = SDL_CreateProperties();
            SDL_SetPointerProperty(p, SDL_PROP_TEXTURE_CREATE_GPU_TEXTURE_POINTER, t);
            SDL_SetNumberProperty(p, SDL_PROP_TEXTURE_CREATE_FORMAT_NUMBER, SDL_PIXELFORMAT_RGBA32);
            SDL_SetNumberProperty(p, SDL_PROP_TEXTURE_CREATE_ACCESS_NUMBER, SDL_TEXTUREACCESS_TARGET);
            SDL_SetNumberProperty(p, SDL_PROP_TEXTURE_CREATE_WIDTH_NUMBER, w);
            SDL_SetNumberProperty(p, SDL_PROP_TEXTURE_CREATE_HEIGHT_NUMBER, h);
            tex = SDL_CreateTextureWithProperties(renderer, p);
            SDL_DestroyProperties(p);
            if (!tex) LOG("cannot show a GPU frame: %s", SDL_GetError());
            else SDL_SetTextureScaleMode(tex, scale_mode());
        }
        return tex;
    };

    uint64_t last_scene = 0;
    Context candidate = CTX_OTHER;
    int candidate_frames = 0;

    float pointer_x=214,pointer_y=120;
    Uint64 pointer_seen=0, pointer_last=SDL_GetTicks();
    bool pointerHeld=false;
    frontend::BattleDrag battleDrag;
    int toolX=-1,toolDeadline=-1,confirmFrom=-1;
    bool toolClick=false;

    bool pointer_down=false;
    const char* previous_mode=nullptr;
    Uint64 padPendingSince=0;
    unsigned autoFrames=0,autoEvent=0;
    const Uint64 startupTime=SDL_GetTicks();
    frontend::VSyncPacer displayPacer(SDL_GetTicksNS());
    Uint64 lastPresent=0;
    const bool measurePacing=test && std::getenv("YKW3_TEST_PACING");
    std::ofstream paceTrace;
    if(measurePacing) paceTrace.open(platform::data_dir()/"presents.tsv");
    bool warnedStartup=false,announcedFrame=false,shownFirst=false,failedPresent=false;
    unsigned idlePolls=0;

    std::vector<SDL_Gamepad *> pads;
    int count = 0; // controllers already connected (the launcher consumed their "added" events)
    if (!test) if (SDL_JoystickID *ids = SDL_GetGamepads(&count)) {
        for (int j = 0; j < count; j++)
            if (SDL_Gamepad *g = SDL_OpenGamepad(ids[j])) pads.push_back(g);
        SDL_free(ids);
    }
    gift::init();
    for (;;) {
        SDL_Event e;
        while (SDL_PollEvent(&e)) {
            switch (e.type) {
            case SDL_EVENT_QUIT: std::_Exit(0);
            case SDL_EVENT_GAMEPAD_ADDED:
                if (test && e.gdevice.which!=control.pad_id) break;
                if (std::none_of(pads.begin(), pads.end(), [&](SDL_Gamepad *g) { return SDL_GetGamepadID(g) == e.gdevice.which; }))
                    if (SDL_Gamepad *g = SDL_OpenGamepad(e.gdevice.which)) pads.push_back(g);
                break;
            case SDL_EVENT_GAMEPAD_REMOVED:
                std::erase_if(pads, [&](SDL_Gamepad *g) {
                    if (SDL_GetGamepadID(g) != e.gdevice.which) return false;
                    SDL_CloseGamepad(g);
                    return true;
                });
                break;
            case SDL_EVENT_WINDOW_FOCUS_LOST:
                if (s.mute_in_background && audio_stream) SDL_SetAudioStreamGain(audio_stream, 0);
                break;
            case SDL_EVENT_WINDOW_FOCUS_GAINED:
                if (audio_stream) SDL_SetAudioStreamGain(audio_stream, test?0.f:float(s.volume) / 100.0f);
                break;
            case SDL_EVENT_KEY_DOWN:
                if (test || e.key.repeat || e.key.windowID!=SDL_GetWindowID(window)) break;
                if (e.key.scancode == SDL_SCANCODE_F11) {
                    s.fullscreen = !(SDL_GetWindowFlags(window) & SDL_WINDOW_FULLSCREEN);
                    SDL_SetWindowFullscreen(window, s.fullscreen);
                    if(!safeStart)s.save();
                }
                // Display modes belong to the launcher. No gameplay hotkey swaps LCDs.
                if (e.key.scancode == SDL_SCANCODE_F10)
                    show_message(pica::toggle_texture_dump() ? "Extraction des textures active (F10 pour arreter)"
                                                             : "Extraction des textures arretee");
                if (e.key.scancode == SDL_SCANCODE_F12 && (e.key.mod & SDL_KMOD_SHIFT)) { // a burst: animations
                    burst_dir = platform::data_dir() / "captures" / ("burst" + std::to_string(SDL_GetTicks()));
                    std::error_code ec;
                    std::filesystem::create_directories(burst_dir, ec);
                    burst_left = 90;
                    pica::request_draw_burst(burst_dir.string(), 60);
                } else if (e.key.scancode == SDL_SCANCODE_F12) {
                    capture_requested = true;
                }
                break;
            default: break;
            }
        }

        // smart layout: follow what the game shows, once it has shown it for a few frames
        if (!unified && s.single_screen && s.smart_layout) {
            pica::SceneInfo scene = pica::scene_info();
            if (scene.serial != last_scene) {
                last_scene = scene.serial;
                Context c = classify(scene);
                candidate_frames = c == candidate ? candidate_frames + 1 : 0;
                candidate = c;
                // a battle's bottom screen sometimes looks like something else for a moment: leaving
                // one takes longer (about 1.5 s; two scenes a frame, top and bottom)
                int needed = layout.context == CTX_BATTLE ? 90 : 8;
                if (candidate_frames >= needed && c != layout.context) {
                    layout.context = c;
                    LOG("layout: %s scene, %s", CONTEXT_NAMES[c], LAYOUT_IDS[layout_for(game_id, c)]);
                    relayout(false);
                }
            }
        }

        Input in;
        if(test){
            bool keys[SDL_SCANCODE_COUNT]={};
            if(control.fake_key>0)keys[control.fake_key]=true;
            in.buttons=keyboard_buttons(keys,in.circle_x,in.circle_y);
        }else in.buttons = keyboard_buttons(SDL_GetKeyboardState(nullptr), in.circle_x, in.circle_y);
        for (SDL_Gamepad *g : pads)
            if(!test || SDL_GetGamepadID(g)==control.pad_id)in.buttons |= gamepad_buttons(g, in.circle_x, in.circle_y);
        const Uint64 now=SDL_GetTicks();
        float elapsed=std::min(.06f,float(now-pointer_last)*.001f);
        pointer_last=now;pointer_down=false;
        if(unified)for(auto *g:pads){
            if(test && SDL_GetGamepadID(g)!=control.pad_id)continue;
            float dx=float(SDL_GetGamepadAxis(g,SDL_GAMEPAD_AXIS_RIGHTX))/32768.f;
            float dy=float(SDL_GetGamepadAxis(g,SDL_GAMEPAD_AXIS_RIGHTY))/32768.f;
            pointer_down=pointer_down || SDL_GetGamepadButton(g,SDL_GAMEPAD_BUTTON_RIGHT_STICK);
            if(dx*dx+dy*dy>.0484f || pointer_down){
                pointer_seen=now+2600;
                auto delta=[&](float v){return std::abs(v)<.17f?0.f:v*std::abs(v)*elapsed*290;};
                pointer_x=std::clamp(pointer_x+delta(dx),0.f,427.9f);
                pointer_y=std::clamp(pointer_y+delta(dy),0.f,239.9f);
            }
        }
        float mx, my, lx=0, ly=0;
        auto mouse=SDL_GetMouseState(&mx,&my);
        if(test){
            mouse=control.test_click?SDL_BUTTON_LMASK:0;
            mx=control.click_x;my=control.click_y;
        }
        bool clicked=(mouse&SDL_BUTTON_LMASK)!=0;
        if(!clicked || !unified)battleDrag.captured=false;
        if((mouse&SDL_BUTTON_RMASK)!=0)in.buttons|=BTN_B;
        if (clicked || pointer_down) {
            if(clicked){
                SDL_RenderCoordinatesFromWindow(renderer,mx,my,&lx,&ly);
                pointer_seen=0;
            }else lx=pointer_x,ly=pointer_y;
            float tx=0,ty=0;uint32_t button=0;
            const bool hit = !unified ? layout.touch_at(lx,ly,tx,ty) :
                clicked ? battleDrag.hit(fusion,!pointerHeld,lx,ly,tx,ty,button) :
                          fusion.hit(lx,ly,tx,ty,button);
            if (hit) {
                in.buttons|=button;in.touching=!button;
                in.touch_x = uint16_t(tx), in.touch_y = uint16_t(ty);
            }
        }
        // A wheel tap focuses an inactive tool but doesn't launch it.
        // Confirm only a new pointer press on the exact requested icon
        // after the game has drawn its yellow focus ring. Never carry the
        // press into a drill choice, course menu, or the aiming surface.
        if(gift::installed){
            const auto kb=SDL_GetKeyboardState(nullptr);
            auto key=[&](SDL_Scancode code){return test?control.fake_key==code:kb[code];};
            uint32_t buttons=in.buttons;
            if(clicked) buttons=0;
            if(test && !clicked){std::lock_guard lk(control.lock);buttons|=control.held.buttons;}
            if(key(SDL_SCANCODE_ESCAPE))buttons|=BTN_B;
            if(key(SDL_SCANCODE_RETURN))buttons|=BTN_A;
            if(key(SDL_SCANCODE_LEFT)||in.circle_x<-90)buttons|=BTN_LEFT;
            if(key(SDL_SCANCODE_RIGHT)||in.circle_x>90)buttons|=BTN_RIGHT;
            if(key(SDL_SCANCODE_UP)||in.circle_y>90)buttons|=BTN_UP;
            if(key(SDL_SCANCODE_DOWN)||in.circle_y<-90)buttons|=BTN_DOWN;
            float ax=0,ay=0;
            SDL_RenderCoordinatesFromWindow(renderer,mx,my,&ax,&ay);
            gift::tick(key(SDL_SCANCODE_F8),unified && !std::strcmp(fusion.mode,"exploration"),clicked,ax*1280/layout.w,ay*720/layout.h,
                (buttons&BTN_A?1:0)|(buttons&BTN_B?2:0)|(buttons&BTN_LEFT?4:0)|(buttons&BTN_RIGHT?8:0)|(buttons&BTN_UP?16:0)|(buttons&BTN_DOWN?32:0)|(buttons&BTN_L?64:0)|(buttons&BTN_R?128:0)|(buttons&BTN_X?256:0));
            if(gift::panel!=0||SDL_GetTicks()<gift::quiet.load())in={};
        }
        const bool pressed=clicked || pointer_down;
        const int frame=top_frames.load(std::memory_order_relaxed);
        const bool wheel=unified && !std::strcmp(fusion.mode,"d_link");
        if(!wheel || frame>toolDeadline || (in.buttons & ~BTN_A))toolX=-1;
        if(!pressed)toolClick=false;
        if(wheel && pressed && !pointerHeld){
            toolX=-1;
            if(in.touching && !in.buttons)for(const auto& z:fusion.targets){
                if(std::strncmp(z.role,"outil_",6) || lx<z.to.x || ly<z.to.y ||
                   lx>=z.to.x+z.to.w || ly>=z.to.y+z.to.h)continue;
                toolX=int(z.from.x); toolDeadline=frame+44;confirmFrom=-1;toolClick=true;
            }
            if(in.buttons==BTN_A)toolClick=true;
        }
        if(toolX>=0 && wheel){
            for(const auto& z:fusion.targets){
                if(z.button!=BTN_A || int(z.from.x)!=toolX || std::strncmp(z.role,"outil_",6))continue;
                // The guest ignores A while a tap is still settling.
                if(confirmFrom<0)confirmFrom=frame+6;
                in.touching=false;
                if(frame>=confirmFrom)in.buttons|=BTN_A;
                else in.buttons&=~BTN_A;
                break;
            }
        }
        if(toolClick && !wheel){
            in.touching=false;
            if(pressed)in.buttons&=~BTN_A;
        }
        pointerHeld=pressed;
        if(test && (control.fake_key!=SDL_SCANCODE_UNKNOWN||control.test_click||control.pad_button>=0||control.pad_axis>=0)){
            static int previous=-1;
            if(previous!=control.until){
                previous=control.until;
                LOG("entreePC: touche=%d bouton=%d axe=%d souris=%d -> %u pad=%d,%d ecran=%d %u,%u",
                    int(control.fake_key),control.pad_button,control.pad_axis,int(control.test_click),
                    in.buttons,in.circle_x,in.circle_y,int(in.touching),in.touch_x,in.touch_y);
            }
        }
        {
            std::lock_guard lk(input_lock);
            current_input = in;
            campInteraction.view(fusion,unified);
            fishingReel.active=unified && !std::strcmp(fusion.mode,"peche");
            if(!fishingReel.active)fishingReel.start=-1;
            battlePad.focus=unified && !std::strcmp(fusion.mode,"combat") && !pressed
                ? fusion.battleFocus : BattlePad::off;
            battlePad.hasGun=battlePad.focus>=0 && std::any_of(fusion.targets.begin(),fusion.targets.end(),
                [](const auto& z){return !std::strcmp(z.role,"blaster");});
            battlePad.sample(top_frames.load(std::memory_order_relaxed));
            fusion.battleGoal=battlePad.focus>=0 ? battlePad.goal : -1;
            fusion.battleReturn=battlePad.focus==BattlePad::grid ? battlePad.entry : -1;
            aim_pointer.view(unified && fusion.canAim,!std::strcmp(fusion.mode,"ciblage"),fusion.aimX,fusion.aimY);
            horizontal_answers=unified && !std::strcmp(fusion.mode,"dejeuner");
        }

        // Keep pumping events and sampling input without continuously
        // resubmitting unchanged LCDs while the GPU or storage is busy.
        const auto pollTime=SDL_GetTicks();
        bool idle=false;
        if(!s.vsync && lastPresent && pollTime-lastPresent<16 && !capture_requested && burst_left==0){
            std::lock_guard lk(frame_lock);
            idle=!frame_dirty[0] && !frame_dirty[1];
        }
        if(idle){
            ++idlePolls;
            SDL_Delay(1);
            continue;
        }
        if(frame>0 && !announcedFrame){
            LOG("startup: first game frame ready at %llu ms, dual=%d, vsync=%d",
                (unsigned long long)(pollTime-startupTime),int(!s.single_screen),int(pacedByDisplay));
            announcedFrame=true;
        }
        if(!announcedFrame && !warnedStartup && pollTime-startupTime>=5000){
            LOG("startup: waiting for first game frame after 5 s, window responding");
            warnedStartup=true;
        }

        Uint64 observed_swap=0,movie_plane=0;
        {
            const float max_top = s.widescreen ? 428.0f : float(TOP_WIDTH);
            std::lock_guard lk(frame_lock);
            for (int i = 0; i < 2; i++) {
                if (!frame_dirty[i]) continue;
                composition::show(i==0,frame_scene[i]);
                if (gpu_frame[i]) { // shown directly; keep canvas stable and cap growth to current widescreen setting
                    float logical = float(frame_width[i]) * SCREEN_HEIGHT / float(frame_height[i]);
                    if (i == 0 && logical > layout.top_width && logical <= max_top)
                        layout.top_width = logical, relayout(false);
                    if(test && control && i==0 && shown_gpu_raw[0]!=gpu_frame[0])
                        observed_swap=SDL_GetTicksNS();
                    shown_gpu_raw[i] = gpu_frame[i];
                    shown_gpu[i] = gpu_texture(gpu_frame[i], frame_width[i], frame_height[i]);
                    frame_dirty[i] = false;
                    continue;
                }
                shown_gpu[i] = nullptr;
                shown_gpu_raw[i] = nullptr;
                if (textures[i]->w != frame_width[i] || textures[i]->h != frame_height[i]) { // new size
                    SDL_DestroyTexture(textures[i]);
                    textures[i] = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_RGBA32, SDL_TEXTUREACCESS_STREAMING,
                                                    frame_width[i], frame_height[i]);
                    SDL_SetTextureScaleMode(textures[i], scale_mode());
                }
                if (i == 0) {
                    float logical = float(frame_width[0]) * SCREEN_HEIGHT / float(frame_height[0]);
                    if (logical > layout.top_width && logical <= max_top)
                        layout.top_width = logical, relayout(false);
                }
                SDL_UpdateTexture(textures[i], nullptr, frames[i].data(), frame_width[i] * 4);
                frame_dirty[i] = false;
            }
        }
        pica::gpu::reap_retired_lcd(
            [](SDL_GPUTexture *t, void *ctx) {
                auto *m = static_cast<std::map<SDL_GPUTexture *, Wrapped> *>(ctx);
                if (auto it = m->find(t); it != m->end()) {
                    if (it->second.tex) SDL_DestroyTexture(it->second.tex);
                    m->erase(it);
                }
            },
            [](SDL_GPUTexture *&p0, SDL_GPUTexture *&p1, void *) {
                std::lock_guard lk(frame_lock);
                p0 = gpu_frame[0], p1 = gpu_frame[1];
            },
            &wrapped, shown_gpu_raw[0], shown_gpu_raw[1]);
        SDL_SetRenderDrawColor(renderer, 0, 0, 0, 255);
        SDL_RenderClear(renderer);
        if(unified){
            const auto& scene=composition::visible();
            if(observed_swap && control.audio_clock)for(const auto &a:scene.top)
                if(a.format==1 && a.width==512 && (a.height==512 || a.height==256) && !a.perspective)
                    movie_plane=a.hash;
            SDL_Texture *overlay=scene.foreground?gpu_texture(scene.foreground,scene.fg_width,scene.fg_height):nullptr;
            if (overlay) SDL_SetTextureScaleMode(overlay,SDL_SCALEMODE_LINEAR);
            const auto &area=scene.district;
            SDL_Texture *district=area.texture?gpu_texture(area.texture,area.w,area.h):nullptr;
            if(district)SDL_SetTextureScaleMode(district,SDL_SCALEMODE_LINEAR);
            // Keep the normal present cadence on both sides of an app switch.
            // The timeout is only a fallback for an unrecognised keys-only page.
            bool motion=previous_mode && !show_touch && padBetweenApps(scene);
            if(!motion)padPendingSince=0;
            else if(!padPendingSince)padPendingSince=now;
            else if(now-padPendingSince>=1400)motion=false;
            fusion.draw(renderer,shown_gpu[0]?shown_gpu[0]:textures[0],shown_gpu[1]?shown_gpu[1]:textures[1],overlay,scene,show_touch,district,motion);
            if(motion){
                // Moving touch regions must not activate either application.
                fusion.targets.clear();
                fusion.canAim=false;
                fusion.mode="pad_motion";
            }
            netChoice.inspect(scene,fusion.mode);
            if(test && control)control.layers(scene,fusion.mode);
            if(pointer_seen>now)fusion.pointer(pointer_x,pointer_y,pointer_down);
            if(test && control && std::strcmp(fusion.mode,"adaptation")==0){
                if(++autoFrames==15 && autoEvent<96){
                    auto file=control.dir/("adapt-"+std::to_string(++autoEvent));
                    composition::dump(file.string()+".tsv");
                    fusion.record(file.string()+".zones");
                }
            }else autoFrames=0;
            if(previous_mode!=fusion.mode){
                LOG("interface: %s (%zu actions)",fusion.mode,fusion.targets.size());
                previous_mode=fusion.mode;
            }
        }else for (int i : {layout.first, 1 - layout.first}) {
            if (!layout.shown[i]) continue;
            SDL_Texture *t = shown_gpu[i] ? shown_gpu[i] : textures[i];
            // the source rect is in native pixels; frames may be rendered larger or narrower
            // (e.g. a 400px 2D/cutscene frame inside a 428px widescreen canvas -> pillarbox cleanly)
            float k = float(t->h) / SCREEN_HEIGHT;
            SDL_FRect src = {layout.src[i].x * k, layout.src[i].y * k, layout.src[i].w * k, layout.src[i].h * k};
            SDL_FRect dst = layout.rect[i];
            if (src.w > float(t->w) && float(t->w) > 0.0f) {
                float ratio = float(t->w) / src.w;
                src.x = 0.0f;
                src.w = float(t->w);
                float new_w = dst.w * ratio;
                dst.x += (dst.w - new_w) * 0.5f;
                dst.w = new_w;
            }
            SDL_SetTextureAlphaModFloat(t, layout.alpha[i]);
            SDL_RenderTexture(renderer, t, &src, &dst);
            if (layout.framed && i != layout.first) { // frame the inset
                SDL_SetRenderDrawColor(renderer, 255, 255, 255, 160);
                SDL_RenderRect(renderer, &dst);
            }
        }
        if (!message.empty() && SDL_GetTicks() < message_until) { // in logical units, over the bottom edge
            float tw = float(message.size()) * SDL_DEBUG_TEXT_FONT_CHARACTER_SIZE, th = SDL_DEBUG_TEXT_FONT_CHARACTER_SIZE;
            float x = std::max(2.0f, (layout.w - tw) / 2), y = layout.h - th - 8;
            SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_BLEND);
            SDL_SetRenderDrawColor(renderer, 10, 30, 70, 210);
            SDL_FRect box{x - 4, y - 3, tw + 8, th + 6};
            SDL_RenderFillRect(renderer, &box);
            SDL_SetRenderDrawColor(renderer, 255, 255, 255, 255);
            SDL_RenderDebugText(renderer, x, y, message.c_str());
        }
        // YW2_WINDOW_SCREENSHOT=<prefix>:<frame>[:<every>:<count>]: saves what the window shows
        // at game frame <frame> (then every <every> frames, <count> times) as <prefix>N.png, then quits
        gift::paint(renderer,layout.w,layout.h);
        static const char *window_shot = std::getenv("YW2_WINDOW_SCREENSHOT");
        static int shots_taken = 0;
        if (window_shot) {
            std::string spec = window_shot, prefix = spec;
            int at = 600, every = 1, count = 1;
            if (auto c = spec.find(':', 2); c != std::string::npos) {
                prefix = spec.substr(0, c);
                std::sscanf(spec.c_str() + c + 1, "%d:%d:%d", &at, &every, &count);
            }
            if (top_frames >= at + shots_taken * every) {
                std::string file = prefix + std::to_string(shots_taken) + ".png";
                SDL_Surface *surface = SDL_RenderReadPixels(renderer, nullptr);
                if (!surface || !SDL_SavePNG(surface, file.c_str())) LOG("window screenshot %s: %s", file.c_str(), SDL_GetError());
                if (surface) SDL_DestroySurface(surface);
                if (++shots_taken >= count) std::_Exit(0);
            }
        }
        if (control) control.tick(top_frames, renderer);
        if (test && std::filesystem::exists(platform::data_dir() / "fin")) {
            std::fflush(nullptr);
            std::_Exit(0);
        }
        if (burst_left > 0) {
            if (SDL_Surface *surface = SDL_RenderReadPixels(renderer, nullptr)) {
                char file[16];
                std::snprintf(file, sizeof file, "%03d.png", 90 - burst_left);
                SDL_SavePNG(surface, (burst_dir / file).string().c_str());
                SDL_DestroySurface(surface);
            }
            if (--burst_left == 0) LOG("captured %s", burst_dir.string().c_str());
        }
        if (capture_requested) { // F12: a screenshot plus what the scene detection saw, for tuning it
            capture_requested = false;
            auto dir = platform::data_dir() / "captures";
            std::error_code ec;
            std::filesystem::create_directories(dir, ec);
            std::string name = std::to_string(SDL_GetTicks());
            if (SDL_Surface *surface = SDL_RenderReadPixels(renderer, nullptr)) {
                SDL_SavePNG(surface, (dir / (name + ".png")).string().c_str());
                SDL_DestroySurface(surface);
            }
            if(unified){
                fusion.record(dir/(name+".zones"));
                composition::dump(dir/(name+".tsv"));
            }
            pica::request_draw_log((dir / (name + "_draws.txt")).string());
            // what the game did lately and what each of its threads waits on, for bugs that build up
            // over a session (the map's missing chunks)
            log_cfg::save_recent((dir / (name + "_recent.txt")).string().c_str());
            if (std::FILE *f = std::fopen((dir / (name + "_threads.txt")).string().c_str(), "w")) {
                kernel::dump_threads(f);
                std::fclose(f);
            }
            pica::SceneInfo scene = pica::scene_info();
            std::ofstream f(dir / (name + ".txt"));
            f << "context " << CONTEXT_NAMES[classify(scene)] << "\ntop_draws " << scene.top_draws << "\ntop_3d_draws "
              << scene.top_3d_draws << "\nbottom_draws " << scene.bottom_draws << "\nbottom_textures";
            for (uint64_t t : scene.bottom_textures) f << " " << std::hex << t << std::dec;
            f << "\n";
            LOG("captured %s", (dir / name).string().c_str());
        }
        const Uint64 presentStart=SDL_GetTicks();
        bool presented=SDL_RenderPresent(renderer);
        lastPresent=SDL_GetTicks();
        if(!presented){
            if(!failedPresent)LOG("display: present failed: %s",SDL_GetError());
            failedPresent=true;
            SDL_Delay(8);
        }else{
            failedPresent=false;
            if(announcedFrame && !shownFirst){
                shownFirst=true;
                LOG("startup: first game frame presented at %llu ms, idle polls=%u",
                    (unsigned long long)(lastPresent-startupTime),idlePolls);
            }
            if(lastPresent-presentStart>=1000)
                LOG("display: present took %llu ms",(unsigned long long)(lastPresent-presentStart));
        }

        if(observed_swap)control.record_swap(observed_swap,SDL_GetTicksNS(),unified?fusion.mode:"deux",presented,movie_plane);
        if(measurePacing){
            paceTrace<<SDL_GetTicksNS()<<'\t'<<frame<<'\t'<<presented<<'\n';
            if((frame & 31)==0)paceTrace.flush();
        }
        if(s.vsync){
            const auto remaining=displayPacer.afterPresent(SDL_GetTicksNS());
            if(remaining) SDL_DelayPrecise(remaining);
        }
        if(test && !measurePacing) SDL_Delay(2);
    }
}

} // namespace frontend

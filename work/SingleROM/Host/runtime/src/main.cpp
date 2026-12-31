#include "dump.h"
#include "frontend/games.h"
#include "mods.h"
#include "frontend/frontend.h"
#include "frontend/handoff.h"
#include "game_code.h"
#include "kernel/kernel.h"
#include "loader.h"
#include "log.h"
#include "memory.h"
#include "net/air.h"
#include "platform.h"
#include <filesystem>
#include <chrono>
#include <fstream>

#include <csignal>
#include <cstring>
#include <cstdlib>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX 1
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

#ifndef _WIN32
#include <dlfcn.h>
#include <execinfo.h>
#include <sys/time.h>
#include <unistd.h>
#if defined(__linux__)
#include <ucontext.h> // the profiler (Linux only)
#endif

#include <algorithm>
#include <atomic>
#include <map>
#endif

namespace {
GameImage game;

// on the game thread: load the dump (with its update, if there is one) and run it
void game_main(const char *dump_path) {
    std::string update; // its update (frontend::use_update, or found by the launcher)
    if (auto id = peek_program_id(dump_path)) update = frontend::update_for(*id);
    open_dump(dump_path, update);
    const frontend::KnownDump *known = frontend::find_dump(dump().program_id());
    mods::apply(dump(), known ? known->game : "", dump().program_id());
    mem::init();
    if (!game_code::linked()) { // the clockwork program: the game's code is its module
        std::string why;
        if (!known) fatal("Clockwork doesn't recognize this game.");
        if (!game_code::load_module(frontend::code_binary(*known, dump().has_update()), &why)) fatal("%s", why.c_str());
    }
    if (!std::getenv("YKW3_TEST_DATA") || std::getenv("YKW3_TEST_BACKUP")) {
        namespace fs = std::filesystem;
        const auto game_dir = platform::game_dir(dump().program_id());
        std::error_code ec;
        if (fs::exists(game_dir / "save",ec)) {
            const auto time = std::chrono::system_clock::now().time_since_epoch();
            const auto stamp = std::to_string(std::chrono::duration_cast<std::chrono::milliseconds>(time).count());
            const auto backup = platform::data_dir() / "Backups" / (game_dir.filename().string()+"-"+stamp);
            fs::create_directories(backup.parent_path(), ec);
            if (!ec) fs::copy(game_dir,backup,fs::copy_options::recursive | fs::copy_options::skip_symlinks,ec);
            if (ec) LOG("sauvegarde: copie de secours impossible (%s)",ec.message().c_str());
            else LOG("sauvegarde: copie de secours %s",backup.string().c_str());
        }
    }
    game = load_game();
    kernel::init(game);
    if (net::air_wanted()) net::air_start(); // in the room from the start, so the others see us
    kernel::run(game);
}

#ifndef _WIN32
// report faults inside guest memory with the guest address
void on_fault(int sig, siginfo_t *info, void *) {
    uint32_t guest;
    char buf[160];
    int n;
    if (mem::guest_address(info->si_addr, &guest))
        n = std::snprintf(buf, sizeof buf, "fatal: guest memory fault at %08x (unmapped)\n", guest);
    else
        n = std::snprintf(buf, sizeof buf, "fatal: host fault (signal %d) at %p\n", sig, info->si_addr);
    (void)!write(2, buf, size_t(n));
    // not async-signal-safe, but the process is ending and this is what makes faults debuggable
    print_trace();
#if defined(__linux__)
    // where in the runtime it happened: "module(+offset)" lines for addr2line
    void *frames[32];
    int count = backtrace(frames, 32);
    Dl_info self{};
    dladdr(reinterpret_cast<void *>(&on_fault), &self);
    for (int i = 0; i < count; i++) {
        Dl_info d{};
        if (dladdr(frames[i], &d) && d.dli_fbase == self.dli_fbase)
            std::fprintf(stderr, "  host frame %d: yw2+%#lx\n", i,
                         (unsigned long)(uintptr_t(frames[i]) - uintptr_t(self.dli_fbase)));
    }
#endif
    if (fatal_hook) fatal_hook("The game stopped because of an internal error (see the log).");
    _exit(1);
}

void on_quit(int) { kernel::dump_threads(); }

// YW2_PROFILE=<file>: samples the host program counter of whichever thread is using CPU
// (SIGPROF), and on SIGTERM/SIGINT writes "<count> <offset in executable>" lines for
// `addr2line -f -C -e yw2`
#if defined(__linux__) && defined(__x86_64__)
constexpr size_t PROFILE_MAX = 1 << 22;
uintptr_t *profile_samples;
std::atomic<size_t> profile_count{0};
const char *profile_path;

void on_prof(int, siginfo_t *, void *uc) {
    size_t i = profile_count.fetch_add(1, std::memory_order_relaxed);
    if (i < PROFILE_MAX) profile_samples[i] = uintptr_t(static_cast<ucontext_t *>(uc)->uc_mcontext.gregs[REG_RIP]);
}

void write_profile(int) {
    signal(SIGPROF, SIG_IGN);
    Dl_info info{};
    dladdr(reinterpret_cast<void *>(&write_profile), &info);
    uintptr_t base = uintptr_t(info.dli_fbase);
    std::map<uintptr_t, size_t> hist;
    size_t n = std::min(profile_count.load(), PROFILE_MAX);
    for (size_t i = 0; i < n; i++) hist[profile_samples[i]]++;
    // "<count> <offset>" for the game binary; "<count> lib:<library>:<symbol>" for shared libraries
    if (FILE *f = std::fopen(profile_path, "w")) {
        for (auto [pc, c] : hist) {
            Dl_info d{};
            if (dladdr(reinterpret_cast<void *>(pc), &d) && d.dli_fbase != info.dli_fbase) {
                const char *lib = d.dli_fname ? std::strrchr(d.dli_fname, '/') : nullptr;
                std::fprintf(f, "%zu lib:%s:%s:%#lx\n", c, lib ? lib + 1 : "?", d.dli_sname ? d.dli_sname : "?",
                             (unsigned long)(pc - uintptr_t(d.dli_fbase)));
            } else {
                std::fprintf(f, "%zu %#lx\n", c, (unsigned long)(pc - base));
            }
        }
        std::fclose(f);
    }
    _exit(0);
}

void start_profiler() {
    profile_path = std::getenv("YW2_PROFILE");
    if (!profile_path) return;
    profile_samples = new uintptr_t[PROFILE_MAX];
    struct sigaction sa {};
    sa.sa_sigaction = on_prof;
    sa.sa_flags = SA_SIGINFO | SA_RESTART;
    sigaction(SIGPROF, &sa, nullptr);
    signal(SIGTERM, write_profile);
    signal(SIGINT, write_profile);
    itimerval t{{0, 1000}, {0, 1000}}; // 1 kHz of CPU time
    setitimer(ITIMER_PROF, &t, nullptr);
}
#else
void start_profiler() {}
#endif

void install_fault_handler() {
    signal(SIGQUIT, on_quit); // Ctrl+\ prints the guest threads
    start_profiler();
    struct sigaction sa {};
    sa.sa_sigaction = on_fault;
    sa.sa_flags = SA_SIGINFO;
    sigaction(SIGSEGV, &sa, nullptr);
    sigaction(SIGBUS, &sa, nullptr);
}
#else
// Record diagnostic addresses relative to the installed image. No dump,
 // heap contents, player data or network reporting are needed to use the .map.
LONG WINAPI game_fault(EXCEPTION_POINTERS *ep) {
    auto &exception=*ep->ExceptionRecord;
    std::fprintf(stderr,"fatal: Windows code=%08lx thread=%lu\n",
                 exception.ExceptionCode,GetCurrentThreadId());
    if (exception.ExceptionCode==EXCEPTION_ACCESS_VIOLATION && exception.NumberParameters>=2) {
        uint32_t guest=0;
        auto at=exception.ExceptionInformation[1];
        if(mem::guest_address(reinterpret_cast<void*>(at),&guest))
            std::fprintf(stderr,"  memoire invitée %08x\n",guest);
        else std::fprintf(stderr,"  memoire Windows, acces=%llu nul=%d\n",
                          static_cast<unsigned long long>(exception.ExceptionInformation[0]),at<65536);
    }
#if defined(_M_X64)
    CONTEXT c=*ep->ContextRecord;
    auto module=GetModuleHandleW(nullptr);
    for(int i=0;i<32 && c.Rip && c.Rsp;i++){
        MEMORY_BASIC_INFORMATION region{};
        if(!VirtualQuery(reinterpret_cast<void*>(c.Rip),&region,sizeof region)) break;
        auto base=region.AllocationBase;
        auto rva=static_cast<unsigned long long>(c.Rip-reinterpret_cast<uintptr_t>(base));
        char path[MAX_PATH+1]={};
        if(base!=module && region.Type==MEM_IMAGE)
            GetModuleFileNameA(static_cast<HMODULE>(base),path,MAX_PATH);
        const char *name=std::strrchr(path,'\\');
        std::fprintf(stderr,"  #%d %s+%llx\n",i,base==module?"YoKaiWatch3":name?name+1:"module",rva);
        DWORD64 image=0, frame=0;
        auto entry=RtlLookupFunctionEntry(c.Rip,&image,nullptr);
        if(!entry) {
            SIZE_T read=0;
            if(!ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(c.Rsp),&c.Rip,8,&read)||read!=8) break;
            c.Rsp+=8;
        } else {
            void *handler=nullptr;
            RtlVirtualUnwind(UNW_FLAG_NHANDLER,image,c.Rip,entry,&c,&handler,&frame,nullptr);
        }
    }
#endif
    std::fflush(stderr);
    return EXCEPTION_CONTINUE_SEARCH;
}
void install_fault_handler() { SetUnhandledExceptionFilter(game_fault); }
#endif
} // namespace

int main(int argc, char **argv) {
    if (!std::getenv("YKW3_TEST_DATA")) {
        const auto dir = platform::data_dir() / "Logs";
        std::error_code ec;
        std::filesystem::create_directories(dir,ec);
        auto now = std::chrono::system_clock::now().time_since_epoch();
        auto stamp = std::to_string(std::chrono::duration_cast<std::chrono::milliseconds>(now).count());
        if (!ec) {
            const auto journal=dir/("session-"+stamp+".log");
#ifdef _WIN32
            _wfreopen(journal.c_str(),L"w",stderr);
#else
            std::freopen(journal.c_str(),"w",stderr);
#endif
        }
    }
    if(std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_TIMED_VIDEO") && std::getenv("YW2_CONTROL")){
        // Keep timed playback independent of the drive used for captures.
        static char trace_log[512*1024];
        std::setvbuf(stderr,trace_log,_IOFBF,sizeof trace_log);
    }else std::setvbuf(stderr,nullptr,_IONBF,0);
    log_cfg::init();
    install_fault_handler();
    const char *dump = nullptr;
    bool force_launcher = false, play = false;
    for (int i = 1; i < argc; i++) {
        if (std::strcmp(argv[i], "--launcher") == 0) force_launcher = true;
        else if (std::strcmp(argv[i], "--play") == 0) play = true; // straight into the game
        else if (std::strcmp(argv[i], "--update") == 0 && i + 1 < argc) {
            if (!frontend::use_update(argv[++i])) {
                std::fprintf(stderr, "%s isn't a decrypted update Clockwork can read\n", argv[i]);
                return 1;
            }
        }
        else if (std::strcmp(argv[i], "--help") == 0 || std::strcmp(argv[i], "-h") == 0) {
            std::printf("Clockwork: Yo-kai Watch, recompiled for PC\n"
                        "usage: %s [--launcher | --play] [--update <its update (.cia/.cxi)>] [your decrypted game dump "
                        "(.3ds/.cci/.cxi/.cia)]\n",
                        argv[0]);
            return 0;
        } else dump = argv[i];
    }
    frontend::run(game_main, dump, force_launcher, play);
}

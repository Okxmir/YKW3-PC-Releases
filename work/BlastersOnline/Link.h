#pragma once
#include <atomic>
#include <cstdlib>
#ifdef _WIN32
#include <windows.h>
#else
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#endif
namespace pcnet {
inline int *memory(){
    static int *block=[]()->int*{
        auto name=std::getenv("YKW3_ONLINE_CHANNEL");
        if(!name)return nullptr;
#ifdef _WIN32
        HANDLE h=OpenFileMappingA(FILE_MAP_ALL_ACCESS,FALSE,name);
        if(!h)return nullptr;
        auto map=static_cast<int*>(MapViewOfFile(h,FILE_MAP_ALL_ACCESS,0,0,0));
        CloseHandle(h);return map;
#else
        int fd=open(name,O_RDWR|O_CLOEXEC|O_NOFOLLOW);
        if(fd<0)return nullptr;
        struct stat st{};
        void* addr=MAP_FAILED;
        if(!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_uid==getuid() && st.st_size==64)
            addr=mmap(nullptr,64,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
        close(fd);
        return addr==MAP_FAILED?nullptr:static_cast<int*>(addr);
#endif
    }();
    return block;
}
inline int read(int index){return memory()?std::atomic_ref<int>(memory()[index]).load():0;}
inline void write(int index,int value){if(memory())std::atomic_ref<int>(memory()[index]).store(value);}
inline std::atomic<bool> online{false};
inline std::atomic<bool> inRaid{false};
inline std::atomic<bool> newPartner{false};
inline bool padSession(){const int mode=read(0);return online.load()&&(mode==2||mode==3);}
inline void start(){
    newPartner=false;
    bool remote=read(0)>0 && read(4)>0;
    online.store(remote);
    if(remote)write(5,1);
}
inline void stop(){inRaid=false;if(online.exchange(false))write(5,-1);}
}


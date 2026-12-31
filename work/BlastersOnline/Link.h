#pragma once
#include <atomic>
#include <cstdlib>
#include <windows.h>
namespace pcnet {
inline int *memory(){
    static int *block=[]()->int*{
        auto name=std::getenv("YKW3_ONLINE_CHANNEL");
        if(!name)return nullptr;
        HANDLE h=OpenFileMappingA(FILE_MAP_ALL_ACCESS,FALSE,name);
        if(!h)return nullptr;
        auto map=static_cast<int*>(MapViewOfFile(h,FILE_MAP_ALL_ACCESS,0,0,0));
        CloseHandle(h);return map;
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


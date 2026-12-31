#pragma once
#include "hd_shortcuts.h"

namespace hd::watch {
#include "clock_hd.inc"

inline bool applies(uint64_t hash,unsigned w,unsigned h,unsigned fmt,unsigned scale){
    return hash==shortcuts::clockSheet && w==128 && h==128 && fmt==0 && scale==4;
}

// Decode the supersampled layers only for the exact common watch atlas.
// A failed overlay must still match the dimensions promised to the renderer.
inline void expand(shortcuts::Bytes& src,bool useLayers){
    if(src.size()!=512*512*4){src.clear();return;}
    shortcuts::Bytes dst(1024*1024*4);
    uLongf n=static_cast<uLongf>(dst.size());
    if(!useLayers || uncompress(dst.data(),&n,clockLayers,
        static_cast<uLong>(sizeof(clockLayers)))!=Z_OK || n!=dst.size()){
        for(size_t x=0;x<1024;x++)for(size_t y=0;y<1024;y++){
            std::copy_n(&src[4*((x/2)*512+y/2)],4,&dst[4*(x*1024+y)]);
        }
    }
    src.swap(dst);
}
}

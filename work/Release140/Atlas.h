#pragma once
#include <vector>
#include <cstdint>
#include <cstring>
#include <iterator>
#include <zstd.h>

namespace hd::menu140 {
struct Rect { unsigned x,y,w,h; };
struct Sheet { unsigned w,h,format,first,count,offset,size,raw; };
#include "Atlas.inc"
// These rectangles are in the upright artwork's coordinate system.
// The pack loader and GPU store a column of that artwork per row.
inline bool apply(std::uint64_t hash,unsigned w,unsigned h,unsigned fmt,unsigned scale,
                  std::vector<std::uint8_t>& output) {
    const auto t=lookup(hash);
    if(!t.count || w!=t.w || h!=t.h || fmt!=t.format || scale!=4 ||
       output.size()!=size_t(w)*h*scale*scale*4 ||
       size_t(t.first)+t.count>std::size(cells) || size_t(t.offset)+t.size>sizeof(payload))return false;
    size_t bytes=0;
    for(unsigned i=0;i<t.count;++i){
        const auto r=cells[t.first+i];
        if(r.x+r.w>h*scale || r.y+r.h>w*scale)return false;
        bytes+=size_t(r.w)*r.h*4;
    }
    if(bytes!=t.raw)return false;
    std::vector<std::uint8_t> pixels(bytes);
    if(ZSTD_decompress(pixels.data(),bytes,payload+t.offset,t.size)!=bytes)return false;
    auto src=pixels.data();
    for(unsigned i=0;i<t.count;++i){
        const auto r=cells[t.first+i];
        for(unsigned x=0;x<r.w;++x){
            auto dst=output.data()+4*(size_t(r.x+x)*w*scale+r.y);
            for(unsigned y=0;y<r.h;++y)
                std::memcpy(dst+4*y,src+4*(size_t(y)*r.w+x),4);
        }
        src+=size_t(r.w)*r.h*4;
    }
    return true;
}
}

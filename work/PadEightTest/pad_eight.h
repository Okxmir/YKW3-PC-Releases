#pragma once
#include <cstdint>
#include <vector>
#include <cstring>
#include <zlib.h>

namespace hd::pad_eight {
struct Slot { unsigned cell, sprite; };
#include "pad_eight.inc"
inline constexpr unsigned side=224, stride=256*4, bytes=side*side*4;
inline bool apply(std::uint64_t hash,unsigned w,unsigned h,unsigned format,unsigned scale,
                  std::vector<std::uint8_t>& output) {
    if(hash!=0x45beca816b589dd8ULL || w!=256 || h!=512 || format!=4 || scale!=4 ||
       output.size()!=stride*2048*4)return false;
    std::vector<std::uint8_t> tiles(8*bytes);
    uLongf n=static_cast<uLongf>(tiles.size());
    if(uncompress(tiles.data(),&n,packed,sizeof(packed))!=Z_OK || n!=tiles.size()) return false;
    // The texture is stored column-first. Keep other cells, text, backgrounds and badges intact.
    for(const auto [cell,sprite] : slots){
        const unsigned x=(cell%8)*side, y=(cell/8)*side;
        auto src=tiles.data()+sprite*bytes;
        auto dst=output.data()+4*(x*stride+y);
        for(unsigned i=0;i<side;++i)
            std::memcpy(dst+i*stride*4,src+i*side*4,side*4);
    }
    return true;
}
}


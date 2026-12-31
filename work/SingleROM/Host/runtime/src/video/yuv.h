#pragma once
#include "video/color.h"
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#if defined(_MSC_VER) && defined(_M_X64)
#include <SDL3/SDL_cpuinfo.h>
#include <immintrin.h>
#endif
namespace pica {
// Common conversion for the y2r:u service and the offline test that follows
// the same 8x8 RGB8 route as the game. Fixed-point, rounded before clamping.
inline constexpr int16_t y2r_coefficients[4][8] = {
    {0x100, 0x166, 0xB6, 0x58, 0x1C5, -0x166F, 0x10EE, -0x1C5B},
    {0x100, 0x193, 0x77, 0x2F, 0x1DB, -0x1933, 0xA7C, -0x1D51},
    {0x12A, 0x198, 0xD0, 0x64, 0x204, -0x1BDE, 0x10F2, -0x229B},
    {0x12A, 0x1CA, 0x88, 0x36, 0x21C, -0x1F04, 0x99C, -0x2421}
};
inline Rgba y2r_pixel(const int16_t *c, int Y, int U, int V, uint8_t alpha) {
    int cy = c[0] * Y;
    int r = ((cy + c[1] * V) >> 3) + c[5] + 0x18;
    int g = ((cy - c[2] * V - c[3] * U) >> 3) + c[6] + 0x18;
    int b = ((cy + c[4] * U) >> 3) + c[7] + 0x18;
    return {uint8_t(std::clamp(r >> 5, 0, 255)), uint8_t(std::clamp(g >> 5, 0, 255)),
            uint8_t(std::clamp(b >> 5, 0, 255)), alpha};
}

// Convert a 4x4 block to sixteen packed BGR texels in Z order. Four
// consecutive texels share U and V. All products use 32-bit lanes. For
// arithmetic shifts, ((v >> 3) + k) >> 5 == (v + 8*k) >> 8, including
// negative values. Saturation is the same as the scalar y2r_pixel path.
#if defined(_MSC_VER) && defined(_M_X64)
struct YuvBatch {
    __m128i y0,y1,y2,y3;
    __m128i cy,rv,gv,gu,bu,dr,dg,db;
    explicit YuvBatch(const int16_t *c) {
        cy=_mm_set1_epi32(c[0]);rv=_mm_set1_epi32(c[1]);
        gv=_mm_set1_epi32(-int(c[2]));gu=_mm_set1_epi32(-int(c[3]));
        bu=_mm_set1_epi32(c[4]);dr=_mm_set1_epi32(8*(c[5]+0x18));
        dg=_mm_set1_epi32(8*(c[6]+0x18));db=_mm_set1_epi32(8*(c[7]+0x18));
    }
    static __forceinline __m128i sample_uv(const uint8_t* src,unsigned pitch){
        uint16_t a,b;std::memcpy(&a,src,2);std::memcpy(&b,src+pitch,2);
        return _mm_cvtepu8_epi32(_mm_cvtsi32_si128(int(uint32_t(a)|(uint32_t(b)<<16))));
    }
    __forceinline __m128i to_rgb(__m128i base)const{
        auto a=_mm_srai_epi32(_mm_add_epi32(y0,_mm_shuffle_epi32(base,0x00)),8);
        auto b=_mm_srai_epi32(_mm_add_epi32(y1,_mm_shuffle_epi32(base,0x55)),8);
        auto c=_mm_srai_epi32(_mm_add_epi32(y2,_mm_shuffle_epi32(base,0xaa)),8);
        auto d=_mm_srai_epi32(_mm_add_epi32(y3,_mm_shuffle_epi32(base,0xff)),8);
        return _mm_packus_epi16(_mm_packs_epi32(a,b),_mm_packs_epi32(c,d));
    }
    static __forceinline __m128i merge(__m128i b,__m128i g,__m128i r){
        return _mm_or_si128(_mm_or_si128(b,g),r);
    }
    __forceinline void convert(const uint8_t *Y,const uint8_t *U,const uint8_t *V,unsigned w,uint8_t *out){
        auto row01=_mm_unpacklo_epi16(_mm_loadu_si32(Y),_mm_loadu_si32(Y+w));
        auto row23=_mm_unpacklo_epi16(_mm_loadu_si32(Y+2*w),_mm_loadu_si32(Y+3*w));
        auto z=_mm_unpacklo_epi64(row01,row23);
        y0=_mm_mullo_epi32(_mm_cvtepu8_epi32(z),cy);
        y1=_mm_mullo_epi32(_mm_cvtepu8_epi32(_mm_srli_si128(z,4)),cy);
        y2=_mm_mullo_epi32(_mm_cvtepu8_epi32(_mm_srli_si128(z,8)),cy);
        y3=_mm_mullo_epi32(_mm_cvtepu8_epi32(_mm_srli_si128(z,12)),cy);
        auto u=sample_uv(U,w/2),v=sample_uv(V,w/2);
        auto b=to_rgb(_mm_add_epi32(db,_mm_mullo_epi32(u,bu)));
        auto g=to_rgb(_mm_add_epi32(dg,_mm_add_epi32(_mm_mullo_epi32(u,gu),_mm_mullo_epi32(v,gv))));
        auto r=to_rgb(_mm_add_epi32(dr,_mm_mullo_epi32(v,rv)));
        _mm_storeu_si128(reinterpret_cast<__m128i*>(out+0),merge(
            _mm_shuffle_epi8(b,_mm_setr_epi8(0,-1,-1,1,-1,-1,2,-1,-1,3,-1,-1,4,-1,-1,5)),
            _mm_shuffle_epi8(g,_mm_setr_epi8(-1,0,-1,-1,1,-1,-1,2,-1,-1,3,-1,-1,4,-1,-1)),
            _mm_shuffle_epi8(r,_mm_setr_epi8(-1,-1,0,-1,-1,1,-1,-1,2,-1,-1,3,-1,-1,4,-1))));
        _mm_storeu_si128(reinterpret_cast<__m128i*>(out+16),merge(
            _mm_shuffle_epi8(b,_mm_setr_epi8(-1,-1,6,-1,-1,7,-1,-1,8,-1,-1,9,-1,-1,10,-1)),
            _mm_shuffle_epi8(g,_mm_setr_epi8(5,-1,-1,6,-1,-1,7,-1,-1,8,-1,-1,9,-1,-1,10)),
            _mm_shuffle_epi8(r,_mm_setr_epi8(-1,5,-1,-1,6,-1,-1,7,-1,-1,8,-1,-1,9,-1,-1))));
        _mm_storeu_si128(reinterpret_cast<__m128i*>(out+32),merge(
            _mm_shuffle_epi8(b,_mm_setr_epi8(-1,11,-1,-1,12,-1,-1,13,-1,-1,14,-1,-1,15,-1,-1)),
            _mm_shuffle_epi8(g,_mm_setr_epi8(-1,-1,11,-1,-1,12,-1,-1,13,-1,-1,14,-1,-1,15,-1)),
            _mm_shuffle_epi8(r,_mm_setr_epi8(10,-1,-1,11,-1,-1,12,-1,-1,13,-1,-1,14,-1,-1,15))));
    }
};
#endif
inline bool y2r_tiled_420(const int16_t *c,unsigned w,unsigned h,const uint8_t* y,
                          const uint8_t* u,const uint8_t* v,uint8_t* dst) {
#if defined(_MSC_VER) && defined(_M_X64)
    static const bool enabled=SDL_HasSSE41() && !std::getenv("YKW3_SCALAR_RGB");
    if(!enabled || w%8 || h%8)return false;
    YuvBatch batch(c);
    for(unsigned row=0;row<h;row+=4)for(unsigned x=0;x<w;x+=4){
        unsigned p=(row/2)*(w/2)+x/2;
        batch.convert(y+row*w+x,u+p,v+p,w,dst+3*tiled_index(x,row,w));
    }
    return true;
#else
    return false;
#endif
}
}

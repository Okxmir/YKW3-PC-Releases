#pragma once
#include <cstdint>
#include <cstddef>
#include <vector>
#include <memory>
#include <zstd.h>
#if defined(_M_X64) || defined(__SSE2__)
#include <emmintrin.h>
#endif

namespace hd {
struct Reader {
    std::unique_ptr<ZSTD_DCtx, decltype(&ZSTD_freeDCtx)> context{ZSTD_createDCtx(),ZSTD_freeDCtx};
    std::unique_ptr<uint8_t[]> planes;
    size_t capacity=0;
};
// Decode already bounded, transposed rows. The predictor uses the previous
// RGBA row in both encodings, including at the boundary between SIMD blocks.
inline bool texture(const uint8_t* src,size_t len,unsigned flags,
                    uint8_t* out,size_t row,size_t n,Reader& scratch){
    if(!row || row%4 || !n || n%row || n>64u*1024*1024 || (flags!=1 && flags!=2) ||
       ZSTD_getFrameContentSize(src,len)!=n)return false;
    // Avoid zero-filling or copying a growing scratch buffer on scene changes.
    // Very large images must not pin a 64 MiB allocation per worker.
    std::unique_ptr<uint8_t[]> large;
    if(flags==2 && n>scratch.capacity){
        if(n>16*1024*1024)large.reset(new uint8_t[n]);
        else {
            scratch.planes.reset(new uint8_t[n]);
            scratch.capacity=n;
        }
    }
    uint8_t* raw=flags==1?out:(large?large.get():scratch.planes.get());
    if(!scratch.context || ZSTD_decompressDCtx(scratch.context.get(),raw,n,src,len)!=n)return false;
    const size_t plane=n/4;
    for(size_t i=flags==1?row:0;i<n;i+=row){
        uint8_t* d=out+i;
        size_t j=0;
#if defined(_M_X64) || defined(__SSE2__)
        if(flags==2){
            for(;j+64<=row;j+=64){
                auto channel=[&](size_t k){
                    return _mm_loadu_si128(reinterpret_cast<const __m128i*>(raw+k*plane+(i+j)/4));
                };
                const auto r=channel(0),g=channel(1),b=channel(2),a=channel(3);
                const auto rg=_mm_unpacklo_epi8(r,g),ba=_mm_unpacklo_epi8(b,a);
                const auto rg2=_mm_unpackhi_epi8(r,g),ba2=_mm_unpackhi_epi8(b,a);
                auto emit=[&](size_t offset,__m128i x){
                    auto p=d+j+offset;
                    if(i)x=_mm_add_epi8(x,_mm_loadu_si128(reinterpret_cast<const __m128i*>(p-row)));
                    _mm_storeu_si128(reinterpret_cast<__m128i*>(p),x);
                };
                emit(0,_mm_unpacklo_epi16(rg,ba));
                emit(16,_mm_unpackhi_epi16(rg,ba));
                emit(32,_mm_unpacklo_epi16(rg2,ba2));
                emit(48,_mm_unpackhi_epi16(rg2,ba2));
            }
        }else{
            for(;j+16<=row;j+=16){
                auto a=_mm_loadu_si128(reinterpret_cast<const __m128i*>(d+j));
                auto b=_mm_loadu_si128(reinterpret_cast<const __m128i*>(d+j-row));
                _mm_storeu_si128(reinterpret_cast<__m128i*>(d+j),_mm_add_epi8(a,b));
            }
        }
#endif
        for(;j<row;++j){
            const auto v=flags==2?raw[(j%4)*plane+(i+j)/4]:d[j];
            d[j]=uint8_t(v+(i?*(d+j-row):0));
        }
    }
    return true;
}

// Each frame remains independently seekable. A Zstd frame is permitted
// only for compact, repetitive JPEGs, never as an unbounded allocation.
inline bool movie(std::vector<uint8_t>& bytes,std::vector<uint8_t>& scratch){
    if(bytes.size()>=2 && bytes[0]==0xff && bytes[1]==0xd8)return true;
    const auto n=ZSTD_getFrameContentSize(bytes.data(),bytes.size());
    if(n<2 || n>8*1024*1024)return false;
    scratch.resize(size_t(n));
    if(ZSTD_decompress(scratch.data(),scratch.size(),bytes.data(),bytes.size())!=n ||
        scratch[0]!=0xff || scratch[1]!=0xd8)return false;
    bytes.swap(scratch);
    return true;
}
}

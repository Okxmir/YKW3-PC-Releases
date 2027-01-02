#include <emmintrin.h>
#include "../Reconstruction/src/codec.cpp"

// Input is contiguous H x W x RGBA. Produce four independent transposed
// planes of unsigned differences; the left boundary is virtual black.
API int planar_delta(const uint8_t* src, int w, int h, uint8_t* out) {
    if(!src || !out || w<=0 || h<=0 || w>4096 || h>4096 || (w&3))return 0;
    const int plane=w*h;
    for(int y=0;y<h;y+=32)for(int x=0;x<w;x+=4){
        uint8_t* dest=out+h*x+y;
        for(int i=y;i<h && i<y+32;++i,++dest){
            const auto* p=src+(i*w+x)*4;
            const auto a=_mm_loadu_si128((const __m128i*)p);
            const auto b=x?_mm_loadu_si128((const __m128i*)(p-4)):_mm_slli_si128(a,4);
            auto d=_mm_sub_epi8(a,b);
            for(int j=0;j<4;++j){
                unsigned v=_mm_cvtsi128_si32(d);
                auto q=dest+h*j;
                q[0]=uint8_t(v);q[plane]=uint8_t(v>>8);q[2*plane]=uint8_t(v>>16);q[3*plane]=uint8_t(v>>24);
                d=_mm_srli_si128(d,4);
            }
        }
    }
    return 1;
}

// Exact equality of all RGB samples is required for a one-component JPEG.
API int monochrome(const uint8_t* rgb, size_t n) {
    if(!rgb || !n)return 0;
    for(size_t i=0;i<n;++i,rgb+=3)
        if(rgb[0]!=rgb[1] || rgb[1]!=rgb[2])return 0;
    return 1;
}

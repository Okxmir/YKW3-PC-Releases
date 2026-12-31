/* Specialized ARMv6 byte operations for the three generated media units.
 * The portable version in arm_ops.c remains the reference and the fallback.
 * Only constant prefixes and operations seen in this game are accelerated.
 * Saturating and halving operations preserve GE. No byte lane can carry
 * into another. x86-64 SSE2 is sufficient. */
#pragma once
#include "recomp.h"
#if defined(_MSC_VER) && defined(_M_X64)
#include <intrin.h>
#include <emmintrin.h>

static __forceinline uint32_t yw_parallel(Ctx *ctx,int prefix,int op,uint32_t a,uint32_t b){
    __m128i x=_mm_cvtsi32_si128((int)a),y=_mm_cvtsi32_si128((int)b);
    if(prefix==4 && op==5)return (uint32_t)_mm_cvtsi128_si32(_mm_subs_epu8(x,y));
    if(prefix==4 && op==4)return (uint32_t)_mm_cvtsi128_si32(_mm_adds_epu8(x,y));
    if(prefix==5 && op==4)return (a&b)+(((a^b)>>1)&0x7f7f7f7fu);
    if(prefix==3 && op==5){
        __m128i high=_mm_set1_epi8((char)0x80);
        __m128i gt=_mm_cmpgt_epi8(_mm_xor_si128(y,high),_mm_xor_si128(x,high));
        ctx->ge=(uint32_t)(~_mm_movemask_epi8(gt))&15u;
        return (uint32_t)_mm_cvtsi128_si32(_mm_sub_epi8(x,y));
    }
    if(prefix==0 && op==5){
        ctx->ge=(uint32_t)(~_mm_movemask_epi8(_mm_cmpgt_epi8(y,x)))&15u;
        return (uint32_t)_mm_cvtsi128_si32(_mm_sub_epi8(x,y));
    }
    if(prefix==3 && op==4){
        __m128i sum=_mm_add_epi8(x,y),high=_mm_set1_epi8((char)0x80);
        __m128i carry=_mm_cmpgt_epi8(_mm_xor_si128(x,high),_mm_xor_si128(sum,high));
        ctx->ge=(uint32_t)_mm_movemask_epi8(carry)&15u;
        return (uint32_t)_mm_cvtsi128_si32(sum);
    }
    return recomp_parallel(ctx,prefix,op,a,b);
}

static __forceinline uint32_t yw_select(uint32_t ge,uint32_t a,uint32_t b){
    static const uint32_t masks[16]={
        0x00000000u,0x000000ffu,0x0000ff00u,0x0000ffffu,
        0x00ff0000u,0x00ff00ffu,0x00ffff00u,0x00ffffffu,
        0xff000000u,0xff0000ffu,0xff00ff00u,0xff00ffffu,
        0xffff0000u,0xffff00ffu,0xffffff00u,0xffffffffu};
    return b^((a^b)&masks[ge&15u]);
}

static __forceinline uint32_t yw_leading(uint32_t x){
    unsigned long bit=0;
    return _BitScanReverse(&bit,x)?31u-(uint32_t)bit:32u;
}

#if defined(YW3_MEDIA)
#define recomp_parallel(ctx,prefix,op,a,b) yw_parallel((ctx),(prefix),(op),(a),(b))
#define sel(mask,a,b) yw_select((mask),(a),(b))
#define clz32(x) yw_leading((x))
#endif
#endif

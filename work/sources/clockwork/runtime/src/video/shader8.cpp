// PICA200 vertex programs evaluated in packets of eight independent vertices.
// The instruction stream is shared. A non-uniform branch falls back to the original
// scalar path for the full packet. No generated instructions, persistent shader files
// or memory from another draw are required.
#include "internal.h"
#include <immintrin.h>
#include <cmath>
#include <cstdint>
#include <algorithm>
namespace pica {
namespace {
using Lane=__m256;
using Index=__m256i;
struct Reg { Lane v[4]; };
inline Lane f(float x){return _mm256_set1_ps(x);}
inline Lane add(Lane a,Lane b){return _mm256_add_ps(a,b);}
inline Lane mul8(Lane a,Lane b){
    // As in the original PICA interpreter, +/-0 times +/-infinity is +0.
    Lane r=_mm256_mul_ps(a,b);
    Lane nan=_mm256_cmp_ps(r,r,_CMP_UNORD_Q);
    if(_mm256_movemask_ps(nan)){
        Lane numbers=_mm256_cmp_ps(a,b,_CMP_ORD_Q);
        r=_mm256_andnot_ps(_mm256_and_ps(nan,numbers),r);
    }
    return r;
}
inline Lane compare8(Lane a,Lane b,uint32_t op){
    switch(op){
    case 0:return _mm256_cmp_ps(a,b,_CMP_EQ_OQ);
    case 1:return _mm256_cmp_ps(a,b,_CMP_NEQ_UQ);
    case 2:return _mm256_cmp_ps(a,b,_CMP_LT_OQ);
    case 3:return _mm256_cmp_ps(a,b,_CMP_LE_OQ);
    case 4:return _mm256_cmp_ps(a,b,_CMP_GT_OQ);
    case 5:return _mm256_cmp_ps(a,b,_CMP_GE_OQ);
    default:return _mm256_castsi256_ps(_mm256_set1_epi32(-1));
    }
}
inline void transpose(Reg& d,Lane a,Lane b,Lane c,Lane e){
    Lane ab0=_mm256_unpacklo_ps(a,b),ab1=_mm256_unpackhi_ps(a,b);
    Lane ce0=_mm256_unpacklo_ps(c,e),ce1=_mm256_unpackhi_ps(c,e);
    d.v[0]=_mm256_shuffle_ps(ab0,ce0,_MM_SHUFFLE(1,0,1,0));
    d.v[1]=_mm256_shuffle_ps(ab0,ce0,_MM_SHUFFLE(3,2,3,2));
    d.v[2]=_mm256_shuffle_ps(ab1,ce1,_MM_SHUFFLE(1,0,1,0));
    d.v[3]=_mm256_shuffle_ps(ab1,ce1,_MM_SHUFFLE(3,2,3,2));
}
struct Context {
    const ShaderSetup& s;
    Reg reg[32]{},out[16]{};
    Index addr[3]{};
    int cond[2]{};
    explicit Context(const ShaderSetup& x):s(x){}
    inline Reg operand(uint32_t r,int idx,unsigned select) const{
        Reg result;
        if(r<32){
            // Input and temporary registers are already in component-major order.
            for(int i=0;i<4;i++)result.v[i]=reg[r].v[(select>>(7-i*2))&3];
        } else if(!idx){
            for(int i=0;i<4;i++)result.v[i]=f(s.f[r-32][(select>>(7-i*2))&3]);
        } else {
            // Indexed uniform reads for skinning. The mask prevents out-of-range
            // reads, including negative offsets. PICA returns a vector of ones.
            Index at=_mm256_add_epi32(_mm256_set1_epi32(int(r)-32),addr[idx-1]);
            Index valid=_mm256_and_si256(_mm256_cmpgt_epi32(at,_mm256_set1_epi32(-1)),
                                         _mm256_cmpgt_epi32(_mm256_set1_epi32(96),at));
            at=_mm256_slli_epi32(at,2);
            for(int i=0;i<4;i++){
                int c=(select>>(7-i*2))&3;
                result.v[i]=_mm256_mask_i32gather_ps(f(1),s.f[0].v+c,at,_mm256_castsi256_ps(valid),4);
            }
        }
        if(select&1)for(auto& x:result.v)x=_mm256_xor_ps(x,f(-0.0f));
        return result;
    }
    inline int evaluate(uint32_t ins)const{
        int x=cond[0]^(((ins>>25)&1)?0:255),y=cond[1]^(((ins>>24)&1)?0:255);
        switch((ins>>22)&3){
        case 0:return x|y;
        case 1:return x&y;
        case 2:return x;
        default:return y;
        }
    }
    bool execute(uint32_t pc){
        struct Frame {uint32_t last,ret,first;uint8_t repeat,inc;bool loop;};
        Frame stack[16];
        int sp=0;
        auto push=[&](Frame a){if(sp<16)stack[sp++]=a;};
        for(int steps=0;steps<0x40000;steps++){
            while(sp>0 && pc==stack[sp-1].last){
                auto& a=stack[sp-1];
                if(a.loop){
                    addr[2]=_mm256_add_epi32(addr[2],_mm256_set1_epi32(a.inc));
                    if(a.repeat--){pc=a.first;continue;}
                }
                pc=a.ret;--sp;
            }
            const uint32_t ins=s.code[pc&4095],op=ins>>26;
            if(op<0x20 || op>=0x2e){
                uint32_t desc,dest,s1,s2,s3=0;
                int off1=0,off2=0,off3=0;
                if(op>=0x30){
                    desc=s.swizzle[ins&31];
                    int idx=(ins>>22)&3;
                    dest=(ins>>24)&31;s1=(ins>>17)&31;
                    if(op>=0x38){s2=(ins>>10)&127;s3=(ins>>5)&31;off2=idx;}
                    else{s2=(ins>>12)&31;s3=(ins>>5)&127;off3=idx;}
                }else{
                    desc=s.swizzle[ins&127];dest=(ins>>21)&31;
                    int idx=(ins>>19)&3;
                    if(op>=0x18 && op<=0x1b){s1=(ins>>14)&31;s2=(ins>>7)&127;off2=idx;}
                    else{s1=(ins>>12)&127;s2=(ins>>7)&31;off1=idx;}
                }
                uint32_t mask=desc&15;
                Reg a=operand(s1,off1,desc>>4),r=a;
                if(op==0x12){
                    if(mask&8)addr[0]=_mm256_cvttps_epi32(a.v[0]);
                    if(mask&4)addr[1]=_mm256_cvttps_epi32(a.v[1]);
                    ++pc;continue;
                }
                if(op!=0x13){
                    Reg b=operand(s2,off2,desc>>13);
                    switch(op){
                    case 0:for(int i=0;i<4;i++)r.v[i]=add(a.v[i],b.v[i]);break;
                    case 1:case 2:case 3:case 0x18:{
                        Lane d=add(add(mul8(a.v[0],b.v[0]),mul8(a.v[1],b.v[1])),mul8(a.v[2],b.v[2]));
                        if(op==2)d=add(d,mul8(a.v[3],b.v[3]));
                        else if(op!=1)d=add(d,b.v[3]);
                        for(auto& q:r.v)q=d;
                        break;
                    }
                    case 4:case 0x19:r.v[0]=f(1);r.v[1]=mul8(a.v[1],b.v[1]);r.v[3]=b.v[3];break;
                    case 5:case 6:{
                        alignas(32)float q[8];_mm256_store_ps(q,a.v[0]);
                        for(float& x:q)x=op==5?std::exp2(x):std::log2(x);
                        for(auto& u:r.v)u=_mm256_load_ps(q);
                        break;
                    }
                    case 7:
                        // LITP uses fmax/fmin with host-specific signed-zero and NaN rules.
                        return false;
                    case 8:for(int i=0;i<4;i++)r.v[i]=mul8(a.v[i],b.v[i]);break;
                    case 9:case 0x1a:case 10:case 0x1b:
                        for(int i=0;i<4;i++)r.v[i]=_mm256_and_ps(f(1),compare8(a.v[i],b.v[i],op==9||op==0x1a?5:2));
                        break;
                    case 11:for(int i=0;i<4;i++)r.v[i]=_mm256_floor_ps(a.v[i]);break;
                    case 12:for(int i=0;i<4;i++)r.v[i]=_mm256_max_ps(a.v[i],b.v[i]);break;
                    case 13:for(int i=0;i<4;i++)r.v[i]=_mm256_min_ps(a.v[i],b.v[i]);break;
                    case 14:case 15:{
                        Lane d=_mm256_div_ps(f(1),op==14?a.v[0]:_mm256_sqrt_ps(a.v[0]));
                        for(auto& q:r.v)q=d;
                        break;
                    }
                    case 0x2e:case 0x2f:
                        cond[0]=_mm256_movemask_ps(compare8(a.v[0],b.v[0],(ins>>24)&7));
                        cond[1]=_mm256_movemask_ps(compare8(a.v[1],b.v[1],(ins>>21)&7));
                        ++pc;continue;
                    default:{
                        if(op<0x30)return false;
                        Reg c=operand(s3,off3,desc>>22);
                        for(int i=0;i<4;i++)r.v[i]=add(mul8(a.v[i],b.v[i]),c.v[i]);
                        break;
                    }
                    }
                }
                Reg& d=dest<16?out[dest]:reg[dest];
                for(int i=0;i<4;i++)if(mask&(8>>i))d.v[i]=r.v[i];
                ++pc;continue;
            }
            uint32_t num=ins&255,dst=(ins>>10)&4095;
            bool uniformTest=(s.b>>((ins>>22)&15))&1;
            int bits=0;
            if(op==0x23||op==0x25||op==0x28||op==0x2c){
                bits=evaluate(ins);
                if(bits!=0 && bits!=255)return false;
            }
            switch(op) {
            case 0x22:return true;
            case 0x20:case 0x23:
                if(op==0x20||bits){
                    int k=sp-1;while(k>=0&&!stack[k].loop)k--;
                    if(k>=0){pc=stack[k].ret;sp=k;continue;}
                }
                break;
            case 0x24:case 0x25:case 0x26:
                if(op==0x24||(op==0x25&&bits)||(op==0x26&&uniformTest)){
                    push({dst+num,pc+1,0,0,0,false});pc=dst;continue;
                }
                break;
            case 0x27:case 0x28:
                if(op==0x27?uniformTest:bits!=0){push({dst,dst+num,0,0,0,false});++pc;}
                else {push({dst+num,dst+num,0,0,0,false});pc=dst;}
                continue;
            case 0x29:{
                auto iu=s.i[(ins>>22)&3];
                addr[2]=_mm256_set1_epi32(iu[1]);
                push({dst+1,dst+1,pc+1,iu[0],iu[2],true});
                ++pc;continue;
            }
            case 0x2c:if(bits){pc=dst;continue;}break;
            case 0x2d:if(uniformTest==!(num&1)){pc=dst;continue;}break;
            default:break;
            }
            ++pc;
        }
        return false;
    }
};
}
bool shade8(const ShaderSetup& setup,uint32_t entry,const Vec4 (&attrs)[8][16],
            uint32_t inputCount,uint64_t inputMap,const int8_t (&semantic)[16][4],
            uint32_t mask,Vertex* result) {
    Context ctx(setup);
    for(unsigned i=0;i<inputCount;i++){
        auto source=[&](unsigned j){
            return _mm256_insertf128_ps(_mm256_castps128_ps256(_mm_loadu_ps(attrs[j][i].v)),
                                         _mm_loadu_ps(attrs[j+4][i].v),1);
        };
        transpose(ctx.reg[(inputMap>>(i*4))&15],source(0),source(1),source(2),source(3));
    }
    if(!ctx.execute(entry))return false;
    for(int i=0;i<8;i++)result[i]=Vertex{};
    for(uint32_t r=0;r<16;r++) {
        if(!(mask&(1u<<r)))continue;
        for(int c=0;c<4;c++){
            int b=semantic[r][c];if(b<0)continue;
            Lane v=ctx.out[r].v[c];
            if(b>=COLOR&&b<COLOR+4)v=_mm256_min_ps(_mm256_andnot_ps(f(-0.0f),v),f(1));
            alignas(32)float col[8];_mm256_store_ps(col,v);
            for(int j=0;j<8;j++)result[j].a[b]=col[j];
        }
    }
    return true;
}
} // namespace pica

#pragma once
#include <algorithm>
#include <cstdint>
#include <cstddef>
#include <cstdlib>

// Atlas storage is transposed. Alternating display columns are alternating
// RGBA rows here. Inspect a new upload before filtering hides this pattern.
namespace hd_guard {
inline bool stripes(const uint8_t* pixels, unsigned width, unsigned height,
                    unsigned scale, const uint8_t* original=nullptr){
    if(!pixels || (scale!=2 && scale!=4) || width<8 || height<8)return false;
    const size_t pitch=size_t(width)*scale*4;
    unsigned seen=0, lowEven=0, lowOdd=0;
    // Vary the sampling offset between rows to avoid following UI grids.
    unsigned dy=std::max(1u,height/24), dx=std::max(1u,width/24);
    for(unsigned y=1;y+2<height;y+=dy){
        const auto* row=pixels+size_t(y)*scale*pitch;
        for(unsigned x=0;x<width;x+=dx){
            unsigned col=std::min(width-1,x+(y*13u)%dx);
            const auto* p=row+(size_t(col)*scale+scale/2)*4;
            if(p[3]<32 || p[pitch+3]<32 || p[2*pitch+3]<32 || p[3*pitch+3]<32)continue;
            ++seen;
            int strongest=0;
            for(unsigned c=0;c<3;c++){
                int a=p[c], b=p[pitch+c], d=p[2*pitch+c], e=p[3*pitch+c];
                int diff=std::max(a,d)<std::min(b,e)?std::min(b,e)-std::max(a,d)
                        :std::min(a,d)>std::max(b,e)?std::max(b,e)-std::min(a,d):0;
                if(std::abs(diff)<48 || std::abs(diff)<=std::abs(strongest))continue;
                if(original){
                    // Reject actual alternating art. Require a large error in
                    // a locally flat, opaque channel of the cartridge texture.
                    auto* q=original+(size_t(y)*width+col)*4;
                    int ref=q[c];
                    if(q[3]<32 || std::abs(ref-int((q-width*4)[c]))>18 ||
                       std::abs(ref-int(q[width*4+c]))>18 ||
                       std::max(std::abs(ref-(a+d)/2),std::abs(ref-(b+e)/2))<48)continue;
                }
                strongest=diff;
            }
            if(strongest>0)++lowEven;
            if(strongest<0)++lowOdd;
        }
    }
    const auto high=std::max(lowEven,lowOdd), low=std::min(lowEven,lowOdd);
    return high>=8 && high*16>=seen && high>low*3;
}

// Keep HD coverage. Reconstruct RGB from native pixels using centre-aligned
// interpolation, clamping taps at the atlas boundaries.
inline void restore_region(uint8_t* dst, const uint8_t* src,unsigned w,unsigned h,unsigned k,
                           unsigned left,unsigned top,unsigned right,unsigned bottom){
    const unsigned unit=2*k;
    for(unsigned y=top*k;y<bottom*k;y++){
        auto* pixel=dst+(size_t(y)*w*k+left*k)*4;
        unsigned sy=2*y+1+k, y0=sy<unit?0:sy/unit-1, y1=std::min(sy/unit,h-1), fy=sy%unit;
        for(unsigned x=left*k;x<right*k;x++,pixel+=4){
            unsigned sx=2*x+1+k, x0=sx<unit?0:sx/unit-1, x1=std::min(sx/unit,w-1), fx=sx%unit;
            const auto* u=src+size_t(y0)*w*4;
            const auto* v=src+size_t(y1)*w*4;
            for(unsigned c=0;c<3;c++){
                unsigned top=u[x0*4+c]*(unit-fx)+u[x1*4+c]*fx;
                unsigned bottom=v[x0*4+c]*(unit-fx)+v[x1*4+c]*fx;
                pixel[c]=uint8_t((top*(unit-fy)+bottom*fy+unit*unit/2)/(unit*unit));
            }
        }
    }
}
inline void restore(uint8_t* dst,const uint8_t* src,unsigned w,unsigned h,unsigned k){
    restore_region(dst,src,w,h,k,0,0,w,h);
}

// The expression sheet is mostly flat skin. Sparse damage on an eyebrow
// can be invisible to the whole-image test. Limit this extra check to the
// two original ETC1 images and look for repeated one-pixel colour spikes.
inline unsigned face_regions(const uint8_t* pixels,uint64_t id,unsigned w,unsigned h,unsigned k){
    const bool poses=id==0xc555c09963fe2cd0ULL && w==512 && h==512;
    const bool field=id==0x2f771984b942b543ULL && w==256 && h==256;
    if(!pixels || (!poses && !field) || (k!=2 && k!=4))return 0;
    const unsigned pitch=w*k*4;
    unsigned result=0;
    for(unsigned i=0;i<(poses?32u:1u);++i){
        // The stored X axis runs down the displayed face.
        unsigned x0=(i/4)*64*k, y0=(i%4)*128*k;
        unsigned x1=x0+(poses?64:96)*k, y1=y0+(poses?128:112)*k;
        unsigned bad=0;
        for(unsigned y=y0+1;y+1<y1 && bad<8;y++){
            auto* p=pixels+size_t(y)*pitch+x0*4;
            for(unsigned x=x0;x<x1;x+=2,p+=8){
                int rg=int(p[0])-p[1],gb=int(p[1])-p[2];
                if(rg>=-48 && rg<=136 && gb>=-64 && gb<=104 && rg+gb>=-48)continue;
                for(unsigned c=0;c<3;c++){
                    const int a=(p-pitch)[c], b=p[c], d=p[pitch+c];
                    if(b<std::min(a,d)-56 || b>std::max(a,d)+56){
                        ++bad;
                        break;
                    }
                }
            }
        }
        if(bad>=8)result|=1u<<i;
    }
    return result;
}
inline void restore_face(uint8_t* dst,const uint8_t* src,unsigned w,unsigned h,unsigned k,unsigned regions){
    if(w==256 && h==256 && (regions&1u)){
        restore_region(dst,src,w,h,k,0,0,96,112);
    }else if(w==512 && h==512){
        for(unsigned i=0;i<32;++i)if(regions&(1u<<i)){
            unsigned x=(i/4)*64,y=(i%4)*128;
            restore_region(dst,src,w,h,k,x,y,x+64,y+128);
        }
    }
}
}

#include <cassert>
#include <cstdio>
#include <vector>
#include "HdGuard.h"
int main(){
    using namespace hd_guard;
    unsigned count=0;
    for(unsigned w: {8u,16u,32u,64u,256u})for(unsigned h: {8u,16u,32u,128u,512u})
    for(unsigned k:{2u,4u})for(unsigned parity:{0u,1u}){
        std::vector<uint8_t> ref(w*h*4,255), px(w*h*4*k*k,255);
        for(unsigned i=0;i<w*h;++i)ref[i*4]=23,ref[i*4+1]=116,ref[i*4+2]=242;
        restore(px.data(),ref.data(),w,h,k);
        assert(!stripes(px.data(),w,h,k));
        for(unsigned i=0;i<w*h*k*k;++i){
            assert(px[i*4]==23 && px[i*4+1]==116 && px[i*4+2]==242);
            if((i/(w*k))%2==parity)px[i*4+2]=uint8_t(28+i%90);
        }
        assert(stripes(px.data(),w,h,k));
        assert(stripes(px.data(),w,h,k,ref.data()));
        for(unsigned i=0;i<w*h*k*k;++i)px[i*4+3]=uint8_t(i%256);
        restore(px.data(),ref.data(),w,h,k);
        for(unsigned i=0;i<w*h*k*k;++i)assert(px[4*i+2]==242&&px[4*i+3]==i%256);
        for(unsigned i=0;i<w*h;++i)ref[i*4+2]=((i/w)%2)?240:28;
        for(unsigned i=0;i<w*h*k*k;++i)px[i*4+2]=((i/(w*k))%2)?240:28,px[i*4+3]=255;
        assert(!stripes(px.data(),w,h,k,ref.data()));
        restore(px.data(),ref.data(),w,h,k);
        assert(!stripes(px.data(),w,h,k));++count;
    }
    printf("%u combinations OK\n",count);
    for(unsigned w:{256u,512u})for(unsigned k:{2u,4u}){
        const uint64_t id=w==256?0x2f771984b942b543ULL:0xc555c09963fe2cd0ULL;
        const unsigned n=w*k;
        std::vector<uint8_t> src(w*w*4,255), hd(n*n*4,255);
        for(unsigned i=0;i<w*w;++i)src[i*4+1]=188,src[i*4+2]=148;
        restore(hd.data(),src.data(),w,w,k);
        // A genuine dark, sharp outline is not a colour spike.
        for(unsigned x=0;x<48;++x)for(unsigned ch=0;ch<3;++ch)
            hd[(size_t(40)*n+x)*4+ch]=24;
        assert(!face_regions(hd.data(),id,w,w,k));
        unsigned expected=0;
        for(unsigned i:{0u,4u,31u}){
            if(w==256 && i)continue;
            unsigned x=(i/4)*64*k+18, y=(i%4)*128*k+10;
            for(unsigned j=0;j<20;++j)hd[(size_t(y)*n+x+j)*4]=0;
            expected|=1u<<i;
        }
        assert(!stripes(hd.data(),w,w,k));
        assert(!face_regions(hd.data(),0,w,w,k));
        assert(face_regions(hd.data(),id,w,w,k)==expected);
        hd[3]=37;
        hd[(size_t(174*k)*n+15)*4]=119;
        restore_face(hd.data(),src.data(),w,w,k,expected);
        assert(!face_regions(hd.data(),id,w,w,k));
        assert(hd[3]==37 && hd[(size_t(174*k)*n+15)*4]==119);
    }
    puts("Face regions at 2x and 4x OK");
}

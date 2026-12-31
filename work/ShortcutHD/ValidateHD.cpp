#include <string>
#include <hd_watch.h>
#include "hd_v1.h"
#include <cstring>
#include "source_detail.h"
#include <fstream>
#include <cassert>
#include <cstdio>
#include <spng.h>
using namespace hd::shortcuts;
void save(const char* name,Bytes& page,int w,int h){
    auto ctx=spng_ctx_new(SPNG_CTX_ENCODER);
    FILE* f=fopen(name,"wb");spng_set_png_file(ctx,f);
    spng_ihdr hdr{};hdr.width=w;hdr.height=h;hdr.bit_depth=8;hdr.color_type=6;spng_set_ihdr(ctx,&hdr);
    assert(spng_encode_image(ctx,page.data(),page.size(),SPNG_FMT_PNG,SPNG_ENCODE_FINALIZE)==0);
    spng_ctx_free(ctx);fclose(f);
}
Bytes get(std::string path,int n){
    std::ifstream f(path+".rgba",std::ios::binary);
    Bytes v(n*n*64);f.read((char*)v.data(),v.size());assert(f);return v;
}
struct Area{int x,y,w,h;};
int main(){
    using namespace hd::watch;
    const char* langs[]={"fr","en","de","es","it"};
    auto v=get("fr-3c24a5654947aa87",128);
    hd::shortcuts::apply(clockSheet,128,v);
    auto down=v;expand(down,false);assert(down.size()==4194304);
    expand(v,true);assert(v.size()==4194304 && v!=down);
    assert(applies(clockSheet,128,128,0,4));
    assert(!applies(clockSheet,128,128,0,2) && !applies(clockSheet,128,128,1,4));
    for(auto lg:langs){
        auto a=get(std::string(lg)+"-3c24a5654947aa87",128);
        hd::shortcuts::apply(clockSheet,128,a);
        expand(a,true);assert(a==v);
    }
    Bytes raw=get("Reference",128);
    Bytes preview(1024*512*4,255),full(1024*1024*4,255),small(512*512*4);
    for(int x=0;x<512;x++)for(int y=0;y<512;y++){
        int offset=4*(x*512+y);
        int sum[4]={};
        for(int i=0;i<2;i++)for(int j=0;j<2;j++){
            auto p=&v[4*((x*2+i)*1024+y*2+j)];
            auto q=&full[4*((y*2+j)*1024+x*2+i)];
            for(int c=0;c<3;c++){
                q[c]=(p[c]*p[3]+(24+c*10)*(255-p[3]))/255;
                sum[c]+=p[c]*p[3];
            }
            sum[3]+=p[3];
        }
        for(int c=0;c<3;c++){
            small[offset+c]=uint8_t(sum[c]/std::max(1,sum[3]));
            preview[(y*1024+x)*4+c]=(raw[offset+c]*raw[offset+3]+(24+c*10)*(255-raw[offset+3]))/255;
            preview[(y*1024+512+x)*4+c]=(sum[c]+(24+c*10)*(1020-sum[3]))/1020;
        }
        small[offset+3]=uint8_t((sum[3]+2)/4);
    }
    save("HUD-HD.png",full,1024,1024);
    save("HUD-match.png",preview,1024,512);
    constexpr Area sprite[]={
        {1,1,22,21},{25,1,22,21},{1,73,7,7},{9,73,6,7},{17,73,7,7},{25,73,6,7},
        {105,1,7,7},{113,1,6,7},{105,9,7,7},{113,9,6,7},{120,0,8,7},
        {0,22,49,50},{49,0,8,24},{64,0,34,34},{64,34,34,34},
        {51,32,12,12},{51,45,12,12},{51,58,12,12},{54,25,4,5},{60,25,4,5},
        {1,83,21,21},{71,85,12,12},{32,72,12,12},{44,72,12,12},
        {57,72,12,12},{70,72,12,12},{32,84,12,12},{44,84,12,12},
        {57,84,12,12},{34,98,15,15},{29,113,12,15},{51,98,17,15},
        {43,113,17,15},{71,98,15,15},{62,113,15,15},
        {99,21,25,20},{99,41,25,20},{91,64,36,34},{0,104,29,24},
        {88,101,20,25},{108,101,20,25}
    };

    Bytes occupied(512*512);
    for(auto box:sprite){
        double m=0,r=0,dx=0,dy=0,rx=0,ry=0,diff=0;
        for(int x=box.x*4;x<(box.x+box.w)*4;x++)for(int y=box.y*4;y<(box.y+box.h)*4;y++){
            int i=4*(x*512+y);occupied[i/4]=1;
            double a=small[i+3]/255.,b=raw[i+3]/255.;
            m+=a;r+=b;dx+=x*a;dy+=y*a;rx+=x*b;ry+=y*b;
            for(int c=0;c<3;c++)diff+=std::abs(a*small[i+c]-b*raw[i+c])/3;
        }
        assert(m>0 && r>0);
        double shift=std::hypot(dx/m-rx/r,dy/m-ry/r);
        assert(shift<2.5 && m/r>.75 && m/r<1.25);
        if(shift>1.3||m/r<.89||m/r>1.11||diff/r>24)printf("xy %3d %3d mass %.2f drift %.2f %.2f diff %.2f\n",box.x,box.y,m/r,dx/m-rx/r,dy/m-ry/r,diff/r);
    }
    int extra=0;
    for(int i=0;i<512*512;i++)if(!occupied[i] && small[4*i+3]){
        if(extra++%20==0)printf("edge %d %d\n",i/512,i%512);
    }
    fflush(stdout);assert(!extra);
    printf("%zu regions, %d overflow pixels\n",std::size(sprite),extra);
}

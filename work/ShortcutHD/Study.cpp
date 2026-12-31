#include "hd_v1.h"
#include <fstream>
#include <cassert>
#include <cstdio>
#include <spng.h>
using namespace hd::legacy;
void shot(Bytes& v,int n,const char* path,int sx,int sy,int width,int height,int scale){
    int w=width*scale,h=height*scale;
    Bytes page(w*h*4,255);
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=4*((sx+x/scale)*n+sy+y/scale);
        for(int c=0;c<3;c++)page[4*(y*w+x)+c]=(v[i+c]*v[i+3]+(24+c*10)*(255-v[i+3]))/255;
    }
    auto ctx=spng_ctx_new(SPNG_CTX_ENCODER);
    FILE* f=fopen(path,"wb");spng_set_png_file(ctx,f);
    spng_ihdr hdr{};hdr.width=w;hdr.height=h;hdr.bit_depth=8;hdr.color_type=6;spng_set_ihdr(ctx,&hdr);
    assert(spng_encode_image(ctx,page.data(),page.size(),SPNG_FMT_PNG,SPNG_ENCODE_FINALIZE)==0);
    spng_ctx_free(ctx);fclose(f);
}
int main(){
    Bytes v(512*512*4);
    std::ifstream f("fr-3c24a5654947aa87.rgba",std::ios::binary);
    f.read((char*)v.data(),v.size());assert(f);hd::legacy::apply(clockSheet,128,v);
    shot(v,512,"Study.png",0,0,512,512,2);
    std::ofstream("Reference.rgba",std::ios::binary).write((char*)v.data(),v.size());
}

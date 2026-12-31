#include "hd_shortcuts.h"
#include <fstream>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <spng.h>
using namespace hd::shortcuts;
Bytes read(std::string name,int w,bool original){
    std::ifstream f(name+".rgba",std::ios::binary);
    Bytes v(w*w*4);f.read((char*)v.data(),v.size());assert(f);
    if(original){
        for(int i=0;i<w;i++)for(int j=0;j<i;j++)for(int c=0;c<4;c++)
            std::swap(v[(i*w+j)*4+c],v[(j*w+i)*4+c]);
    }
    return v;
}
int main(){
    int w=7*side,h=5*side;Bytes page(w*h*4,255);
    std::string lang[]={"fr","en","de","es","it"};
    std::string key[]={"144b14858c60b24a","db1482cb57756bda","b348df6650ab8e47","833402ccee0d4d92","113189156411ba86"};
    Cache cache[2];int j=0;
    for(auto lg:lang){
        for(int radarId=0;radarId<2;radarId++){
            int n=radarId?64:256;
            auto hash=radarId?"9d29518f002ec449":key[j];
            auto k=std::stoull(hash,nullptr,16);
            assert(matches(k,n,n,radarId?0:13));
            auto original=read("native-"+lg+"-"+std::to_string(n),n,true);
            auto before=read(lg+"-"+hash,n*K,false);
            auto dst=before;
            auto start=std::chrono::steady_clock::now();
            cache[radarId].apply(k,n,original,dst);
            printf("%s %d: %.2f ms\n",lg.c_str(),n,std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count());
            auto again=before;cache[radarId].apply(k,n,{},again);assert(again==dst);
            Bytes mask(n*n,0);
            for(size_t m=0;m<(radarId?1:std::size(cells));m++){
                Cell c=radarId?radar:cells[m];
                for(int x=0;x<N;x++)for(int y=0;y<N;y++)assert(mask[(c.x+x)*n+c.y+y]++==0);
            }
            for(int x=0;x<n*K;x++)for(int y=0;y<n*K;y++)if(!mask[x/K*n+y/K])assert(!memcmp(&before[4*(x*n*K+y)],&dst[4*(x*n*K+y)],4));
            for(int i=0;i<7;i++){
                if((i==0)!=bool(radarId))continue;
                int index[]={0,10,0,8,6,3,9};
                auto c=radarId?radar:cells[index[i]];
                for(int x=0;x<side;x++)for(int y=0;y<side;y++){
                    auto a=&dst[((c.x*K+x)*n*K+c.y*K+y)*4],b=&page[((j*side+y)*w+i*side+x)*4];
                    for(int t=0;t<3;t++)b[t]=(a[t]*a[3]+(24+t*10)*(255-a[3]))/255;
                }
            }
        }
        j++;
    }
    auto ctx=spng_ctx_new(SPNG_CTX_ENCODER);
    FILE* f=fopen("proof.png","wb");spng_set_png_file(ctx,f);
    spng_ihdr hdr{};hdr.width=w;hdr.height=h;hdr.bit_depth=8;hdr.color_type=6;spng_set_ihdr(ctx,&hdr);
    assert(spng_encode_image(ctx,page.data(),page.size(),SPNG_FMT_PNG,SPNG_ENCODE_FINALIZE)==0);
    spng_ctx_free(ctx);fclose(f);
}

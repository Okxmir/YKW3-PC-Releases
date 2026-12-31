#include <string>
#include "hd_shortcuts.h"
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
int main(){
    std::string lang[]={"fr","en","de","es","it"};
    std::string key[]={"144b14858c60b24a","db1482cb57756bda","b348df6650ab8e47","833402ccee0d4d92","113189156411ba86"};
    int w=1120,h=380;
    Bytes page(w*h*4,255),all(5*192*5*192*4,255);
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        auto p=&page[(y*w+x)*4];
        int q=(x==560?68:0);
        p[0]=21+q;p[1]=36+q;p[2]=42+q;
    }
    for(int j=0;j<5;j++)for(int k=0;k<2;k++){
        int n=k?64:256;
        std::string hash=k?"9d29518f002ec449":key[j];
        uint64_t id=std::stoull(hash,nullptr,16);
        assert(matches(id,n,n,k?0:13));
        Bytes before(n*n*64);
        std::ifstream f(lang[j]+"-"+hash+".rgba",std::ios::binary);
        f.read((char*)before.data(),before.size());assert(f);
        auto dst=before; hd::detail::Cache cache;cache.apply(id,n,{},dst); Cache v2;v2.apply(id,n,{},before);
        for(int i=0;i<5;i++){
            if((i==0)!=bool(k))continue;
            int index[]={0,10,0,8,6};
            int x0[]={32,210,388,121,299};
            Cell c=k?radar:cells[index[i]];
            for(int t=0;t<3;t++){
                if(j&&t<2)continue;
                int size=t==2?192:142;
                for(int y=0;y<size;y++)for(int x=0;x<size;x++){
                    auto to=t==2?&all[4*((j*side+y)*960+i*side+x)]:&page[4*((y+(i<3?30:208))*w+t*560+x+x0[i])];
                    auto get=[&](int a,int b){return &(t?dst:before)[4*((c.x*K+a)*n*K+c.y*K+b)];};
                    float u=(x+.5f)*side/size-.5f,v=(y+.5f)*side/size-.5f;
                    int l=int(u),r=std::min(l+1,191),a=int(v),b=std::min(a+1,191);
                    auto sample=[&](int ch){
                        return std::lerp(std::lerp(float(get(l,a)[ch]),float(get(r,a)[ch]),u-l),std::lerp(float(get(l,b)[ch]),float(get(r,b)[ch]),u-l),v-a);
                    };
                    for(int ch=0;ch<3;ch++)to[ch]=uint8_t(std::lerp(ch==0?21.f:ch==1?36.f:42.f,sample(ch),sample(3)/255)+.5f);
                }
            }
        }
    }
    save("Details.png",page,w,h);
    save("DetailsLangues.png",all,960,960);
}

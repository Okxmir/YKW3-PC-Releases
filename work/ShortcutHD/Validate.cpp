#include <string>
#include <hd_shortcuts.h>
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
void checkSprites(const Bytes& original,const Bytes& updated){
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
        double mass[2]={},cx[2]={},cy[2]={};
        for(int x=box.x*4;x<(box.x+box.w)*4;x++)for(int y=box.y*4;y<(box.y+box.h)*4;y++){
            int i=x*512+y;
            // Radar and alert share a corner of transparent padding.
            if(occupied[i]++)assert(x>=364 && x<392 && y>=256 && y<272 && updated[4*i+3]<128 && original[4*i+3]<128);
            for(int t=0;t<2;t++){
                double a=(t?updated:original)[4*i+3]/255.;
                mass[t]+=a;cx[t]+=x*a;cy[t]+=y*a;
            }
        }
        assert(mass[0]>0 && mass[1]>0);
        double ratio=mass[1]/mass[0],drift=std::hypot(cx[0]/mass[0]-cx[1]/mass[1],cy[0]/mass[0]-cy[1]/mass[1]);
        if(ratio<.75||ratio>1.25||drift>2.5)printf("Check %d %d scale %.2f drift %.2f %.2f\n",box.x,box.y,ratio,cx[1]/mass[1]-cx[0]/mass[0],cy[1]/mass[1]-cy[0]/mass[0]);
    }
    int extra=0;
    for(int i=0;i<512*512;i++){
        if(!occupied[i] && memcmp(&original[4*i],&updated[4*i],4))extra++;
        assert((original[4*i+3]>=128)==(updated[4*i+3]>=128));
        if(!original[4*i+3])assert(!updated[4*i+3]);
    }
    assert(!extra);
    printf("%zu regions, %d modified pixels outside sprites, identical silhouettes\n",std::size(sprite),extra);
}
int main(){
    std::string lang[]={"fr","en","de","es","it"};
    std::string key[]={"144b14858c60b24a","db1482cb57756bda","b348df6650ab8e47","833402ccee0d4d92","113189156411ba86"};
    Bytes clock;
    for(int j=0;j<5;j++)for(int k=0;k<3;k++){
        int n=k==0?256:k==1?64:128;
        std::string hash=k==0?key[j]:k==1?"9d29518f002ec449":"3c24a5654947aa87";
        uint64_t id=std::stoull(hash,nullptr,16);
        assert(matches(id,n,n,k?0:13));
        assert(!matches(id+1,n,n,k?0:13));
        assert(!matches(id,n,n,k?13:0));
        auto before=get(lang[j]+"-"+hash,n),dst=before;
        hd::shortcuts::apply(id,n,dst);
        auto raw=before;
        if(k==2)hd::legacy::apply(id,n,before);
        assert(dst!=before);
        if(k==2 && !j){
            checkSprites(before,dst);
            Bytes view(960*270*4,255);
            for(int i=0;i<4;i++){
                auto& img=i<2?before:dst;
                for(int y=0;y<270;y++)for(int x=0;x<240;x++){
                    auto q=&view[4*(y*960+240*i+x)];
                    for(int c=0;c<3;c++)q[c]=(i<2?17:17)+c*12;
                    auto layer=[&](int sx,int sy,int w,int h,float dx,float dy,float angle=0.f){
                        float u=(x+.5f-dx),v=(y+.5f-dy);
                        float px=u*std::cos(angle)+v*std::sin(angle),py=v*std::cos(angle)-u*std::sin(angle);
                        if(px<0||py<0||px>=w-1||py>=h-1)return;
                        int pos=4*((sx+int(px))*512+sy+int(py));
                        for(int c=0;c<3;c++){
                            auto p=&img[pos];
                            auto a=[&](int n){return std::lerp(float(q[c]),float(p[n+c]),p[n+3]/255.f);};
                            q[c]=uint8_t(std::lerp(std::lerp(a(0),a(2048),px-int(px)),std::lerp(a(4),a(2052),px-int(px)),py-int(py))+.5f);
                        }
                    };
                    layer(256,i%2?0:136,136,136,52,55);
                    if(!(i%2))layer(204,128,48,48,96,129);
                    layer(0,88,196,200,20,23);
                    float theta=i%2?-1.57f:-2.10f;
                    layer(196,0,32,96,120-16*std::cos(theta)+80*std::sin(theta),123-16*std::sin(theta)-80*std::cos(theta),theta);
                    layer(116,452,48,60,185,194);
                }
            }
            save("Cadrans-Fideles.png",view,960,270);
        }
        if(k!=2){
            hd::detail::Cache reference;reference.apply(id,n,{},before);
            assert(dst==before);
        }else{
            if(j==0)clock=dst;
            assert(clock==dst);
            Bytes page(1024*512*4,255);
            int changed=0;
            for(int y=0;y<512;y++)for(int x=0;x<512;x++){
                int pos=4*(x*512+y);
                if(memcmp(&dst[pos],&before[pos],4)){
                    changed++;
                    // This revision covers the entire atlas except for the
                    // approved bezel and needle. Neither may drift.
                    assert(!(x<196 && y>=88 && y<288));
                    assert(!(x>=196 && x<228 && y<96));
                }
                for(int l=0;l<=1;l++){
                    auto a=&(l?dst:before)[pos];
                    auto b=&page[4*(y*1024+x+512*l)];
                    for(int t=0;t<3;t++)b[t]=(a[t]*a[3]+(24+t*10)*(255-a[3]))/255;
                }
            }
            assert(changed>5000);
            if(!j)save("Planche-Fidele.png",page,1024,512);
        }
        printf("%s %d OK\n",lang[j].c_str(),n);
    }
}

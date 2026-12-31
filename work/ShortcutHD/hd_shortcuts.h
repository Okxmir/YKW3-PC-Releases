#include <fstream>
#include <string>
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

// The game supplies both art and lettering. Only resample the original
// command cells, never the map, prompts or neighbouring cells in the atlas.
namespace hd::shortcuts {
constexpr int N=48, K=4, side=N*K;
struct Cell {int x,y;};
constexpr Cell cells[]={{0,24},{96,24},{144,24},{192,24},{48,72},{96,72},
                        {144,72},{192,72},{0,120},{48,120},{96,120},{144,120}};
constexpr Cell radar{0,0};
inline bool matches(uint64_t h, unsigned w, unsigned height, unsigned fmt){
    if(w!=height)return false;
    if(w==64 && fmt==0)return h==0x9d29518f002ec449ULL;
    if(w!=256 || fmt!=13)return false;
    switch(h){
        case 0xdb1482cb57756bdaULL: case 0x144b14858c60b24aULL:
        case 0xb348df6650ab8e47ULL: case 0x113189156411ba86ULL:
        case 0x833402ccee0d4d92ULL: return true;
        default: return false;
    }
}
using Bytes=std::vector<uint8_t>;

struct Cache {
    void apply(uint64_t hash,int width,const Bytes&,Bytes& dst) {
        
        Bytes native=dst;
        auto smooth=[&](Cell cell,int start,int end){
            auto px=[&](int x,int y){return &dst[4*((cell.x*K+x)*width*K+cell.y*K+y)];};
            // Smooth block steps and recover local contrast along original contours.
            using F=std::array<float,4>;
            std::vector<F> src(side*side),tmp(src.size()),soft(src.size()),base(src.size());
            for(int y=0;y<side;y++)for(int x=0;x<side;x++){
                auto p=px(x,y);
                src[y*side+x]={float(p[0]),float(p[1]),float(p[2]),float(std::min({p[0],p[1],p[2]}))};
            }
            auto blur=[&](const auto& in,auto& out,int r,float sig){
                float taps[10]={},total=0;
                for(int d=-r;d<=r;d++)total+=taps[std::abs(d)]=std::exp(-.5f*d*d/(sig*sig));
                for(int d=0;d<=r;d++)taps[d]/=total;
                for(int pass=0;pass<2;pass++){
                    auto& from=pass?tmp:in;
                    auto& to=pass?out:tmp;
                    for(int i=0;i<side*side;i++){
                        int x=pass?i/side:i%side;
                        F acc{};
                        for(int d=-r;d<=r;d++){
                            const auto& v=from[i+(pass?side:1)*(std::clamp(x+d,0,side-1)-x)];
                            for(int c=0;c<4;c++)acc[c]+=v[c]*taps[std::abs(d)];
                        }
                        to[i]=acc;
                    }
                }
            };
            blur(src,soft,3,1.24f);blur(src,base,7,3.35f);
            for(int y=2;y<side-2;y++)for(int x=2;x<side-2;x++){
                auto p=px(x,y); if(p[3]<250)continue;
                int i=y*side+x;
                const auto& s=soft[i]; const auto& b=base[i];
                const float mask=std::clamp(std::min(y-start,end-y)/4.f,0.f,1.f);
                float low=255,high=0;
                for(int j:{-4*side,-3*side-3,-3*side+3,-4,0,4,3*side-3,3*side+3,4*side}){
                    float v=soft[std::clamp(i+j,0,side*side-1)][3];
                    low=std::min(low,v);high=std::max(high,v);
                }
                float range=std::max(1.f,high-low);
                float confidence=mask*std::clamp((high-155)/50,0.f,1.f)*std::clamp((range-44)/75,0.f,1.f);
                float ink=std::clamp((s[3]-low)/range,0.f,1.f);
                float coverage=std::clamp((ink-.405f)*2.65f,0.f,1.f);
                float delta=(coverage-ink)*range;
                for(int c=0;c<3;c++){
                    float color=s[c]+.68f*(s[c]-b[c]);
                    float ratio=std::clamp((258.f-b[c])/(258.f-b[3]),0.f,1.f);
                    color+=confidence*(s[c]+delta*ratio-color);
                    p[c]=uint8_t(std::clamp(color+.5f,0.f,255.f));
                }
            }
        };
        if(width==64)smooth(radar,88,140);else
        for(int i:{0,2,4,6,7,8,10})smooth(cells[i],i==8?51:i==0||i==2?94:88,i==0||i==2?182:146);

        const std::string lang=hash==0x144b14858c60b24aULL?"fr":hash==0xdb1482cb57756bdaULL?"en":
            hash==0xb348df6650ab8e47ULL?"de":hash==0x113189156411ba86ULL?"it":"es";
        auto draw=[&](Cell cell, std::string id, std::array<int,3> ink,int x0,int y0,int x1,int y1){
            auto px=[&](int x,int y){return &dst[4*((cell.x*K+x)*width*K+cell.y*K+y)];};
            Bytes coverage(side*side*2);
            std::ifstream f(id+".coverage",std::ios::binary);
            if(!f.read((char*)coverage.data(),coverage.size())) throw std::runtime_error(id);
            Bytes erase(side*side);
            for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x){
                auto p=native.data()+(px(x,y)-dst.data());
                if(std::min({p[0],p[1],p[2]})<230)continue;
                if(id.ends_with("mirror")&&y>134)continue;
                if(id=="frbike"&&x<43&&y>123)continue;
                if(id.ends_with("bike")&&y>115&&std::min({p[0],p[1],p[2]})<246)continue;
                if(id.ends_with("bike")&&y>135&&(lang!="en"||x<78||x>101))continue;
                for(int u=-4;u<=4;u++)for(int v=-4;v<=4;v++){
                    int d=u*u+v*v;
                    if(d<=16)erase[(y+v)*side+x+u]=std::max<int>(erase[(y+v)*side+x+u],std::min(255,(17-d)*23));
                }
            }
            for(int y=0;y<side;y++)for(int x=0;x<side;x++){
                int i=y*side+x;
                int a=coverage[i],b=std::max(coverage[i+side*side],erase[i]);
                if(!b&&!a)continue;
                auto p=px(x,y);
                for(int c=0;c<3;c++){
                    int bg=(ink[c]*b+p[c]*(255-b)+127)/255;
                    p[c]=(255*a+bg*(255-a)+127)/255;
                }
            }
        };
        if(width==64){draw(radar,"radar",{170,82,16},24,93,171,135);return;}
        draw(cells[4],"radar",{0,87,20},24,93,171,135);
        for(int i:{0,2})draw(cells[i],"pad",{112,46,170},13,101,179,179);
        draw(cells[10],lang+"link",{181,18,119},11,94,185,lang=="it"?143:138);
        draw(cells[8],lang+"mirror",{84,94,104},10,lang=="es"?81:57,183,144);
        for(int i:{6,7})draw(cells[i],lang+"bike",i==6?std::array<int,3>{0,65,112}:std::array<int,3>{169,83,11},
             lang=="fr"?30:13,94,lang=="fr"?162:179,lang=="en"?141:137);
    }
};
}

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
namespace hd::detail {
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
        auto enhance=[&](Cell cell){
            using Pixel=std::array<float,4>;
            auto texel=[&](int x,int y){return &dst[4*((cell.x*K+x)*width*K+cell.y*K+y)];};
            std::vector<Pixel> src(side*side),temp(src.size()),soft(src.size()),wide(src.size());
            for(int y=0;y<side;y++)for(int x=0;x<side;x++){
                auto p=texel(x,y);
                for(int c=0;c<4;c++)src[y*side+x][c]=c==3?p[3]:p[c]*(p[3]/255.f);
            }
            auto blur=[&](auto& out,int r,float sig){
                float taps[10]={},total=0;
                for(int d=-r;d<=r;d++)total+=taps[std::abs(d)]=std::exp(-.5f*d*d/(sig*sig));
                for(int d=0;d<=r;d++)taps[d]/=total;
                for(int pass=0;pass<2;pass++){
                    auto& from=pass?temp:src;
                    auto& to=pass?out:temp;
                    for(int i=0;i<side*side;i++){
                        int x=pass?i/side:i%side;
                        Pixel acc{};
                        for(int d=-r;d<=r;d++){
                            const auto& v=from[i+(pass?side:1)*(std::clamp(x+d,0,side-1)-x)];
                            for(int c=0;c<4;c++)acc[c]+=v[c]*taps[std::abs(d)];
                        }
                        to[i]=acc;
                    }
                }
            };
            blur(soft,4,1.27f);blur(wide,9,3.8f);
            auto at=[&](int x,int y){return std::clamp(y,0,side-1)*side+std::clamp(x,0,side-1);};
            for(int y=0;y<side;y++)for(int x=0;x<side;x++){
                auto p=texel(x,y);
                int i=y*side+x;
                const auto& s=soft[i]; const auto& b=wide[i];
                // The local colour axis is inferred from opposite sides of the edge.
                Pixel corr{},lower=s,upper=s;
                float sum=0;
                for(auto d:std::array<Cell,8>{{{4,0},{4,2},{3,3},{2,4},{0,4},{-2,4},{-3,3},{-4,2}}}){
                    const auto& l=soft[at(x+d.x,y+d.y)];
                    const auto& h=soft[at(x-d.x,y-d.y)];
                    float m=0,dot=0;
                    for(int c=0;c<4;c++){
                        m+=(l[c]-h[c])*(l[c]-h[c]);
                        dot+=(s[c]-l[c])*(h[c]-l[c]);
                        lower[c]=std::min({lower[c],l[c],h[c]});
                        upper[c]=std::max({upper[c],l[c],h[c]});
                    }
                    float u=std::clamp(dot/(m+.001f),0.f,1.f);
                    float t=std::clamp((u-.5f)*2.65f+.5f,0.f,1.f);
                    float w=m*m;
                    for(int c=0;c<4;c++)corr[c]+=w*(t-u)*(h[c]-l[c]);
                    sum+=w;
                }
                Pixel v{};
                for(int c=0;c<4;c++){
                    float a=s[c]+.87f*corr[c]/(sum+1600000.f)+.29f*(s[c]-b[c]);
                    v[c]=std::clamp(a,std::min(lower[c],src[i][c]),std::max(upper[c],src[i][c]));
                }
                for(int c=0;c<4;c++)p[c]=uint8_t(std::clamp((c==3?v[c]:v[c]*255/std::max(1.f,v[3]))+.5f,0.f,255.f));
            }
        };
        if(width==64)enhance(radar);
        else for(int i:{0,2,4,6,7,8,10})enhance(cells[i]);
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

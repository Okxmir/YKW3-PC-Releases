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
namespace hd::stock {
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
        
        if(!matches(hash,width,width,width==64?0:13)||dst.size()!=size_t(width*K)*width*K*4)return;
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
    }
};
}

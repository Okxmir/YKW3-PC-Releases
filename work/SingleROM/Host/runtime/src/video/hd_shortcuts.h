#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <span>
#include <zlib.h>
#include <vector>

// Localized exploration shortcuts and the common watch. All coordinates
// refer to native texels, before the game's UV transposition.
namespace hd::shortcuts {
namespace labels {
#include "hd_shortcut_labels.inc"
struct Set { std::span<const unsigned char> link,mirror,bike; };
inline constexpr Set localized[]={
    {frlink,frmirror,frbike}, {enlink,enmirror,enbike}, {delink,demirror,debike},
    {itlink,itmirror,itbike}, {eslink,esmirror,esbike}
};
}
constexpr int N=48, K=4, side=N*K;
struct Cell {int x,y;};
constexpr Cell cells[]={{0,24},{96,24},{144,24},{192,24},{48,72},{96,72},
                        {144,72},{192,72},{0,120},{48,120},{96,120},{144,120}};
constexpr Cell radar{0,0};
constexpr uint64_t sheets[]={0x144b14858c60b24aULL,0xdb1482cb57756bdaULL,
    0xb348df6650ab8e47ULL,0x113189156411ba86ULL,0x833402ccee0d4d92ULL};
constexpr uint64_t clockSheet=0x3c24a5654947aa87ULL;
inline bool matches(uint64_t hash,unsigned w,unsigned height,unsigned fmt){
    if(w!=height)return false;
    if(w==64 && fmt==0)return hash==0x9d29518f002ec449ULL;
    if(w==128 && fmt==0)return hash==clockSheet;
    if(w==256 && fmt==13)for(auto h:sheets)if(h==hash)return true;
    return false;
}
using Bytes=std::vector<uint8_t>;

// Filter each sprite separately in premultiplied RGBA. No cross-tile taps.
inline void enhance(Bytes& dst,int width,Cell cell,int tileWidth=N,int tileHeight=N){
            const int nx=tileWidth*K,ny=tileHeight*K;
            using Pixel=std::array<float,4>;
    auto texel=[&](int x,int y){return &dst[4*((cell.x*K+x)*width*K+cell.y*K+y)];};
    std::vector<Pixel> src(nx*ny),temp(src.size()),soft(src.size()),wide(src.size());
    for(int y=0;y<ny;y++)for(int x=0;x<nx;x++){
        auto p=texel(x,y);
        for(int c=0;c<4;c++)src[y*nx+x][c]=c==3?p[3]:p[c]*(p[3]/255.f);
    }
    auto blur=[&](auto& out,int r,float sig){
        float taps[10]={},total=0;
        for(int d=-r;d<=r;d++)total+=taps[std::abs(d)]=std::exp(-.5f*d*d/(sig*sig));
        for(int d=0;d<=r;d++)taps[d]/=total;
        for(int pass=0;pass<2;pass++){
            auto& from=pass?temp:src;
            auto& to=pass?out:temp;
            for(int i=0;i<nx*ny;i++){
                int x=pass?i/nx:i%nx;
                Pixel acc{};
                for(int d=-r;d<=r;d++){
                    const auto& v=from[i+(pass?nx:1)*(std::clamp(x+d,0,(pass?ny:nx)-1)-x)];
                    for(int c=0;c<4;c++)acc[c]+=v[c]*taps[std::abs(d)];
                }
                to[i]=acc;
            }
        }
    };
    blur(soft,4,1.27f);blur(wide,9,3.8f);
    auto at=[&](int x,int y){return std::clamp(y,0,ny-1)*nx+std::clamp(x,0,nx-1);};
    for(int y=0;y<ny;y++)for(int x=0;x<nx;x++){
        auto p=texel(x,y);
        int i=y*nx+x;
        const auto& s=soft[i]; const auto& b=wide[i];
        // The local colour axis is inferred from opposite nxs of the edge.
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
}

// The bezel repeats every 30 degrees. Recombine its twelve sectors in
// polar space to suppress block edges without rotating the time or needle.
inline void bezel(Bytes& dst){
    const auto at=[](int x,int y){return 4*(x*512+y);};
    constexpr float tau=6.28318530718f;
    std::array<float,12> cs{},sn{};
    for(int k=0;k<12;k++){cs[k]=std::cos(k*tau/12);sn[k]=std::sin(k*tau/12);}
    Bytes original=dst;
    for(int x=4;x<196;x++)for(int y=92;y<284;y++){
        float dx=x+.5f-100,dy=y+.5f-188;
        float radius=std::sqrt(dx*dx+dy*dy);
        auto p=dst.data()+at(x,y);
        if(radius<58 || radius>94)continue;
        if(radius<64 || radius>86){
            // Preserve the original lower drop shadow and the inner blue lip.
            float outer=92.f+std::max(0.f,dy/radius)*3.6f;
            float a=std::clamp(std::min(radius-60,outer-radius)+.5f,0.f,1.f);
            if(radius<64){
                float fade=std::clamp((radius-60)/4,0.f,1.f);
                p[0]=uint8_t(100+34*fade);p[1]=uint8_t(158+38*fade);p[2]=uint8_t(170+33*fade);
            }else{
                float edge=std::clamp(radius-87.5f,0.f,1.f);
                float shadow=std::clamp(radius-91.5f,0.f,1.f);
                p[0]=uint8_t(199-188*edge+29*shadow);
                p[1]=uint8_t(232-225*edge+25*shadow);
                p[2]=uint8_t(236-228*edge+25*shadow);
            }
            p[3]=uint8_t(a*255+.5f);
            continue;
        }
        float avg[3]={};
        for(int k=0;k<12;k++){
            float u=99.5f+dx*cs[k]-dy*sn[k],v=187.5f+dx*sn[k]+dy*cs[k];
            int i=int(u),j=int(v);
            for(int c=0;c<3;c++){
                auto q=original.data()+at(i,j)+c;
                avg[c]+=std::lerp(std::lerp(float(q[0]),float(q[2048]),u-i),
                                  std::lerp(float(q[4]),float(q[2052]),u-i),v-j);
            }
        }
        // Restore the three tones of the printed scale after angular averaging.
        const float tone=avg[0]/12;
        float mark=std::clamp((144-tone)/9,0.f,1.f);
        float band=std::clamp((183-tone)/8,0.f,1.f);
        float edge=std::clamp((radius-65.4f)*.65f,0.f,1.f);
        p[0]=uint8_t(std::lerp(186.f,198-37*band-58*mark,edge));
        p[1]=uint8_t(std::lerp(222.f,232-28*band-53*mark,edge));
        p[2]=uint8_t(std::lerp(223.f,235-24*band-49*mark,edge));
        p[3]=255;
    }
}

// Preserve the pivot and bounding box used by the original animation.
inline void needle(Bytes& dst){
    for(int x=196;x<228;x++)for(int y=0;y<96;y++){
        float dx=x+.5f-212,dy=y+.5f-80;
        float r=std::sqrt(dx*dx+dy*dy);
        float stem=std::hypot(dx,std::max(0.f,std::abs(dy+35)-35));
        auto p=dst.data()+4*(x*512+y);
        auto aa=[](float d){return std::clamp(.5f-d,0.f,1.f);};
        float a=aa(std::min(r-15.6f,stem-8.f));
        float ivory=aa(std::min(r-12,stem-4.25f));
        float inset=aa(std::abs(r-5.7f)-1.4f);
        float shine=aa(r-4.4f);
        p[0]=uint8_t(16+228*ivory-95*inset+9*shine);
        p[1]=uint8_t(11+222*ivory-99*inset+16*shine);
        p[2]=uint8_t(12+213*ivory-96*inset+21*shine);
        p[3]=uint8_t(255*a+.5f);
    }
}
// Sharpen the actual texels of a single sprite, never an adjacent tile.
// The alpha transfer is centred at 50%: no pixel crosses the silhouette.
// For colour, use the local edge direction and stay within the sampled range.
inline void crisp(const Bytes& src,Bytes& dst,int x0,int y0,int w,int h){
    auto pixel=[&](int x,int y){return 4*(x*512+y);};
    constexpr Cell axes[]={{3,0},{0,3},{2,2},{2,-2}};
    for(int x=x0;x<x0+w;x++)for(int y=y0;y<y0+h;y++){
        const int offset=pixel(x,y);
        const auto* p=src.data()+offset;
        auto* q=dst.data()+offset;
        if(!p[3])continue;
        float a=p[3]/255.f;
        // Smooth falloff preserves translucent highlights, including the warning glow.
        float bw=a*a*(3.f-2.f*a);
        q[3]=uint8_t(255.f*(.18f*a+.82f*bw)+.5f);
        if(p[3]<100)continue;
        float acc[3]={},sum=0;
        for(auto d:axes){
            int x1=x-d.x,y1=y-d.y,x2=x+d.x,y2=y+d.y;
            if(x1<x0||x2>=x0+w||y1<y0||y1>=y0+h||y2<y0||y2>=y0+h)continue;
            const auto* l=src.data()+pixel(x1,y1);
            const auto* r=src.data()+pixel(x2,y2);
            if(l[3]<170||r[3]<170)continue;
            float m=0,dot=0;
            for(int c=0;c<3;c++){
                float v=float(r[c])-l[c];
                m+=v*v;dot+=(p[c]-l[c])*v;
            }
            if(m<550)continue;
            float t=std::clamp(dot/m,0.f,1.f);
            float target=std::clamp((t-.5f)*1.95f+.5f,0.f,1.f);
            float weight=m*m;
            sum+=weight;
            for(int c=0;c<3;c++){
                float value=p[c]+(target-t)*(r[c]-l[c]);
                float lo=std::min({l[c],p[c],r[c]}),hi=std::max({l[c],p[c],r[c]});
                acc[c]+=weight*(std::clamp(value,lo,hi)-p[c]);
            }
        }
        for(int c=0;c<3;c++)q[c]=uint8_t(p[c]+.87f*acc[c]/(sum+8100000.f)+.5f);
    }
    // Subpixel edge coverage. Smooth the correction, not the underlying texture.
    Bytes sharpened(w*h*4);
    for(int u=0;u<w;u++)std::copy_n(dst.data()+pixel(x0+u,y0),h*4,&sharpened[4*u*h]);
    for(int u=1;u<w-1;u++)for(int v=1;v<h-1;v++){
        int i=pixel(x0+u,y0+v);
        if(src[i+3]<120)continue;
        for(int c=0;c<3;c++){
            float add=0,total=0;
            for(int du=-1;du<=1;du++)for(int dv=-1;dv<=1;dv++){
                int k=i+4*(du*512+dv);
                if(src[k+3]<120)continue;
                int weight=(du==0?2:1)*(dv==0?2:1);
                add+=weight*(sharpened[4*((u+du)*h+v+dv)+c]-src[k+c]);
                total+=weight;
            }
            float correction=.50f*add/total+.50f*(dst[i+c]-src[i+c]);
            dst[i+c]=uint8_t(std::clamp(src[i+c]+correction+.5f,0.f,255.f));
        }
    }
}
inline void apply(uint64_t hash,int width,Bytes& dst){
    if(dst.size()!=size_t(width*K)*width*K*4)return;
    if(hash==clockSheet){
        if(width!=128)return;
        // Bezel, hand, time face, proximity gauge, eye states, markers,
        // grade letters and weather. The stamina layers are filtered separately below.
        struct Tile {int x,y,w,h;};
        constexpr Tile parts[]={
            {0,22,49,50},{49,0,8,24},{64,0,34,34},{64,34,34,34},
            {51,32,12,12},{51,45,12,12},{51,58,12,12},{54,25,4,5},{60,25,4,5},
            {1,83,21,21},{71,85,12,12},{32,72,12,12},{44,72,12,12},
            {57,72,12,12},{70,72,12,12},{32,84,12,12},{44,84,12,12},
            {57,84,12,12},{34,98,15,15},{29,113,12,15},{51,98,17,15},
            {43,113,17,15},{71,98,15,15},{62,113,15,15}
        };
        for(auto t:parts)enhance(dst,width,{t.x,t.y},t.w,t.h);
        bezel(dst);
        needle(dst);
        constexpr Tile other[]={
            {1,1,22,21},{25,1,22,21},{1,73,7,7},{9,73,6,7},{17,73,7,7},{25,73,6,7},
            {105,1,7,7},{113,1,6,7},{105,9,7,7},{113,9,6,7},{120,0,8,7},
            {99,21,25,20},{99,41,25,20},{91,64,36,34},{0,104,29,24},
            {88,101,20,25},{108,101,20,25}
        };
        const Bytes source=dst;
        for(size_t i=2;i<std::size(parts);i++){
            auto t=parts[i];crisp(source,dst,4*t.x,4*t.y,4*t.w,4*t.h);
        }
        for(auto t:other)crisp(source,dst,4*t.x,4*t.y,4*t.w,4*t.h);
        return;
    }
    const auto lg=std::find(std::begin(sheets),std::end(sheets),hash)-std::begin(sheets);
    if(width!=64 && lg==std::size(sheets))return;
    const bool fr=lg==0,en=lg==1,it=lg==3,es=lg==4;
    enum class Kind {Radar,Pad,Link,Mirror,Bike};
    auto draw=[&](Cell cell, Kind kind,std::span<const unsigned char> compressed,
                  std::array<int,3> ink,int x0,int y0,int x1,int y1){
        auto px=[&](int x,int y){return &dst[4*((cell.x*K+x)*width*K+cell.y*K+y)];};
        Bytes coverage(side*side*2);
        uLongf count=static_cast<uLongf>(coverage.size());
        if(uncompress(coverage.data(),&count,compressed.data(),static_cast<uLong>(compressed.size()))!=Z_OK ||
           count!=coverage.size())return;
        // Suppress only the original white ink and its fringe. The small
        // exclusions keep the mirror and wheel highlights outside the mask.
        Bytes erase(side*side);
        for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x){
            auto p=px(x,y);
            if(std::min({p[0],p[1],p[2]})<230)continue;
            if(kind==Kind::Mirror&&y>134)continue;
            if(kind==Kind::Bike&&fr&&x<43&&y>123)continue;
            if(kind==Kind::Bike&&y>115&&std::min({p[0],p[1],p[2]})<246)continue;
            if(kind==Kind::Bike&&y>135&&(!en||x<78||x>101))continue;
            for(int u=-4;u<=4;u++)for(int v=-4;v<=4;v++){
                int d=u*u+v*v;
                if(d<=16)erase[(y+v)*side+x+u]=uint8_t(std::max<int>(erase[(y+v)*side+x+u],std::min(255,(17-d)*23)));
            }
        }
        enhance(dst,width,cell);
        for(int y=0;y<side;y++)for(int x=0;x<side;x++){
            int i=y*side+x;
            int a=coverage[i],b=std::max(coverage[i+side*side],erase[i]);
            if(!b&&!a)continue;
            auto p=px(x,y);
            for(int c=0;c<3;c++){
                int bg=(ink[c]*b+p[c]*(255-b)+127)/255;
                p[c]=uint8_t((255*a+bg*(255-a)+127)/255);
            }
        }
    };
    if(width==64){draw(radar,Kind::Radar,labels::radar,{170,82,16},24,93,171,135);return;}
    const auto& text=labels::localized[lg];
    draw(cells[4],Kind::Radar,labels::radar,{0,87,20},24,93,171,135);
    for(int i:{0,2})draw(cells[i],Kind::Pad,labels::pad,{112,46,170},13,101,179,179);
    draw(cells[10],Kind::Link,text.link,{181,18,119},11,94,185,it?143:138);
    draw(cells[8],Kind::Mirror,text.mirror,{84,94,104},10,es?81:57,183,144);
    for(int i:{6,7})draw(cells[i],Kind::Bike,text.bike,i==6?std::array<int,3>{0,65,112}:std::array<int,3>{169,83,11},
        fr?30:13,94,fr?162:179,en?141:137);
}
} // namespace hd::shortcuts

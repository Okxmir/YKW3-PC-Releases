// Feed real planar Mobiclip frames into Clockwork's y2r equations, tiled DMA,
// the shipped HD reader, and (for selected frames) the actual Fusion compositor.
// The input is decoded offline. This does not claim playback of the story's ending.
#include "video/yuv.h"
#include "media.h"
#include "video/remaster.h"
#include "frontend/fusion.h"
#include "frontend/settings.h"
#include "platform.h"
#include <SDL3/SDL.h>
#include <array>
#include <vector>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <io.h>
#include <fcntl.h>
#include <fstream>
#include <stdexcept>
using Bytes=std::vector<uint8_t>;
struct Packet {
    uint32_t movie,frame,height,flags;
    uint64_t expected;
};
static_assert(sizeof(Packet)==24);
constexpr uint32_t compare=1, capture=2, contiguous=4, duplicate=8;
static void check(bool valid, const char* text) {
    if(!valid)throw std::runtime_error(text);
}
static uint64_t signature(const Bytes& p) {
    uint64_t h=0xcbf29ce484222325ULL;
    for(size_t i=0;i<p.size();i+=8){
        uint64_t word;std::memcpy(&word,&p[i],8);
        h=(h^word)*0x100000001b3ULL;
        h^=h>>29;
    }
    return h;
}
static unsigned media_sweep(){
#if defined(_MSC_VER) && defined(_M_X64)
    // Every byte pair on all four lanes. Neighbours vary independently
    // of the tested pair. Preserve every GE input when the instruction
    // specifies no update, and compare the following SEL as well.
    unsigned n=0;
    for(unsigned lane=0;lane<4;++lane)for(unsigned pair=0;pair<65536;++pair){
        unsigned shift=8*lane,keep=~(255u<<shift);
        unsigned a=(keep&(pair*0x8291569bu))|((pair>>8)<<shift);
        unsigned b=(keep&(pair*0x34e19761u))|((pair&255u)<<shift);
        check(yw_leading(a)==clz32(a) && yw_leading(b)==clz32(b),"CLZ");
        Ctx p{},q{};
        for(unsigned flag=0;flag<16;++flag){
            check(yw_select(flag,a,b)==sel(flag,a,b),"selection GE");
            p.ge=q.ge=flag;
#define MEDIA_CASE(prefix,op) do { \
            auto ref=recomp_parallel(&p,prefix,op,a,b); \
            auto native=yw_parallel(&q,prefix,op,a,b); \
            check(ref==native && p.ge==q.ge && p.q==q.q,"packed ARMv6"); \
            check(sel(p.ge,a,b)==yw_select(q.ge,a,b),"packed ARMv6 SEL"); \
            n++; \
        } while(0)
            MEDIA_CASE(4,5);MEDIA_CASE(4,4);MEDIA_CASE(5,4);
            MEDIA_CASE(3,5);MEDIA_CASE(0,5);MEDIA_CASE(3,4);
#undef MEDIA_CASE
        }
    }
    for(unsigned i=0;i<32;++i)check(yw_leading(1u<<i)==31-i,"CLZ bit");
    check(yw_leading(0)==32,"CLZ zero");
    return n;
#else
    return 0;
#endif
}
static unsigned fast_sweep() {
    // All 256^3 combinations in every standard coefficient mode. The
    // four Y lanes in each chroma block have different values; varying
    // both chroma coordinates also tests the entire Z-ordered address map.
    constexpr unsigned side=512;
    Bytes y(side*side),u(256*256),v(256*256),pixels(side*side*3);
    for(unsigned row=0;row<256;row++)for(unsigned x=0;x<256;x++){
        u[row*256+x]=uint8_t(x);v[row*256+x]=uint8_t(row);
    }
    unsigned tested=0;
    for(const auto& c:pica::y2r_coefficients)for(unsigned j=0;j<256;j+=4){
        for(unsigned row=0;row<side;row++)for(unsigned x=0;x<side;x++)
            y[row*side+x]=uint8_t(j+2*(row&1)+(x&1));
        if(!pica::y2r_tiled_420(c,side,side,y.data(),u.data(),v.data(),pixels.data()))return 0;
        for(unsigned row=0;row<side;row++)for(unsigned x=0;x<side;x++){
            unsigned iy=y[row*side+x];
            auto ref=pica::y2r_pixel(c,iy,x/2,row/2,255);
            auto actual=&pixels[pica::tiled_index(x,row,side)*3];
            check(actual[0]==ref.b && actual[1]==ref.g && actual[2]==ref.r,"conversion SSE4.1 et scalaire");
            tested++;
        }
    }
    return tested;
}
static uint64_t scalar_ns=0,vector_ns=0;
static void convert(unsigned h,const Bytes& y,const Bytes& u,const Bytes& v,Bytes& rgb,int mode) {
    const auto c=pica::y2r_coefficients[mode];
    auto before=SDL_GetTicksNS();
    for(uint32_t row=0;row<h;row++)for(uint32_t x=0;x<400;x++){
        auto ix=(row/2)*200+x/2;
        auto px=pica::y2r_pixel(c,y[row*400+x],u[ix],v[ix],255);
        pica::fb_encode(pica::FB_RGB8,px,rgb.data()+3*pica::tiled_index(x,row,400));
    }
    auto mid=SDL_GetTicksNS();
    scalar_ns+=mid-before;
    static Bytes fast;
    fast.resize(rgb.size());
    if(pica::y2r_tiled_420(c,400,h,y.data(),u.data(),v.data(),fast.data())){
        vector_ns+=SDL_GetTicksNS()-mid;
        check(fast==rgb,"plan du film converti par SSE4.1");
        rgb.swap(fast);
    }
}
static void proof(const Packet& p,remaster::Image& img,int second) {
    bool dual=p.height==480;
    auto s=SDL_CreateSurface(1920,1080,SDL_PIXELFORMAT_RGBA32);
    check(s!=nullptr,"surface");
    auto r=SDL_CreateSoftwareRenderer(s);
    check(r && SDL_SetRenderLogicalPresentation(r,428,240,SDL_LOGICAL_PRESENTATION_STRETCH),"renderer");
    auto make=[&](int w,int x,int y){
        auto t=SDL_CreateTexture(r,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,w,960);
        check(t && SDL_UpdateTexture(t,nullptr,img.rgba.data()+size_t(y)*img.w*4+x*4,img.w*4),"texture");
        SDL_SetTextureScaleMode(t,SDL_SCALEMODE_LINEAR);
        return t;
    };
    SDL_Texture* top=make(1600,0,0);
    SDL_Texture* bottom=dual?make(1280,160,second*4):nullptr;
    composition::View scene;
    scene.top.push_back({1,512,img.h/4,1,6,0,0,400,240,1,false});
    if(dual)scene.bottom.push_back({2,512,img.h/4,1,6,0,0,320,240,1,false});
    frontend::Fusion composition;
    SDL_SetRenderDrawColor(r,0,0,0,255);SDL_RenderClear(r);
    composition.draw(r,top,bottom,nullptr,scene,false);
    if(dual)check(std::strcmp(composition.mode,"generique")==0,"fusion du generique");
    SDL_RenderPresent(r);
    const auto dest=platform::data_dir()/("film-"+std::to_string(p.movie)+"-"+std::to_string(p.frame)+".png");
    check(SDL_SavePNG(s,dest.string().c_str()),"image");
    SDL_DestroyRenderer(r);
    SDL_DestroySurface(s);
}
static int run() {
    check(std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_TEST_PACK"),"profil d'essai requis");
    _setmode(_fileno(stdin),_O_BINARY);
    std::fprintf(stderr,"media=%u\n",media_sweep());
    std::fprintf(stderr,"SSE41=%u\n",fast_sweep());
    frontend::settings().hd_movies=true;
    frontend::settings().hd_textures=false;
    std::ofstream out(platform::data_dir()/"verification.tsv");
    out<<"film\timage\tplans\tdecalage\tatlas\tmesure\n";
    int n=0,tested=0,mode=0,matches=15;
    Bytes y,u,v,rgb,raw(512*512*3);
    remaster::Image hd;
    remaster::MoviePlanes retained;
    Bytes snapshot;
    size_t held=0;
    auto read=[](Bytes& b,size_t s){b.resize(s);check(std::fread(b.data(),1,s,stdin)==s,"donnees incompletes");};
    for(;;){
        Packet p{};
        size_t count=std::fread(&p,1,sizeof(p),stdin);
        if(!count && std::feof(stdin))break;
        check(count==sizeof(p) && (p.height==240 || p.height==480),"en-tete");
        unsigned h=p.height;
        read(y,400*h);read(u,100*h);read(v,100*h);rgb.resize(1200*h);
        if(p.flags&compare) {
            for(int k=0;k<4;k++){
                if(!(matches&(1<<k)))continue;
                convert(h,y,u,v,rgb,k);
                if(signature(rgb)!=p.expected)matches&=~(1<<k);
            }
            check(matches!=0,"conversion RGB differente de celle enregistree en jeu");
            for(int k=0;k<4;k++)if(matches&(1<<k)){mode=k;break;}
            tested++;
            continue;
        }
        convert(h,y,u,v,rgb,mode);
        remaster::converted(400,h,y,u,v,rgb);
        int second=(p.flags&contiguous)?240:256;
        int atlas=h==480 || (p.flags&duplicate)?512:256;
        std::fill(raw.begin(),raw.end(),0);
        for(unsigned row=0;row<h/8;row++){
            unsigned line=row<30?row*8:second+(row-30)*8;
            std::memcpy(raw.data()+size_t(line)*512*3,rgb.data()+size_t(row)*9600,9600);
        }
        // Exercise both contiguous CPU output and the deferred upload
        // used by SDL. Keep one read-only upload across cache evictions.
        hd.movie=hd.dual_movie=false;
        hd.stage_movie=(n%2)==0;
        hd.planes={};
        const bool ok=remaster::texture(hd,0,512,atlas,1,raw.data());
        if(ok && hd.stage_movie) {
            check(hd.planes.size()==size_t(2048)*atlas*4*4,"taille de transfert video");
            hd.rgba.resize(hd.planes.size());
            hd.planes.copy(hd.rgba.data());
            if(!retained.upper){ retained=hd.planes;snapshot=hd.rgba; }
        }
        if(retained.upper && n%31==30) {
            Bytes check_pixels(retained.size());
            retained.copy(check_pixels.data());
            check(check_pixels==snapshot,"plan conserve sur plusieurs transferts");
            retained={};held++;
        }
        if(!ok || !hd.movie || hd.dual_movie!=(h==480)
            || hd.w!=2048 || hd.h!=unsigned(atlas*4) || hd.rgba.size()!=size_t(hd.w)*hd.h*4){
            std::fprintf(stderr,"film %u frame %u\n",p.movie,p.frame);
            throw std::runtime_error("surface HD manquante ou dimensions invalides");
        }
        if(p.flags&capture)proof(p,hd,second);
        uint64_t sig=0;
        for(unsigned part=0;part<h/240;part++)for(size_t row=0;row<960;row+=47){
            auto base=hd.rgba.data()+(row+part*second*4)*hd.w*4;
            for(size_t x=0;x<1600;x+=43){
                check(base[x*4+3]==255,"alpha de la video");
                sig=(sig*131U)^base[x*4]^uint64_t(base[x*4+1]<<8)^uint64_t(base[x*4+2]<<16);
            }
            check(std::memcmp(base+1599*4,base+1600*4,4)==0,"bord de la video");
        }
        out<<p.movie<<'\t'<<p.frame<<'\t'<<(h/240)<<'\t'<<second<<'\t'<<atlas<<'\t'<<sig<<'\n';
        if(++n%1000==0){out.flush();std::fprintf(stderr,"controle %d\n",n);}
    }
    std::fprintf(stderr,"retained=%zu\n",held);
    std::fprintf(stderr,"scalar=%llu simd=%llu\n",(unsigned long long)scalar_ns,(unsigned long long)vector_ns);
    remaster::stats();
    std::fprintf(stderr,"RGB=%d mode=%d images=%d\n",tested,mode,n);
    return n?0:3;
}
int main(){
    try{return run();}
    catch(const std::exception& e){std::fprintf(stderr,"controle interrompu %s %s\n",e.what(),SDL_GetError());return 2;}
}

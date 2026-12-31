#include <algorithm>
#include "fusion.h"
#include "frontend.h"
#include <cstdio>
#include <cmath>
#include <cstring>
#define CHECK(x) do { if(!(x)) {printf("failed line %d: %s (%s)\n",__LINE__,#x,SDL_GetError());return 1;} } while(0)
#include <fstream>
#include <sstream>
#include <string>
int main(int argc,char**argv){
    CHECK(argc>1);
    auto surface=SDL_CreateSurface(428,240,SDL_PIXELFORMAT_RGBA32);
    auto r=SDL_CreateSoftwareRenderer(surface);
    CHECK(surface && r);
    auto plane=[&](int w,int h,Uint8 red,Uint8 green){
        auto s=SDL_CreateSurface(w,h,SDL_PIXELFORMAT_RGBA32);
        SDL_FillSurfaceRect(s,nullptr,SDL_MapSurfaceRGB(s,red,green,0));
        auto t=SDL_CreateTextureFromSurface(r,s);
        SDL_DestroySurface(s);
        return t;
    };
    auto top=plane(428,240,255,0),bottom=plane(320,240,0,255),fg=plane(288,368,0,0);
    frontend::Fusion ui;
    int scenes=0,pads=0;
    for(int i=1;i<argc;++i){
        std::ifstream file(argv[i]); std::string line;
        CHECK(std::getline(file,line));
        composition::View v;
        while(std::getline(file,line)){
            composition::Layer a;int screen,frame;
            std::istringstream s(line);
            CHECK(s>>screen>>frame>>std::hex>>a.hash>>std::dec>>a.width>>a.height>>a.format>>a.count>>a.x0>>a.y0>>a.x1>>a.y1>>a.alpha>>a.perspective);
            (screen?v.bottom:v.top).push_back(a);
        }
        const uint64_t lower[]={0x6423dccee5feb1f7ULL,0xa7b58168eb370ed8ULL,0xd1f2c4016a3d827bULL,
           0xb24fd47efd69983fULL,0xecbd84cf087faf56ULL,0x63ebf3049cfac24eULL};
        const uint64_t upper[]={0x1671406c6580d58dULL,0x27aae4fbcd2b62a5ULL,0x2be9c5a77fc94574ULL,
           0x4ca38a288e949e8aULL,0x898069892fb3054bULL,0xfe0b737114740d82ULL};
        auto match=[](auto& list,auto& hashes){
            return std::any_of(list.begin(),list.end(),[&](auto& a){return std::find(std::begin(hashes),std::end(hashes),a.hash)!=std::end(hashes);});
        };
        bool vacuum=match(v.top,upper)||match(v.bottom,lower);
        if(!vacuum){
            ui.draw(r,top,bottom,fg,v,false);
            CHECK(strcmp(ui.mode,"resultats_aspirateur"));
            if(!strcmp(ui.mode,"applications_equipe")){
                int apps=0;
                for(auto& z:ui.targets){
                    auto d=z.to;
                    CHECK(d.x>=0 && d.x+d.w<=428.01f && d.y>=0 && d.h+d.y<=240.01f);
                    if(!strcmp(z.role,"application"))++apps;
                    if(!strcmp(z.role,"yo_kai_pad"))CHECK(d.y<=1);
                }
                CHECK(apps==8);
                ++pads;
            }
            continue;
        }
        for(int lang=0;lang<6;lang++){
            auto scene=v;
            for(auto& a:scene.bottom)if(std::find(std::begin(lower),std::end(lower),a.hash)!=std::end(lower))a.hash=lower[lang];
            for(auto& a:scene.top)if(std::find(std::begin(upper),std::end(upper),a.hash)!=std::end(upper))a.hash=upper[lang];
            for(auto overlay:{fg,static_cast<SDL_Texture*>(nullptr)}){
                ui.draw(r,top,bottom,overlay,scene,false);
                CHECK(!strcmp(ui.mode,"resultats_aspirateur") && ui.targets.size()==1);
                const auto& region=ui.targets[0];auto d=region.to;
                CHECK(d.x>218 && d.y>=46 && d.x+d.w<=428 && d.y+d.h<=240 && d.w*3==d.h*4);
                CHECK(SDL_FlushRenderer(r));
                Uint8 R,G,B,A;
                CHECK(SDL_ReadSurfacePixel(surface,105,117,&R,&G,&B,&A) && R==255 && G==0);
                for(float iy:{1.f,20.f,155.f,190.f,206.f,210.f,220.f,230.f,239.f})for(float ix:{1.f,32.f,61.f,100.f,179.f,252.f,293.f,319.f}){
                    float x=0,y=0;uint32_t buttons=0;
                    const float u=d.x+d.w*ix/320.f, h=d.y+d.h*iy/240.f;
                    CHECK(ui.hit(u,h,x,y,buttons) && !buttons && std::abs(ix-x)<.01f && std::abs(iy-y)<.01f);
                    CHECK(SDL_ReadSurfacePixel(surface,(int)u,(int)h,&R,&G,&B,&A) && R==0 && G==255);
                }
                ++scenes;
            }
        }
    }
    printf("Pads %d, vacuum layouts %d\n",pads,scenes);
    CHECK(pads>=15 && scenes>=12);
    SDL_DestroyRenderer(r); SDL_DestroySurface(surface);
}

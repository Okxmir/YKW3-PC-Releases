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
    int scenes=0;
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
        constexpr unsigned long long sheets[]={0x18778e32ccde596cULL,0x48c8e95cab29d68aULL,0x08acba03eb72adcaULL,0x0d39dac2f7812809ULL,
                        0xf56b517b2fc8f657ULL,0xeaa4d5b7dd3efc12ULL,0x639a4f1d305de0d9ULL,0xbf2ecaad0ba56673ULL,
                        0x3223f89931558a86ULL,0x9872234416fb25abULL,0xe50133cf0bf12fd7ULL,0x904c21217b450391ULL};
        auto companion=[&](const auto& a){return std::find(std::begin(sheets),std::end(sheets),a.hash)!=std::end(sheets);};
        if(!std::any_of(v.bottom.begin(),v.bottom.end(),companion)){
            ui.draw(r,top,bottom,fg,v,false);
            CHECK(std::strcmp(ui.mode,"compagnon"));
            continue;
        }
        for(auto sheet:sheets){
            auto scene=v;
            for(auto& a:scene.bottom)if(companion(a))a.hash=sheet;
            for(auto overlay:{fg,static_cast<SDL_Texture*>(nullptr)}){
                ui.draw(r,top,bottom,overlay,scene,false);
                CHECK(!strcmp(ui.mode,"compagnon") && ui.targets.size()==1);
                const auto& region=ui.targets[0];auto d=region.to;
                CHECK(d.x>204 && d.y>0 && d.x+d.w<=428 && d.y+d.h<=240 && d.w*3==d.h*4);
                CHECK(SDL_FlushRenderer(r));
                Uint8 R,G,B,A;
                CHECK(SDL_ReadSurfacePixel(surface,105,117,&R,&G,&B,&A) && R==255 && G==0);
                for(float iy:{1.f,20.f,155.f,190.f,206.f,210.f,220.f,230.f,239.f})for(float ix:{1.f,32.f,61.f,100.f,179.f,252.f,293.f,319.f}){
                    float x=0,y=0;uint32_t buttons=0;
                    const float u=d.x+d.w*ix/320.f, h=d.y+d.h*iy/240.f;
                    CHECK(ui.hit(u,h,x,y,buttons) && !buttons && std::abs(ix-x)<.01f && std::abs(iy-y)<.01f);
                    CHECK(SDL_ReadSurfacePixel(surface,(int)u,(int)h,&R,&G,&B,&A) && R==0 && G==255);
                }
                float x,y;uint32_t mask=0;
                CHECK(!ui.hit(384,220,x,y,mask) && !ui.hit(24,222,x,y,mask));
                ++scenes;
            }
        }
    }
    CHECK(scenes>=24);
    printf("PASS %d layouts, 5 languages + shared sheets, all edge probes, both paths\n",scenes);
    SDL_DestroyRenderer(r); SDL_DestroySurface(surface);
}

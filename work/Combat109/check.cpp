#include "fusion.h"
#include "frontend.h"
#include <cstdio>
#include <cmath>
#include <cstring>
#define CHECK(x) do { if(!(x)) {printf("failed line %d: %s (%s)\n",__LINE__,#x,SDL_GetError());return 1;} } while(0)
#include "battle_drag.h"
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
    int plain=0,gun=0,scenes=0;
    for(int i=1;i<argc;++i){
        std::ifstream file(argv[i]); std::string line;
        CHECK(std::getline(file,line));
        composition::View v;
        bool weapon=false,meter=false;
        while(std::getline(file,line)){
            composition::Layer a;int screen,frame;
            std::istringstream s(line);
            CHECK(s>>screen>>frame>>std::hex>>a.hash>>std::dec>>a.width>>a.height>>a.format>>a.count>>a.x0>>a.y0>>a.x1>>a.y1>>a.alpha>>a.perspective);
            (screen?v.bottom:v.top).push_back(a);
            if(screen && a.hash==0xe0a19bcd9134d166ULL && a.x0==262 && a.y0==80)weapon=true;
            if(!screen && a.hash==0xc9cf23302b59d8baULL && a.x0==4 && a.y0==35)meter=true;
        }
        for(int pass=0;pass<2;pass++){
            ui.draw(r,top,bottom,pass?fg:nullptr,v,false);
            CHECK(SDL_FlushRenderer(r));
            if(std::strcmp(ui.mode,"combat")){
                for(auto& t:ui.targets)CHECK(strcmp(t.role,"blaster"));
                ++scenes;
                continue;
            }
            CHECK(ui.targets.size()==(weapon?7:6));
            const auto leaf=std::filesystem::path(argv[i]).filename().string();
            if(weapon && leaf=="soul.tsv")CHECK(ui.battleFocus==0);
            if(weapon && leaf=="target.tsv")CHECK(ui.battleFocus==1);
            if(weapon && leaf=="down1.tsv")CHECK(ui.battleFocus==5);
            if(weapon && leaf=="down2.tsv")CHECK(ui.battleFocus==3);
            if(weapon)++gun;else ++plain;
            if(meter){
                Uint8 R,G,B,A;
                for(int y=35;y<=158;++y)for(int x=4;x<=28;++x){
                    CHECK(SDL_ReadSurfacePixel(surface,x,y,&R,&G,&B,&A) && R==255 && G==0);
                }
            }
            for(auto& t:ui.targets){
                auto d=t.to;
                CHECK(d.x>0 && d.x+d.w<428 && d.y>30 && d.y+d.h<201);
                CHECK(!meter || d.x>29);
                CHECK(d.x<350 || d.y>85);
                for(auto& u:ui.targets)if(&t!=&u)CHECK(!SDL_HasRectIntersectionFloat(&t.to,&u.to));
                float x,y;uint32_t buttons=0;
                CHECK(ui.hit(d.x+d.w*.5f,d.y+d.h*.5f,x,y,buttons));
                CHECK(!buttons && std::abs(x-t.from.x-t.from.w*.5f)<.1f && std::abs(y-t.from.y-t.from.h*.5f)<.1f);
                if(!strcmp(t.role,"blaster"))CHECK(x>277 && x<308 && y>93 && y<117);
                if(!strcmp(t.role,"reserve")){
                    for(float k:{.16f,.5f,.84f}){
                        frontend::BattleDrag drag;
                        for(int j=0;j<68;++j)CHECK(drag.hit(ui,j==0,d.x+d.w*k,d.y+9-j,x,y,buttons));
                    }
                }
            }
        }
    }
    printf("replayed %d traces x 2 paths: %d blaster / %d plain / %d other\n",argc-1,gun,plain,scenes);
    CHECK(gun && plain && scenes);
    SDL_DestroyRenderer(r); SDL_DestroySurface(surface);
}

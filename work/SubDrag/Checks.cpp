#include "frontend/fusion.h"
#include "video/zombie_night.h"
#include <iostream>
#include <sstream>
#include <fstream>
#include <stdexcept>
#include <cmath>
#include <algorithm>
#include <cstring>
using namespace std;
namespace fs=std::filesystem;
using composition::Layer;
using composition::View;
using frontend::Fusion;
static void check(bool result,const char* why){if(!result)throw runtime_error(why);}
static bool eq(float a,float b){return abs(a-b)<.002f;}
static View load(fs::path p){
    View v;ifstream f(p);string row;getline(f,row);
    while(getline(f,row)){
        istringstream s(row);int screen; long frame;Layer l{};
        if(!(s>>screen>>frame>>hex>>l.hash>>dec>>l.width>>l.height>>l.format>>l.count>>l.x0>>l.y0>>l.x1>>l.y1>>l.alpha>>l.perspective))throw runtime_error("invalid trace");
        (screen?v.bottom:v.top).push_back(l);
    }
    return v;
}
#include "frontend/battle_drag.h"
using frontend::BattleDrag;
int main(int argc,char** argv) try {
    auto surface=SDL_CreateSurface(428,240,SDL_PIXELFORMAT_RGBA32);
    auto r=SDL_CreateSoftwareRenderer(surface);
    check(r,"software renderer");
    Fusion ui;
    int total=0,lost=0,recovered=0,steps=0;
    auto draw=[&](string file){
        auto v=load(fs::path(argv[1])/(file+".tsv"));
        check(!v.bottom.empty(),"missing frame");
        ui.draw(r,nullptr,nullptr,nullptr,v,false);
        cout<<file<<" "<<ui.mode<<endl;
    };
    float u=0,v=0;uint32_t buttons=0;
    for(string file:{"baie84/active","cantine35/dispo"}){
        draw(file);
        check(!strcmp(ui.mode,"combat")||!strcmp(ui.mode,"placement"),"wrong mode");
        BattleDrag d;
        for(int i=0;i<3;i++)for(int j=0;j<9;j++)for(int n:{2,18,60,120,600}){
            float lastY=240.f;
            bool failed=false;
            for(int k=0;k<=n;k++){
                float s=float(k)/n;
                float x=(1-s)*(358.5f+24*i)+s*(357.5f+25*(j%3));
                float y=(1-s)*189.57f+s*(98.f+75.89f*(.5f+j/3)/3.f);
                float a,b;uint32_t raw=0;
                bool ok=ui.hit(x,y,a,b,raw);
                failed|=!ok;
                buttons=0;
                check(d.hit(ui,k==0,x,y,u,v,buttons)&&!buttons,"contact lost");
                if(ok)check(eq(a,u)&&eq(b,v),"existing target moved");
                else {
                    check(v>=188.999f&&v<=193.001f&&u>=76&&u<=244,"bad gap");
                    recovered++;
                }
                check(v<=lastY+.002f,"reverse");
                lastY=v;steps++;
            }
            check(eq(u,104+56*(j%3))&&eq(v,19+170.f*(j/3+.5f)/3),"drop location");
            total++;lost+=failed;
        }
        check(!d.hit(ui,true,380,176,u,v,buttons),"empty click");
        check(d.hit(ui,true,380,190,u,v,buttons),"start");
        for(int i=0;i<300;i++)check(d.hit(ui,false,380,176,u,v,buttons),"pause");
        check(!d.hit(ui,false,323,176,u,v,buttons),"outside");
        check(!d.hit(ui,false,380,176,u,v,buttons),"stale capture");
        check(d.hit(ui,true,380,190,u,v,buttons),"start");
        check(!d.hit(ui,true,380,176,u,v,buttons),"release + fresh press");
        check(d.hit(ui,true,380,190,u,v,buttons),"start");
        draw("baie84/actNew");
        d.hit(ui,false,380,176,u,v,buttons);
        check(!d.captured,"capture carried to targeting");
    }
    for(string file:{"parking47/donner","BingoFixed/start","baie84/actNew","BingoFixed/coin"}){
        draw(file);
        BattleDrag d;
        for(int x=0;x<428;x+=2)for(int y=239;y>=0;y--){
            float a=0,b=0;uint32_t raw=0;buttons=0;
            bool old=ui.hit(x,y,a,b,raw),now=d.hit(ui,y==239,x,y,u,v,buttons);
            check(old==now&&raw==buttons&&(!now||(eq(a,u)&&eq(b,v)))&&!d.captured,"unrelated mode changed");
        }
    }
    check(lost>0&&recovered>0,"did not reproduce");
    cout<<total<<" paths; "<<steps<<" samples; "<<lost<<" previously interrupted; "<<recovered<<" bridged samples; 0 lost now"<<endl;
    SDL_DestroyRenderer(r); SDL_DestroySurface(surface);
    return 0;
} catch(const exception& e){cerr<<e.what()<<endl;return 1;}

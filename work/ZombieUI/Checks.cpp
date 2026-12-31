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
struct Vertex {float pos[4],tc01[4];};
struct Surface {float scale,tw,th;int height=400;};
struct DrawRec {Surface* color;SDL_FRect viewport;Layer layer;uint32_t first,count;};
vector<Vertex> vertices;
#include "rects.inc"
void submit(DrawRec& cur){
    auto &a=cur.layer;
#include "identify.inc"
}
void integrate(DrawRec& d){
    auto& a=d.layer;
    do{
#include "place.inc"
    }while(false);
}
static void cell(float x,float y,float side,float u,float v){
    for(auto p: {0,1,3,0,3,2}){
        float s=p&1,t=p>>1;
        vertices.push_back({{1-2*(y+t*side)/240,2*(x+s*side)/428-1,0,1},
                            {(v+t*side)/256,1-(u+s*side)/256,0,0}});
    }
}
static View load(fs::path p){
    View v;ifstream f(p);string row;getline(f,row);
    while(getline(f,row)){
        istringstream s(row);int screen; long frame;Layer l{};
        if(!(s>>screen>>frame>>hex>>l.hash>>dec>>l.width>>l.height>>l.format>>l.count>>l.x0>>l.y0>>l.x1>>l.y1>>l.alpha>>l.perspective))throw runtime_error("invalid trace");
        (screen?v.bottom:v.top).push_back(l);
    }
    return v;
}
int main(int argc,char** argv){
    auto surface=SDL_CreateSurface(428,240,SDL_PIXELFORMAT_RGBA32);
    auto r=SDL_CreateSoftwareRenderer(surface);
    check(r,"software renderer");
    const auto normal=load(fs::path(argv[1])/"BingoFixed/start.tsv");
    Fusion ui;
    auto draw=[&](const View& v){ui.draw(r,nullptr,nullptr,nullptr,v,false);};
    auto target=[&](const char* name){
        for(auto& q:ui.targets)if(!strcmp(q.role,name))return q.to;
        throw runtime_error(name);
    };
    for(int k: {1,3,5,8}){
        Surface s{float(k),240.f*k,428.f*k};
        DrawRec disc{&s,{0,0,s.tw,s.th},{0x5338025df192f34eULL,256,256,13,60,28,18,396,230},0,60};
        vertices.clear();
        // Nine-slice and an unrelated sprite in the same submission.
        for(int y=0;y<3;y++)for(int x=0;x<3;x++)cell(360+12*x,18+12*y,12,x*12,200+y*12);
        cell(28,218,12,73,71);
        submit(disc);check(disc.layer.zombieDial,"dial recognition");
        integrate(disc);
        auto z=map_bounds(disc,0,54),other=map_bounds(disc,54,6);
        check(eq(other.x0,28)&&eq(other.y0,218),"unrelated sprite moved");
        DrawRec rim{&s,{0,0,s.tw,s.th},{0x3c24a5654947aa87ULL,128,128,0,6,353,11,403,61},60,6};
        cell(353,11,50,0,22);submit(rim);integrate(rim);
        auto face=map_bounds(rim,60,6);
        check(eq(z.x0+z.x1,face.x0+face.x1)&&eq(z.y0+z.y1,face.y0+face.y1)&&eq(z.x1-z.x0,30.6f),"dial offset");
        auto scene=normal;scene.top.push_back(disc.layer);draw(scene);
        auto m=target("plan");check(eq(m.y+m.h,186),"nameplate");
        cout<<"x"<<k<<" Z and rim center "<<(z.x0+z.x1)/2<<" "<<(z.y0+z.y1)/2<<"\n";
    }
    uint64_t mission[]={0x97776eccc560e0b6ULL,0xbf03df47d1c5b2f3ULL,0x76fa420ee3ed6890ULL,0x475abd0f84f4f9d6ULL,0x9c4ec406a6ee07c3ULL};
    uint64_t select[]={0x9a67cb279593c28dULL,0xbc3dc9f6666e5e8bULL,0x16233231ce98d009ULL,0xd952793aa58d6e6eULL,0x628e1e2861ad4f40ULL};
    uint64_t top[]={0xf568564b793dd2d2ULL,0xe89debb1a117fbbdULL,0x3f80748887bd5883ULL,0x2a05283c077e1a9cULL,0x79de7bfe0dd5c68dULL};
    for(int i=0;i<5;i++){
        auto v=normal;
        v.top.push_back({mission[i],128,128,13,6,354,74,428,96});
        draw(normal);auto original=ui.targets;draw(v);
        check(original.size()==ui.targets.size(),"lost map input");
        for(size_t j=0;j<original.size();j++){
            auto a=original[j],b=ui.targets[j];
            if(a.to.x<150)check(eq(a.to.y-b.to.y,17),"map hit offset");
            else check(eq(a.to.y,b.to.y),"other HUD");
            check(!memcmp(&a.from,&b.from,sizeof(a.from)),"touch changed");
        }
        for(int chest=0;chest<2;chest++)for(int modal=0;modal<2;modal++){
            View page;
            page.top.push_back({top[i],256,512,13,6,0,0,428,240});
            page.bottom.push_back({chest?0xa7f5662d6866dc32ULL:select[i],64,512,13,6,0,0,320,240});
            if(modal)page.bottom.push_back({0x36de8ba0a39c1b3aULL,256,512,13,6,0,0,320,240});
            draw(page);
            check(!strcmp(ui.mode,"zombie_menu")&&ui.targets.size()==1,"menu");
            auto q=target("zombie_selection");
            check(q.x>=228&&q.x+q.w<=428&&q.y+q.h<=240,"pane overlap");
            float u,v;uint32_t mask=0;
            for(float a:{0.f,.5f,.995f})for(float b:{0.f,.5f,.995f}){
                check(ui.hit(q.x+a*q.w,q.y+b*q.h,u,v,mask)&&eq(u,a*320)&&eq(v,b*240),"touch mismatch");
            }
            check(!ui.hit(118,120,u,v,mask),"preview click");
        }
    }
    draw(normal);
    auto m=target("plan");check(eq(m.y+m.h,203),"normal map");
    cout<<"5 editions, levels, chest, confirmation and map hit regions passed\n";
    int count=0;
    for(auto& dir:fs::directory_iterator(argv[1]))if(dir.is_directory()){
        for(auto& f:fs::directory_iterator(dir.path())){
            if(f.path().extension()!=".zones")continue;
            auto p=f.path();p.replace_extension(".tsv");
            if(!fs::exists(p))continue;
            auto v=load(p);
            check(none_of(v.bottom.begin(),v.bottom.end(),composition::zombie::selector),"non-Zombie menu captured");
            check(none_of(v.top.begin(),v.top.end(),[](auto& a){return composition::zombie::details(a)||composition::zombie::objective(a.hash);}),"non-Zombie top captured");
            count++;
        }
    }
    cout<<count<<" other captures without false activation\n";
}

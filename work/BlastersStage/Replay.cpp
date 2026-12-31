#include "fusion.h"
#include <iostream>
#include <fstream>
#include <algorithm>
#include <cmath>
#include <string>
using namespace frontend;
int main(int argc,char** argv){
 auto surface=SDL_CreateSurface(428,240,SDL_PIXELFORMAT_RGBA32);
 auto renderer=SDL_CreateSoftwareRenderer(surface);
 if(!renderer)return 1;
 for(int i=1;i<argc;i++){
  composition::View scene;
  std::ifstream in(argv[i]); std::string first;
  std::getline(in,first);
  int screen,frame; composition::Layer l;
  std::string x0,y0,x1,y1;
  while(in>>screen>>frame>>std::hex>>l.hash>>std::dec>>l.width>>l.height>>l.format>>l.count>>x0>>y0>>x1>>y1>>l.alpha>>l.perspective){
   l.x0=std::stof(x0);l.y0=std::stof(y0);l.x1=std::stof(x1);l.y1=std::stof(y1);
   (screen?scene.bottom:scene.top).push_back(l);
  }
  if(!in.eof())return 9;
  Fusion hud;
  const bool bossNotice=std::filesystem::path(argv[i]).stem()=="boss5";
  SDL_Texture* screenTex=nullptr;
  if(bossNotice){
    auto upper=SDL_CreateSurface(428,240,SDL_PIXELFORMAT_RGBA32);
    if(!upper)return 13;
    SDL_FillSurfaceRect(upper,nullptr,SDL_MapSurfaceRGB(upper,0,0,0));
    SDL_Rect textArea{146,221,135,13};
    SDL_FillSurfaceRect(upper,&textArea,SDL_MapSurfaceRGB(upper,197,72,65));
    screenTex=SDL_CreateTextureFromSurface(renderer,upper);
    SDL_DestroySurface(upper);
    if(!screenTex)return 14;
  }
  hud.draw(renderer,screenTex,nullptr,nullptr,scene,false);
  if(bossNotice){
    SDL_FlushRenderer(renderer);
    for(int x:{148,214,278})for(int y:{168,173,178}){
      Uint8 red=0,green=0,blue=0,alpha=0;
      if(!SDL_ReadSurfacePixel(surface,x,y,&red,&green,&blue,&alpha)||
           red!=197||green!=72||blue!=65)return 15;
    }
    SDL_DestroyTexture(screenTex);
  }
  std::cout<<argv[i]<<" "<<hud.mode<<" "<<hud.targets.size()<<"\n";
  auto file=std::filesystem::path(argv[i]).stem();
  const bool liveCoop=std::string(argv[i]).find("Multi/")!=std::string::npos;
  if(liveCoop && (file=="chat" || file=="stickers")){
    if(std::string(hud.mode)!="blasters_messages" || hud.targets.size()!=1)return 10;
    float u=0,v=0;uint32_t buttons=0;
    if(!hud.hit(229,186,u,v,buttons)||u>53||v<204||buttons)return 11;
    if(!hud.hit(262,82,u,v,buttons)||u<10||u>160||v<42||v>80||buttons)return 12;
    continue;
  }
  if(std::string(hud.mode)!="blasters_raid")return 2;
  // The host and peer have no chat control during the native abort/fade.
  const bool coop=liveCoop || std::string(argv[i]).find("N1/")!=std::string::npos &&
                  std::filesystem::path(argv[i]).stem()!="abort" &&
                  std::filesystem::path(argv[i]).stem()!="r2" &&
                  std::string(argv[i]).find("Join/drop.tsv")==std::string::npos;
  if(coop && std::none_of(hud.targets.begin(),hud.targets.end(),[](auto& a){return std::string(a.role)=="messages";}))return 7;
  if(!coop && std::any_of(hud.targets.begin(),hud.targets.end(),[](auto& a){return std::string(a.role)=="messages";}))return 8;
  for(auto &a:hud.targets){
   auto r=a.to;
   if(r.x<0||r.y<0||r.x+r.w>428||r.y+r.h>240)return 3;
   for(auto &b:hud.targets)if(&a!=&b && r.x<b.to.x+b.to.w && r.y<b.to.y+b.to.h && b.to.x<r.x+r.w && b.to.y<r.y+r.h){std::cerr<<a.role<<" overlaps "<<b.role<<"\n";return 4;}
   for(float h:{720.f,900.f,1080.f,1440.f,2160.f}){
    float u=0,v=0;uint32_t buttons=0;
    float x=std::round((r.x+r.w/2)*h/240)*240/h;
    float y=std::round((r.y+r.h/2)*h/240)*240/h;
    if(!hud.hit(x,y,u,v,buttons)||buttons!=a.button||std::abs(u-a.from.x-a.from.w/2)>1||std::abs(v-a.from.y-a.from.h/2)>1)return 5;
   }
  }
  for(const char* role:{"signal","sac","ame","attaque","technique_x","technique_y","pause_donjon","plan_donjon","relais_1"}){
   if(std::none_of(hud.targets.begin(),hud.targets.end(),[&](auto &a){return std::string(a.role)==role;})){
    std::cerr<<"missing "<<role<<"\n";return 6;
   }
  }
 }
 SDL_DestroyRenderer(renderer);SDL_DestroySurface(surface);
}

#include "frontend/fusion.h"
#include <iostream>
#include <sstream>
#include <fstream>
#include <string>
int main(int argc,char **argv){
 auto surface=SDL_CreateSurface(428,240,SDL_PIXELFORMAT_RGBA32);
 auto renderer=SDL_CreateSoftwareRenderer(surface);
 if(!renderer)return 2;
 int tested=0,bad=0;
 for(auto& d:std::filesystem::directory_iterator(argv[1])){
  if(!d.is_directory())continue;
  for(auto& file:std::filesystem::directory_iterator(d)){
   if(file.path().extension()!=".zones")continue;
   std::string mode,line;std::ifstream(file.path())>>mode;
   if(mode!="recompenses" && mode.rfind("blasters_",0)!=0)continue;
   auto path=file.path();path.replace_extension(".tsv");
   std::ifstream src(path); if(!std::getline(src,line))continue;
   composition::View scene{};
   while(std::getline(src,line)){
    std::istringstream parser(line);int screen; long frame;
    composition::Layer l{};
    if(!(parser>>screen>>frame>>std::hex>>l.hash>>std::dec>>l.width>>l.height>>l.format>>l.count>>l.x0>>l.y0>>l.x1>>l.y1>>l.alpha>>l.perspective))return 3;
    (screen?scene.bottom:scene.top).push_back(l);
   }
   frontend::Fusion ui;
   ui.draw(renderer,nullptr,nullptr,nullptr,scene,false);
   if(mode=="recompenses"){
    tested++;
    if(ui.mode!=mode || ui.targets.size()<4 || ui.targets[0].to.x!=240 || ui.targets[1].to.y!=86 || ui.targets[2].to.y!=124 || !ui.targets[3].button){std::cout<<path<<" got "<<ui.mode<<"\n";bad++;}
   }else if(std::string(ui.mode).rfind("blasters_",0)!=0)std::cout<<"Check "<<path<<" "<<mode<<" "<<ui.mode<<"\n";
  }
 }
 std::cout<<tested<<" regular reward scenes, "<<bad<<" failures\n";
 return bad||!tested;
}

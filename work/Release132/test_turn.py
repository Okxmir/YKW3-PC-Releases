from pathlib import Path
src=Path('sdl.cpp').read_text(encoding='utf8')
start=src.index('static struct CampInteraction')
end=src.index('} campInteraction;',start)+len('} campInteraction;')
Path('test_coach.cpp').write_text(r'''#include <cassert>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <vector>
struct Box{float x,y,w,h;};
struct Fusion{
 struct Target{ Box from,to;const char* role;uint32_t button;};
 const char* mode;
 std::vector<Target> targets;
};
struct Input{ uint32_t buttons;int16_t circle_x=0,circle_y=0;bool touching=false;};
constexpr int BTN_A=1,CIRCLE_MAX=156;
''' + src[start:end]+r'''
int main(){
 Fusion ui{"blasters_camp",{{{},{185,33,60,83},"coach_face",1}}};
 auto &c=campInteraction;
 auto step=[&](Input in,int frame){c.apply(in,frame);return in;};
 c.view(ui,false); assert(step({1},0).buttons==1);
 c.view(ui,true); step({0},1);
 for(int i=2;i<50;i++){auto in=step({0},i);assert(!in.buttons && !in.circle_x && !in.circle_y);}
 auto turn=step({1},50);assert(!turn.buttons && turn.circle_y>140);
 assert(step({0},51).circle_y>140);
 ui.targets[0].role="coach_go"; c.view(ui,true);
 for(int i=52;i<56;i++)assert(step({0},i).buttons==1);
 assert(!step({0},56).buttons);
 assert(step({1},57).buttons==1);
 ui.targets[0].role="coach_face"; c.view(ui,true);
 step({0},58);
 assert(step({1,90,0},59).buttons==1);
 step({0},60);step({1},61);
 ui.mode="blasters_dialogue";c.view(ui,true);
 assert(!step({0},62).buttons && !step({0},63).circle_y);
 ui.mode="blasters_camp";c.view(ui,true);
 assert(step({1},64).circle_y>140);
 for(int i=65;i<100;i++){auto in=step({0},i);assert(!in.buttons);if(i>=77)assert(!in.circle_y);}
 ui.targets.clear();c.view(ui,true);assert(step({1},101).buttons==1);
}
''',encoding='utf8')




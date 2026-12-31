#pragma once
#include <cstdint>
#include <vector>
#include <memory>
#include <filesystem>
struct SDL_GPUTexture;

namespace composition {
// The offscreen copy contains the end of buttons extending past the LCD.
inline constexpr int bleed=24;
struct Layer {
    uint64_t hash=0;
    uint32_t width=0, height=0, format=0, count=0;
    float x0=0,y0=0,x1=0,y1=0,alpha=1;
    bool perspective=false;
    bool zombieDial=false;
};
// The animated 34x26 hand shares an atlas with the rings around medals.
// Its left edge oscillates by 6 px. The first formation cell starts at 55.
inline int battle_cursor(const Layer& a) {
    if(a.hash!=0x4e9327c68a97824bULL || a.count!=6 || a.perspective ||
       a.x1-a.x0<33 || a.x1-a.x0>35 || a.y1-a.y0<25 || a.y1-a.y0>27)return -1;
    const bool left=a.x0>=39 && a.x0<=51, right=a.x0>=235 && a.x0<=247;
    if(left || right){
        // The Blaster variant has three shorter slots on the right.
        if(right && a.y0>=22 && a.y0<=24)return 1;
        if(right && a.y0>=90 && a.y0<=92)return 5;
        if(right && a.y0>=158 && a.y0<=160)return 3;
        if(a.y0>=34 && a.y0<=36)return right?1:0;
        if(a.y0>=146 && a.y0<=148)return right?3:2;
    }
    return 4;
}
// Inventory draws the scrolled strip of category tabs beyond both edges.
// A shared signature keeps the foreground scissor and hit layout in sync.
inline bool inventory_tabs(const Layer& a) {
    return a.hash==0xa7f5662d6866dc32ULL && a.y0>=23 && a.y0<=25 &&
           a.y1>=59 && a.y1<=61 && a.x0<0 && a.x1>320;
}
// The animated turquoise touch surface can slide under the LCD mask.
// Its full-size mesh and the Y action belong to the targeting mode only.
inline bool pin_board(const Layer& a) {
    return !a.perspective && a.hash==0xe0a19bcd9134d166ULL && a.count==72 &&
           a.x0<=1 && a.x1>=319 && a.y0<2 && a.y1>=239;
}
inline bool pin_key(const Layer& a) {
    // During the press animation the green inset shrinks for a
    // moment. The surrounding label remains on the touch surface.
    return !a.perspective && (a.hash==0x9b914890bc6e6271ULL || a.hash==0xe0a19bcd9134d166ULL) &&
           a.x0>=97 && a.x1<=225 && a.y0>=201 && a.x1-a.x0>=65;
}
// A double-height movie can be submitted as a single 400 x 480
// rectangle. Retain the lower half even if the second LCD is used
// for timed captions, or for nothing at all.
inline bool stacked_movie(const Layer& a) {
    return !a.perspective && a.count==6 && a.width==512 && a.height==512 && a.format==1 &&
           a.x0<1.f && a.x1>427.f && a.y0>=-.1f && a.y0<.1f && a.y1>479.8f && a.y1<480.2f;
}
// The instruction normally slides from the centre of the minigame to a
// corner across the clipped playfield. Keep it separate through the slide.
inline constexpr uint64_t purify=0x1242bd764cf6bd75ULL;
inline bool clean_label(const Layer& a){
    const float w=a.x1-a.x0,h=a.y1-a.y0;
    return a.hash==purify && a.count==6 && !a.perspective && a.y0>=0 && a.y0<20 &&
           a.y1<56 && w>60 && w<150 && h>18 && h<49 && h*58.16f<=w*21.94f;
}
inline bool clean_level(const Layer& a){
    return a.hash==purify && a.count==12 && !a.perspective &&
        a.x1-a.x0>89 && a.x1-a.x0<102 && a.y0>201 && a.y1<=239;
}
inline bool spell_label(const Layer& a) {
    if(clean_label(a))return true;
    return a.hash==0x7ebea3b3af44c633ULL && a.count==6 && !a.perspective &&
        a.x0>80 && a.y0>=0 && a.y0<20 && a.y1<56 && a.x1-a.x0>62 &&
        a.x1-a.x0<147 && a.y1-a.y0>18 && a.y1-a.y0<48;
}
inline float label_ratio(const Layer& a) { return 58.16f/(a.x1-a.x0); }
// Put the directional arrows in the unused margin of the transparent
// sheet, separate from the streets and place names. Slots follow screen
// order left/up/down/right. Source coordinates remain the touch contract.
struct Pan {int slot;float dx,dy;};
inline Pan map_pan(const Layer& a) {
    if(a.hash==0xdb1482cb57756bdaULL && a.count==18){
        if(a.x0>=20 && a.x0<=24 && a.y0>91 && a.y0<97)return {0,-22.f-a.x0,0};
        if(a.x0>=136 && a.x0<=142){
            if(a.y0>=20 && a.y0<=24)return {1,0,-22.f-a.y0};
            if(a.y0>=187 && a.y0<=191)return {2,0,242.f-a.y0};
        }
        if(a.x0>=277 && a.x0<=281 && a.y0>91 && a.y0<97)return {3,322.f-a.x0,0};
    }
    return {-1,0,0};
}
inline bool item_pointer(const Layer& a) {
    return a.hash==0x4e9327c68a97824bULL && a.count==6 && !a.perspective &&
        a.x1-a.x0>=32 && a.x1-a.x0<=36 && a.y1-a.y0>=24 && a.y1-a.y0<=28;
}
struct TextLine {float x0,y0,x1,y1;};
void glyph(float x0,float y0,float x1,float y1);
struct District {
    SDL_GPUTexture *texture=nullptr;
    int w=0,h=0;
    float dx=0,dy=0;
    bool large=false;
    float ratio=1.f;
};
struct View {
    District district{};
    std::vector<TextLine> lines;
    std::vector<Layer> top,bottom;
    uint64_t top_id=0,bottom_id=0;
    SDL_GPUTexture *foreground=nullptr;
    int fg_width=0,fg_height=0;
};
void add(bool top,const Layer &draw);
enum class Page { Other, Friends, Library, Team, Collection, Viewer, Map, WorldMap, Ready, Battle, BattleItems, SwitchHero, Charge, Aiming, Pad };
Page page();
bool active();
void enable(bool state);
void present(bool top,SDL_GPUTexture* foreground=nullptr,int w=0,int h=0,District district={});
bool keep(const Layer &draw);
// A transfer and a host swap are different events. Keep the two original
// layer lists with the LCD slots that own their pixels. The render thread
// uses just those slots, even if a newer page was built in the meantime.
using Frame=std::shared_ptr<const View>;
Frame freeze(bool top);
void show(bool top,const Frame& frame);
const View& visible();
void dump(const std::filesystem::path& path);
} // namespace composition

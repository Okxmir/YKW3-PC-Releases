#pragma once
#include "video/composition.h"
#include <SDL3/SDL.h>
#include <filesystem>
#include <vector>
#include <string>

namespace frontend {
class Fusion {
public:
    using Box=SDL_FRect;
    struct Target { Box from,to; const char *role; uint32_t button; };
    std::vector<Target> targets;
    // The guest integrates each unit of stylus travel as 100/64 pixels.
    // Quantise only once, when writing a contact to the HID service.
    static constexpr float stylus=.64f;
    static constexpr Box aiming{160.5f-214.f*stylus,96.5f-120.f*stylus,428.f*stylus,240.f*stylus};
    int battleFocus=-1, battleGoal=-1, battleReturn=-1;
    bool canAim=false;
    float aimX=214,aimY=120;
    const char* mode="demarrage";
    void draw(SDL_Renderer *renderer,SDL_Texture *upper,SDL_Texture *lower,SDL_Texture *foreground,
              const composition::View &scene,bool expanded,SDL_Texture *district=nullptr,bool padMotion=false);
    bool hit(float x,float y,float& u,float& v,uint32_t& buttons) const;
    void record(const std::filesystem::path& output) const;
    void inspect_sheet(const std::filesystem::path& path);
    void pointer(float x,float y,bool down);
private:
    SDL_Renderer *r=nullptr;
    SDL_Texture *top=nullptr,*bottom=nullptr,*fg=nullptr;
    SDL_Texture *lightmap[2]{};
    void credits(bool stacked=false,bool lowerPlane=true);
    void quad(SDL_Texture *t,Box src,Box dst,bool rotated=false,float radius=0,float opacity=1);
    void panel(Box dst,float radius=5);
    void rect(Box b,SDL_Color color,float radius=0);
    void ramp(Box b,SDL_Color a,SDL_Color z);
    void item(const char *role,Box src,Box dst,bool extracted=true,float radius=0,uint32_t button=0);
    void target(const char *role,Box src,Box dst,uint32_t button=0);
    void background();
    void curtain(float alpha);
};
} // namespace frontend

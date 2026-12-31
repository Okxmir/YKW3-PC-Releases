#pragma once
#include <SDL3/SDL.h>
#include "gift.h"
namespace gift {
inline std::atomic_uint64_t quiet{0};
void init();
void tick(bool,bool,bool,float,float,int);
void paint(SDL_Renderer*,float,float);
}


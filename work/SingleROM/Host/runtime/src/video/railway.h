#pragma once
#include "video/composition.h"
#include <cmath>

namespace composition::railway {
// The translated station names change the atlas hash. Identify the scrolling
// strip by its dimensions instead, including positions while the player pans.
inline bool strip(const Layer& a) {
    return !a.perspective && a.format==0 && a.width==256 && a.height==512 &&
           a.count==6 && std::abs(a.y0-26)<.5f && std::abs(a.y1-206)<.5f &&
           std::abs(a.x1-a.x0-440)<.5f;
}
inline bool tab(const Layer& a) {
    return !a.perspective && a.format==0 && a.width==256 && a.height==512 &&
           a.count==18 && std::abs(a.x0-296)<.5f && std::abs(a.x1-320)<.5f &&
           std::abs(a.y0-28)<.5f && std::abs(a.y1-60)<.5f;
}
}

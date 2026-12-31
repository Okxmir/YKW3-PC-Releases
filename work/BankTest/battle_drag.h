#pragma once
#include "fusion.h"
#include <algorithm>
#include <cstring>

namespace frontend {
// A mouse stroke can outlive a redraw. Keep only the capture flag, never
// pointers into the previous frame's target list.
struct BattleDrag {
    bool captured = false;

    bool hit(const Fusion& ui, bool first, float x, float y,
             float& u, float& v, uint32_t& buttons) {
        const bool direct = ui.hit(x,y,u,v,buttons);
        if (first) captured = false;
        if (!first && !captured) return direct;
        if (std::strcmp(ui.mode,"combat") && std::strcmp(ui.mode,"placement")) {
            captured = false;
            return direct;
        }
        const Fusion::Target *bench = nullptr, *grid = nullptr;
        for (const auto& t : ui.targets) {
            if (!std::strcmp(t.role,"reserve")) bench = &t;
            if (!std::strcmp(t.role,"formation")) grid = &t;
        }
        auto inside = [=](const SDL_FRect& d) {
            return x>=d.x && x<d.x+d.w && y>=d.y && y<d.y+d.h;
        };
        if (!bench || !grid || buttons || direct || first) {
            captured = bench && grid && direct && !buttons &&
                       (inside(bench->to) || (!first && inside(grid->to)));
            return direct;
        }

        // The PC layout separates the panels. Interpolate between their
        // native edges only while carrying a reserve medal across the gap.
        const float edge = grid->to.y + grid->to.h;
        if (y<edge || y>=bench->to.y || x<grid->to.x || x>=grid->to.x+grid->to.w) {
            captured = false;
            return false;
        }
        const float t = (y-edge)/(bench->to.y-edge);
        auto project = [x](const Fusion::Target& a) {
            return a.from.x + std::clamp((x-a.to.x)/a.to.w,0.f,1.f)*a.from.w;
        };
        u = (1-t)*project(*grid) + t*project(*bench);
        v = (1-t)*(grid->from.y+grid->from.h) + t*bench->from.y;
        return true;
    }
};
} // namespace frontend

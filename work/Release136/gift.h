#pragma once
#include <atomic>
#include <cstdint>
namespace gift {
inline std::atomic_int panel{0},pending{-1},answer{0};
inline std::atomic_bool installed{false};
struct Gift{uint32_t id,source,stock,quantity,limit,x,y;char name[96];};
inline Gift list[175];
}


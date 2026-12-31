#pragma once
#include "gift.h"
#include <filesystem>
namespace gift {
inline std::atomic_uint icons{0};
inline std::atomic_bool showing{false};
inline thread_local bool readingDesk=false;
inline unsigned char atlas[32*32*175*4]{};
void load_slot(const std::filesystem::path&);
void persist(const std::filesystem::path&);
}

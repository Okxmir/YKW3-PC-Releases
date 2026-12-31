#pragma once
#include "platform.h"
#include "log.h"
#include <fstream>
#include <string>

namespace platform {
// An optional local mirror for large, read-only game archives. Only checked
// at open, never in the frame loop. Keep the original file name for indexing.
inline std::ifstream open_asset(const std::filesystem::path& original,
                                std::ios::openmode mode = std::ios::binary) {
#ifdef _WIN32
    namespace fs = std::filesystem;
    const auto ext = original.extension();
    if (ext == ".fa" || ext == ".yhd" || ext == ".yhp") {
        std::ifstream index(data_dir() / "ReadCache.tsv");
        uint64_t bytes;
        int64_t source_time, mirror_time;
        std::string source, mirror;
        while (index >> bytes >> source_time >> mirror_time && index.get() == '\t' &&
               std::getline(index, source, '\t') && std::getline(index, mirror)) {
            if (source != original.lexically_normal().string()) continue;
            fs::path candidate(mirror);
            if (!candidate.is_absolute() || candidate.root_name().native().size() != 2 ||
                candidate.extension() != ext) break;
            auto valid = [bytes](const fs::path& p, int64_t expected) {
                std::error_code ec;
                if (fs::file_size(p, ec) != bytes || ec) return false;
                const auto t = fs::last_write_time(p, ec);
                // MSVC's file clock uses the NTFS epoch, in 100 ns units.
                return !ec && t.time_since_epoch().count() == expected;
            };
            if (!valid(original, source_time) || !valid(candidate, mirror_time)) break;
            std::ifstream cached(candidate, mode);
            if (cached) {
                LOG("cache: SSD %s", original.filename().string().c_str());
                return cached;
            }
            break;
        }
    }
#endif
    return std::ifstream(original, mode);
}
} // namespace platform

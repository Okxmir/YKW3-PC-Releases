#pragma once
#include <cstdint>
#include <filesystem>
#include <vector>
#include <future>
#include <memory>

namespace remaster {
std::filesystem::path directory();
bool static_image(uint64_t hash, unsigned w, unsigned h, unsigned fmt);
// Immutable until the transfer has completed. The JPEG worker owns
// padding and the edge guard. The render thread only writes to the
// mapped transfer buffer, which may be write-combined on a discrete GPU.
struct MoviePlanes {
    using Plane=std::shared_ptr<const std::vector<uint8_t>>;
    Plane upper,lower;
    unsigned split=1024;
    static constexpr unsigned pitch=2048*4, bytes=pitch*1024;
    size_t size() const { return upper?(lower?2u*bytes:bytes):0u; }
    void copy(uint8_t *dst) const;
};
struct Image {
    uint32_t w = 0, h = 0;
    std::vector<uint8_t> rgba;
    std::future<std::vector<uint8_t>> pixels;
    bool movie = false;
    bool dual_movie = false;
    bool stage_movie = false;
    MoviePlanes planes;
};
void converted(unsigned w, unsigned h, const std::vector<uint8_t>& y, const std::vector<uint8_t>& u,
               const std::vector<uint8_t>& v, const std::vector<uint8_t>& rgb);
bool texture(Image &out, uint64_t hash, unsigned w, unsigned h, unsigned fmt, const uint8_t *raw);
void stats();
} // namespace remaster

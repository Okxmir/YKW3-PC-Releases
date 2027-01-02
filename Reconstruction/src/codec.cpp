// Private decoding tools. The functions extracted from Clockwork retain its MIT license.
#include "level5.h"
#include <cstdint>
#include <cstring>
#include "decoder.inc"

#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C" __attribute__((visibility("default")))
#endif
using ArcEntry = void (*)(const char*, uint64_t, uint64_t);
API int list_archive(const uint8_t* src, size_t n, ArcEntry add) {
    auto arc = level5::read_arc0([&](uint64_t off, void* out, uint64_t len) {
        if (len>n || off>n-len) return false;
        std::memcpy(out,src+off,len);
        return true;
    },n);
    if (!arc) return -1;
    for (auto& [path,e] : arc->files) {
        if (e.size>n || e.offset>n-e.size) return -2;
        add(path.c_str(),e.offset,e.size);
    }
    return int(arc->files.size());
}
API int expand_l5(const uint8_t* src, size_t n, uint8_t* out, size_t len) {
    if (n<4 || len > 128*1024*1024u) return 0;
    uint32_t header; std::memcpy(&header,src,4);
    if ((header>>3)!=len) return 0;
    auto decompressed=level5::decompress(src,n);
    if (!decompressed || decompressed->size()!=len) return 0;
    if (len) std::memcpy(out,decompressed->data(),len);
    return 1;
}
API uint64_t gpu_hash(const uint8_t* src, size_t n) { return hash_bytes(src,n); }
API int rgba8(const uint8_t* src, size_t n, unsigned width, unsigned height, unsigned fmt, uint8_t* out) {
    if (!width || !height || width>4096 || height>4096 || ((width|height)&7) ||
        fmt>=14 || n != size_t(width)*height*pica::BITS[fmt]/8) return 0;
    pica::Texture t{};
    t.data=src; t.width=width; t.height=height; t.format=fmt;
    pica::decode_texture(t,out);
    return 1;
}

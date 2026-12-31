#include "desk.h"
// GPU renderer (SDL_GPU). See gpu.h.
//
// Surfaces: render targets live in GPU textures keyed by guest address, size and format, at
// the requested resolution scale (and 16:9 margin for top-screen targets). They hold rows in
// memory order, like the PICA's tiled buffers, so they can be sampled as textures directly
// (render-to-texture) with the same coordinate rule as uploaded textures. Clears and display
// transfers to the LCDs stay on the GPU; transfers elsewhere read the surface back to guest
// memory, and CPU-side writes to a surface's memory make it reload from guest memory.
//
// Draws: triangles arrive shaded and clip-space from the CPU; culling and the widescreen
// adjustment happen per triangle here. Each draw records its pipeline (blend/depth/stencil/
// mask state), textures and a uniform block for the uber-shader (TEV, lighting, fog, alpha
// test). A command list's draws are recorded into one command buffer when it ends.
//
// Frame interpolation (see the section below): the games draw at 30 fps; each draw is also drawn a
// second time, halfway between its place in the last frame and this one, into twin surfaces, which
// make an in-between frame shown one VBlank before the game's own (through a short queue).
#include "gpu.h"

#include "log.h"
#include "memory.h"
#include "mods.h"
#include "video/upscale.h"
#include "platform.h"
#include "video/pica.h"
#include "video/remaster.h"
#include "video/composition.h"
#include "video/zombie_night.h"
#include "video/map_atlas.h"
#include "video/railway.h"
#include "Raft.h"
#include "video/language_roles.h"
#include "frontend/settings.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <unordered_set>
#include <unordered_map>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <filesystem>
#include <map>
#include <memory>
#include <string>
#include <vector>

namespace pica::gpu {

Costs costs;

namespace {

#include "shaders.inc"
#include "quick.inc"
SDL_GPUShader *simpleFs=nullptr,*litFs=nullptr;

struct GpuVertex {
    float pos[4], color[4], tc01[4], tc2w[4], quat[4], view[4];
};

// std140 layout matching pica.frag's Frag block
struct FragUniforms {
    int32_t tev_src[6][4];
    int32_t tev_op[6][4];
    float tev_const[6][4];
    float buffer_init[4];
    int32_t misc[4];
    int32_t flags[4];
    float fog_color[4];
    int32_t tex_wrap[3][4];
    float tex_border[3][4];
    int32_t light_misc[4];
    int32_t lut_use[7][4];
    float lut_scale[7][4];
    float ambient[4];
    float light[56][4];
};
static_assert(sizeof(FragUniforms) == 1600, "must match the shader's uniform block");

struct BlitUniforms {
    float size[4];
    int32_t mode[4];
};

SDL_GPUDevice *dev = nullptr;
std::atomic<int> readbacks{0}; // GPU -> guest memory copies, for YW2_FPS
bool ok = false;
SDL_GPUShader *vs_pica, *fs_pica, *fs_pica_wdepth, *vs_full, *fs_blit; // fs_pica_wdepth: writes w-buffer depth
SDL_GPUTextureFormat depth_format;
SDL_GPUTexture *lut_tex, *dummy_tex;
SDL_GPUSampler *nearest_clamp, *linear_clamp;
SDL_GPUGraphicsPipeline *blit_pipeline, *seed_pipeline;
SDL_GPUSampleCount lcd_samples=SDL_GPU_SAMPLECOUNT_1;

// ---- surfaces ----

// Diagnostic transfer counts, enabled only by the existing FPS trace.
static const bool trackWork=std::getenv("YW2_FPS")!=nullptr;
struct Work {
    uint64_t blitPixels=0, copyBytes=0, resolvePixels=0;
    int frames=0, resolves=0, clears=0;
} saved;
struct Surface {
    uint32_t addr, width, height, format; // guest buffer: address, size, color or depth format
    bool depth;
    int scale, margin;
    uint32_t tw, th; // texture size
    SDL_GPUTexture *tex;
    bool reload; // guest memory has content the texture lacks
    bool fresh;  // just created: cleared before first use (GPU memory starts with leftovers)
    bool drawn;  // the GPU drew into it since guest memory last had its contents
    // guest memory when it and the texture last agreed (loaded, downloaded or filled): if it
    // changes, the CPU put something else there (memory is reused, e.g. for streamed map data)
    uint64_t guest_hash;
    uint64_t last_used; // use_clock when last drawn to or sampled
    // frame interpolation: the same image as drawn halfway between the last frame and this one
    // (same size and format), holding this frame's in-between image when twin_frame is the frame
    SDL_GPUTexture *twin = nullptr;
    SDL_GPUTexture *samples = nullptr, *twin_samples = nullptr;
    SDL_GPUSampleCount sample_count = SDL_GPU_SAMPLECOUNT_1;
    uint64_t twin_frame = UINT64_MAX;
    // Exact contents after a full clear, valid only until the next write.
    bool solid=false, clearTwin=false;
    SDL_FColor clearColor{};
    float clearDepth=1;
    uint8_t clearStencil=0;

    uint32_t bpp() const { return depth ? (format == 0 ? 2 : format == 3 ? 4 : 3) : fb_bpp(format); }
    uint32_t bytes() const { return width * height * bpp(); }
};
std::vector<std::unique_ptr<Surface>> surfaces;
uint64_t use_clock = 0; // top-screen frames so far, for evicting what the game stopped using

uint64_t hash_bytes(const uint8_t *p, size_t n);

uint64_t guest_hash(const Surface &s) {
    const uint8_t *g = phys(s.addr, s.bytes());
    return g ? hash_bytes(g, s.bytes()) : 0;
}

// true (and the texture is dropped) if the CPU has replaced the surface's memory since it and
// the texture last agreed; the GPU's image is then obsolete and must never be written back
bool overwritten(Surface *s) {
    if (s->depth) return false;
    if (guest_hash(*s) == s->guest_hash) return false;
    s->reload = true, s->drawn = false;
    return true;
}

uint32_t to_physical(uint32_t addr) {
    if (addr >= mem::VRAM_BASE && addr < mem::VRAM_BASE + mem::VRAM_SIZE) return addr - mem::VRAM_BASE + 0x18000000;
    if (addr >= mem::LINEAR_BASE && addr < mem::LINEAR_BASE + 0x08000000) return addr - mem::LINEAR_BASE + 0x20000000;
    return addr;
}

SDL_GPUTexture *make_texture(uint32_t w, uint32_t h, SDL_GPUTextureFormat format, SDL_GPUTextureUsageFlags usage,
                             SDL_GPUSampleCount samples=SDL_GPU_SAMPLECOUNT_1) {
    SDL_GPUTextureCreateInfo info{};
    info.type = SDL_GPU_TEXTURETYPE_2D;
    info.format = format;
    info.usage = usage;
    info.width = w, info.height = h;
    info.layer_count_or_depth = 1, info.num_levels = 1;
    info.sample_count = samples;
    SDL_GPUTexture *t = SDL_CreateGPUTexture(dev, &info);
    if (!t) fatal("GPU texture %ux%u: %s", w, h, SDL_GetError());
    return t;
}

Surface *get_surface(uint32_t addr, uint32_t w, uint32_t h, uint32_t format, bool depth) {
    int margin, scale;
    requested_enhancement(&margin, &scale);
    if (h != 400) margin = 0; // only top-screen targets widen
    for (auto &s : surfaces)
        if (s->addr == addr && s->width == w && s->height == h && s->format == format && s->depth == depth &&
            s->scale == scale && s->margin == margin) {
            s->last_used = use_clock;
            return s.get();
        }
    auto s = std::make_unique<Surface>();
    s->addr = addr, s->width = w, s->height = h, s->format = format, s->depth = depth;
    s->scale = scale, s->margin = margin;
    s->tw = w * uint32_t(scale), s->th = (h + 2 * uint32_t(margin)) * uint32_t(scale);
    if(h==400 && (w==240 || w==480))s->sample_count=lcd_samples;
    if(!depth && s->sample_count!=SDL_GPU_SAMPLECOUNT_1) {
        s->samples=make_texture(s->tw,s->th,SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                SDL_GPU_TEXTUREUSAGE_COLOR_TARGET,s->sample_count);
    }
    s->tex = depth ? make_texture(s->tw, s->th, depth_format, SDL_GPU_TEXTUREUSAGE_DEPTH_STENCIL_TARGET, s->sample_count)
                   : make_texture(s->tw, s->th, SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                  SDL_GPU_TEXTUREUSAGE_COLOR_TARGET | SDL_GPU_TEXTUREUSAGE_SAMPLER);
    s->reload = true, s->fresh = true, s->drawn = false, s->guest_hash = 0, s->last_used = use_clock;
    surfaces.push_back(std::move(s));
    return surfaces.back().get();
}

Surface *find_color_surface(uint32_t addr) {
    Surface *best = nullptr;
    for (auto &s : surfaces)
        if (!s->depth && s->addr == addr && (!best || s->width * s->height > best->width * best->height))
            best = s.get();
    return best;
}

// ---- textures, samplers, pipelines ----

struct CachedTexture {
    SDL_GPUTexture *tex;
    uint64_t hash;
    uint64_t last_used; // use_clock
    uint32_t w, h;      // the GPU texture's size: the game's, or an HD replacement's
    uint32_t changes = 0; // times its contents changed: text the game draws into it, not art
};
// Immutable HD art follows its content across guest allocations. Dynamic text
// and movies still reuse their address slot. Both share the same trim budget.
std::map<std::tuple<uint64_t, uint32_t, uint32_t, uint32_t, bool>, CachedTexture> textures;
// texture hashes already taken in this command list, by address and size: a map atlas is sampled by
// a dozen draws a frame, and hashing its half a megabyte for each was most of a draw's setup. The
// game doesn't change a texture in the middle of a list; anything that writes guest memory here
// (downloads, fills, transfers, the guest's DMA) clears it
std::unordered_map<uint64_t, uint64_t> list_hashes;
std::map<int, SDL_GPUSampler *> samplers;
std::map<std::string, SDL_GPUGraphicsPipeline *> pipelines;

uint64_t hash_content(const uint8_t *p, size_t n) {
    uint64_t h = 0xcbf29ce484222325ull;
    size_t i = 0;
    for (; i + 8 <= n; i += 8) {
        uint64_t w;
        std::memcpy(&w, p + i, 8);
        h = (h ^ w) * 0x100000001b3ull;
        h ^= h >> 29;
    }
    for (; i < n; i++) h = (h ^ p[i]) * 0x100000001b3ull;
    return h;
}

// Texture and surface lookups run on the renderer. Most source pixels are
// identical across command lists. Compare *all* bytes before reusing a hash:
// guest addresses can be recycled, including for movie frames and menu text.
uint64_t hash_bytes(const uint8_t *p, size_t n) {
    constexpr size_t budget = 8u << 20;
    if (n < 4096 || n > budget / 8) return hash_content(p, n);
    struct Entry {
        const uint8_t *address;
        size_t length;
        uint64_t start, hash;
    };
    static Entry slots[1024]{};
    static std::unique_ptr<uint8_t[]> bytes(new (std::nothrow) uint8_t[budget]);
    if (!bytes) return hash_content(p, n);
    static uint64_t cursor = 0;
    const uint64_t key = (uintptr_t(p) >> 4) * 0x9e3779b97f4a7c15ull;
    auto &entry = slots[key >> 54];
    // Absolute offsets expire as soon as the ring overlaps the first byte.
    if (entry.address == p && entry.length == n && cursor - entry.start <= budget &&
        std::memcmp(p, bytes.get() + entry.start % budget, n) == 0)
        return entry.hash;
    const auto remaining = budget - cursor % budget;
    if (remaining < n) cursor += remaining;
    auto *copy = bytes.get() + cursor % budget;
    std::memcpy(copy, p, n);
    entry = {p, n, cursor, hash_content(copy, n)};
    cursor += n;
    return entry.hash;
}

SDL_GPUSampler *sampler(bool linear, uint32_t wrap_s, uint32_t wrap_t) {
    int key = int(linear) | int(wrap_s & 7) << 1 | int(wrap_t & 7) << 4;
    auto it = samplers.find(key);
    if (it != samplers.end()) return it->second;
    auto mode = [](uint32_t w) {
        switch (w & 7) {
        case 2:
        case 6:
        case 7: return SDL_GPU_SAMPLERADDRESSMODE_REPEAT;
        case 3: return SDL_GPU_SAMPLERADDRESSMODE_MIRRORED_REPEAT;
        default: return SDL_GPU_SAMPLERADDRESSMODE_CLAMP_TO_EDGE;
        }
    };
    SDL_GPUSamplerCreateInfo info{};
    info.min_filter = info.mag_filter = linear ? SDL_GPU_FILTER_LINEAR : SDL_GPU_FILTER_NEAREST;
    info.mipmap_mode = SDL_GPU_SAMPLERMIPMAPMODE_NEAREST;
    info.address_mode_u = mode(wrap_s), info.address_mode_v = mode(wrap_t);
    info.address_mode_w = SDL_GPU_SAMPLERADDRESSMODE_CLAMP_TO_EDGE;
    SDL_GPUSampler *s = SDL_CreateGPUSampler(dev, &info);
    samplers[key] = s;
    return s;
}

struct PipelineKey {
    uint32_t blend_cfg;
    uint8_t blend, color_mask, depth_test, depth_func, depth_write, stencil, stencil_func, stencil_fail,
        stencil_zfail, stencil_zpass, stencil_read, stencil_write, has_depth, wdepth, samples, fast;
};

SDL_GPUBlendFactor blend_factor(uint32_t f) {
    static constexpr SDL_GPUBlendFactor F[16] = {
        SDL_GPU_BLENDFACTOR_ZERO,           SDL_GPU_BLENDFACTOR_ONE,
        SDL_GPU_BLENDFACTOR_SRC_COLOR,      SDL_GPU_BLENDFACTOR_ONE_MINUS_SRC_COLOR,
        SDL_GPU_BLENDFACTOR_DST_COLOR,      SDL_GPU_BLENDFACTOR_ONE_MINUS_DST_COLOR,
        SDL_GPU_BLENDFACTOR_SRC_ALPHA,      SDL_GPU_BLENDFACTOR_ONE_MINUS_SRC_ALPHA,
        SDL_GPU_BLENDFACTOR_DST_ALPHA,      SDL_GPU_BLENDFACTOR_ONE_MINUS_DST_ALPHA,
        SDL_GPU_BLENDFACTOR_CONSTANT_COLOR, SDL_GPU_BLENDFACTOR_ONE_MINUS_CONSTANT_COLOR,
        SDL_GPU_BLENDFACTOR_CONSTANT_COLOR, SDL_GPU_BLENDFACTOR_ONE_MINUS_CONSTANT_COLOR, // constant alpha
        SDL_GPU_BLENDFACTOR_SRC_ALPHA_SATURATE, SDL_GPU_BLENDFACTOR_ONE,
    };
    return F[f & 0xF];
}

SDL_GPUBlendOp blend_op(uint32_t e) {
    static constexpr SDL_GPUBlendOp E[8] = {SDL_GPU_BLENDOP_ADD, SDL_GPU_BLENDOP_SUBTRACT,
                                            SDL_GPU_BLENDOP_REVERSE_SUBTRACT, SDL_GPU_BLENDOP_MIN,
                                            SDL_GPU_BLENDOP_MAX, SDL_GPU_BLENDOP_ADD,
                                            SDL_GPU_BLENDOP_ADD, SDL_GPU_BLENDOP_ADD};
    return E[e & 7];
}

SDL_GPUCompareOp compare_op(uint32_t f) {
    static constexpr SDL_GPUCompareOp C[8] = {SDL_GPU_COMPAREOP_NEVER,         SDL_GPU_COMPAREOP_ALWAYS,
                                              SDL_GPU_COMPAREOP_EQUAL,         SDL_GPU_COMPAREOP_NOT_EQUAL,
                                              SDL_GPU_COMPAREOP_LESS,          SDL_GPU_COMPAREOP_LESS_OR_EQUAL,
                                              SDL_GPU_COMPAREOP_GREATER,       SDL_GPU_COMPAREOP_GREATER_OR_EQUAL};
    return C[f & 7];
}

SDL_GPUStencilOp stencil_op(uint32_t o) {
    static constexpr SDL_GPUStencilOp S[8] = {
        SDL_GPU_STENCILOP_KEEP,      SDL_GPU_STENCILOP_ZERO,          SDL_GPU_STENCILOP_REPLACE,
        SDL_GPU_STENCILOP_INCREMENT_AND_CLAMP, SDL_GPU_STENCILOP_DECREMENT_AND_CLAMP, SDL_GPU_STENCILOP_INVERT,
        SDL_GPU_STENCILOP_INCREMENT_AND_WRAP, SDL_GPU_STENCILOP_DECREMENT_AND_WRAP};
    return S[o & 7];
}

int64_t now_ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch())
        .count();
}

SDL_GPUGraphicsPipeline *pipeline(const PipelineKey &k) {
    std::string key(reinterpret_cast<const char *>(&k), sizeof k);
    auto it = pipelines.find(key);
    if (it != pipelines.end()) return it->second;
    int64_t t0 = now_ns();

    SDL_GPUVertexBufferDescription vb{};
    vb.slot = 0, vb.pitch = sizeof(GpuVertex), vb.input_rate = SDL_GPU_VERTEXINPUTRATE_VERTEX;
    SDL_GPUVertexAttribute attrs[6];
    for (uint32_t i = 0; i < 6; i++)
        attrs[i] = {i, 0, SDL_GPU_VERTEXELEMENTFORMAT_FLOAT4, i * 16};

    SDL_GPUColorTargetDescription color{};
    color.format = SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM;
    auto &b = color.blend_state;
    b.enable_blend = k.blend;
    b.color_blend_op = blend_op(k.blend_cfg), b.alpha_blend_op = blend_op(k.blend_cfg >> 8);
    b.src_color_blendfactor = blend_factor(k.blend_cfg >> 16), b.dst_color_blendfactor = blend_factor(k.blend_cfg >> 20);
    b.src_alpha_blendfactor = blend_factor(k.blend_cfg >> 24), b.dst_alpha_blendfactor = blend_factor(k.blend_cfg >> 28);
    b.enable_color_write_mask = true;
    b.color_write_mask = k.color_mask;

    SDL_GPUGraphicsPipelineCreateInfo info{};
    info.vertex_shader = vs_pica, info.fragment_shader = k.wdepth ? fs_pica_wdepth : fs_pica;
    if(k.fast==1)info.fragment_shader=simpleFs;
    if(k.fast==2)info.fragment_shader=litFs;
    info.vertex_input_state.vertex_buffer_descriptions = &vb;
    info.vertex_input_state.num_vertex_buffers = 1;
    info.vertex_input_state.vertex_attributes = attrs;
    info.vertex_input_state.num_vertex_attributes = 6;
    info.primitive_type = SDL_GPU_PRIMITIVETYPE_TRIANGLELIST;
    info.rasterizer_state.fill_mode = SDL_GPU_FILLMODE_FILL;
    info.rasterizer_state.cull_mode = SDL_GPU_CULLMODE_NONE; // culled per triangle on the CPU
    info.rasterizer_state.enable_depth_clip = false; // clamp, as the PICA does (planes are clip distances)
    auto &ds = info.depth_stencil_state;
    ds.enable_depth_test = k.has_depth; // depth writes need the test enabled; ALWAYS when the game's test is off
    ds.compare_op = k.depth_test ? compare_op(k.depth_func) : SDL_GPU_COMPAREOP_ALWAYS;
    ds.enable_depth_write = k.has_depth && k.depth_write;
    ds.enable_stencil_test = k.has_depth && k.stencil;
    SDL_GPUStencilOpState so{stencil_op(k.stencil_fail), stencil_op(k.stencil_zpass), stencil_op(k.stencil_zfail),
                             compare_op(k.stencil_func)};
    ds.front_stencil_state = ds.back_stencil_state = so;
    ds.compare_mask = k.stencil_read, ds.write_mask = k.stencil_write;
    info.target_info.color_target_descriptions = &color;
    info.target_info.num_color_targets = 1;
    info.multisample_state.sample_count = SDL_GPUSampleCount(k.samples);
    info.target_info.has_depth_stencil_target = k.has_depth;
    info.target_info.depth_stencil_format = depth_format;
    SDL_GPUGraphicsPipeline *p = SDL_CreateGPUGraphicsPipeline(dev, &info);
    if (!p) fatal("GPU pipeline: %s", SDL_GetError());
    pipelines[key] = p;
    costs.pipelines++, costs.pipeline_ns += now_ns() - t0;
    return p;
}

// ---- the batch ----

struct DrawRec {
    SDL_GPUGraphicsPipeline *pipeline, *selected;
    SDL_GPUGraphicsPipeline *fg_pipeline=nullptr;
    uint32_t fg_offset=UINT32_MAX;
    bool district=false,largeDistrict=false;
    float districtX=0,districtY=0,districtRatio=1;
    composition::Layer layer{};
    Surface *color, *depth;
    SDL_GPUViewport viewport;
    SDL_Rect scissor;
    uint8_t stencil_ref;
    SDL_FColor blend_const;
    SDL_GPUTexture *tex[3];
    SDL_GPUSampler *samp[3];
    FragUniforms fu;
    float depth_map[4];
    uint32_t first, count;
    // frame interpolation: the draw across frames (see match_key), its triangles before culling, and
    // where its in-between vertices are (in `vertices`, after the batch's own)
    uint64_t match = 0;
    uint32_t tris = 0, ifirst = 0;
    bool keepSamples=false;
    bool interpolated = false;
};

#include "legends.inc"

struct TextureUpload {
    SDL_GPUTexture *tex;
    std::vector<uint8_t> rgba;
    uint32_t w, h;
    remaster::MoviePlanes planes;
    std::future<std::vector<uint8_t>> pixels;
    Texture original{};
    std::vector<uint8_t> originalBytes;
    void resolve() {
        if(!pixels.valid())return;
        rgba=pixels.get();
        if(rgba.size()!=size_t(w)*h*4) {
            // Missing or damaged pack after indexing. Keep the same GPU dimensions
            // and recover the original pixels from the snapshot taken at draw time.
            original.data=originalBytes.data();
            std::vector<uint8_t> source(size_t(original.width)*original.height*4);
            decode_texture(original,source.data());
            rgba.resize(size_t(w)*h*4);
            const uint32_t k=w/original.width;
            for(uint32_t y=0;y<h;y++)for(uint32_t x=0;x<w;x++){
                std::memcpy(&rgba[(size_t(y)*w+x)*4],&source[(size_t(y/k)*original.width+x/k)*4],4);
            }
            LOG("textures: HD indisponible, retour aux pixels du jeu %ux%u",original.width,original.height);
        }
    }
};
struct SurfaceLoad {
    Surface *surface;
    std::vector<uint8_t> rgba; // native size, rows in memory order
};

std::vector<DrawRec> batch;
std::vector<GpuVertex> vertices;
std::vector<TextureUpload> texture_uploads;
std::vector<SurfaceLoad> surface_loads;
std::vector<Surface *> depth_clears; // new depth surfaces start at the far plane
bool lut_upload = false;
uint32_t lut_version_done = ~0u, fog_done[128];
std::vector<float> lut_pixels(256 * 25 * 2);

DrawRec cur;
bool cur_skip = true;
float cur_ky = 1.0f; // widescreen: clip-space y factor for triangles that keep their size
uint32_t cur_cull = 0;
uint32_t cur_tex0 = 0; // texture unit 0's address, to recognize a HUD element between frames
uint32_t cur_tris = 0; // triangles of the current draw so far, culled or not
// a viewport reaching past its target (see fit_viewport): clip-space x and y become
// a * x + b * w, so the triangles land where the game's viewport would have put them
bool cur_refit = false;
float refit_ax = 1, refit_bx = 0, refit_ay = 1, refit_by = 0;
// per triangle in `vertices`: its index among its draw's triangles before culling, which is the
// same from frame to frame while the vertex count after culling isn't (frame interpolation)
std::vector<uint32_t> tri_ids;

// decodes a guest color buffer to RGBA rows in memory order
std::vector<uint8_t> read_guest(const Surface &s) {
    std::vector<uint8_t> out(size_t(s.width) * s.height * 4, 0);
    const uint8_t *g = phys(s.addr, s.bytes());
    if (!g) return out;
    for (uint32_t y = 0; y < s.height; y++)
        for (uint32_t x = 0; x < s.width; x++) {
            Rgba c = fb_decode(s.format, g + tiled_index(x, y, s.width) * s.bpp());
            uint8_t *o = &out[(size_t(y) * s.width + x) * 4];
            o[0] = c.r, o[1] = c.g, o[2] = c.b, o[3] = c.a;
        }
    return out;
}

void prepare_surface(Surface *s) {
    if (!s->reload) return;
    s->reload = false;
    s->solid=false;
    if (s->depth) {
        depth_clears.push_back(s);
        return;
    }
    surface_loads.push_back({s, read_guest(*s)});
    s->guest_hash = guest_hash(*s);
}

// Copies a surface's image back into guest memory (downsampled to the game's size), so CPU-side
// transfers and copies out of it see what the GPU drew: e.g. 3D models the game renders
// off-screen and then copies into a texture.
void out_of_gpu_memory();

void download_surface(Surface *s) {
    if(std::getenv("YKW3_TEST_DATA")){
        static unsigned cut=0;
        if(++cut<800 || cut%60==0)
            LOG("relecture: %llu %08x %u %u %u %u",(unsigned long long)use_clock,s->addr,s->width,s->height,s->format,s->scale);
    }
    list_hashes.clear();
    readbacks++;
    int64_t t0 = now_ns();
    flush();
    uint32_t w = s->width, h = s->height;
    SDL_GPUTexture *tmp = make_texture(w, h, SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                       SDL_GPU_TEXTUREUSAGE_SAMPLER | SDL_GPU_TEXTUREUSAGE_COLOR_TARGET);
    SDL_GPUCommandBuffer *cmd = SDL_AcquireGPUCommandBuffer(dev);
    SDL_GPUBlitInfo blit{};
    blit.source.texture = s->tex;
    blit.source.y = uint32_t(s->margin * s->scale);
    blit.source.w = s->tw, blit.source.h = h * uint32_t(s->scale);
    blit.destination.texture = tmp;
    blit.destination.w = w, blit.destination.h = h;
    blit.load_op = SDL_GPU_LOADOP_DONT_CARE;
    blit.filter = SDL_GPU_FILTER_LINEAR;
    SDL_BlitGPUTexture(cmd, &blit);
    SDL_GPUTransferBufferCreateInfo tbi{SDL_GPU_TRANSFERBUFFERUSAGE_DOWNLOAD, w * h * 4, 0};
    SDL_GPUTransferBuffer *tb = SDL_CreateGPUTransferBuffer(dev, &tbi);
    if (!tb) out_of_gpu_memory(), tb = SDL_CreateGPUTransferBuffer(dev, &tbi);
    if (!tb) {
        SDL_CancelGPUCommandBuffer(cmd);
        SDL_ReleaseGPUTexture(dev, tmp);
        return;
    }
    SDL_GPUCopyPass *copy = SDL_BeginGPUCopyPass(cmd);
    SDL_GPUTextureRegion src{};
    src.texture = tmp, src.w = w, src.h = h, src.d = 1;
    SDL_GPUTextureTransferInfo dst{tb, 0, w, h};
    SDL_DownloadFromGPUTexture(copy, &src, &dst);
    SDL_EndGPUCopyPass(copy);
    SDL_GPUFence *fence = SDL_SubmitGPUCommandBufferAndAcquireFence(cmd);
    SDL_WaitForGPUFences(dev, true, &fence, 1);
    SDL_ReleaseGPUFence(dev, fence);
    const auto *rgba = static_cast<const uint8_t *>(SDL_MapGPUTransferBuffer(dev, tb, false));
    if (rgba) {
        if (uint8_t *guest = phys(s->addr, s->bytes())) {
            uint32_t bpp = s->bpp();
            for (uint32_t y = 0; y < h; y++)
                for (uint32_t x = 0; x < w; x++) {
                    const uint8_t *p = rgba + (size_t(y) * w + x) * 4;
                    fb_encode(s->format, {p[0], p[1], p[2], p[3]}, guest + tiled_index(x, y, w) * bpp);
                }
        }
        SDL_UnmapGPUTransferBuffer(dev, tb);
    }
    SDL_ReleaseGPUTransferBuffer(dev, tb);
    SDL_ReleaseGPUTexture(dev, tmp);
    s->drawn = false;
    s->guest_hash = guest_hash(*s);
    costs.downloads++, costs.download_ns += now_ns() - t0;
}

// ---- HD textures ----
//
// A texture is known by a hash of its bytes in guest memory (hash_bytes), whatever its address. F10
// dumps each new one the game uses as dump/textures/<game>/<hash>_<w>x<h>_f<format>.png, upright;
// a PNG in an enabled mod's textures/ folder whose name starts with that hash is drawn in its place,
// at its own size (any size: texture coordinates are relative)

struct HdImage {
    uint32_t w = 0, h = 0;
    std::vector<uint8_t> rgba; // rows bottom-up, as decode_texture writes them; empty: couldn't load
};
std::unordered_map<uint64_t, std::string> hd_files; // hash -> PNG, later mods winning
std::unordered_map<uint64_t, HdImage> hd_loaded;
bool hd_indexed = false;
std::atomic<bool> dumping{std::getenv("YW2_DUMP_HD") != nullptr}; // or from the start (testing)
std::unordered_set<uint64_t> dumped;

void index_hd_textures() {
    hd_indexed = true;
    namespace fs = std::filesystem;
    std::error_code ec;
    // AI-upscaled textures first, so that a pack's own wins
    std::vector<fs::path> folders;
    if (upscale::on()) folders.push_back(upscale::cache_folder());
    for (const fs::path &folder : mods::texture_folders()) folders.push_back(folder);
    for (const fs::path &folder : folders)
        for (auto it = fs::recursive_directory_iterator(folder, ec); it != fs::recursive_directory_iterator();
             it.increment(ec)) {
            std::string name = it->path().filename().string();
            if (name.size() < 20 || it->path().extension() != ".png") continue;
            char *end = nullptr;
            const auto prefix = name.substr(0, 16);
            uint64_t h = std::strtoull(prefix.c_str(), &end, 16);
            if (end && *end == 0) hd_files[h] = it->path().string();
        }
    if (!hd_files.empty()) LOG("textures: %zu HD texture%s", hd_files.size(), hd_files.size() == 1 ? "" : "s");
}

// the HD image for a texture's hash, loaded once; null: none
const HdImage *hd_texture(uint64_t h) {
    if (!hd_indexed) index_hd_textures();
    auto f = hd_files.find(h);
    if (f == hd_files.end()) return nullptr;
    auto [it, fresh] = hd_loaded.try_emplace(h);
    HdImage &img = it->second;
    if (fresh) {
        SDL_Surface *s = SDL_LoadPNG(f->second.c_str());
        SDL_Surface *c = s ? SDL_ConvertSurface(s, SDL_PIXELFORMAT_RGBA32) : nullptr;
        if (c) {
            img.w = uint32_t(c->w), img.h = uint32_t(c->h);
            if(std::getenv("YKW3_TEST_DATA"))
                LOG("complement: %016llx %ux%u",(unsigned long long)h,img.w,img.h);
            img.rgba.resize(size_t(img.w) * img.h * 4);
            for (uint32_t y = 0; y < img.h; y++) // PNG rows run top-down
                std::memcpy(&img.rgba[size_t(y) * img.w * 4],
                            static_cast<const uint8_t *>(c->pixels) + size_t(img.h - 1 - y) * size_t(c->pitch), img.w * 4);
        } else {
            LOG("textures: couldn't load %s: %s", f->second.c_str(), SDL_GetError());
        }
        if (c) SDL_DestroySurface(c);
        if (s) SDL_DestroySurface(s);
    }
    return img.rgba.empty() ? nullptr : &img;
}

void dump_hd(const Texture &t, uint64_t h, const std::vector<uint8_t> &rgba) {
    if (!dumping.load(std::memory_order_relaxed) || !dumped.insert(h).second) return;
    namespace fs = std::filesystem;
    fs::path dir = platform::data_dir() / "dump" / "textures" / (mods::game().empty() ? "game" : mods::game());
    std::error_code ec;
    fs::create_directories(dir, ec);
    char name[64];
    std::snprintf(name, sizeof name, "%016llx_%ux%u_f%u.png", (unsigned long long)h, t.width, t.height, t.format);
    if (fs::exists(dir / name, ec)) return;
    std::vector<uint8_t> upright(rgba.size());
    size_t row = size_t(t.width) * 4;
    for (uint32_t y = 0; y < t.height; y++) std::memcpy(&upright[y * row], &rgba[(t.height - 1 - y) * row], row);
    SDL_Surface *s = SDL_CreateSurfaceFrom(int(t.width), int(t.height), SDL_PIXELFORMAT_RGBA32, upright.data(), int(row));
    if (s) SDL_SavePNG(s, (dir / name).string().c_str()), SDL_DestroySurface(s);
}

composition::Layer current_layer;
SDL_GPUTexture *texture_for(const Texture &t, int unit, bool& enhancedSample) {
    enhancedSample=false;
    // render-to-texture: sample the GPU copy, unless the memory has since been given new
    // contents (then it is an ordinary texture, decoded below)
    Surface *s = find_color_surface(t.addr);
    if (s && s->width == t.width && s->height == t.height && !s->reload && !overwritten(s)) {
        s->last_used = use_clock;
        return s->tex;
    }
    before_cpu_read(t.addr, t.bytes); // a texture inside a GPU-drawn buffer (not at its start)
    auto [known, fresh] = list_hashes.try_emplace((uint64_t(t.addr) << 32) ^ t.bytes);
    if (fresh) known->second = hash_bytes(t.data, t.bytes);
    uint64_t h = known->second;
    if (unit==0 || !current_layer.hash) {
        current_layer.hash=edition::role(h);current_layer.width=t.width;current_layer.height=t.height;current_layer.format=t.format;
    }
    const bool immutable = remaster::static_image(h, t.width, t.height, t.format);
    auto key = std::make_tuple(immutable ? h : uint64_t(t.addr), t.width, t.height, t.format, immutable);
    auto it = textures.find(key);
    if (it != textures.end() && it->second.hash == h) {
        enhancedSample=it->second.w>t.width || it->second.h>t.height;
        it->second.last_used = use_clock;
        return it->second.tex;
    }
    int64_t t0 = now_ns();
    if (std::getenv("YKW3_TEXTURE_TRACE")) {
        static FILE *audit=[](){
            FILE* f=std::fopen((platform::data_dir()/"textures.log").string().c_str(),"w");
            // A live CSV flush per video texture stalls the guest thread on
            // mechanical disks. The controller flushes all files at exit.
            if(f && std::getenv("YKW3_TEST_DATA") && std::getenv("YW2_CONTROL")){
                static char cache[512*1024];
                std::setvbuf(f,cache,_IOFBF,sizeof cache);
            }
            return f;
        }();
        if (audit) {
            std::fprintf(audit,"%llu %08x %016llx %u %u %u %u\n",(unsigned long long)use_clock,t.addr,
                         (unsigned long long)h,t.width,t.height,t.format,unsigned(t.mag_linear));
            if(!std::getenv("YW2_CONTROL"))std::fflush(audit);
        }
    }
    const HdImage *hd = hd_texture(h);
    remaster::Image enhanced;
    enhanced.stage_movie=true;
    const bool packed=!hd && remaster::texture(enhanced,h,t.width,t.height,t.format,t.data);
    uint32_t w = hd ? hd->w : packed ? enhanced.w : t.width;
    uint32_t th= hd ? hd->h : packed ? enhanced.h : t.height;
    enhancedSample=w>t.width || th>t.height;
    uint32_t changes = it != textures.end() && it->second.hash != 0 ? it->second.changes + 1 : 0;
    if (it != textures.end() && (it->second.w != w || it->second.h != th)) { // an HD texture came or went
        SDL_ReleaseGPUTexture(dev, it->second.tex);
        textures.erase(it);
        it = textures.end();
    }
    if (it == textures.end())
        it = textures.emplace(key, CachedTexture{make_texture(w, th, SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                                              SDL_GPU_TEXTUREUSAGE_SAMPLER),
                                                 h, use_clock, w, th})
                 .first;
    it->second.last_used = use_clock;
    it->second.hash = h;
    it->second.changes = std::max(it->second.changes, changes);
    TextureUpload u{it->second.tex, {}, w, th};
    if (hd) {
        u.rgba = hd->rgba;
    } else if (packed) {
        u.rgba = std::move(enhanced.rgba);
        if(enhanced.movie)u.planes=std::move(enhanced.planes);
        if(enhanced.pixels.valid()){
            u.pixels=std::move(enhanced.pixels);
            u.original=t;
            u.original.data=nullptr;
            u.originalBytes.assign(t.data,t.data+t.bytes);
        }
        if(h==viewer_art::page && w==1024 && th==2048){
            u.resolve();
            static viewer_art::Sheet sheet;
            sheet.apply(u.rgba);
        }else if(h==viewer_art::Services::page && w==1024 && th==1024){
            u.resolve();
            static viewer_art::Services services;
            services.apply(u.rgba);
        }
    } else {
        u.rgba.resize(size_t(t.width) * t.height * 4);
        decode_texture(t, u.rgba.data());
        // A 512x512 RGB8 asset can also be a static image. F10 keeps
        // the first few samples at a changing address, including those
        // formats. Avoid flooding a profile with every movie frame.
        if (t.format!=1 || t.width!=512 || (t.height!=512 && t.height!=256) ||
            it->second.changes<4 || std::getenv("YKW3_DUMP_MOVIES"))
            dump_hd(t,h,u.rgba);
        // not one the game keeps rewriting (its text): each version would be upscaled for nothing
        if (it->second.changes < 3) upscale::request(h, t.width, t.height, u.rgba.data());
    }
    texture_uploads.push_back(std::move(u));
    costs.textures++, costs.texture_ns += now_ns() - t0;
    return it->second.tex;
}

void update_luts(bool lighting, bool fog) {
    bool lights_changed = lighting && lut_version_done != lighting_lut_version;
    bool fog_changed = fog && std::memcmp(fog_done, fog_lut, sizeof fog_done) != 0;
    if (!lights_changed && !fog_changed) return;
    if (!batch.empty()) flush(); // earlier draws keep the old tables
    for (int t = 0; t < 24; t++)
        for (int i = 0; i < 256; i++) {
            uint32_t e = lighting_lut[t][i];
            float diff = float((e >> 12) & 0x7FF) / 2047.0f;
            lut_pixels[(t * 256 + i) * 2] = float(e & 0xFFF) / 4095.0f;
            lut_pixels[(t * 256 + i) * 2 + 1] = (e >> 23) & 1 ? -diff : diff;
        }
    for (int i = 0; i < 128; i++) {
        uint32_t e = fog_lut[i];
        lut_pixels[(24 * 256 + i) * 2] = float((e >> 13) & 0x7FF) / 2047.0f;
        lut_pixels[(24 * 256 + i) * 2 + 1] = float(int32_t(e << 19) >> 19) / 2047.0f;
    }
    lut_version_done = lighting_lut_version;
    std::memcpy(fog_done, fog_lut, sizeof fog_done);
    lut_upload = true;
}

float f16(uint32_t v) {
    if ((v & 0x7FFF) == 0) return 0.0f;
    uint32_t bits = ((v & 0x8000) << 16) | ((((v >> 10) & 0x1F) + 127 - 15) << 23) | ((v & 0x3FF) << 13);
    float f;
    std::memcpy(&f, &bits, 4);
    return f;
}
float f20(uint32_t v) {
    if ((v & 0x7FFFF) == 0) return 0.0f;
    uint32_t bits = ((v & 0x80000) << 12) | ((((v >> 12) & 0x7F) + 127 - 63) << 23) | ((v & 0xFFF) << 11);
    float f;
    std::memcpy(&f, &bits, 4);
    return f;
}

void fill_lighting(FragUniforms &u) {
    uint32_t c0 = regs[LIGHTING_CONFIG0], c1 = regs[LIGHTING_CONFIG1];
    uint32_t config = (c0 >> 4) & 0xF;
    int count = int(regs[LIGHTING_NUM_LIGHTS] & 7) + 1;
    u.light_misc[0] = count, u.light_misc[1] = int32_t(c0), u.light_misc[2] = int32_t(c1), u.light_misc[3] = int32_t(config);
    auto color = [](uint32_t c, float *o) {
        o[0] = float((c >> 20) & 0x3FF) / 255.0f, o[1] = float((c >> 10) & 0x3FF) / 255.0f;
        o[2] = float(c & 0x3FF) / 255.0f, o[3] = 1.0f;
    };
    color(regs[LIGHTING_AMBIENT], u.ambient);
    auto supported = [config](int sampler) {
        switch (sampler) {
        case 0: return config != 1;
        case 1: return config != 0 && config != 1 && config != 5;
        case 8: return config != 2 && config != 3;
        case 3: return config != 0 && config != 2 && config != 4;
        case 6: return config != 3;
        default: return config == 4 || config == 5 || config == 8;
        }
    };
    static constexpr float SCALES[8] = {1, 2, 4, 8, 0, 0, 0.25f, 0.5f};
    // d0, d1, sp, fr, rr, rg, rb: register shift, config1 disable bit, sampler id
    static constexpr int SHIFT[7] = {0, 4, 8, 12, 24, 20, 16}, DISABLE[7] = {16, 17, -1, 19, 20, 21, 22},
                         SAMPLER[7] = {0, 1, 8, 3, 6, 5, 4};
    uint32_t abs = regs[LIGHTING_LUT_ABS], input = regs[LIGHTING_LUT_INPUT], scale = regs[LIGHTING_LUT_SCALE];
    for (int i = 0; i < 7; i++) {
        bool on = (DISABLE[i] < 0 || !((c1 >> DISABLE[i]) & 1)) && supported(SAMPLER[i]);
        u.lut_use[i][0] = on, u.lut_use[i][1] = !((abs >> (SHIFT[i] + 1)) & 1);
        u.lut_use[i][2] = int32_t((input >> SHIFT[i]) & 7);
        u.lut_scale[i][0] = SCALES[(scale >> SHIFT[i]) & 7];
    }
    uint32_t perm = regs[LIGHTING_PERMUTATION];
    for (int i = 0; i < count; i++) {
        int num = int((perm >> (4 * i)) & 7);
        const uint32_t *r = &regs[LIGHT0 + 0x10 * num];
        float(*l)[4] = &u.light[i * 7];
        color(r[0], l[0]), color(r[1], l[1]), color(r[2], l[2]), color(r[3], l[3]);
        l[4][0] = f16(r[4] & 0xFFFF), l[4][1] = f16(r[4] >> 16), l[4][2] = f16(r[5] & 0xFFFF);
        l[4][3] = float(r[9] & 1);
        auto s13 = [](uint32_t v) { return float(int32_t(v << 19) >> 19) / 2047.0f; };
        l[5][0] = s13(r[6] & 0x1FFF), l[5][1] = s13((r[6] >> 16) & 0x1FFF), l[5][2] = s13(r[7] & 0x1FFF);
        l[5][3] = float((r[9] >> 1) & 1);
        l[6][0] = f20(r[10] & 0xFFFFF), l[6][1] = f20(r[11] & 0xFFFFF), l[6][2] = float(num);
        l[6][3] = float((r[9] >> 2) & 3);
    }
}

std::atomic<int> pass_count{0}, flush_count{0}; // for YW2_FPS: render passes and batches sent

// Color surfaces keep a single-sample, readable texture. The top LCD also
// keeps its subpixel coverage across PICA passes. Sampling, history effects,
// screenshots and the final scanout still read the resolved texture.
void render_target(SDL_GPUColorTargetInfo& ct,Surface& s,bool mid,bool keepSamples=false){
    SDL_GPUTexture *output=mid?s.twin:s.tex;
    SDL_GPUTexture *coverage=mid?s.twin_samples:s.samples;
    ct.texture=coverage?coverage:output;
    if(coverage && keepSamples){
        ct.resolve_texture=nullptr;
        ct.store_op=SDL_GPU_STOREOP_STORE;
        if(trackWork){saved.resolvePixels+=uint64_t(s.tw)*s.th;++saved.resolves;}
        return;
    }
    ct.resolve_texture=coverage?output:nullptr;
    ct.store_op=coverage?SDL_GPU_STOREOP_RESOLVE_AND_STORE:SDL_GPU_STOREOP_STORE;
}

// A CPU write only updates the readable texture. Replicate it into the
// sample planes before they become a target again. No filtering, alpha
// conversion, or extra render-to-RAM round trip.
void seed_samples(SDL_GPUCommandBuffer* cmd,Surface& s){
    if (!s.samples) return;
    SDL_GPUColorTargetInfo ct{};
    ct.texture=s.samples;
    ct.load_op=SDL_GPU_LOADOP_DONT_CARE;
    ct.store_op=SDL_GPU_STOREOP_STORE;
    auto* pass=SDL_BeginGPURenderPass(cmd,&ct,1,nullptr);
    SDL_BindGPUGraphicsPipeline(pass,seed_pipeline);
    SDL_GPUTextureSamplerBinding b{s.tex,nearest_clamp};
    SDL_BindGPUFragmentSamplers(pass,0,&b,1);
    BlitUniforms u{};
    u.mode[3]=1;
    SDL_PushGPUFragmentUniformData(cmd,0,&u,sizeof u);
    SDL_DrawGPUPrimitives(pass,3,1,0,0);
    SDL_EndGPURenderPass(pass);
}

void begin_render_pass(SDL_GPUCommandBuffer *cmd, SDL_GPURenderPass *&pass, Surface *&bound_color,
                       Surface *&bound_depth, Surface *color, Surface *depth, bool keepSamples) {
    if (pass && bound_color == color && bound_depth == depth) return;
    if (pass) SDL_EndGPURenderPass(pass);
    SDL_GPUColorTargetInfo ct{};
    render_target(ct,*color,false,keepSamples);
    ct.load_op = SDL_GPU_LOADOP_LOAD;
    SDL_GPUDepthStencilTargetInfo dt{};
    if (depth) {
        dt.texture = depth->tex;
        dt.load_op = dt.stencil_load_op = SDL_GPU_LOADOP_LOAD;
        dt.store_op = dt.stencil_store_op = SDL_GPU_STOREOP_STORE;
    }
    pass = SDL_BeginGPURenderPass(cmd, &ct, 1, depth ? &dt : nullptr);
    bound_color = color, bound_depth = depth;
    pass_count++;
}

// Frees textures the game hasn't used for `idle` frames, and render targets whose content is in
// guest memory (not drawn since). Streaming new areas keeps putting textures at new addresses,
// so without this GPU memory fills up and allocations start failing. Only called between
// batches, when nothing queued refers to them.
void trim_caches(uint64_t idle) {
    for (auto it = textures.begin(); it != textures.end();) {
        if (use_clock - it->second.last_used > idle) {
            SDL_ReleaseGPUTexture(dev, it->second.tex);
            it = textures.erase(it);
        } else {
            ++it;
        }
    }
    std::erase_if(surfaces, [&](const std::unique_ptr<Surface> &s) {
        if (use_clock - s->last_used <= idle || s->drawn) return false;
        SDL_ReleaseGPUTexture(dev, s->tex);
        if (s->twin) SDL_ReleaseGPUTexture(dev, s->twin);
        if (s->samples) SDL_ReleaseGPUTexture(dev, s->samples);
        if (s->twin_samples) SDL_ReleaseGPUTexture(dev, s->twin_samples);
        return true;
    });
}

// GPU memory ran out: frees everything not used this frame, and says so once
void out_of_gpu_memory() {
    static bool warned = false;
    if (!warned) LOG("gpu: out of GPU memory; freeing cached textures");
    warned = true;
    trim_caches(0);
}

// The batches' staging and vertex buffers, kept from one batch to the next and made larger when one
// needs it. SDL gives each use fresh memory underneath while the GPU still reads the last (cycling),
// from a pool it reuses; new buffers for every batch cost more than filling and drawing them.
// A big map or a movie should not permanently resize every in-flight tiny
// upload (SDL cycles the entire buffer, once for each busy command list).
struct Stage { SDL_GPUTransferBuffer *tb=nullptr; uint64_t last=0; };
Stage stages[16]{};
struct VboSlot { SDL_GPUBuffer *gpu=nullptr; uint64_t last=0; };
VboSlot vbos[16]{};
uint32_t vertex_buffer_size = 0;
uint32_t biggest_stage=0;

uint32_t room_for(size_t bytes) {
    uint32_t size = 1u << 20;
    while (size < bytes && size < (1u << 31)) size <<= 1;
    return size;
}

SDL_GPUTransferBuffer *staging_for(size_t bytes) {
    uint32_t capacity=65536, index=0;
    while(capacity<bytes && index<15) {capacity<<=1;++index;}
    if(capacity<bytes) return nullptr;
    auto &s=stages[index];
    s.last=use_clock;
    if(!s.tb) {
        SDL_GPUTransferBufferCreateInfo info{SDL_GPU_TRANSFERBUFFERUSAGE_UPLOAD,capacity,0};
        s.tb=SDL_CreateGPUTransferBuffer(dev,&info);
        biggest_stage=std::max(biggest_stage,capacity);
    }
    return s.tb;
}

SDL_GPUBuffer *vertices_for(size_t bytes) {
    uint32_t capacity=65536,index=0;
    while(capacity<bytes && index<15) {capacity<<=1;++index;}
    if(capacity<bytes)return nullptr;
    auto& slot=vbos[index];
    slot.last=use_clock;
    if(!slot.gpu) {
        SDL_GPUBufferCreateInfo info{SDL_GPU_BUFFERUSAGE_VERTEX,capacity,0};
        slot.gpu=SDL_CreateGPUBuffer(dev,&info);
        if(slot.gpu)vertex_buffer_size=std::max(vertex_buffer_size,capacity);
    }
    return slot.gpu;
}

// copies pending texture, LUT, surface and vertex data to the GPU (one copy pass)
void upload_pending(SDL_GPUCommandBuffer *cmd, SDL_GPUBuffer **vbuf) {
    size_t total = 0;
    for (auto &u : texture_uploads) {
        u.resolve();
        total += u.planes.upper?u.planes.size():u.rgba.size();
    }
    for (auto &l : surface_loads) total += l.rgba.size();
    // R32G32_FLOAT requires 8-byte aligned bufferOffset in Vulkan
    if (lut_upload) total = ((total + 7) & ~size_t(7)) + lut_pixels.size() * sizeof(float);
    size_t vbytes = vertices.size() * sizeof(GpuVertex);
    total += vbytes;
    if (!total) return;
    SDL_GPUTransferBuffer *tb = staging_for(total);
    if (!tb) out_of_gpu_memory(), tb = staging_for(total);
    auto *map = tb ? static_cast<uint8_t *>(SDL_MapGPUTransferBuffer(dev, tb, true)) : nullptr;
    if (!map) { // drop this batch's uploads; textures are uploaded again when next used
        for (auto &u : texture_uploads)
            for (auto &[key, c] : textures)
                if (c.tex == u.tex) c.hash = 0;
        for (auto &l : surface_loads) l.surface->reload = true;
        texture_uploads.clear(), surface_loads.clear();
        return;
    }
    size_t at = 0;
    struct Item {
        size_t offset;
        SDL_GPUTexture *tex;
        uint32_t w, h;
    };
    std::vector<Item> items;
    std::vector<SDL_GPUTexture *> loaded; // native-size staging textures for surface loads
    for (auto &u : texture_uploads) {
        if(u.planes.upper)u.planes.copy(map+at);
        else std::memcpy(map+at,u.rgba.data(),u.rgba.size());
        items.push_back({at, u.tex, u.w, u.h});
        at += u.planes.upper?u.planes.size():u.rgba.size();
    }
    for (auto &l : surface_loads) {
        std::memcpy(map + at, l.rgba.data(), l.rgba.size());
        SDL_GPUTexture *staging = make_texture(l.surface->width, l.surface->height, SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                               SDL_GPU_TEXTUREUSAGE_SAMPLER);
        loaded.push_back(staging);
        items.push_back({at, staging, l.surface->width, l.surface->height});
        at += l.rgba.size();
    }
    if (lut_upload) at = (at + 7) & ~size_t(7);
    size_t lut_at = at;
    if (lut_upload) {
        std::memcpy(map + at, lut_pixels.data(), lut_pixels.size() * sizeof(float));
        at += lut_pixels.size() * sizeof(float);
    }
    size_t vert_at = at;
    if (vbytes) std::memcpy(map + at, vertices.data(), vbytes);
    SDL_UnmapGPUTransferBuffer(dev, tb);

    SDL_GPUCopyPass *copy = SDL_BeginGPUCopyPass(cmd);
    for (auto &it : items) {
        SDL_GPUTextureTransferInfo src{tb, uint32_t(it.offset), it.w, it.h};
        SDL_GPUTextureRegion dst{};
        dst.texture = it.tex, dst.w = it.w, dst.h = it.h, dst.d = 1;
        SDL_UploadToGPUTexture(copy, &src, &dst, false);
    }
    if (lut_upload) {
        SDL_GPUTextureTransferInfo src{tb, uint32_t(lut_at), 256, 25};
        SDL_GPUTextureRegion dst{};
        dst.texture = lut_tex, dst.w = 256, dst.h = 25, dst.d = 1;
        SDL_UploadToGPUTexture(copy, &src, &dst, false);
    }
    if (vbytes) {
        *vbuf = vertices_for(vbytes);
        if (!*vbuf) out_of_gpu_memory(), *vbuf = vertices_for(vbytes);
        if (*vbuf) { // otherwise this batch isn't drawn
            SDL_GPUTransferBufferLocation src{tb, uint32_t(vert_at)};
            SDL_GPUBufferRegion dst{*vbuf, 0, uint32_t(vbytes)};
            SDL_UploadToGPUBuffer(copy, &src, &dst, true);
        }
    }
    SDL_EndGPUCopyPass(copy);

    // surface loads: scale the guest image into the (possibly larger, wider) surface
    for (size_t i = 0; i < surface_loads.size(); i++) {
        Surface *s = surface_loads[i].surface;
        SDL_GPUBlitInfo blit{};
        blit.source.texture = loaded[i];
        blit.source.w = s->width, blit.source.h = s->height;
        blit.destination.texture = s->tex;
        blit.destination.x = 0, blit.destination.y = uint32_t(s->margin * s->scale);
        blit.destination.w = s->tw, blit.destination.h = s->height * uint32_t(s->scale);
        blit.load_op = SDL_GPU_LOADOP_LOAD;
        blit.filter = SDL_GPU_FILTER_LINEAR;
        SDL_BlitGPUTexture(cmd, &blit);
        seed_samples(cmd,*s);
        SDL_ReleaseGPUTexture(dev, loaded[i]);
    }
    texture_uploads.clear();
    surface_loads.clear();
    lut_upload = false;
}

void clear_fresh(SDL_GPUCommandBuffer *cmd) {
    for (auto &sp : surfaces) {
        Surface *s = sp.get();
        if (!s->fresh) continue;
        s->fresh = false;
        if (s->depth) continue; // cleared below
        SDL_GPUColorTargetInfo ct{};
        render_target(ct,*s,false);
        ct.clear_color = {0, 0, 0, 0};
        ct.load_op = SDL_GPU_LOADOP_CLEAR;
        SDL_EndGPURenderPass(SDL_BeginGPURenderPass(cmd, &ct, 1, nullptr));
    }
}

void clear_new_depth(SDL_GPUCommandBuffer *cmd) {
    for (Surface *s : depth_clears) {
        s->solid=true;s->clearDepth=1;s->clearStencil=0;
        SDL_GPUDepthStencilTargetInfo dt{};
        dt.texture = s->tex;
        dt.clear_depth = 1.0f, dt.clear_stencil = 0;
        dt.load_op = dt.stencil_load_op = SDL_GPU_LOADOP_CLEAR;
        dt.store_op = dt.stencil_store_op = SDL_GPU_STOREOP_STORE;
        SDL_EndGPURenderPass(SDL_BeginGPURenderPass(cmd, nullptr, 0, &dt));
    }
    depth_clears.clear();
}

SDL_GPUShader *make_shader(const unsigned char *code, size_t size, SDL_GPUShaderStage stage, uint32_t samplers_n,
                           uint32_t uniforms) {
    SDL_GPUShaderCreateInfo info{};
    info.code = code, info.code_size = size;
    info.entrypoint = "main";
    info.format = SDL_GPU_SHADERFORMAT_SPIRV;
    info.stage = stage;
    info.num_samplers = samplers_n;
    info.num_uniform_buffers = uniforms;
    SDL_GPUShader *s = SDL_CreateGPUShader(dev, &info);
    if (!s) LOG("gpu: shader: %s", SDL_GetError());
    return s;
}

// ---- LCD frames ----

// Each LCD framebuffer's GPU images, round robin
struct LcdFrames {
    // When interpolation is active, the queue owns the latest LCD image.
    // The fallback reader can use it directly until that slot is reused.
    SDL_GPUTexture *queued=nullptr;
    SDL_GPUTexture *current()const{return queued?queued:tex[latest];}
    SDL_GPUTexture *tex[3] = {};
    composition::Frame scene[3];
    int w = 0, h = 0, next = 0, latest = -1;
};
std::map<uint32_t, LcdFrames> lcd; // by guest virtual address of the LCD framebuffer
SDL_Mutex *lcd_lock;
// LCD/top-queue textures waiting to be released on the render thread once no longer displayed
std::vector<SDL_GPUTexture *> retired_lcd;
// CPU writes from other threads (e.g. y2r:u) queued safely and applied on the GX thread
std::vector<std::pair<uint32_t, uint32_t>> pending_invalidations;

void apply_pending_invalidations() {
    std::vector<std::pair<uint32_t, uint32_t>> pending;
    SDL_LockMutex(lcd_lock);
    pending.swap(pending_invalidations);
    SDL_UnlockMutex(lcd_lock);
    if (pending.empty()) return;
    list_hashes.clear();
    for (auto [addr, size] : pending) {
        uint32_t p = to_physical(addr);
        for (auto &s : surfaces)
            if (p < s->addr + s->bytes() && s->addr < p + size) s->reload = true, s->drawn = false;
    }
}

// ---- frame interpolation ----
//
// The games run at 30 fps: a new frame every second VBlank. Between two of them, an in-between
// frame is drawn and shown at the VBlank in between, so motion runs at 60. The game itself is
// unchanged; its frames are shown one VBlank later than they would be.
//
// Triangles reach the renderer in clip space (shaded on the CPU), so putting a vertex halfway
// between where it was last frame and where it is now is the same as drawing it with matrices
// halfway between (clip = M v is linear in M): the camera and every model move smoothly, skinned
// ones too. A draw is matched to last frame's by what it draws (match_key), and each triangle by
// its index before culling. What has no match (new this frame, text that changed) is drawn where
// it is now; a draw that jumped across the screen (a camera cut) too.
//
// The in-between frame is drawn alongside the game's, batch by batch, into twins of the surfaces
// drawn to, so clears, render-to-texture and the order of passes are the game's own. A twin starts
// each frame as a copy of its surface, before the frame first draws to it.
//
// The game keeps 30 fps on average, but its frames don't land on the VBlanks evenly: one done just
// after a VBlank takes three, the next one then only one. So the top screen's frames (in-between
// and the game's, alternately) go through a short queue, one per VBlank (TopQueue), which rides
// out a late frame, whichever framebuffer the game put them in.

std::atomic<bool> interp_wanted{false};
bool interp_on = false;    // recording frames (the setting, as of the frame being drawn)
bool interp_this = false;  // this frame gets an in-between frame: the last one took two VBlanks
uint64_t frame_serial = 0; // top-screen frames done, for Surface::twin_frame
std::atomic<uint64_t> vblanks{0};
uint64_t last_frame_vblank = 0;
float cadence = 1;               // VBlanks per top-screen frame, averaged
constexpr float INTERP_T = 0.5f; // halfway: a frame every second VBlank
constexpr float JUMP = 0.5f;     // mean movement (in clip-space units) past which a draw jumped

// a frame's draws as drawn: for each, by match key (draws alike share one), its triangles before
// culling, where each one's three vertices are in `verts` (-1: culled), and where it was on screen
struct FrameRecord {
    struct Draw {
        uint32_t tris, slots; // count, and its first entry in `slots`
        float cx, cy;         // its vertices' mean place in normalized device coordinates
        bool taken = false;   // matched to a draw of the next frame
    };
    std::unordered_map<uint64_t, std::vector<Draw>> draws;
    std::vector<int32_t> slots;
    std::vector<GpuVertex> verts;
    void clear() { draws.clear(), slots.clear(), verts.clear(); }
};
FrameRecord last_frame, this_frame;
int moved_3d = 0, jumped_3d = 0; // this frame's matched 3D draws, and those that jumped
// for YW2_FPS: in-between frames made, and draws drawn into them (matched to last frame's, jumped)
struct InterpStats {
    int frames = 0, mids = 0, draws = 0, matched = 0, jumped = 0;
    int intervals[4] = {}; // frames that took 1, 2, 3, 4+ VBlanks
    int not_planned = 0, no_twin = 0, cut = 0; // top frames without an in-between one, by why
    int repeats = 0, dropped = 0;              // VBlanks that showed nothing new; frames dropped to catch up
} interp_stats;

uint64_t mix(uint64_t h, uint64_t v) { return (h ^ v) * 0x9E3779B97F4A7C15ull + (h >> 29); }

// the current draw in any frame: what it draws to and with, and its triangles before culling.
// Draws alike (ground tiles, people sharing a model) share a key, and each is matched to the one
// nearest it last frame (see centroid): by their order, one coming into view or leaving it would
// pair every draw after it with its neighbour, drawn stretched halfway between the two
uint64_t match_key(const DrawRec &d) {
    uint64_t h = mix(mix(mix(1, d.color->addr), cur_tex0), cur_tris);
    return mix(mix(h, uint64_t(uintptr_t(d.pipeline))), regs[VS_ENTRY]);
}

// a draw's mean place on screen: its vertices in front of the eye, in normalized device coordinates
// (those far off screen counted at its edge)
void centroid(const GpuVertex *v, uint32_t count, float &cx, float &cy) {
    double x = 0, y = 0;
    uint32_t n = 0;
    for (uint32_t i = 0; i < count; i++) {
        float w = v[i].pos[3];
        if (w <= 1e-4f) continue;
        x += std::clamp(v[i].pos[0] / w, -1.5f, 1.5f), y += std::clamp(v[i].pos[1] / w, -1.5f, 1.5f), n++;
    }
    cx = n ? float(x / n) : 0.0f, cy = n ? float(y / n) : 0.0f;
}

// last frame's draw like `key` nearest (cx, cy) with `tris` triangles, not matched yet; null: none
FrameRecord::Draw *nearest_last(uint64_t key, uint32_t tris, float cx, float cy) {
    auto it = last_frame.draws.find(key);
    if (it == last_frame.draws.end()) return nullptr;
    FrameRecord::Draw *best = nullptr;
    float best_d = 0;
    for (FrameRecord::Draw &c : it->second) {
        if (c.taken || c.tris != tris) continue;
        float d = (c.cx - cx) * (c.cx - cx) + (c.cy - cy) * (c.cy - cy);
        if (!best || d < best_d) best = &c, best_d = d;
    }
    if (best) best->taken = true;
    return best;
}

bool twin_live(const Surface *s) { return s->twin && s->twin_frame == frame_serial; }

// `out` (a copy of `now`) moved `t` of the way from `last` to `now`: position, and the normal
// quaternion and view vector that light it
void lerp_vertex(GpuVertex &out, const GpuVertex &last, const GpuVertex &now, float t) {
    float dot = 0;
    for (int c = 0; c < 4; c++) dot += last.quat[c] * now.quat[c];
    float q = dot < 0 ? -1.0f : 1.0f; // q and -q are the same rotation: take the near one
    for (int c = 0; c < 4; c++) {
        out.pos[c] = last.pos[c] + (now.pos[c] - last.pos[c]) * t;
        out.quat[c] = q * last.quat[c] + (now.quat[c] - q * last.quat[c]) * t;
    }
    for (int c = 0; c < 3; c++) out.view[c] = last.view[c] + (now.view[c] - last.view[c]) * t;
}

// records the batch's draws for the next frame and, in a frame that gets an in-between frame,
// appends their in-between vertices to `vertices`
void interpolate_batch() {
    static std::vector<GpuVertex> mid; // kept: a new one for every batch cost more than filling it
    mid.clear();
    for (DrawRec &d : batch) {
        uint32_t slots = uint32_t(this_frame.slots.size());
        this_frame.slots.resize(slots + d.tris, -1);
        for (uint32_t v = d.first; v < d.first + d.count; v += 3) {
            this_frame.slots[slots + tri_ids[v / 3]] = int32_t(this_frame.verts.size());
            this_frame.verts.insert(this_frame.verts.end(), vertices.begin() + v, vertices.begin() + v + 3);
        }
        float cx, cy;
        centroid(&vertices[d.first], d.count, cx, cy);
        this_frame.draws[d.match].push_back({d.tris, slots, cx, cy});
        // the bottom screen shows the game's frames as they come
        d.interpolated = interp_this && d.color->height != 320;
        if (!d.interpolated) continue;
        d.ifirst = uint32_t(vertices.size() + mid.size());
        size_t at = mid.size();
        mid.insert(mid.end(), vertices.begin() + d.first, vertices.begin() + d.first + d.count);
        interp_stats.draws++;
        const FrameRecord::Draw *was = nearest_last(d.match, d.tris, cx, cy);
        if (!was) continue;
        interp_stats.matched++;
        auto last_slot = [&](uint32_t v) { return last_frame.slots[was->slots + tri_ids[v / 3]]; };
        bool perspective = false;
        double moved = 0;
        int n = 0;
        for (uint32_t v = d.first; v < d.first + d.count; v += 3) {
            int32_t s = last_slot(v);
            if (s < 0) continue;
            for (int k = 0; k < 3; k++) {
                const GpuVertex &a = last_frame.verts[size_t(s) + k], &b = vertices[v + k];
                perspective |= std::fabs(b.pos[3] - 1.0f) > 1e-4f;
                if (a.pos[3] <= 1e-4f || b.pos[3] <= 1e-4f) continue;
                // movement on screen: a vertex next to the eye (ground under the camera) lands far
                // off it, where a small step is a huge one, and would make its whole draw look like
                // it jumped (then drawn where it is now, cracks open against its neighbours)
                auto on_screen = [](float c, float w) { return std::clamp(c / w, -1.5f, 1.5f); };
                moved += std::fabs(on_screen(a.pos[0], a.pos[3]) - on_screen(b.pos[0], b.pos[3])) +
                         std::fabs(on_screen(a.pos[1], a.pos[3]) - on_screen(b.pos[1], b.pos[3]));
                n++;
            }
        }
        bool jumped = n && moved / n > JUMP;
        if (perspective) moved_3d++, jumped_3d += jumped;
        interp_stats.jumped += jumped;
        if (jumped) continue;
        for (uint32_t v = d.first; v < d.first + d.count; v += 3) {
            int32_t s = last_slot(v);
            if (s < 0) continue;
            for (int k = 0; k < 3; k++)
                lerp_vertex(mid[at + (v - d.first) + k], last_frame.verts[size_t(s) + k], vertices[v + k], INTERP_T);
        }
    }
    vertices.insert(vertices.end(), mid.begin(), mid.end());
}

// before a batch's in-between draws: twins of the surfaces they draw to start from their surfaces
// (the first time this frame), and twins of surfaces just reloaded from guest memory take the new
// image too
void sync_twins(SDL_GPUCommandBuffer *cmd, const std::vector<Surface *> &reloaded) {
    std::vector<Surface *> copy;
    auto add = [&](Surface *s) {
        if (s && std::find(copy.begin(), copy.end(), s) == copy.end()) copy.push_back(s);
    };
    for (Surface *s : reloaded)
        if (twin_live(s)) add(s);
    for (const DrawRec &d : batch)
        if (d.interpolated) {
            if (!twin_live(d.color)) add(d.color);
            if (d.depth && !twin_live(d.depth)) add(d.depth);
        }
    if (copy.empty()) return;
    SDL_GPUCopyPass *pass=nullptr;
    for (Surface *s : copy) {
        if (!s->twin)
            s->twin = s->depth ? make_texture(s->tw, s->th, depth_format, SDL_GPU_TEXTUREUSAGE_DEPTH_STENCIL_TARGET, s->sample_count)
                               : make_texture(s->tw, s->th, SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                              SDL_GPU_TEXTUREUSAGE_COLOR_TARGET | SDL_GPU_TEXTUREUSAGE_SAMPLER);
        if (s->samples && !s->twin_samples)
            s->twin_samples=make_texture(s->tw,s->th,SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                         SDL_GPU_TEXTUREUSAGE_COLOR_TARGET,s->sample_count);
        // Initialising on first attachment use avoids copying the full MSAA
        // image, including depth/stencil. Preserve real copies for feedback,
        // reloaded textures, and any surface sampled before its first draw.
        s->clearTwin=false;
        if(s->solid && !s->reload){
            for(const auto& d:batch){
                if(!d.interpolated)continue;
                if(d.tex[0]==s->tex || d.tex[1]==s->tex || d.tex[2]==s->tex)break;
                if(d.color==s || d.depth==s){s->clearTwin=true;break;}
            }
        }
        if(s->clearTwin){
            if(trackWork){
                ++saved.clears;
                auto samples=1ull<<unsigned(s->sample_count);
                saved.copyBytes+=uint64_t(s->tw)*s->th*4*(s->depth?samples:(s->samples?samples+1:1));
            }
            s->twin_frame=frame_serial;
            continue;
        }
        if(!pass)pass=SDL_BeginGPUCopyPass(cmd);
        SDL_GPUTextureLocation from{}, to{};
        from.texture = s->tex, to.texture = s->twin;
        SDL_CopyGPUTextureToTexture(pass, &from, &to, s->tw, s->th, 1, false);
        if (s->samples) {
            from.texture=s->samples;
            to.texture=s->twin_samples;
            SDL_CopyGPUTextureToTexture(pass,&from,&to,s->tw,s->th,1,false);
        }
        s->twin_frame = frame_serial;
    }
    if(pass)SDL_EndGPUCopyPass(pass);
}

void release_twins() {
    for (auto &s : surfaces) {
        if (s->twin) SDL_ReleaseGPUTexture(dev, s->twin), s->twin = nullptr;
        if (s->twin_samples) SDL_ReleaseGPUTexture(dev, s->twin_samples), s->twin_samples = nullptr;
    }
}

// The top screen's frames while interpolating, shown one per VBlank (see above). It keeps `depth`
// frames ready after the game adds its own: three at 30 fps (the next VBlank's, the in-between one
// and the game's), so a frame that comes a VBlank late still finds one; one at 60 fps
struct TopQueue {
    SDL_GPUTexture *tex[8] = {};
    composition::Frame scene[8];
    int w = 0, h = 0, next = 0, latest = -1;
    std::deque<int> ready;
    size_t depth = 1;
    bool priming = true;    // ran dry: waits for `depth` frames before going on
    uint64_t last_push = 0; // `vblanks` when a frame last came
    uint32_t addr = 0;      // the LCD framebuffer the game put its last frame in

    void reset() { ready.clear(), latest = -1, priming = true; }
} top_queue; // under lcd_lock

// a VBlank: the next frame in the queue, if it's going
void advance_top_queue() {
    TopQueue &q = top_queue;
    if (q.ready.empty()) {
        if (q.latest >= 0 && !q.priming) interp_stats.repeats++;
        q.priming = true;
        return;
    }
    if (q.priming && q.ready.size() < q.depth) return;
    q.priming = false;
    while (q.ready.size() > q.depth) q.ready.pop_front(), interp_stats.dropped++; // fell behind
    q.latest = q.ready.front();
    q.ready.pop_front();
}

// SDL GPU cycles busy transfer, uniform and vertex buffers. The GSP worker
// can outrun the renderer by hundreds of frames when interpolation saturates
// the GPU at 4K. Bound actual outstanding work, not just the presentation queue.
unsigned gpu_pressure=0,pressure_events=0;
int interpolation_rest=0;
void submit_lcd(SDL_GPUCommandBuffer* cmd,bool top){
    static std::deque<SDL_GPUFence*> queue;
    if(!top){SDL_SubmitGPUCommandBuffer(cmd);return;}
    auto* f=SDL_SubmitGPUCommandBufferAndAcquireFence(cmd);
    if(f)queue.push_back(f);
    else {LOG("GPU: submission failed: %s",SDL_GetError());return;}
    while(!queue.empty() && SDL_QueryGPUFence(dev,queue.front())){
        SDL_ReleaseGPUFence(dev,queue.front());queue.pop_front();
    }
    if(queue.size()>2) {
        auto* oldest=queue.front();
        int64_t start=now_ns();
        bool success=SDL_WaitForGPUFences(dev,true,&oldest,1);
        auto ns=now_ns()-start;
        SDL_ReleaseGPUFence(dev,oldest);
        queue.pop_front();
        if(!success)LOG("GPU: cannot wait for previous frame: %s",SDL_GetError());
        if(ns>1500000){
            ++pressure_events;gpu_pressure=std::min(16u,gpu_pressure+2);
            if(gpu_pressure>=6 && interp_on){
                // Under sustained load leave GPU time for the real camera and
                // inputs. Resume between-frame draws automatically after 1 s.
                interpolation_rest=30;
                gpu_pressure=0;
            }
        }
    }else if(gpu_pressure>0)--gpu_pressure;
}
// a top-screen frame is done: the next one is interpolated from it
void end_interp_frame() {
    uint64_t now = vblanks.load(), interval = now - last_frame_vblank;
    last_frame_vblank = now;
    interp_stats.intervals[std::min<uint64_t>(std::max<uint64_t>(interval, 1), 4) - 1]++;
    std::swap(last_frame, this_frame);
    this_frame.clear();
    moved_3d = jumped_3d = 0;
    frame_serial++;
    bool want = interp_wanted.load();
    if (interp_on && !want) release_twins(), last_frame.clear();
    interp_on = want;
    // a game drawing every VBlank (movies, some menus) has no gap to fill
    cadence = 0.75f * cadence + 0.25f * float(std::min<uint64_t>(std::max<uint64_t>(interval, 1), 4));
    interp_this = interp_on && cadence > 1.5f && interpolation_rest==0;
    if(interpolation_rest>0)--interpolation_rest;
    static const bool stats = std::getenv("YW2_FPS") != nullptr;
    if (stats && interp_on && ++interp_stats.frames == 150) {
        const InterpStats &s = interp_stats;
        LOG("interpolation: %d in-between frames for %d frames; draws %d, matched %d, jumped %d; VBlanks per frame "
            "1:%d 2:%d 3:%d 4+:%d; skipped: not planned %d, no twin %d, cut %d; VBlanks repeated %d, frames dropped %d",
            s.mids, s.frames, s.draws, s.matched, s.jumped, s.intervals[0], s.intervals[1], s.intervals[2],
            s.intervals[3], s.not_planned, s.no_twin, s.cut, s.repeats, s.dropped);
        if(pressure_events)LOG("GPU: %u waits >1.5ms, interpolation rest=%d",pressure_events,interpolation_rest);
        pressure_events=0;
        interp_stats = {};
    }
}

} // namespace

bool init(SDL_GPUDevice *device) {
    dev = device;
    if (!(SDL_GetGPUShaderFormats(dev) & SDL_GPU_SHADERFORMAT_SPIRV)) {
        LOG("gpu: this GPU backend doesn't take SPIR-V; using the software renderer");
        return false;
    }
    vs_pica = make_shader(SPIRV_pica_vert, sizeof SPIRV_pica_vert, SDL_GPU_SHADERSTAGE_VERTEX, 0, 1);
    simpleFs=make_shader(plain_spv,sizeof plain_spv,SDL_GPU_SHADERSTAGE_FRAGMENT,4,1);
    litFs=make_shader(lit_spv,sizeof lit_spv,SDL_GPU_SHADERSTAGE_FRAGMENT,4,1);
    fs_pica = make_shader(SPIRV_pica_frag, sizeof SPIRV_pica_frag, SDL_GPU_SHADERSTAGE_FRAGMENT, 4, 1);
    fs_pica_wdepth = make_shader(SPIRV_pica_wdepth_frag, sizeof SPIRV_pica_wdepth_frag, SDL_GPU_SHADERSTAGE_FRAGMENT, 4, 1);
    vs_full = make_shader(SPIRV_fullscreen_vert, sizeof SPIRV_fullscreen_vert, SDL_GPU_SHADERSTAGE_VERTEX, 0, 0);
    fs_blit = make_shader(SPIRV_blit_lcd_frag, sizeof SPIRV_blit_lcd_frag, SDL_GPU_SHADERSTAGE_FRAGMENT, 1, 1);
    if (!vs_pica || !fs_pica || !fs_pica_wdepth || !vs_full || !fs_blit) return false;

    depth_format = SDL_GPU_TEXTUREFORMAT_D24_UNORM_S8_UINT;
    if (!SDL_GPUTextureSupportsFormat(dev, depth_format, SDL_GPU_TEXTURETYPE_2D,
                                      SDL_GPU_TEXTUREUSAGE_DEPTH_STENCIL_TARGET))
        depth_format = SDL_GPU_TEXTUREFORMAT_D32_FLOAT_S8_UINT;

    lut_tex = make_texture(256, 25, SDL_GPU_TEXTUREFORMAT_R32G32_FLOAT, SDL_GPU_TEXTUREUSAGE_SAMPLER);
    dummy_tex = make_texture(1, 1, SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM, SDL_GPU_TEXTUREUSAGE_SAMPLER);
    SDL_GPUSamplerCreateInfo si{};
    si.address_mode_u = si.address_mode_v = si.address_mode_w = SDL_GPU_SAMPLERADDRESSMODE_CLAMP_TO_EDGE;
    nearest_clamp = SDL_CreateGPUSampler(dev, &si);
    si.min_filter = si.mag_filter = SDL_GPU_FILTER_LINEAR;
    linear_clamp = SDL_CreateGPUSampler(dev, &si);

    SDL_GPUColorTargetDescription color{};
    color.format = SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM;
    SDL_GPUGraphicsPipelineCreateInfo pi{};
    pi.vertex_shader = vs_full, pi.fragment_shader = fs_blit;
    pi.primitive_type = SDL_GPU_PRIMITIVETYPE_TRIANGLELIST;
    pi.target_info.color_target_descriptions = &color;
    pi.target_info.num_color_targets = 1;
    blit_pipeline = SDL_CreateGPUGraphicsPipeline(dev, &pi);
    if (!blit_pipeline) {
        LOG("gpu: %s", SDL_GetError());
        return false;
    }
    if(frontend::settings().smooth_edges){
        for (auto samples : {SDL_GPU_SAMPLECOUNT_4, SDL_GPU_SAMPLECOUNT_2}){
            if(!SDL_GPUTextureSupportsSampleCount(dev,depth_format,samples) ||
               !SDL_GPUTextureSupportsSampleCount(dev,color.format,samples))continue;
            pi.multisample_state.sample_count=samples;
            seed_pipeline=SDL_CreateGPUGraphicsPipeline(dev,&pi);
            if(seed_pipeline){
                lcd_samples=samples;
                break;
            }
        }
    }
    LOG("gpu: echantillons contours=%u",1u<<unsigned(lcd_samples));
    lcd_lock = SDL_CreateMutex();
    std::memset(fog_done, 0xFF, sizeof fog_done);
    ok = true;
    LOG("gpu: renderer active (%s)", SDL_GetGPUDeviceDriver(dev));
    return true;
}

bool active() { return ok; }
int take_readback_count() { return readbacks.exchange(0); }
void take_pass_counts(int *passes, int *flushes) { *passes = pass_count.exchange(0), *flushes = flush_count.exchange(0); }

bool fit_viewport(DrawRec &d);

void begin_list() {
    apply_pending_invalidations();
    list_hashes.clear();
    // AI-upscaled textures that are ready: drawn in place of the originals from their next use
    if (!upscale::on()) return;
    if (!hd_indexed) index_hd_textures();
    for (auto &[h, path] : upscale::take_ready()) {
        if (hd_files.count(h)) continue; // a pack has its own
        hd_files[h] = path;
        hd_loaded.erase(h);
        for (auto &[key, c] : textures)
            if (c.hash == h) c.hash = 0; // uploaded again, as the HD image
    }
}

void begin_draw() {
    apply_pending_invalidations();
    cur_skip = true;
    current_layer={};
    uint32_t dim = regs[FB_DIM];
    uint32_t w = dim & 0x7FF, h = ((dim >> 12) & 0x3FF) + 1;
    if (!w || h < 2) return;
    uint32_t color_addr = (regs[COLOR_ADDR] & 0x0FFFFFFF) << 3, depth_addr = (regs[DEPTH_ADDR] & 0x0FFFFFFF) << 3;
    uint32_t cfmt = (regs[COLOR_FORMAT] >> 16) & 7, dfmt = regs[DEPTH_FORMAT] & 3;
    if (!color_addr || !phys(color_addr, w * h * fb_bpp(cfmt))) return;
    bool depth_used = (regs[DEPTH_STENCIL_READ_ALLOW] || regs[DEPTH_STENCIL_WRITE_ALLOW]) && depth_addr;

    DrawRec &d = cur;
    d = DrawRec{};
    d.color = get_surface(color_addr, w, h, cfmt, false);
    d.depth = depth_used ? get_surface(depth_addr, w, h, dfmt, true) : nullptr;
    prepare_surface(d.color);
    if (d.depth) prepare_surface(d.depth);
    int s = d.color->scale, m = d.color->margin;
    cur_ky = m ? float(h) / float(h + 2 * uint32_t(m)) : 1.0f;
    cur_cull = regs[CULL_MODE] & 3;
    cur_tex0 = regs[TEX0_ADDR];
    cur_tris = 0;

    FragUniforms &u = d.fu;
    std::memset(&u, 0, sizeof u);
    // textures
    bool lighting = !(regs[LIGHTING_OFF] & 1);
    uint32_t fogreg = regs[TEV_BUFFER_CONFIG];
    bool fog = (fogreg & 7) == 5;
    static constexpr uint32_t TEV_STAGE[6] = {0x0C0, 0x0C8, 0x0D0, 0x0D8, 0x0F0, 0x0F8};
    int stages = 6;
    auto passthrough = [](const uint32_t *r) {
        return (r[2] & 0xF) == 0 && ((r[2] >> 16) & 0xF) == 0 && (r[0] & 0xF) == 0xF && ((r[0] >> 16) & 0xF) == 0xF &&
               (r[1] & 0xF) == 0 && ((r[1] >> 12) & 7) == 0 && (r[4] & 3) == 0 && ((r[4] >> 16) & 3) == 0;
    };
    while (stages > 0 && passthrough(&regs[TEV_STAGE[stages - 1]])) stages--;
    bool used[16] = {};
    for (int i = 0; i < 6; i++) {
        const uint32_t *r = &regs[TEV_STAGE[i]];
        uint32_t csrc = r[0] & 0xFFF, asrc = (r[0] >> 16) & 0xFFF;
        uint32_t cop = r[1] & 0xFFF, aop = 0;
        for (int k = 0; k < 3; k++) aop |= ((r[1] >> (12 + 4 * k)) & 7) << (4 * k);
        u.tev_src[i][0] = int32_t(csrc), u.tev_src[i][1] = int32_t(asrc);
        u.tev_src[i][2] = int32_t(cop), u.tev_src[i][3] = int32_t(aop);
        uint32_t cs = r[4] & 3, as = (r[4] >> 16) & 3;
        u.tev_op[i][0] = int32_t(r[2] & 0xF), u.tev_op[i][1] = int32_t((r[2] >> 16) & 0xF);
        u.tev_op[i][2] = int32_t(cs == 3 ? 2 : cs), u.tev_op[i][3] = int32_t(as == 3 ? 2 : as);
        for (int c = 0; c < 4; c++) u.tev_const[i][c] = float((r[3] >> (8 * c)) & 0xFF) / 255.0f;
        if (i < stages)
            for (int k = 0; k < 3; k++) used[(csrc >> (4 * k)) & 0xF] = used[(asrc >> (4 * k)) & 0xF] = true;
    }
    uint32_t b = regs[TEV_BUFFER_COLOR];
    for (int c = 0; c < 4; c++) u.buffer_init[c] = float((b >> (8 * c)) & 0xFF) / 255.0f;
    u.misc[0] = stages;
    u.misc[1] = int32_t(((fogreg >> 8) & 0xF) | (((fogreg >> 12) & 0xF) << 4));
    uint32_t at = regs[ALPHA_TEST];
    u.misc[2] = int32_t((at & 1) << 3 | ((at >> 4) & 7)), u.misc[3] = int32_t((at >> 8) & 0xFF);
    bool tex2_uses_tex1 = (regs[TEX_CONFIG] >> 13) & 1;
    uint32_t c0 = regs[LIGHTING_CONFIG0];
    bool lighting_reads_tex = lighting && ((c0 & 1) || ((c0 >> 28) & 3));
    int sampled = 0;
    u.flags[2]=0;
    for (int unit = 0; unit < 3; unit++) {
        d.tex[unit] = dummy_tex, d.samp[unit] = nearest_clamp;
        Texture t = load_texture(unit);
        if (!t.data || !(used[3 + unit] || lighting_reads_tex)) continue;
        bool enhancedSample=false;
        d.tex[unit] = texture_for(t,unit,enhancedSample);
        if(unit==0 && enhancedSample && (t.format<=4 || t.format>=12) && !lighting_reads_tex)
            u.flags[2]=int32_t(frontend::settings().hd_focus);
        // Avoid stair steps when a 4x label lands between samples of a 5x canvas.
        d.samp[unit] = sampler(t.mag_linear || enhancedSample, t.wrap_s, t.wrap_t);
        u.tex_wrap[unit][0] = (t.wrap_s & 3) == 1, u.tex_wrap[unit][1] = (t.wrap_t & 3) == 1;
        u.tex_border[unit][0] = t.border.r / 255.0f, u.tex_border[unit][1] = t.border.g / 255.0f;
        u.tex_border[unit][2] = t.border.b / 255.0f, u.tex_border[unit][3] = t.border.a / 255.0f;
        sampled |= 1 << unit;
    }
    bool wbuffer = !(regs[DEPTHMAP_ENABLE] & 1);
    u.flags[0] = int32_t(lighting) | int32_t(fog) << 1 | int32_t((fogreg >> 16) & 1) << 2 | int32_t(tex2_uses_tex1) << 3 |
                 int32_t(((regs[TEX0_PARAM] >> 28) & 7) == 3) << 4 | int32_t(wbuffer) << 5;
    u.flags[1] = sampled;
    uint32_t fc = regs[FOG_COLOR];
    for (int c = 0; c < 3; c++) u.fog_color[c] = float((fc >> (8 * c)) & 0xFF) / 255.0f;
    if (lighting) fill_lighting(u);
    update_luts(lighting, fog);
    d.depth_map[0] = f24(regs[DEPTH_SCALE]), d.depth_map[1] = f24(regs[DEPTH_OFFSET]);

    // fixed-function state
    PipelineKey k{};
    k.blend = (regs[COLOR_OP] >> 8) & 1;
    k.blend_cfg = k.blend ? regs[BLEND_FUNC] : 0;
    uint32_t dm = regs[DEPTH_COLOR_MASK];
    k.color_mask = regs[COLOR_WRITE_ALLOW] ? uint8_t((dm >> 8) & 0xF) : 0;
    k.samples = uint8_t(d.color->sample_count);
    k.has_depth = d.depth != nullptr;
    k.wdepth = k.has_depth && wbuffer; // the shader writes the depth (see pica.frag)
    bool can_write = regs[DEPTH_STENCIL_WRITE_ALLOW] != 0;
    k.depth_test = dm & 1, k.depth_func = uint8_t((dm >> 4) & 7), k.depth_write = ((dm >> 12) & 1) && can_write;
    uint32_t st = regs[STENCIL_TEST], so = regs[STENCIL_OP];
    k.stencil = dfmt == 3 && (st & 1);
    k.stencil_func = uint8_t((st >> 4) & 7);
    k.stencil_fail = uint8_t(so & 7), k.stencil_zfail = uint8_t((so >> 4) & 7), k.stencil_zpass = uint8_t((so >> 8) & 7);
    k.stencil_read = uint8_t(st >> 24), k.stencil_write = can_write ? uint8_t(st >> 8) : 0;
    d.stencil_ref = uint8_t(st >> 16);
    // No effects outside combiner, fog and alpha. Keep all other configurations generic.
    if(!k.wdepth && sampled==1){
        auto stage=[&](int i,int rgb,int a,int op,int ao,int sr,int sa){
            auto src=u.tev_src[i], ops=u.tev_op[i];
            return src[0]==rgb && src[1]==a && !src[2] && !src[3] &&
                   ops[0]==op && ops[1]==ao && ops[2]==sr && ops[3]==sa;
        };
        if(simpleFs && stages==1 && stage(0,0xe30,0xe30,1,1,1,1))k.fast=1;
        if(litFs && stages==3 && stage(0,0x323,0xe30,8,1,0,1) &&
           stage(1,0xf1f,0xfff,1,0,0,0) && stage(2,0xf0f,0xfff,1,0,1,0))k.fast=2;
    }
    auto normal=k;
    normal.fast=0;
    d.pipeline=pipeline(normal);
    d.selected=k.fast?pipeline(k):d.pipeline;
    uint32_t bc = regs[BLEND_COLOR];
    d.blend_const = {float(bc & 0xFF) / 255.0f, float((bc >> 8) & 0xFF) / 255.0f, float((bc >> 16) & 0xFF) / 255.0f,
                     float((bc >> 24) & 0xFF) / 255.0f};

    // viewport and scissor, in the surface's pixels (top-left origin; rows in memory order)
    auto sext10 = [](uint32_t v) { return int32_t(v << 22) >> 22; };
    float hw = f24(regs[VIEWPORT_WIDTH]), hh = f24(regs[VIEWPORT_HEIGHT]);
    float vx = float(sext10(regs[VIEWPORT_XY] & 0x3FF)), vy = float(sext10((regs[VIEWPORT_XY] >> 16) & 0x3FF));
    float H = float(h);
    d.viewport = {vx * float(s), (H - (vy + 2 * hh)) * float(s), 2 * hw * float(s), (2 * hh + 2 * float(m)) * float(s),
                  0.0f, 1.0f};
    int sx0 = 0, sy0 = 0, sx1 = int(w) - 1, sy1 = int(h) - 1 + 2 * m;
    if (regs[SCISSOR_MODE] & 3) { // include mode (exclude mode is rare and not done here)
        int x0 = int(regs[SCISSOR_MIN] & 0x3FF), y0 = int((regs[SCISSOR_MIN] >> 16) & 0x3FF);
        int x1 = int(regs[SCISSOR_MAX] & 0x3FF), y1 = int((regs[SCISSOR_MAX] >> 16) & 0x3FF);
        if ((regs[SCISSOR_MODE] & 3) == 3) {
            bool full = y0 <= 0 && y1 >= int(h) - 1;
            sx0 = x0, sx1 = x1;
            if (!full) sy0 = y0 + m, sy1 = y1 + m;
        }
    }
    int total_rows = int(h) + 2 * m;
    int top = total_rows - 1 - sy1; // raster rows run bottom to top; texture rows top to bottom
    d.scissor = {sx0 * s, top * s, std::max(0, sx1 - sx0 + 1) * s, std::max(0, sy1 - sy0 + 1) * s};
    if (!fit_viewport(d)) return; // nothing of it is on the target
    d.first = uint32_t(vertices.size());
    cur_skip = false;
}

// SDL_GPU wants the viewport and scissor inside the render target; the PICA (like Vulkan itself)
// takes a viewport reaching past it, e.g. a camera's view drawn partly off a small target. The
// viewport is cut down to the target, and the triangles moved to make up for it (cur_refit). In
// window pixels, x = left + (ndc_x + 1) w / 2 and y = top + (1 - ndc_y) h / 2 (y down, ndc y up).
// False if the viewport misses the target entirely
bool fit_viewport(DrawRec &d) {
    cur_refit = false;
    const float tw = float(d.color->tw), th = float(d.color->th);
    SDL_GPUViewport &v = d.viewport;
    float x0 = std::max(v.x, 0.0f), y0 = std::max(v.y, 0.0f);
    float x1 = std::min(v.x + v.w, tw), y1 = std::min(v.y + v.h, th);
    if (!(x1 > x0) || !(y1 > y0)) return false; // also catches NaN viewport dimensions
    if (x0 != v.x || y0 != v.y || x1 != v.x + v.w || y1 != v.y + v.h) {
        float cw = x1 - x0, ch = y1 - y0;
        refit_ax = v.w / cw, refit_bx = 2 * (v.x - x0) / cw + refit_ax - 1;
        refit_ay = v.h / ch, refit_by = 1 - refit_ay - 2 * (v.y - y0) / ch;
        v.x = x0, v.y = y0, v.w = cw, v.h = ch;
        cur_refit = true;
    }
    SDL_Rect &r = d.scissor;
    int rx1 = std::min(r.x + r.w, int(d.color->tw)), ry1 = std::min(r.y + r.h, int(d.color->th));
    r.x = std::clamp(r.x, 0, int(d.color->tw)), r.y = std::clamp(r.y, 0, int(d.color->th));
    r.w = std::max(0, rx1 - r.x), r.h = std::max(0, ry1 - r.y);
    return true;
}

void triangle(const Vertex &v0, const Vertex &v1, const Vertex &v2) {
    if (cur_skip) return;
    uint32_t tri = cur_tris++;
    const Vertex *v[3] = {&v0, &v1, &v2};
    float ky[3] = {1, 1, 1}, kx = 1, shift = 0;
    if (cur_ky != 1.0f) { // widescreen: see widescreen.cpp
        bool perspective = false;
        float lo = 1e9f, hi = -1e9f, xlo = 1e9f, xhi = -1e9f;
        for (auto *x : v) {
            float w = x->a[POS + 3];
            perspective |= std::fabs(w - 1.0f) > 1e-4f;
            lo = std::min(lo, x->a[POS + 1] / w), hi = std::max(hi, x->a[POS + 1] / w);
            xlo = std::min(xlo, x->a[POS] / w), xhi = std::max(xhi, x->a[POS] / w);
        }
        // only full-screen layers (backgrounds, fades, tints) and bars across the whole width (a
        // banner, a menu's title bar: see side_of) stretch; other HUD keeps its size
        bool full_screen = draw_fills_screen || (!perspective && draw_geom.valid && draw_geom.full_width) ||
                           (!perspective && lo <= -0.99f && hi >= 0.99f && xlo <= -0.99f && xhi >= 0.99f);
        if (!full_screen) ky[0] = ky[1] = ky[2] = cur_ky;
        // the camera pulled back: the 3D scene drawn smaller about the middle
        if (!full_screen && perspective) {
            kx = camera_zoom();
            for (float &k : ky) k *= kx;
        }
        // 2D on the sides keeps its distance from the (new) screen edge
        if (!full_screen && !perspective) shift = float(draw_anchor) * (1.0f - cur_ky);
    }
    // cull (mode 1 keeps clockwise, 2 counter-clockwise), when the triangle is in front
    if (cur_cull == 1 || cur_cull == 2) {
        float w0 = v0.a[POS + 3], w1 = v1.a[POS + 3], w2 = v2.a[POS + 3];
        if (w0 > 0 && w1 > 0 && w2 > 0) {
            float x0 = v0.a[POS] / w0, y0 = v0.a[POS + 1] / w0, x1 = v1.a[POS] / w1, y1 = v1.a[POS + 1] / w1;
            float x2 = v2.a[POS] / w2, y2 = v2.a[POS + 1] / w2;
            float area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0);
            if ((cur_cull == 1 && area >= 0) || (cur_cull == 2 && area <= 0)) return;
        }
    }
    for (int i = 0; i < 3; i++) {
        const float *a = v[i]->a;
        GpuVertex g;
        g.pos[0] = a[POS] * kx, g.pos[1] = a[POS + 1] * ky[i] + shift * a[POS + 3], g.pos[2] = a[POS + 2], g.pos[3] = a[POS + 3];
        if (cur_refit) g.pos[0] = refit_ax * g.pos[0] + refit_bx * g.pos[3], g.pos[1] = refit_ay * g.pos[1] + refit_by * g.pos[3];
        for (int c = 0; c < 4; c++) g.color[c] = a[COLOR + c], g.quat[c] = a[QUAT + c];
        g.tc01[0] = a[TEX0], g.tc01[1] = a[TEX0 + 1], g.tc01[2] = a[TEX1], g.tc01[3] = a[TEX1 + 1];
        g.tc2w[0] = a[TEX2], g.tc2w[1] = a[TEX2 + 1], g.tc2w[2] = a[TEX0_W], g.tc2w[3] = 0;
        g.view[0] = a[VIEW], g.view[1] = a[VIEW + 1], g.view[2] = a[VIEW + 2], g.view[3] = 0;
        vertices.push_back(g);
    }
    tri_ids.push_back(tri);
}

// HUD size: shrinks the top screen's HUD, meaning 2D at the screen's edges (dialogue boxes, the
// "Objective" bar, area names, icons) and anything drawn over it in the same frame (a portrait's
// face over its body, a name tag over its box). 2D floating over the scene keeps its size and
// place: it points at something in the 3D world (the bug net's and the Yo-kai Lens's aim).
// HUD against a side of the width shrinks toward that edge (see side_point). Other HUD in the lower
// part shrinks toward the bottom center of the screen: one point for all of it keeps its pieces
// together. Other HUD entirely in the upper half (an area name, status icons) shrinks toward its
// own corner or the top center, so it stays where the game put it. 3D and large 2D (backdrops)
// keep their size.
struct HudBox {
    float xlo, xhi, ylo, yhi;
    float ax, ay; // the point it shrinks toward
    bool full_width = false; // a bar across the whole width: only its height shrinks
};
std::vector<HudBox> hud_boxes; // this frame's HUD, unscaled; cleared when the frame goes to the LCD
// elements (texture and vertex count) seen away from the edges and HUD: they float over the scene
// and are never HUD, even when moved against an edge (the Yo-kai Lens while scanning). Deciding
// per frame made them jump between full and HUD size. Counted in frames in a row: an element only
// floats after FLOAT_FRAMES of it, and any frame as HUD starts it over, so a dialogue box (and the
// text on it, whose key is just the font and its length) floating while it opens never does.
std::unordered_map<uint64_t, int> floating;
constexpr int FLOAT_FRAMES = 30;
// this frame's draws that look like they float, until the frame (or batch) is done: HUD drawn
// over them later claims them instead (a portrait's face comes before the body that reaches the
// edge, and shares its texture and vertex count)
struct Candidate {
    uint32_t first, count;
    HudBox box;
    uint64_t key;
};
std::vector<Candidate> candidates;

// Widescreen, per group: this frame's top-screen 2D draws still in the batch. Each was shifted to a
// side when drawn (see side_of), one at a time, so pieces of one thing could disagree (a speech
// bubble's background left centered while its portrait and text moved to the edge). Once the frame
// (or batch) is drawn, pieces touching each other are placed together: centered if any reaches past
// the middle (a dialogue box: its portrait stays with it), else at the edge one of them touches.
struct PlacedDraw {
    uint32_t first, count;
    DrawGeom g;
    float ky;     // the target's widescreen factor (cur_ky) when drawn
    float k = 1;  // HUD scale applied to it since (a shift before scaling moves it k times as far)
    float ax = 0, ay = 0; // the point it shrank toward, when it did
    bool on_bar = false;  // shrank as part of a bar across the whole width (in place along the width)
    uint64_t key = 0;     // the element across frames: texture, vertex count and rough place (see held_sides)
};

// The side each element was placed at, across frames. What an element is grouped with changes from
// frame to frame (a damage number or a speech bubble passing over it), and with it the side it goes
// to: it jittered between the edge and its own place. A new side only sticks after HOLD_FRAMES of
// it in a row
struct HeldSide {
    int side, pending, frames;
    uint64_t frame; // use_clock when last counted
};
std::unordered_map<uint64_t, HeldSide> held_sides;
constexpr int HOLD_FRAMES = 6;

int hold_side(uint64_t key, int want) {
    if (held_sides.size() > 4096) held_sides.clear();
    auto it = held_sides.find(key);
    if (it == held_sides.end()) {
        held_sides[key] = {want, want, 0, use_clock};
        return want;
    }
    HeldSide &h = it->second;
    if (want == h.side) {
        h.frames = 0;
        return want;
    }
    if (want != h.pending) h.pending = want, h.frames = 0;
    if (h.frame != use_clock) h.frames++, h.frame = use_clock;
    if (h.frames < HOLD_FRAMES) return h.side;
    h.side = want, h.frames = 0;
    return want;
}
std::vector<PlacedDraw> placed;

void shrink(uint32_t first, uint32_t count, float ax, float ay, float k, bool keep_width = false);

// HUD at a side of the width shrinks toward a point on that edge: the corner when it touches the
// top or bottom too, else the edge's middle. Everything along one side shrinks about the same point
// and keeps its layout: the party panel's rows, the speech bubble and its portrait above them
void side_point(float xlo, float xhi, int side, float *ax, float *ay) {
    *ax = xhi >= 0.95f ? 1.0f : xlo <= -0.95f ? -1.0f : 0.0f, *ay = float(side);
}

void anchor_groups() {
    size_t n = placed.size();
    // Each team member has a gauge, fill, level, HP and portrait. The game
    // batches the digits of all three together but emits the cards individually.
    // They form one panel at a fixed scale. Anchoring each batch to the closest
    // wide edge offsets some numbers and fills by 14 original texels.
    if(n && composition::active()){
        const auto page=composition::page();
        if(page==composition::Page::Friends || page==composition::Page::Pad || page==composition::Page::SwitchHero){
            for(auto& d:placed){
                if(!d.g.applied || d.g.full_width)continue;
                const float offset=float(d.g.applied)*(1.f-d.ky)*d.k;
                for(uint32_t v=d.first;v<d.first+d.count;++v)
                    vertices[v].pos[1]-=offset*vertices[v].pos[3];
                d.g.applied=0;
            }
            return;
        }
    }
    if (n < 2) return;
    std::vector<size_t> parent(n);
    for (size_t i = 0; i < n; i++) parent[i] = i;
    auto root = [&](size_t i) {
        while (parent[i] != i) i = parent[i] = parent[parent[i]];
        return i;
    };
    // Pieces belong together when they really overlap (a bubble's text on its background, and its
    // portrait, which covers only the bubble's end: a fifth of the portrait or so), or when they
    // touch and keep to the same side (the rows of a panel). Merely touching isn't enough: a chat
    // bubble flying past the area name would be pulled to its side
    constexpr float EPS = 0.01f;
    auto area = [](const DrawGeom &g) { return std::max(g.xhi - g.xlo, 0.0f) * std::max(g.yhi - g.ylo, 0.0f); };
    // particles spread over the scene and bars across the whole width (see side_of) join nothing:
    // their box overlaps all the HUD and would make one group of it, with one side and one point to
    // shrink toward for both the party panel on the left and the buttons on the right
    for (size_t i = 0; i < n; i++)
        for (size_t j = i + 1; j < n; j++) {
            const DrawGeom &a = placed[i].g, &b = placed[j].g;
            if (a.alone || b.alone) continue;
            if (!(a.xlo <= b.xhi + EPS && b.xlo <= a.xhi + EPS && a.ylo <= b.yhi + EPS && b.ylo <= a.yhi + EPS)) continue;
            float common = std::max(std::min(a.xhi, b.xhi) - std::max(a.xlo, b.xlo), 0.0f) *
                           std::max(std::min(a.yhi, b.yhi) - std::max(a.ylo, b.ylo), 0.0f);
            if (common >= 0.1f * std::min(area(a), area(b)) || (a.own && a.own == b.own)) parent[root(i)] = root(j);
        }
    // each group's box (before any shift or scaling), which sides of the width its pieces reach,
    // and whether one of them pins it to the middle
    struct Box {
        float xlo = 1e9f, xhi = -1e9f, ylo = 1e9f, yhi = -1e9f;
        bool left = false, right = false, pins = false;
        int side() const { return pins || left == right ? 0 : left ? -1 : 1; }
    };
    std::vector<Box> box(n);
    auto measure = [&] {
        std::fill(box.begin(), box.end(), Box{});
        for (size_t i = 0; i < n; i++) {
            const DrawGeom &g = placed[i].g;
            Box &b = box[root(i)];
            b.xlo = std::min(b.xlo, g.xlo), b.xhi = std::max(b.xhi, g.xhi), b.ylo = std::min(b.ylo, g.ylo), b.yhi = std::max(b.yhi, g.yhi);
            b.left |= g.ylo <= -0.95f, b.right |= g.yhi >= 0.95f, b.pins |= g.pins;
        }
    };
    // the rows of a side panel (Blasters' party: one row per Yo-kai) only touch, and only some of
    // their pieces reach the edge: groups that touch and reach the same side are one panel, also
    // when one of them crosses the middle (a speech bubble whose portrait covers the top row)
    for (bool merged = true; merged;) {
        merged = false;
        measure();
        for (size_t i = 0; i < n && !merged; i++)
            for (size_t j = i + 1; j < n && !merged; j++) {
                if (root(i) != i || root(j) != j || placed[i].g.alone || placed[j].g.alone) continue;
                const Box &a = box[i], &b = box[j];
                if (a.pins || b.pins || !((a.left && b.left) || (a.right && b.right))) continue;
                if (!(a.xlo <= b.xhi + EPS && b.xlo <= a.xhi + EPS && a.ylo <= b.yhi + EPS && b.ylo <= a.yhi + EPS)) continue;
                parent[j] = i, merged = true;
            }
    }
    measure();
    // the side of the width a piece goes with: its group's, for the pieces in that half. A group can
    // reach both (a chain of overlaps from the party panel through a speech bubble and the enemy's
    // HP bar to an icon at the top right): each half keeps to its own side, the middle stays put
    auto half_side = [&](size_t i) {
        const Box &b = box[root(i)];
        const DrawGeom &g = placed[i].g;
        return b.pins ? 0 : b.left && g.yhi <= 0.0f ? -1 : b.right && g.ylo >= 0.0f ? 1 : 0;
    };
    // pieces that shrank on a bar across the whole width but belong with HUD on a side go with that
    // side (Squeeky's name and HP over the banner along the bottom, while the rest of the party panel
    // shrank toward its edge); a menu's rows, all on their bars, stay in place
    std::vector<bool> off_bar(n, false);
    for (size_t i = 0; i < n; i++)
        if (placed[i].k < 1.0f && !placed[i].on_bar && !placed[i].g.alone) off_bar[root(i)] = true;
    for (size_t i = 0; i < n; i++) {
        PlacedDraw &d = placed[i];
        int side = half_side(i);
        if (!d.on_bar || d.k == 1.0f || !off_bar[root(i)] || !side) continue;
        float ax, ay;
        side_point(d.g.xlo, d.g.xhi, side, &ax, &ay);
        for (uint32_t v = d.first; v < d.first + d.count; v++) { // undo, then toward the side's point
            float *p = vertices[v].pos;
            p[0] = ax + (d.ax + (p[0] - d.ax) / d.k - ax) * d.k;
            p[1] = ay + (d.ay + (p[1] - d.ay) / d.k - ay) * d.k;
        }
        d.ax = ax, d.ay = ay, d.on_bar = false;
    }
    // a group is HUD as a whole: when its largest piece shrank as HUD, the pieces that didn't shrink
    // with it the same way (a portrait reaching past the screen's edge, behind its dialogue box,
    // otherwise stays full size above the shrunken box)
    std::vector<size_t> scaled(n, SIZE_MAX); // per root: its largest HUD-scaled piece
    for (size_t i = 0; i < n; i++) {
        size_t r = root(i);
        if (placed[i].k < 1.0f && (scaled[r] == SIZE_MAX || area(placed[i].g) > area(placed[scaled[r]].g))) scaled[r] = i;
    }
    // HUD on a side is HUD every frame: in a frame where none of its pieces shrank on its own (the
    // ones reaching the edge counted as floating), it would pop back to full size
    std::vector<int> pieces(n, 0);
    for (size_t i = 0; i < n; i++) pieces[root(i)]++;
    float hud_k = hud_scale();
    bool hud_on = hud_k < 1.0f && top_has_3d();
    for (size_t i = 0; i < n; i++) {
        if (placed[i].k != 1.0f || scaled[root(i)] != SIZE_MAX || !hud_on || pieces[root(i)] < 2) continue;
        int side = half_side(i);
        if (!side) continue;
        float ax, ay;
        side_point(placed[i].g.xlo, placed[i].g.xhi, side, &ax, &ay);
        shrink(placed[i].first, placed[i].count, ax, ay, hud_k);
    }
    for (size_t i = 0; i < n; i++) {
        size_t s = scaled[root(i)];
        if (s == SIZE_MAX || placed[i].k != 1.0f) continue;
        const PlacedDraw &hud = placed[s];
        // in a group on one side, the pieces in that half of the width go where pieces of their own
        // touching the edge would (the lower rows of the party panel, whose pieces short of the edge
        // didn't shrink, while the top row did); the rest goes with the largest piece
        float ax = hud.ax, ay = hud.ay;
        int side = half_side(i);
        const DrawGeom &g = placed[i].g;
        if (side) side_point(g.xlo, g.xhi, side, &ax, &ay);
        shrink(placed[i].first, placed[i].count, ax, ay, hud.k);
    }
    std::vector<int> side(n, 2); // per root: 2 undecided, 3 conflicting, else -1/0/1
    std::vector<bool> pinned(n, false);
    for (size_t i = 0; i < n; i++) {
        size_t r = root(i);
        if (placed[i].g.pins) pinned[r] = true;
        int own = placed[i].g.own;
        if (own) side[r] = side[r] == 2 || side[r] == own ? own : 3;
    }
    for (size_t i = 0; i < n; i++) {
        size_t r = root(i);
        // no piece touches an edge on its own (Blasters' buttons while the soul gauge pulses just
        // short of it): the group's box still may
        int undecided = box[r].side() ? box[r].side() : placed[i].g.applied;
        int want = pinned[r] ? 0 : side[r] == 3 ? half_side(i) : side[r] == 2 ? undecided : side[r];
        // reaching neither side and across the middle: it's centered (the enemy's HP bar at the top,
        // whose portrait at its left end touches the top edge in the left half)
        if (!box[r].left && !box[r].right && box[r].ylo < 0.0f && box[r].yhi > 0.0f) want = 0;
        want = hold_side(placed[i].key, want);
        PlacedDraw &d = placed[i];
        char note[200];
        std::snprintf(note, sizeof note, "  group %zu: x=[%.2f,%.2f] y=[%.2f,%.2f] own=%d pins=%d side %d -> %d k=%.2f\n", r, d.g.xlo,
                      d.g.xhi, d.g.ylo, d.g.yhi, d.g.own, d.g.pins, d.g.applied, want, d.k);
        pica::draw_log_note(note);
        if (want == d.g.applied) continue;
        float delta = float(want - d.g.applied) * (1.0f - d.ky) * d.k;
        for (uint32_t v = d.first; v < d.first + d.count; v++) vertices[v].pos[1] += delta * vertices[v].pos[3];
        d.g.applied = want;
    }
}

void shrink(uint32_t first, uint32_t count, float ax, float ay, float k, bool keep_width) {
    for (PlacedDraw &d : placed)
        if (d.first == first) d.k *= k, d.ax = ax, d.ay = ay;
    for (uint32_t i = first; i < first + count; i++) {
        float *p = vertices[i].pos;
        p[0] = ax + (p[0] - ax) * k;
        if (!keep_width) p[1] = ay + (p[1] - ay) * k;
    }
}

// the candidates nothing claimed float
void settle_candidates() {
    if (floating.size() > 4096) floating.clear();
    for (const Candidate &c : candidates) {
        int &n = floating[c.key];
        n = std::min(n + 1, FLOAT_FRAMES);
    }
    candidates.clear();
}

void scale_hud(uint32_t first, uint32_t count, float k) {
    float xlo = 1e9f, xhi = -1e9f, ylo = 1e9f, yhi = -1e9f;
    for (uint32_t i = first; i < first + count; i++) {
        const float *p = vertices[i].pos;
        if (std::fabs(p[3] - 1.0f) > 1e-4f) return; // 3D
        xlo = std::min(xlo, p[0]), xhi = std::max(xhi, p[0]), ylo = std::min(ylo, p[1]), yhi = std::max(yhi, p[1]);
    }
    // backdrops, sky and light overlays (half the screen or more) keep their size
    if ((xhi - xlo) / 2 * (yhi - ylo) / (2 * cur_ky) >= 0.5f) return;
    // over HUD: mostly on it (text on a dialogue box), not just passing over a corner of it (a chat
    // bubble sliding under the area name, which would suddenly shrink)
    auto mostly_on = [](float axlo, float axhi, float aylo, float ayhi, const HudBox &b) {
        float common = std::max(std::min(axhi, b.xhi) - std::max(axlo, b.xlo), 0.0f) *
                       std::max(std::min(ayhi, b.yhi) - std::max(aylo, b.ylo), 0.0f);
        return common > 0.0f && common >= 0.5f * (axhi - axlo) * (ayhi - aylo);
    };
    auto overlaps = [&](const HudBox &b) { return mostly_on(xlo, xhi, ylo, yhi, b); };
    // reaching the edge itself: the Objective bar, dialogue boxes and area names do; the bug net's
    // pointer floating just above the bottom (-0.92) and the Yo-kai Lens's ring (0.81) do not
    bool at_edge = xlo < -0.95f || xhi > 0.95f || ylo < -0.95f || yhi > 0.95f;
    auto under = std::find_if(hud_boxes.begin(), hud_boxes.end(), overlaps);
    uint64_t key = uint64_t(cur_tex0) << 32 | count;
    if (!at_edge && under == hud_boxes.end()) {
        candidates.push_back({first, count, {xlo, xhi, ylo, yhi, 0, 0}, key});
        return;
    }
    // pressed against an edge with nothing under it: a floating element (the Lens) stays as it is.
    // Over HUD, it is part of it (text on a dialogue box)
    if (under == hud_boxes.end()) {
        auto f = floating.find(key);
        if (f != floating.end() && f->second >= FLOAT_FRAMES) return;
    }
    floating.erase(key);
    // the top screen is rotated: clip x runs along its height (-1 at the bottom), y along its width.
    // Drawn over HUD: toward the same point, so it stays with it (a name tag over its box). A bar
    // across the whole width stretches to the new edges and only gets thinner, toward the top or
    // bottom; what's on it stays where it is along the width, shrinking about its own middle (an
    // icon and the move name next to it), or about the edge it touches (an icon at the bar's end)
    auto in_place = [](float lo, float hi) { return lo <= -0.99f ? -1.0f : hi >= 0.99f ? 1.0f : (lo + hi) / 2; };
    bool full_width = draw_geom.valid && draw_geom.full_width;
    float ax = -1.0f, ay = 0.0f; // the bottom center
    int side = !draw_geom.valid             ? 0
               : draw_geom.ylo <= -0.95f && draw_geom.yhi < 0.0f ? -1
               : draw_geom.yhi >= 0.95f && draw_geom.ylo > 0.0f  ? 1
                                                                 : 0;
    if (full_width) {
        float center = (xlo + xhi) / 2;
        ax = center < -1.0f / 3 ? -1.0f : center > 1.0f / 3 ? 1.0f : 0.0f;
    } else if (under != hud_boxes.end()) {
        ax = under->ax, ay = under->full_width ? in_place(ylo, yhi) : under->ay;
    } else if (side) {
        side_point(draw_geom.xlo, draw_geom.xhi, side, &ax, &ay);
    } else if (xlo > 0.0f) {
        float center = (ylo + yhi) / 2;
        ax = 1.0f, ay = center < -1.0f / 3 ? -1.0f : center > 1.0f / 3 ? 1.0f : 0.0f;
    }
    char note[160];
    std::snprintf(note, sizeof note, "  hud x=[%.2f,%.2f] y=[%.2f,%.2f] toward (%.2f,%.2f)%s k=%.2f\n", xlo, xhi, ylo, yhi, ax, ay,
                  under != hud_boxes.end() ? " (over hud)" : "", k);
    pica::draw_log_note(note);
    bool on_bar = under != hud_boxes.end() && under->full_width; // before the push moves the boxes
    hud_boxes.push_back({xlo, xhi, ylo, yhi, ax, ay, full_width});
    shrink(first, count, ax, ay, k, full_width);
    auto mark_on_bar = [](uint32_t f) {
        for (PlacedDraw &d : placed)
            if (d.first == f) d.on_bar = true;
    };
    if (on_bar) mark_on_bar(first);
    // earlier pieces it covers belong to it, and so do the pieces they cover in turn (a portrait's
    // face over its body, the body over the dialogue box's backdrop)
    std::vector<HudBox> claimed{{xlo, xhi, ylo, yhi, ax, ay, full_width}};
    while (!claimed.empty()) {
        HudBox b = claimed.back();
        claimed.pop_back();
        for (size_t i = 0; i < candidates.size();) {
            const HudBox &c = candidates[i].box;
            if (!mostly_on(c.xlo, c.xhi, c.ylo, c.yhi, b)) {
                i++;
                continue;
            }
            Candidate piece = candidates[i];
            candidates.erase(candidates.begin() + long(i));
            floating.erase(piece.key);
            float py = b.full_width ? in_place(piece.box.ylo, piece.box.yhi) : b.ay;
            HudBox box{piece.box.xlo, piece.box.xhi, piece.box.ylo, piece.box.yhi, b.ax, py};
            hud_boxes.push_back(box);
            claimed.push_back(box);
            shrink(piece.first, piece.count, b.ax, py, k);
            if (b.full_width) mark_on_bar(piece.first);
        }
    }
}

#include "probe.inc"
// The canopy over the pier and the pizzeria sign are in world space.
// Keep interaction marks below their painted lettering, even as the
// camera pans and the exclamation mark bobs. Only project faces using
// this portion of the atlas, from this scene and in the current frame.
struct Awning {
    struct Edge {float l,r,t,b;};
    std::vector<Edge> parts;
    uint64_t frame=0;
    void read(const DrawRec& d,const composition::Layer& a){
        if(!a.perspective || d.color->height!=400)return;
        const bool food=a.hash==0xf4f94b6e90bc95e9ULL || a.hash==0x97b34cfdea96915fULL;
        if(!food && a.hash!=0x1e785e86e4bad934ULL && a.hash!=0xb9ee4b0aa2036425ULL)return;
        const float u0=food?433.f:889.f,u1=food?514.f:1026.f;
        const float v0=food?123.f:88.f,v1=food?151.f:116.f;
        if(frame!=use_clock){frame=use_clock;parts.clear();}
        const float s=float(d.color->scale),tw=float(d.color->tw)/s,th=float(d.color->th)/s;
        for(uint32_t i=d.first;i+2<d.first+d.count;i+=3){
            Edge edge{1.e6f,-1.e6f,1.e6f,-1.e6f};
            int n=0;
            for(;n<3;++n){
                auto& v=vertices[i+n];
                float u=(1.f-v.tc01[1])*a.height,t=v.tc01[0]*a.width;
                if(u<u0 || u>u1 || t<v0 || t>v1 || v.pos[3]<.001f)break;
                float px=th-(d.viewport.y+d.viewport.h*(1-v.pos[1]/v.pos[3])*.5f)/s;
                float py=(tw-(d.viewport.x+d.viewport.w*(1+v.pos[0]/v.pos[3])*.5f)/s)*240.f/tw;
                edge.l=std::min(edge.l,px);edge.r=std::max(edge.r,px);
                edge.t=std::min(edge.t,py);edge.b=std::max(edge.b,py);
            }
            if(n==3 && edge.r>=0 && edge.l<=428 && edge.b>=0 && edge.t<=240 &&
               edge.b-edge.t>3.f && parts.size()<256)parts.push_back(edge);
        }
    }
    float ceiling(const composition::Layer& a) const {
        float limit=3;
        if(frame!=use_clock)return limit;
        for(const auto& part:parts) {
            if(part.l>=a.x1 || part.r<=a.x0 || part.t>a.y0+15 || part.b>a.y1-7)continue;
            // Last two UV rows form the dark trim rather than the lettering.
            limit=std::max(limit,part.b-.085f*(part.b-part.t));
        }
        return limit;
    }
} awning;


// Coach and GO are 3D draws, not a bottom-screen button.
static uint64_t coach_clock = UINT64_MAX, coach_mark_clock = UINT64_MAX;
static float coach_x = 0, coach_y = 0, coach_mark_x = 0;
void end_draw() {
    if (cur_skip) return;
    cur.count = uint32_t(vertices.size()) - cur.first;
    cur.fg_offset=UINT32_MAX;cur.district=false;
    if (cur.count && (cur.color->height==320 || cur.color->height==400)) {
        auto &a=current_layer; a.count=cur.count;
        a.x0=a.y0=1.e7f; a.x1=a.y1=-1.e7f;
        a.alpha=vertices[cur.first].color[3];
        a.perspective=std::fabs(vertices[cur.first].pos[3]-1.f)>1.e-4f;
        if(!a.perspective) {
            float s=float(cur.color->scale),tw=float(cur.color->tw)/s,th=float(cur.color->th)/s;
            const bool lines=cur.color->height==320 && cur.count%6==0 &&
                    (a.hash==0x7f8bcf8614a9db55ULL || a.hash==0xea9784a49cce8039ULL);
            float x0=1.e7f,y0=1.e7f,x1=-1.e7f,y1=-1.e7f;
            for(uint32_t i=cur.first;i<cur.first+cur.count;++i){
                auto p=vertices[i].pos;
                float x=th-(cur.viewport.y+cur.viewport.h*(1-p[1])*.5f)/s;
                float y=(tw-(cur.viewport.x+cur.viewport.w*(1+p[0])*.5f)/s)*240.f/tw;
                a.x0=std::min(a.x0,x);a.x1=std::max(a.x1,x);
                a.y0=std::min(a.y0,y);a.y1=std::max(a.y1,y);
                if(lines){
                    x0=std::min(x0,x);y0=std::min(y0,y);x1=std::max(x1,x);y1=std::max(y1,y);
                    if((i-cur.first)%6==5){
                        composition::glyph(x0,y0,x1,y1);
                        x0=y0=1.e7f;x1=y1=-1.e7f;
                    }
                }
            }
            // The fifth selected answer uses an offset highlight, while
            // the caption and native input stay on the original baseline.
            if(cur.color->height==320 && gift::showing && cur.viewport.w>0 &&
               ((a.hash==0x36de8ba0a39c1b3aULL && a.count==42 && a.x0>19 && a.x0<21 && a.y1>234 && a.y1<236) ||
                (a.hash==0xbd7d5af9df9c9369ULL && a.x0>22 && a.x0<24 && a.y0>195 && a.y0<197))){
                const float shift=22.f*tw*s/(240.f*cur.viewport.w);
                for(uint32_t i=cur.first;i<cur.first+cur.count;++i)
                    vertices[i].pos[0]+=shift;
                a.y0-=11; a.y1-=11;
            }
        }else if(cur.color->height==400 && composition::active() &&
            (a.hash==0x14dcc411d570d6b2ULL || a.hash==0x2f771984b942b543ULL ||
                a.hash==0xe350d8631d71228bULL ||
                (coach_clock==use_clock && a.width==512 && a.height==512 && a.format==13 && a.count==6) ||
                a.hash==0xd24ac41da5e6445fULL || (std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_PROJECT_BOUNDS")))){
            // Both protagonists and interaction markers. The camera can drop to
            // street level and the avatar can walk behind a fixed lower HUD.
            float scale=float(cur.color->scale);
            float th=float(cur.color->th)/scale,tw=float(cur.color->tw)/scale;
            for(uint32_t i=cur.first;i<cur.first+cur.count;++i){
                auto p=vertices[i].pos;
                if(p[3]<=1.e-5f)continue;
                float x=th-(cur.viewport.y+cur.viewport.h*(1-p[1]/p[3])*.5f)/scale;
                float y=(tw-(cur.viewport.x+cur.viewport.w*(1+p[0]/p[3])*.5f)/scale)*240.f/tw;
                a.x0=std::min(a.x0,x);a.x1=std::max(a.x1,x);
                a.y0=std::min(a.y0,y);a.y1=std::max(a.y1,y);
            }
            if(a.x0>a.x1)a.x0=a.y0=a.x1=a.y1=0;
            if(a.hash==0xe350d8631d71228bULL && a.count>2000){
                coach_clock=use_clock;
                coach_x=.5f*(a.x0+a.x1);
                coach_y=a.y0;
            }
            // Only the marker immediately above this actor. The same atlas is
            // also used for the exclamation mark above the table.
            if(a.width==512 && a.height==512 && a.format==13 && coach_clock==use_clock && a.count==6 &&
               a.x1-a.x0>12 && a.x1-a.x0<66 &&
               std::abs(.5f*(a.x0+a.x1)-coach_x)<21 && a.y1<coach_y+14 &&
               a.y1>coach_y-40 && a.y1>-12 && a.y1-a.y0<65 && a.y1>a.y0+8){
                coach_mark_clock=use_clock;
                coach_mark_x=a.x0;
                if(a.y0<3 && cur.viewport.w>0 && cur.viewport.h>0){
                    // Fit the whole speech bubble into the gap above his cap.
                    // Preserve its aspect ratio, animation and depth.
                    const float k=std::clamp((coach_y-4.f)/(a.y1-a.y0),.48f,1.f);
                    const float center=.5f*(a.x0+a.x1);
                    for(uint32_t i=cur.first;i<cur.first+cur.count;++i){
                        auto p=vertices[i].pos;
                        if(p[3]<=1.e-5f)continue;
                        const float x=th-(cur.viewport.y+cur.viewport.h*(1-p[1]/p[3])*.5f)/scale;
                        const float y=(tw-(cur.viewport.x+cur.viewport.w*(1+p[0]/p[3])*.5f)/scale)*240.f/tw;
                        p[1]+=(center-x)*(1-k)*2.f*scale*p[3]/cur.viewport.h;
                        p[0]-=(3.f+(y-a.y0)*k-y)*2.f*scale*p[3]*tw/(240.f*cur.viewport.w);
                    }
                    a.x0=center+(a.x0-center)*k;a.x1=center+(a.x1-center)*k;
                    a.y1=3.f+(a.y1-a.y0)*k;a.y0=3.f;
                }
            }
            // Quest and speech marks are camera-facing sprites. At a high
            // counter the top of a flag can disappear. Keep its tail above
            // the actor's head and progressively fit it to the room left.
            // Work in homogeneous coordinates so its depth is unchanged.
            const float floorY=a.hash==0xd24ac41da5e6445fULL?awning.ceiling(a):3.f;
            if(a.hash==0xd24ac41da5e6445fULL && cur.count==6 && a.y0<floorY && a.y1>=12 &&
               a.y1-a.y0>12 && a.y1-a.y0<72 && a.x0<425 && a.x1>3) {
                const float k=std::max(.58f,(a.y1-floorY)/(a.y1-a.y0));
                const float cx=.5f*(a.x0+a.x1);
                const float y=std::max(3.f,std::min(floorY,a.y1+4.f-k*(a.y1-a.y0)));
                const float w=k*(a.x1-a.x0);
                if(w>6.f && w<92.f) {
                    const float x=std::clamp(cx-w*.5f,3.f,425.f-w);
                    for(uint32_t i=cur.first;i<cur.first+cur.count;++i){
                        auto p=vertices[i].pos;
                        if(p[3]<=1.e-5f)continue;
                        float u=th-(cur.viewport.y+cur.viewport.h*(1-p[1]/p[3])*.5f)/scale;
                        float v=(tw-(cur.viewport.x+cur.viewport.w*(1+p[0]/p[3])*.5f)/scale)*240.f/tw;
                        p[1]+=(x+(u-a.x0)*k-u)*2.f*scale*p[3]/cur.viewport.h;
                        p[0]-=(y+(v-a.y0)*k-v)*2.f*scale*p[3]*tw/(240.f*cur.viewport.w);
                    }
                    a.x0=x;a.x1=x+w;a.y1=y+k*(a.y1-a.y0);a.y0=y;
                }
            }
        }else a.x0=a.y0=a.x1=a.y1=0;
        // Keep the native camp title clear of GO during the entrance animation.
        if(!a.perspective && coach_mark_clock==use_clock && cur.color->height==400 &&
           a.width==64 && a.height==256 && a.format==13 && a.count==24 &&
           a.x0<=1 && a.y0<52 && a.x1>coach_mark_x && a.y1-a.y0>46 && a.y1-a.y0<50 && cur.viewport.w>0){
            const float dy=154.f-a.y0;
            for(uint32_t i=cur.first;i<cur.first+cur.count;++i){
                auto p=vertices[i].pos;
                p[0]-=dy*2.f*float(cur.color->tw)/(240.f*cur.viewport.w);
            }
            a.y0+=dy;a.y1+=dy;
        }
        // Park the spell label clear of the hexagon, including its entry frames.
        if(composition::active() && cur.color->height==320 && composition::spell_label(a)) {
            const float k=composition::label_ratio(a);
            float s=float(cur.color->scale),tw=float(cur.color->tw)/s;
            float left=318-(a.x1-a.x0)*k;
            for(uint32_t i=cur.first;i<cur.first+cur.count;++i){
                auto &p=vertices[i].pos;
                float x=320-(cur.viewport.y+cur.viewport.h*(1-p[1])*.5f)/s;
                float y=(tw-(cur.viewport.x+cur.viewport.w*(1+p[0])*.5f)/s)*240.f/tw;
                p[1]+=(left+(x-a.x0)*k-x)*2*s/cur.viewport.h;
                p[0]-=(1+(y-a.y0)*k-y)*2*s/cur.viewport.w*tw/240.f;
            }
        }
        if(composition::active())awning.read(cur,a);
        probe_uv(cur,a);
        probe_cells(cur,a);
        a.zombieDial=false;
        if(cur.color->height==400 && composition::zombie::dialSheet(a) && cur.count%6==0){
            for(uint32_t i=cur.first;i<cur.first+cur.count;i+=6){
                if(composition::zombie::dialCell(&vertices[i])){a.zombieDial=true;break;}
            }
        }
        cur.layer=a;
        if(a.width==512 && a.format==1 && std::getenv("YKW3_TEST_DATA")){
            static int uvLogs=0;
            if(uvLogs<6 || cur.color->height==320 && uvLogs<14){
                ++uvLogs;
                float ux=10,uy=10,vx=-10,vy=-10;
                for(uint32_t i=cur.first;i<cur.first+cur.count;++i){
                    auto &tc=vertices[i].tc01;
                    ux=std::min(ux,tc[0]);uy=std::min(uy,tc[1]);
                    vx=std::max(vx,tc[0]);vy=std::max(vy,tc[1]);
                }
                LOG("film uv: target=%u t=%u %u  uv=%.6f %.6f ... %.6f %.6f",cur.color->height,a.width,a.height,
                   ux,uy,vx,vy);
            }
        }
        if(cur.color->height==320 && cur.color->width==240 && composition::active() && composition::keep(a)){
            PipelineKey k{};
            k.blend=1;k.color_mask=15;
            // premultiplied output from straight RGB: src.a / (1-src.a), 1 / (1-src.a)
            k.blend_cfg=0x71760000u;
            cur.fg_pipeline=pipeline(k);
        }
        composition::add(cur.color->height==400,a);
    }
    if (cur.count && cur.color->height == 400 && cur_ky != 1.0f && draw_geom.valid) {
        // rough place: an element that moves a little (a bar filling) is still the same one
        uint64_t qx = uint64_t(int((draw_geom.xlo + 2.0f) * 10.0f)), qy = uint64_t(int((draw_geom.ylo + 2.0f) * 10.0f));
        uint64_t key = (uint64_t(cur_tex0) * 0x9E3779B97F4A7C15ull) ^ (uint64_t(cur.count) * 0xC2B2AE3D27D4EB4Full) ^ (qx << 16 | qy);
        placed.push_back({cur.first, cur.count, draw_geom, cur_ky, 1, 0, 0, false, key});
    }
    float hud = hud_scale();
    if (cur.count && hud < 1.0f && cur.color->height == 400 && top_has_3d()) scale_hud(cur.first, cur.count, hud);
    if (cur.count) {
        cur.tris = cur_tris, cur.match = match_key(cur);
        batch.push_back(cur);
    }
}

// Make space for the touch controls by relocating real upper-screen 2D layers and
// the name-selection camera. Skip the game world's perspective geometry everywhere else.
#include "map_layout.inc"
static bool nameScene=false,bookScene=false,itemScene=false,trophyScene=false,battleStrip=false;
static bool resultsBackdrop=false;
// The page marker keeps the same 24x24 atlas cell as it squashes.
// The warnings and full-width tutorial ribbons use different positions.
static bool lower_page_marker(const DrawRec& d) {
    const auto& a=d.layer;
    if(a.hash!=0x36de8ba0a39c1b3aULL || d.count!=6 || a.perspective ||
       a.x0<375.f || a.x0>396.f || a.y0<196.f || a.y1<220.f ||
       std::abs(a.x1-a.x0-24.f)>.2f || a.y1-a.y0>25.f)return false;
    float u0=512.f,u1=0.f,v0=256.f,v1=0.f;
    for(uint32_t i=d.first;i<d.first+6;i++){
        const auto tc=vertices[i].tc01;
        const float u=(1-tc[1])*a.height,v=tc[0]*a.width;
        u0=std::min(u0,u);u1=std::max(u1,u);
        v0=std::min(v0,v);v1=std::max(v1,v);
    }
    // protect_expression has inset all four UV edges by 0.32 texels.
    return std::abs(u0-216.f)<.65f && std::abs(u1-240.f)<.65f &&
           std::abs(v0)<.65f && std::abs(v1-24.f)<.65f;
}
void integrated_layers() {
    bool names=false,portrait=false,result=false;
    using Page=composition::Page;
    const auto page=composition::page();
    bool changing=page==Page::SwitchHero;
    bool friends=page==Page::Friends || page==Page::Pad || changing;
    bool instruction=false;
    float moveY=0,noticeEdge=-1;
    bool profile=page==Page::Library || page==Page::Team || page==Page::Collection;
    for(auto &d:batch) if(d.color->height==400) {
        // A character may span several GPU batches. Detect its backdrop before
        // the first 3D pass and reset at the next top LCD transfer.
        nameScene|=d.layer.hash==0x454161c10dc933f4ULL;
        bookScene|=d.layer.hash==0x633dd585fc2987bfULL && d.layer.x1-d.layer.x0>416;
        resultsBackdrop|=d.layer.hash==0x7066e0e067ec59feULL && !d.layer.perspective && d.layer.x1-d.layer.x0>416;
        // The last two native rows of the portrait rims lie below the old
        // LCD. Move the entire group (face, name, health and soul) together.
        battleStrip|=d.layer.hash==0xc9cf23302b59d8baULL && d.layer.y0>195 && d.layer.x1-d.layer.x0>=420;
        names|=d.layer.hash==0x9497954b26129119ULL;
        portrait|=d.layer.hash==0xff7a172e31397925ULL;
        result|=d.layer.hash==0x433bf7ccb1795772ULL;
        if(page==Page::Other && d.layer.hash==0xaba6add3340884c1ULL && d.layer.x0<=1 &&
           d.layer.x1>=427 && d.layer.y0>20 && d.layer.y1<219)noticeEdge=d.layer.y1;
        if(page==Page::Map && d.layer.hash==0xaba6add3340884c1ULL && d.layer.x1-d.layer.x0>375 &&
           d.layer.y0>21 && d.layer.y0<105 && d.layer.y1-d.layer.y0<=115) {
            instruction=true;
            moveY=10.f-d.layer.y0;
        }
    }
    BattleCallout callout;
    FriendsLayout party;
    if(page==Page::Friends || page==Page::Pad)party.prepare();
    MapNames local;
    local.prepare(page);
    for(auto& d:batch){
        if(d.color->height==320 && d.count && !d.layer.perspective) {
            // The PC action ring replaces the hand at the native side buttons.
            // Keep the hand on the grid, the bench and the selection dialogs.
            if(page==Page::Battle){
                const int slot=composition::battle_cursor(d.layer);
                if(((slot>=0 && slot<4) || slot==5) && std::any_of(batch.begin(),batch.end(),[](const auto& draw){
                    const auto& a=draw.layer;
                    return draw.color->height==320 && a.hash==0xe0a19bcd9134d166ULL &&
                           a.x0<1 && a.x1>=73 && a.x1<85 && a.y1>99 && a.y1<110;
                }) && std::none_of(batch.begin(),batch.end(),[](const auto& draw){
                    return draw.layer.hash==0x6122bdaaa5aa67e4ULL;
                })){
                    move_rect(d,d.first,d.count,1,1,-400.f,0.f);
                    continue;
                }
            }
            arrange_map_controls(d,page,local);
            continue;
        }
        if(d.color->height!=400 || d.color->margin==0)continue;
        auto& a=d.layer;
        if(!a.perspective && d.count && a.format==13 &&
           composition::raft::part(a.hash)==composition::raft::Title) {
            const auto fit=composition::raft::banner(map_bounds(d,d.first,d.count));
            move_rect(d,d.first,d.count,fit.scale,fit.scale,fit.dx,fit.dy);
            continue;
        }


        if(composition::stacked_movie(a)){
            // Preserve all 480 movie rows in the 5x colour target.
            // Frontend::credits restores the aspect ratio of both planes.
            move_rect(d,d.first,d.count,1.f,.5f,0,0);
            continue;
        }
        if(!a.perspective && d.count) {
            protect_expression(d);
            if(fit_tutorial(d))continue;
        }
        // The small running gauge is on the watch atlas too. Its emitting
        // character can enter the clock's bounding box. Keep the two batches
        // separate so that the gauge never jumps to the clock's pivot.
        if(!a.perspective && a.hash==0x3c24a5654947aa87ULL &&
           d.count>=6 && d.count<=42 && !(d.count%6)){
            const auto body=map_bounds(d,d.first,6);
            if(std::abs(body.x1-body.x0-22.f)<.3f && std::abs(body.y1-body.y0-21.f)<.3f){
                // Use the entire alpha mask of each 6 or 7 pixel segment.
                // A fixed inset would flatten the illuminated corners.
                constexpr float k=.93f;
                move_rect(d,d.first,d.count,k,k,(body.x0+body.x1)*.5f*(1.f-k),
                          (body.y0+body.y1)*.5f*(1.f-k));
                continue;
            }
        }
        // The two quest completion stamps are separate from the notebook
        // text. Move the rectangular stamp onto the bottom of the photo,
        // and fit the circular seal in the margin between the binder rings.
        if(!a.perspective && a.hash==0x10e6fc198d017792ULL && d.count==6){
            if(std::fabs(a.x0-54.f)<.5f && std::fabs(a.y0-139.f)<.5f){
                move_rect(d,d.first,6,1.f,1.f,-3.f,-23.f);
                continue;
            }
            if(std::fabs(a.x0-326.f)<.5f && std::fabs(a.y0-72.f)<.5f){
                move_rect(d,d.first,6,.5f,.5f,15.f-.5f*a.x0,51.f-.5f*a.y0);
                continue;
            }
        }
        // The mission ribbon spans the entire widened scene. Its last quad
        // is the edge artwork, not another strip of the backdrop. Restore its
        // native aspect ratio and keep the neighbour's pixels out of the rim.
        if(!a.perspective && a.hash==0x04c17a6efd110441ULL && d.count==18 &&
           a.x0<=.25f && a.x1>427 && a.y0>210.f && a.y1-a.y0<30.f){
            const auto tag=map_bounds(d,d.first+12,6);
            if(tag.x0<.25f && tag.x1>50 && tag.x1<52 && tag.y1-tag.y0>28.f){
                inset_cell(d.first+12,a,.32f);
                move_rect(d,d.first+12,6,48.f/(tag.x1-tag.x0),1.f,0.f,0.f);
            }
            continue;
        }
        if(!a.perspective && page==Page::Map && d.count && a.hash==0xea9784a49cce8039ULL &&
           a.x0>=71 && a.x0<=78 && a.y0>=220 && a.y1-a.y0<17){
            move_rect(d,d.first,d.count,1.f,1.f,61.f-a.x0,0.f);
            continue;
        }
        // Clock/radar: the rim, face, moving hand, rank tab, eye and
        // weather glyph have different draw calls but one common pivot.
        // Anchor after widening. Scaling their individual bounds would
        // pull the hand away from its pivot during the sweep.
        auto placeClock=[&](uint32_t first,uint32_t count){
            constexpr float k=.85f;
            move_rect(d,first,count,k,k,422.f*(1.f-k),6.f*(1.f-k));
        };
        if(a.zombieDial){
            for(uint32_t i=d.first;i+6<=d.first+d.count;i+=6){
                if(!composition::zombie::dialCell(&vertices[i]))continue;
                const auto cell=map_bounds(d,i,6);
                if(cell.x0>=338 && cell.x1<=431 && cell.y0>=-3 && cell.y1<=79)
                    placeClock(i,6);
            }
        }
        if(!a.perspective && d.count && composition::zombie::objective(a.hash) &&
           a.x0>300 && a.x1<=431 && a.y0>=55 && a.y1<166){
            move_rect(d,d.first,d.count,1,1,-6.f,0.f);
            continue;
        }
        if(!a.perspective && d.count && a.hash==0x3c24a5654947aa87ULL &&
           a.x0>=338 && a.x1<=431 && a.y0>=-3 && a.y1<=79) {
            placeClock(d.first,d.count);
            continue;
        }
        if(d.count && callout.handle(d,page))continue;
        if(d.count && battle_layout(d,page))continue;
        if(!a.perspective && d.count && arrange_world(d))continue;
        float scale=1, ox=0,oy=0,dx=0,dy=0;
        const bool backdrop=a.hash==0x090640c9b93f947aULL || a.hash==0x2382b54621986309ULL
                            || a.hash==0x667bd3c01d5e3a4eULL;
        if((friends||profile) && (backdrop || a.hash==0x0963a87f7c441522ULL))continue;
        // The game slides the previous objective just below the main LCD.
        // Leave it offscreen rather than shrinking it into the new party.
        if(changing && !a.perspective && a.y0>207 &&
           (a.hash==0x04c17a6efd110441ULL || a.hash==0xea9784a49cce8039ULL))continue;
        if((friends||profile) && a.hash && !a.perspective && a.x0<=0 && a.x1>=428 && a.y0<=0 && a.y1>=240)continue;
        // The spinning vacuum precedes its item card. Align all three model
        // textures with the card's centre, even in separate GPU batches.
        // Neither the normal vacuum app nor battle rewards match both tests.
        if(resultsBackdrop && a.perspective && (a.hash==0x292ea833c47af17cULL ||
           a.hash==0x0f0fa80e94f7f48bULL || a.hash==0x2a9ed1063de01a3eULL)){
            dx=-90.f;
        }else if(instruction && !a.perspective && a.hash && a.y0>8 && a.y1<235 &&
           a.hash!=0xd113cc6e838fae59ULL) {
            dy=moveY;
        }else if(friends || profile) {
            // The patterned wallpaper and its angled banner keep filling the panel.
            // Move the real 3D meshes, localized font quads, gauge, front / back
            // portraits and their effects together, without redrawing a small LCD.
            bool banner=!a.perspective && a.y0<14 && a.y1<=49;
            if(changing && banner){
                // Keep the ribbon spanning the entire window. Its top edge
                // is at y=0, while the rank badge sits just above the frame.
                scale=.69f;
                dx=a.hash==0x1860ba4a510975dbULL?0.f:3.f;
                dy=a.hash==0x1860ba4a510975dbULL?0.f:9.f;
            }else if(friends) {
                if(!changing)party.align(d);
                scale=banner?.497f:.478f;
                dx=banner?5.f:3.f;dy=banner?7.f:50.f;
                if(banner && page==Page::Pad){
                    // The rank badge overhangs its ribbon by ten native pixels.
                    // Anchor the strip to the window, keeping the badge inside.
                    if(a.hash==0x2eb17538739b2313ULL && a.x1-a.x0>425){
                        move_rect(d,d.first,d.count,428.f/(a.x1-a.x0),.59f,0,0);
                        continue;
                    }
                    dx=3.f;dy=5.5f;
                }
            }else if(banner){
                scale=.717f;dx=0;dy=0;
                // Rank type, number and face originally start on or just
                // outside the old LCD edge. Preserve their entire outlines.
                if(a.hash==0x5338025df192f34eULL && a.x0>=180 && a.y0<2)dy=2.6f;
                if(a.x0>=-.1f && a.x0<=16 && std::fabs(a.x1-a.x0-44.f)<.2f &&
                   std::fabs(a.y1-a.y0-44.f)<.2f)dx=3.f,dy=2.4f;
            }else{
                scale=page==Page::Team?.66f:.528f;
                dx=4;oy=134;dy=-19;
            }
            if(!banner){
                // Off-canvas status pages are still submitted by the game. Keep
                // them clipped while rendering the slide between pages 1/2/3.
                auto &sc=d.scissor;
                int off=int((428-(dx+428*scale))*d.color->scale);
                int iy=std::max(sc.y,off);
                sc.h=std::max(0,std::min(sc.y+sc.h,int((428-dx)*d.color->scale))-iy);
                sc.y=iy;
            }
        }else if(page==Page::Viewer && !a.perspective && a.hash==0x5338025df192f34eULL &&
                 a.y0<2 && a.y1<38 && a.x0>=180){
            dy=3.1f;
        }else if(page==Page::Viewer && !a.perspective && a.x0>=-.1f && a.x0<=16 &&
                 std::fabs(a.y0)<.1f && std::fabs(a.x1-a.x0-44.f)<.2f && std::fabs(a.y1-44.f)<.2f){
            dx=4.f;dy=3.f;
        }else if(result && a.hash==0x5338025df192f34eULL && a.y0>216 && a.x0>314){
            dx=-90;dy=-4;
        }else if(result && a.y0>32 && a.y1<234 && a.x1-a.x0<425 &&
              !(a.hash==0x433bf7ccb1795772ULL && a.x0>275 && a.y0<10)){
            scale=.526f;ox=0;oy=134;dx=5;dy=-12;
        }else if(!a.perspective && a.hash==0x84f0bd1154260362ULL &&
                a.y0>=208 && a.x0>=330 && a.x1>425 && a.count==12){
            // The edge-cropped hint repeats the actual FIRE control. The latter
            // now lives on this same canvas and is itself clickable.
            dx=144.f;
        }else if(battleStrip && !a.perspective && a.y0>199 && a.y1<270 && a.x1-a.x0<410) {
            dy=-5.f;
        }else if(a.hash==0xc9cf23302b59d8baULL && a.x0>=366 && a.x0<428 && a.y0>5 && a.y1<95){
            // Enemy positions line up with the interactive formation below.
            dx=-14;
        }else if(a.hash==0xa4192282b385104fULL && a.x0>4 && a.x1<424 && a.y1>135){
            scale=.736f;ox=214;oy=0;dy=-1.5f;
        }else if(a.hash==0x548ba0be357f0acdULL && a.y0>198 && a.y1<242) {
            const bool coins=a.x0>=213 && a.x1<285;
            scale=.61f;ox=(a.x0+a.x1)*.5f<214||coins?0.f:428.f;oy=219;
            dx=coins?-37.f:(ox==0?-4.f:-8.f);
        }else if(a.hash==0x1218d39e9d04064dULL){
            scale=.466f;ox=210;oy=120;dx=-129;dy=-19;
        }else if(a.hash==0x303bf75e9f81096fULL || a.hash==0xed224bdbfcd7bfdcULL ||
                 a.hash==0x975d6dec1a6e458cULL){
            scale=.465f;ox=214;oy=120;dx=-134;dy=-10;
        }else if(a.hash==0x5af848e636e74281ULL && a.y0<2){
            itemScene=true;
            scale=.80f;ox=0;oy=0;dx=6;dy=2;
        }else if(a.hash==0xf64ed659b5baaf2bULL && a.y0<13){
            trophyScene=true;
        }else if(itemScene && ((a.y0>=37 && a.y1<=230) ||
                 (a.y0>=28 && a.y1<=46 && a.x0>=270 && a.x1<=385 && a.count==6))) {
            // Equipped-by badges vary with the wearer and the language.
            // Apply the same transform as the item card beneath them.
            scale=.54f;ox=214;oy=132;dx=-110;dy=-15;
        }else if(trophyScene && a.y0>=38 && a.y1<=242) {
            scale=.70f;ox=214;oy=138;dy=-34;
        }else if(bookScene && (a.perspective || a.x1-a.x0<414)) {
            scale=.552f;ox=220;oy=120;dx=-100;dy=-6;
        }else if(nameScene && a.perspective) {
            scale=.736f;ox=214;oy=100;dx=-112;dy=-29;
        }else if(names && portrait) {
            if(a.hash==0xff7a172e31397925ULL){
                // Both portraits are already on the two selectable identities.
                dx=-536;
            }else if((a.hash==0x9497954b26129119ULL || a.hash==0x7f8bcf8614a9db55ULL) && a.y0>176){
                scale=.77f;ox=214;oy=213;dx=-118;dy=-23;
            }else continue;
        }else if(names && !portrait && a.y0>188 &&
                 (a.hash==0x9497954b26129119ULL || a.hash==0x7f8bcf8614a9db55ULL)){
            // Public-name notice and pennant overlap in the source.
            dy=8.f;
        }else if(noticeEdge>0.f && a.hash==0x36de8ba0a39c1b3aULL && d.count==6 &&
                 a.x0>344 && a.x0<348 && a.x1>368 && a.x1<372 && a.y1>=noticeEdge-4 && a.y1<=noticeEdge+15){
            // Preserve the animated page cue fully inside the blue ribbon.
            dx=19.f;dy=-13.f;
        }else if(lower_page_marker(d)){
            // Anchor the point of the animated quad, also during its squash.
            // Widescreen grouping can shift only the narrow frames by 14.
            // Use the final vertices, not the pre-grouping bounds in d.layer.
            const auto shown=map_bounds(d,d.first,d.count);
            const float edge=std::min(shown.y1-7.9f,227.25f);
            move_rect(d,d.first,d.count,.9f,.9f,399.f-.9f*shown.x1,edge-.9f*shown.y1);
            continue;
        }else continue;
        for(uint32_t i=d.first;i<d.first+d.count;i++){
            auto p=vertices[i].pos;
            p[1]=p[1]*scale+((ox/214.f-1)*(1-scale)+dx/214.f)*p[3];
            p[0]=p[0]*scale+((1-oy/120.f)*(1-scale)-dy/120.f)*p[3];
        }
    }
    local.report();
}

// RGBA copy of the actionable bottom sprites. Its alpha holds accumulated coverage, so
// the frontend draws them without showing the second LCD wallpaper. GPU only, no readback.
// Use the original texture samplers, TEV constants and clip boxes, in original stacking order.
// Capture the neighbourhood before the 3DS frame, tabs and gradient are
// painted over its edges. This keeps the original stylus layer intact.
// The four rotating GPU surfaces follow the same lifetime as the foreground.
struct DistrictLayer {
    SDL_GPUTexture *tex[4]{};
    composition::District current{};
    uint32_t width=0,height=0,slot=0;
    void copy(SDL_GPUCommandBuffer *cmd,const DrawRec& d) {
        const auto *s=d.color;
        if(!s || !s->tex || s->height!=320 || s->width!=240 || s->margin || s->samples)return;
        if(width && (s->tw!=width || s->th!=height))return;
        width=s->tw;height=s->th;
        if(!tex[slot])tex[slot]=make_texture(width,height,SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                               SDL_GPU_TEXTUREUSAGE_COLOR_TARGET|SDL_GPU_TEXTUREUSAGE_SAMPLER);
        if(!tex[slot])return;
        SDL_GPUTextureLocation from{},to{};
        from.texture=s->tex;to.texture=tex[slot];
        auto *pass=SDL_BeginGPUCopyPass(cmd);
        SDL_CopyGPUTextureToTexture(pass,&from,&to,width,height,1,false);
        SDL_EndGPUCopyPass(pass);
        current={tex[slot],int(width),int(height),d.districtX,d.districtY,d.largeDistrict,d.districtRatio};
    }
    void advance() {
        if(current.texture)slot=(slot+1)%4;
        current={};
    }
} districtLayer;

struct Foreground {
    SDL_GPUTexture *tex[4]{};
    uint32_t w=0,h=0;
    int slot=0;
    bool started=false;
    float firstRow=0,lastRow=240;
    bool description=false,bagGrid=false;
    void project() {
        // Copy only the 2D vertices. The extra margin is GPU-only and never
        // changes what the game reads or the original 320 x 240 input grid.
        bool railway=false;
        // Called after interpolation, so the main-frame triangle IDs stay valid.
        for(auto& d:batch){
            if(!d.fg_pipeline || d.color->height!=320 || !d.count)continue;
            if(composition::railway::strip(d.layer))railway=true;
            // Preserve the live route including the moving station marker,
            // before the native shortcut sprites overlap its lower edge.
            if(railway && (d.layer.hash==0xdb1482cb57756bdaULL ||
                           composition::railway::tab(d.layer))){
                d.district=true;
                railway=false;
            }
            // Blasters T emits the signal key immediately after its floor
            // plan and live markers. Preserve this surface before the HUD.
            if(d.layer.hash==0x8667e308ebd3498cULL && std::abs(d.layer.x0-280)<.5f &&
               std::abs(d.layer.y0-154)<.5f && d.layer.x1>319 && std::abs(d.layer.y1-200)<.5f)
                d.district=true;
            const auto &v=d.viewport;
            float margin=float(composition::bleed*d.color->scale);
            float w=float(d.color->tw),h=float(d.color->th);
            d.fg_offset=uint32_t(vertices.size());
            for(uint32_t i=d.first;i<d.first+d.count;i++){
                GpuVertex copy=vertices[i];
                auto p=copy.pos;
                p[0]=(v.w*p[0]+(2*v.x+v.w-w)*p[3])/(w+2*margin);
                p[1]=(v.h*p[1]+(h-2*v.y-v.h)*p[3])/(h+2*margin);
                // Sample just the original instruction, with transparency,
                // using the 24px gutter rather than a rectangle of wallpaper.
                if(composition::spell_label(d.layer))
                    p[0]+=44.f*d.color->scale/(w+2*margin);
                // A pointer can extend to the left of the board. Isolate
                // its sprite from the deactivated labels under the grid.
                if(composition::clean_level(d.layer)){
                    // A sliding level badge must stay separate from the
                    // gesture surface and the live B button below it.
                    constexpr float pad=composition::bleed;
                    const float x=(1+p[1])*(160+pad)-pad;
                    const float y=(1-p[0])*(120+pad)-pad;
                    p[1]=(pad+6+(x-d.layer.x0)*.62f)/(160+pad)-1;
                    p[0]=1-(pad-21.6f+(y-d.layer.y0)*.62f)/(120+pad);
                }
                if(composition::item_pointer(d.layer)){
                    constexpr float pad=composition::bleed;
                    float x=(1+p[1])*(160+pad)-pad;
                    float y=(1-p[0])*(120+pad)-pad;
                    p[1]=(pad+185+(x-d.layer.x0)*.62f)/(160+pad)-1;
                    p[0]=1-(pad-22+(y-d.layer.y0)*.62f)/(120+pad);
                }
                vertices.push_back(copy);
            }
            // Some cells touch their neighbours, e.g. the letters in Switch.
            // Avoid pulling those neighbours through the bilinear filter at
            // the four fractional edges of a foreground sprite. Leave source
            // grid, map, 3D meshes, repeat samplers and custom quads alone.
            const auto &a=d.layer;
            if((a.hash!=0x9f2840c242dda948ULL && a.hash!=0xdb1482cb57756bdaULL && a.hash!=0x36ec73bb3b964113ULL
                 && a.hash!=0x9b914890bc6e6271ULL && a.hash!=0x0f375d75c302b02dULL
                 && !(a.hash==0x36de8ba0a39c1b3aULL && a.x1-a.x0>=223 && a.y1-a.y0>25 && a.y1-a.y0<=60)
                 && a.hash!=0x4ef6fb45c63d0428ULL && a.hash!=0x4a9a7811e2fda27dULL
                 && !(a.hash==0xf5b229d306ef6d3fULL && a.x1-a.x0<256.f))
                    || d.count%6 || !a.width || !a.height || a.perspective)continue;
            for(uint32_t idx=d.fg_offset;idx<d.fg_offset+d.count;idx+=6)
                inset_cell(idx,a,a.hash==0xf5b229d306ef6d3fULL && d.count>6?.415f:.22f);
        }
    }
    void render(SDL_GPUCommandBuffer *cmd,SDL_GPUBuffer *vbuf) {
        SDL_GPURenderPass *p=nullptr;
        for(const auto& d:batch){
            const auto &a=d.layer;
            // The map frame is submitted after the terrain, text and pins.
            // Start anew here so area tiles never sit behind extracted shortcuts.
            if(d.district && (a.hash==0x8667e308ebd3498cULL ||
                              a.hash==0xdb1482cb57756bdaULL || composition::railway::tab(a))){
                if(p){SDL_EndGPURenderPass(p);p=nullptr;}
                started=false;
            }
            if(d.color->height==320 && (a.hash==0x36de8ba0a39c1b3aULL || a.hash==0x73ae1fe39fd41c80ULL ||
               a.hash==0xdb1482cb57756bdaULL) &&
               a.x0<=1 && a.y0<=1 && a.x1>=319 && a.y1>=239) {
                if(p){SDL_EndGPURenderPass(p);p=nullptr;}
                // Discard the covered menu when starting a modal foreground.
                started=false;
            }
            if(d.color->height!=320)continue;
            // PICA masks delimit a scrolling list. Reapply the same bounds to its transparent
            // replay, including the partially visible first and last lines during scrolling.
            if(a.hash==0x3c24a5654947aa87ULL && a.x0<=1 && a.x1>=319) {
                if(a.y0<0 && a.y1>0)firstRow=a.y1;
                if(a.y0>80 && a.y1>=239)lastRow=a.y0;
                continue;
            }
            // On the medal list a backing and a live, localized line are
            // drawn before the opaque ribbon. In a transparent replay the
            // ribbon itself is omitted. Clip this underlay to the list so
            // no duplicate text appears beneath the illustrated title.
            if(a.hash==0xa7f5662d6866dc32ULL && a.x0<=.25f && a.y0<=.25f &&
               a.x1>=319.75f && a.y1>=207.5f && a.y1<=208.5f &&
               (composition::page()==composition::Page::Library ||
                composition::page()==composition::Page::Collection ||
                composition::page()==composition::Page::Team))firstRow=std::max(firstRow,22.f);
            if(a.hash==0x78a49397a3ec131cULL || a.hash==0x679cebd33c177aa7ULL || (a.hash==0x36de8ba0a39c1b3aULL && a.y0<=1 && a.y1>=239) ||
               (a.hash==0x9f2840c242dda948ULL && a.y0>=207 && a.y1>234) ||
               (a.hash==0xa7f5662d6866dc32ULL && ((a.x0>220 && a.y1<28) || (a.y0>20 && a.y0<28 && a.y1>175)))){
                firstRow=0;lastRow=240;
            }
            if(a.hash==0x9f2840c242dda948ULL && a.x0<2 && a.x1>318 && a.y0>170){
                description=true;continue;
            }
            if(!d.fg_pipeline) continue;
            // The presenter stays on the weather LCD. Exclude her from
            // the isolated X button in the separate transparent replay.
            if(a.hash==0x233b04ee4029a267ULL && a.x0>=190 && a.y1>=239)continue;
            bool line=description && (a.hash==0xea9784a49cce8039ULL||a.hash==0x7f8bcf8614a9db55ULL);
            description=false;
            uint32_t W=d.color->tw,H=d.color->th;
            auto cut=d.scissor;
            // The six inventory columns occupy [16,304). The game submits
            // two extra columns for scrolling. Clip only their art, counts
            // and NEW/E badges, never the navigation arrows or bottom keys.
            if(composition::inventory_tabs(a))bagGrid=true;
            // Use the upper ribbon once. Leave the localized Inventory
            // lettering and sort indicator on transparent pixels.
            if(a.hash==0x985b090c2f3d5cfdULL && a.y0<=1 && a.y1<=25 &&
               (bagGrid || composition::page()==composition::Page::Pad))continue;
            // Keep the dropdown tip from leaking into the first row of tabs.
            if(bagGrid && a.hash==0xa7f5662d6866dc32ULL && a.y0<0 && a.x0>=113 && a.y1<=24){
                int first=int(std::round(W*(1.f-22.8f/240)));
                if(cut.x<first){
                    cut.w-=first-cut.x;
                    if(cut.w<=0)continue;
                    cut.x=first;
                }
            }
            // Adjacent Pad pages are still submitted under the two arrows.
            // Limit the app art to the four visible columns in the replay.
            const bool padEdge=a.y0>=34 && a.y1<=180 && (a.x0<16 || a.x1>304) &&
                a.hash!=0x9f2840c242dda948ULL && composition::page()==composition::Page::Pad;
            if(padEdge || (bagGrid && a.y0>=56 && a.y1<=198 &&
               (a.hash==0x380b63254add15f9ULL || a.hash==0x5338025df192f34eULL ||
                a.hash==0xa7f5662d6866dc32ULL))){
                // Rotated render target: horizontal margins use scissor Y.
                int inset=int(std::round(H/20.f));
                int start=std::max(cut.y,inset),end=std::min(cut.y+cut.h,int(H)-inset);
                if(end<=start)continue;
                cut.y=start;cut.h=end-start;
            }
            if(!line && (firstRow>0 || lastRow<240)){
                int left=std::max(cut.x,int(std::round(float(W)*(1.f-lastRow/240))));
                int right=std::min(cut.x+cut.w,int(std::round(float(W)*(1.f-firstRow/240))));
                if(left>=right)continue;
                cut.x=left;cut.w=right-left;
            }
            int extra=int(composition::bleed*d.color->scale);
            bool fullX=cut.x==0 && cut.w==int(W);
            bool fullY=cut.y==0 && cut.h==int(H);
            W+=2*extra; H+=2*extra;
            if(fullX)cut.w=int(W);else cut.x+=extra;
            if(fullY)cut.h=int(H);else cut.y+=extra;
            SDL_GPUViewport viewport{0,0,float(W),float(H),d.viewport.min_depth,d.viewport.max_depth};
            if(W!=w || H!=h) {
                if(w) continue; // a different, non-LCD pass
                w=W;h=H;
                for(auto& t:tex)t=make_texture(w,h,SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                    SDL_GPU_TEXTUREUSAGE_COLOR_TARGET|SDL_GPU_TEXTUREUSAGE_SAMPLER);
            }
            if(!p){
                SDL_GPUColorTargetInfo ct{};
                ct.texture=tex[slot];
                ct.load_op=started?SDL_GPU_LOADOP_LOAD:SDL_GPU_LOADOP_CLEAR;
                ct.clear_color={0,0,0,0};
                ct.store_op=SDL_GPU_STOREOP_STORE;
                p=SDL_BeginGPURenderPass(cmd,&ct,1,nullptr);
                started=true;
                pass_count++;
            }
            SDL_BindGPUGraphicsPipeline(p,d.fg_pipeline);
            SDL_SetGPUViewport(p,&viewport);
            SDL_SetGPUScissor(p,&cut);
            SDL_SetGPUBlendConstants(p,d.blend_const);
            SDL_GPUBufferBinding vb{vbuf,0};
            SDL_BindGPUVertexBuffers(p,0,&vb,1);
            SDL_GPUTextureSamplerBinding texs[4]={{d.tex[0],d.samp[0]},{d.tex[1],d.samp[1]},{d.tex[2],d.samp[2]},{lut_tex,nearest_clamp}};
            SDL_BindGPUFragmentSamplers(p,0,texs,4);
            SDL_PushGPUVertexUniformData(cmd,0,d.depth_map,sizeof d.depth_map);
            SDL_PushGPUFragmentUniformData(cmd,0,&d.fu,sizeof d.fu);
            SDL_DrawGPUPrimitives(p,d.count,1,d.fg_offset==UINT32_MAX?d.first:d.fg_offset,0);
        }
        if(p)SDL_EndGPURenderPass(p);
    }
    void publish() {
        composition::present(false,started?tex[slot]:nullptr,int(w),int(h),districtLayer.current);
        districtLayer.advance();
        if(started)slot=(slot+1)%4;
        started=false;firstRow=0;lastRow=240;description=bagGrid=false;
    }
} foreground;

// A depth switch ends a pass but the next pass still reads the same
// multisample attachment. Resolve only on the last pass of a contiguous
// run. Never cross a flush, colour change, or read of the resolved target.
void plan_resolves(){
    for(size_t begin=0;begin<batch.size();){
        auto* s=batch[begin].color;
        size_t end=begin;
        size_t last=begin;
        bool feedback=false;
        while(end<batch.size() && batch[end].color==s){
            const auto& d=batch[end];
            if(end>begin && d.depth!=batch[end-1].depth)last=end;
            feedback|=d.district || d.tex[0]==s->tex || d.tex[1]==s->tex || d.tex[2]==s->tex;
            ++end;
        }
        if(s->samples && s->height==400 && !feedback)
            for(size_t j=begin;j<last;j++)batch[j].keepSamples=true;
        begin=end;
    }
}
void flush() {
    if (batch.empty() && texture_uploads.empty() && surface_loads.empty() && depth_clears.empty() && !lut_upload)
        return;
    flush_count++;
    anchor_groups(); // before the vertices go to the GPU
    if(composition::active())integrated_layers();
    if (interp_on) interpolate_batch();
    if(composition::active())foreground.project();
    std::vector<Surface *> reloaded;
    for (auto &l : surface_loads) reloaded.push_back(l.surface);
    SDL_GPUCommandBuffer *cmd = SDL_AcquireGPUCommandBuffer(dev);
    SDL_GPUBuffer *vbuf = nullptr;
    clear_fresh(cmd);
    upload_pending(cmd, &vbuf);
    clear_new_depth(cmd);
    if (!vbuf) batch.clear(); // out of GPU memory: this batch is lost
    plan_resolves();
    if (interp_this) sync_twins(cmd, reloaded);
    SDL_GPURenderPass *pass = nullptr;
    Surface *bc = nullptr, *bd = nullptr;
    for (const DrawRec &d : batch) {
        if(d.district){
            if(pass){SDL_EndGPURenderPass(pass);pass=nullptr;}
            districtLayer.copy(cmd,d);
        }
        begin_render_pass(cmd, pass, bc, bd, d.color, d.depth,d.keepSamples);
        d.color->drawn = true;
        d.color->solid=false;
        if(d.depth)d.depth->solid=false;
        SDL_BindGPUGraphicsPipeline(pass, d.selected);
        SDL_SetGPUViewport(pass, &d.viewport);
        SDL_SetGPUScissor(pass, &d.scissor);
        SDL_SetGPUStencilReference(pass, d.stencil_ref);
        SDL_SetGPUBlendConstants(pass, d.blend_const);
        SDL_GPUBufferBinding vb{vbuf, 0};
        SDL_BindGPUVertexBuffers(pass, 0, &vb, 1);
        SDL_GPUTextureSamplerBinding tex[4] = {
            {d.tex[0], d.samp[0]}, {d.tex[1], d.samp[1]}, {d.tex[2], d.samp[2]}, {lut_tex, nearest_clamp}};
        SDL_BindGPUFragmentSamplers(pass, 0, tex, 4);
        SDL_PushGPUVertexUniformData(cmd, 0, d.depth_map, sizeof d.depth_map);
        SDL_PushGPUFragmentUniformData(cmd, 0, &d.fu, sizeof d.fu);
        SDL_DrawGPUPrimitives(pass, d.count, 1, d.first, 0);
    }
    if (pass) SDL_EndGPURenderPass(pass), pass = nullptr;
    if(vbuf)foreground.render(cmd,vbuf);
    // the in-between frame: the same draws into the twins, sampling what this frame drew in between
    if (interp_this) {
        std::unordered_map<SDL_GPUTexture *, SDL_GPUTexture *> twin;
        for (auto &s : surfaces)
            if (twin_live(s.get())) twin[s->tex] = s->twin;
        SDL_GPUTexture *bound_color = nullptr, *bound_depth = nullptr;
        for (const DrawRec &d : batch) {
            if (!d.interpolated) continue;
            SDL_GPUTexture *color = d.color->twin, *depth = d.depth ? d.depth->twin : nullptr;
            if (!pass || bound_color != color || bound_depth != depth) {
                if (pass) SDL_EndGPURenderPass(pass);
                SDL_GPUColorTargetInfo ct{};
                render_target(ct,*d.color,true,d.keepSamples);
                ct.load_op = SDL_GPU_LOADOP_LOAD;
                SDL_GPUDepthStencilTargetInfo dt{};
                dt.texture = depth;
                dt.load_op = dt.stencil_load_op = SDL_GPU_LOADOP_LOAD;
                dt.store_op = dt.stencil_store_op = SDL_GPU_STOREOP_STORE;
                if(d.color->clearTwin){
                    ct.load_op=SDL_GPU_LOADOP_CLEAR;
                    ct.clear_color=d.color->clearColor;
                    d.color->clearTwin=false;
                }
                if(depth && d.depth->clearTwin){
                    dt.load_op=dt.stencil_load_op=SDL_GPU_LOADOP_CLEAR;
                    dt.clear_depth=d.depth->clearDepth;
                    dt.clear_stencil=d.depth->clearStencil;
                    d.depth->clearTwin=false;
                }
                pass = SDL_BeginGPURenderPass(cmd, &ct, 1, depth ? &dt : nullptr);
                bound_color = color, bound_depth = depth;
                pass_count++;
            }
            SDL_BindGPUGraphicsPipeline(pass, d.selected);
            SDL_SetGPUViewport(pass, &d.viewport);
            SDL_SetGPUScissor(pass, &d.scissor);
            SDL_SetGPUStencilReference(pass, d.stencil_ref);
            SDL_SetGPUBlendConstants(pass, d.blend_const);
            SDL_GPUBufferBinding vb{vbuf, 0};
            SDL_BindGPUVertexBuffers(pass, 0, &vb, 1);
            SDL_GPUTextureSamplerBinding tex[4] = {{d.tex[0], d.samp[0]}, {d.tex[1], d.samp[1]}, {d.tex[2], d.samp[2]},
                                                   {lut_tex, nearest_clamp}};
            for (int i = 0; i < 3; i++)
                if (auto it = twin.find(tex[i].texture); it != twin.end()) tex[i].texture = it->second;
            SDL_BindGPUFragmentSamplers(pass, 0, tex, 4);
            SDL_PushGPUVertexUniformData(cmd, 0, d.depth_map, sizeof d.depth_map);
            SDL_PushGPUFragmentUniformData(cmd, 0, &d.fu, sizeof d.fu);
            SDL_DrawGPUPrimitives(pass, d.count, 1, d.ifirst, 0);
        }
        if (pass) SDL_EndGPURenderPass(pass);
    }
    SDL_SubmitGPUCommandBuffer(cmd);
    batch.clear();
    vertices.clear();
    tri_ids.clear();
    placed.clear();
    settle_candidates(); // their vertices are gone
    static uint64_t trimmed = 0;
    if (use_clock - trimmed >= 45) {
        trimmed=use_clock;
        uint64_t memory=0;
        for(auto &[key,c]:textures) memory+=uint64_t(c.w)*c.h*4;
        for(auto &slot:vbos)
            if(slot.gpu && use_clock-slot.last>180){
                SDL_ReleaseGPUBuffer(dev,slot.gpu);
                slot.gpu=nullptr;
            }
        for(auto &s:stages)
            if(s.tb && use_clock-s.last>180){
                SDL_ReleaseGPUTransferBuffer(dev,s.tb);
                s.tb=nullptr;
            }
        if(std::getenv("YW2_FPS") && (use_clock % 180 < 45)){
            uint64_t render=0;
            uint32_t slots=0;
            for(auto &s:surfaces){
                const uint64_t area=4ull*s->tw*s->th;
                const uint64_t samples=1ull<<unsigned(s->sample_count);
                render+=area*(s->depth?samples:1)*(s->twin?2:1);
                if(s->samples)render+=area*samples*(s->twin_samples?2:1);
            }
            for(auto &s:stages)slots+=s.tb!=nullptr;
            LOG("video: clock=%llu textures=%zu/%lluMiB surfaces=%zu/%lluMiB stages=%u max=%uMiB vertex=%uMiB",
                (unsigned long long)use_clock,textures.size(),(unsigned long long)(memory>>20),
                surfaces.size(),(unsigned long long)(render>>20),slots,biggest_stage>>20,vertex_buffer_size>>20);
        }
        trim_caches(memory>1600ull*1024*1024?8:memory>1024ull*1024*1024?60:420);
    }
}

bool memory_fill(uint32_t start, uint32_t end, uint32_t value, uint32_t control) {
    apply_pending_invalidations();
    list_hashes.clear();
    if (!ok || !start || end <= start) return false;
    uint32_t p = to_physical(start);
    bool any = std::any_of(surfaces.begin(), surfaces.end(), [&](const std::unique_ptr<Surface> &s) { return s->addr == p; });
    if (!any) return false;
    // flush before iterating `surfaces`: flush() may call trim_caches() and erase idle surfaces
    flush();
    bool hit = false;
    SDL_GPUCommandBuffer *cmd = nullptr;
    for (auto &s : surfaces) {
        if (s->addr != p) continue;
        if (!hit) {
            cmd = SDL_AcquireGPUCommandBuffer(dev);
            hit = true;
        }
        s->reload = false;
        if (s->depth) {
            SDL_GPUDepthStencilTargetInfo dt{};
            dt.texture = s->tex;
            float max = s->format == 0 ? 65535.0f : 16777215.0f;
            dt.clear_depth = float(value & (s->format == 0 ? 0xFFFF : 0xFFFFFF)) / max;
            dt.clear_stencil = s->format == 3 ? uint8_t(value >> 24) : 0;
            s->solid=true;s->clearDepth=dt.clear_depth;s->clearStencil=dt.clear_stencil;
            dt.load_op = dt.stencil_load_op = SDL_GPU_LOADOP_CLEAR;
            dt.store_op = dt.stencil_store_op = SDL_GPU_STOREOP_STORE;
            SDL_EndGPURenderPass(SDL_BeginGPURenderPass(cmd, nullptr, 0, &dt));
            if (twin_live(s.get())) dt.texture = s->twin, SDL_EndGPURenderPass(SDL_BeginGPURenderPass(cmd, nullptr, 0, &dt));
        } else {
            uint8_t bytes[4];
            std::memcpy(bytes, &value, 4);
            uint32_t width = (control >> 8) & 3;
            Rgba c = width == 2 && s->format == FB_RGBA8 ? fb_decode(FB_RGBA8, bytes) : fb_decode(s->format, bytes);
            s->drawn = false, s->guest_hash = guest_hash(*s); // the fill already wrote guest memory
            SDL_GPUColorTargetInfo ct{};
            render_target(ct,*s,false);
            ct.clear_color = {c.r / 255.0f, c.g / 255.0f, c.b / 255.0f, c.a / 255.0f};
            s->solid=true;s->clearColor=ct.clear_color;
            ct.load_op = SDL_GPU_LOADOP_CLEAR;
            SDL_EndGPURenderPass(SDL_BeginGPURenderPass(cmd, &ct, 1, nullptr));
            if (twin_live(s.get())) {
                render_target(ct,*s,true);
                SDL_EndGPURenderPass(SDL_BeginGPURenderPass(cmd, &ct, 1, nullptr));
            }
        }
    }
    if (cmd) SDL_SubmitGPUCommandBuffer(cmd);
    (void)end;
    return hit;
}

bool display_transfer(uint32_t in, uint32_t out, uint32_t in_w, uint32_t in_h, uint32_t out_w, uint32_t out_h,
                      uint32_t flags) {
    if (!ok) return false;
    apply_pending_invalidations();
    list_hashes.clear();
    if (in_h == 400) { // a top-screen frame is done
        anchor_groups();
        placed.clear();
        hud_boxes.clear(), settle_candidates(), use_clock++;
    }
    bool top = in_h == 400;
    // YW2_TEST_READBACK: every frame goes GPU -> guest memory -> CPU transfer (tests readback)
    static const bool test_readback = std::getenv("YW2_TEST_READBACK") != nullptr;
    if (test_readback) {
        before_cpu_read(in, in_w * in_h * 4);
        if (top) end_interp_frame();
        return false;
    }
    uint32_t p = to_physical(in);
    Surface *src = nullptr;
    for (auto &s : surfaces)
        if (!s->depth && s->addr == p && s->width == in_w && s->height == in_h) src = s.get();
    // the LCDs take linear RGB output; other transfers (into textures) go through guest memory
    bool to_lcd = !(flags & 2) && !(flags & 0x20) && (((flags >> 12) & 7) <= 1);
    // The full-size camera trail also feeds a smaller bloom sample. Keep the
    // reduction on the device so the next fragment pass reads its true detail.
    // The battle transition also builds 512² -> 256² -> 128² -> 64².
    bool mip=(in_w==256 && in_h==512) || (in_w==in_h && (in_w==512 || in_w==256 || in_w==128));
    if(src && mip && flags==0x02000020 && in_w==out_w && in_h==out_h &&
       src->format==0 && src->drawn && !src->reload && !overwritten(src) &&
       !std::getenv("YKW3_FORCE_READBACK") && to_physical(out)==p+in_w*in_h*4) {
        src->last_used=use_clock;
        flush();
        auto* down=get_surface(to_physical(out),in_w/2,in_h/2,0,false);
        auto* cmd=SDL_AcquireGPUCommandBuffer(dev);
        SDL_GPUBlitInfo copy{};
        copy.source.texture=src->tex;
        copy.source.w=src->tw;copy.source.h=src->th;
        copy.destination.texture=down->tex;
        copy.destination.w=down->tw;copy.destination.h=down->th;
        copy.filter=SDL_GPU_FILTER_LINEAR;
        copy.load_op=SDL_GPU_LOADOP_DONT_CARE;
        SDL_BlitGPUTexture(cmd,&copy);
        SDL_SubmitGPUCommandBuffer(cmd);
        down->solid=false;down->drawn=true;down->fresh=down->reload=false;
        down->guest_hash=guest_hash(*down);
        static unsigned reflections[5]{};
        auto &n=reflections[in_w!=in_h?0:in_w==512?1:in_w==256?2:3];
        if(std::getenv("YW2_FPS") && (++n==1 || n%120==0))LOG("refletHD: %ux%u n=%u",down->tw,down->th,n);
        return true;
    }
    if (!src || !to_lcd) {
        if (top) end_interp_frame();
        return false;
    }
    flush();
    uint32_t hs = ((flags >> 24) & 3) ? 1 : 0, vs = ((flags >> 24) & 3) == 2 ? 1 : 0;
    int w = int(src->th >> vs), h = int(src->tw >> hs); // upright: rows of the output become columns
    (void)out_w, (void)out_h;

    SDL_LockMutex(lcd_lock);
    LcdFrames &f = lcd[out];
    // Under lcd_lock. Keep an older framebuffer alive by exchanging ownership
    // with an unused texture of the same size, without a GPU copy.
    auto detach=[](SDL_GPUTexture*& texture){
        if(!texture)return;
        for(auto& entry:lcd){
            auto& fb=entry.second;
            if(fb.queued!=texture)continue;
            if(fb.latest>=0)std::swap(texture,fb.tex[fb.latest]);
            fb.queued=nullptr;
            break;
        }
    };
    if (f.w != w || f.h != h) {
        f.queued=nullptr;
        for (auto *t : f.tex)
            if (t) retired_lcd.push_back(t);
        for (auto *&t : f.tex)
            t = make_texture(uint32_t(w), uint32_t(h), SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                             SDL_GPU_TEXTUREUSAGE_COLOR_TARGET | SDL_GPU_TEXTUREUSAGE_SAMPLER);
        f.w = w, f.h = h, f.latest = -1;
    }
    int slot = f.next;
    f.next = (f.next + 1) % 3;
    // while interpolating, the top screen's frames also go to its queue: an in-between frame, unless
    // the camera cut (most of the 3D jumped)
    bool queue = top && interp_on;
    bool mid = queue && interp_this && twin_live(src) && !(jumped_3d * 2 > moved_3d);
    TopQueue &q = top_queue;
    int qslot = -1, qmid = -1;
    if (queue) {
        if (q.w != w || q.h != h) {
            for (auto *&t : q.tex)if(t){
                detach(t);
                retired_lcd.push_back(t);
            }
            for (auto *&t : q.tex)
                t = make_texture(uint32_t(w), uint32_t(h), SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                 SDL_GPU_TEXTUREUSAGE_COLOR_TARGET | SDL_GPU_TEXTUREUSAGE_SAMPLER);
            q.w = w, q.h = h, q.reset();
        }
        if (mid) qmid = q.next, q.next = (q.next + 1) % 8;
        qslot = q.next, q.next = (q.next + 1) % 8;
        if(mid)detach(q.tex[qmid]);
        detach(q.tex[qslot]);
    }
    SDL_UnlockMutex(lcd_lock);

    SDL_GPUCommandBuffer *cmd = SDL_AcquireGPUCommandBuffer(dev);
    auto blit = [&](SDL_GPUTexture *from, SDL_GPUTexture *target) {
        SDL_GPUColorTargetInfo ct{};
        ct.texture = target;
        ct.load_op = SDL_GPU_LOADOP_DONT_CARE, ct.store_op = SDL_GPU_STOREOP_STORE;
        SDL_GPURenderPass *pass = SDL_BeginGPURenderPass(cmd, &ct, 1, nullptr);
        SDL_BindGPUGraphicsPipeline(pass, blit_pipeline);
        SDL_GPUTextureSamplerBinding b{from, linear_clamp};
        SDL_BindGPUFragmentSamplers(pass, 0, &b, 1);
        BlitUniforms u{{float(w), float(h), float(src->tw), float(src->th)}, {int32_t(flags & 1), int32_t(hs), int32_t(vs), 0}};
        SDL_PushGPUFragmentUniformData(cmd, 0, &u, sizeof u);
        SDL_DrawGPUPrimitives(pass, 3, 1, 0, 0);
        SDL_EndGPURenderPass(pass);
    };
    if (!queue) blit(src->tex, f.tex[slot]);
    if (mid) blit(src->twin, q.tex[qmid]);
    if (queue) {
        blit(src->tex, q.tex[qslot]);
        if(trackWork)saved.blitPixels+=uint64_t(w)*h;
    }
    if(top && trackWork && ++saved.frames==150){
        LOG("reuse: frames=150 blit-pixels=%llu copy-bytes=%llu clears=%d resolve-pixels=%llu resolves=%d",
            (unsigned long long)saved.blitPixels,(unsigned long long)saved.copyBytes,saved.clears,
            (unsigned long long)saved.resolvePixels,saved.resolves);
        saved={};
    }
    submit_lcd(cmd,top);
    if(in_h==400){composition::present(true);nameScene=bookScene=itemScene=trophyScene=battleStrip=resultsBackdrop=false;}
    else if(in_h==320)foreground.publish();

    auto scene=(in_h==400 || in_h==320) ? composition::freeze(in_h==400) : composition::Frame{};
    SDL_LockMutex(lcd_lock);
    f.queued=queue?q.tex[qslot]:nullptr;
    f.latest = slot;
    f.scene[slot]=scene;
    if (queue) {
        q.scene[qslot]=scene;
        if(mid)q.scene[qmid]=scene;
        if (mid) interp_stats.mids++;
        else if (!interp_this) interp_stats.not_planned++;
        else if (!twin_live(src)) interp_stats.no_twin++;
        else interp_stats.cut++;
        if (!interp_this) { // a frame every VBlank: shown at the next one
            q.ready.clear(), q.depth = 1;
        } else {
            q.depth = 3;
        }
        if (mid) q.ready.push_back(qmid);
        else if (interp_this) q.ready.push_back(qslot); // no in-between frame: the game's, twice
        q.ready.push_back(qslot);
        q.last_push = vblanks.load(), q.addr = out;
    }
    SDL_UnlockMutex(lcd_lock);
    if (top) end_interp_frame();
    return true;
}

// The Watch uses a 72x120 offscreen target in an RGBA8 128x128 atlas.
// A 3DS TextureCopy line here is eight pixels high. Its gaps are whole tiles,
// allowing a rectangular GPU blit instead of downloading and re-uploading
// a 1x copy every frame. The standard surface tracking still supplies real
// guest bytes if the CPU later asks to read from the destination.
bool copy_rendered_tiles(uint32_t in,uint32_t out,uint32_t size,uint32_t in_line,uint32_t out_line){
    if(!ok || std::getenv("YKW3_FORCE_READBACK"))return false;
    const uint32_t src_addr=to_physical(in),dst_addr=to_physical(out);
    bool lens=size==0x8700 && in_line==0x90 && out_line==0x00700090 && src_addr-dst_addr==0xe900;
    // Two layouts of the 240x400 history buffer: the summons and the
    // battle wipe. 512-wide storage has a 272-texel left gutter.
    bool wipe=out_line==0x022001e0;
    bool scene=size==0x5dc00 && in_line==0x1e0 && (out_line==0x002001e0 || wipe);
    if(!lens && !scene)return false;
    const uint32_t atlasW=lens?128:(wipe?512:256),atlasH=lens?128:512,w=lens?72:240,h=lens?120:400;
    const uint32_t x=atlasW-w,y=atlasH-h,base=dst_addr-tiled_index(x,y,atlasW)*4;
    if((base&127)!=0 || (base<src_addr+size && base+atlasW*atlasH*4>src_addr))return false;
    if(base+tiled_index(x,y,atlasW)*4!=dst_addr || !phys(base,atlasW*atlasH*4))return false;
    apply_pending_invalidations();
    flush();
    Surface *src=nullptr;
    for(auto &s:surfaces) if(s->addr==src_addr && !s->depth && s->format==0 && s->width==w &&
                              s->height==h && s->drawn && !s->reload) {src=s.get();break;}
    if(!src || overwritten(src) || (!scene && src->margin))return false;
    Surface *dst=get_surface(base,atlasW,atlasH,0,false);
    if(dst->margin || src->scale!=dst->scale)return false;
    src->last_used=dst->last_used=use_clock;
    if(!dst->reload)overwritten(dst);
    if(dst->reload){prepare_surface(dst);flush();}
    const uint32_t m=uint32_t(src->scale);
    auto* cmd=SDL_AcquireGPUCommandBuffer(dev);
    SDL_GPUBlitInfo copy{};
    copy.source.texture=src->tex;
    // The full-screen time samples are drawn back at 428 columns. Include
    // both margins so the trails remain registered with the 16:9 camera.
    copy.source.w=src->tw;copy.source.h=src->th;
    copy.destination.texture=dst->tex;
    copy.destination.x=x*m;copy.destination.y=y*m;
    copy.destination.w=w*m;copy.destination.h=h*m;
    copy.load_op=SDL_GPU_LOADOP_LOAD;
    copy.filter=scene?SDL_GPU_FILTER_LINEAR:SDL_GPU_FILTER_NEAREST;
    SDL_BlitGPUTexture(cmd,&copy);
    SDL_SubmitGPUCommandBuffer(cmd);
    dst->solid=false;dst->drawn=true;
    list_hashes.clear();
    static uint64_t nLens=0,nScene=0,nWipe=0;
    auto& count=lens?nLens:(wipe?nWipe:nScene);
    if(std::getenv("YW2_FPS") && (++count==1 || count%120==0))
        LOG("copieHD: %ux%u dans %ux%u, x%u, n=%llu",w,h,atlasW,atlasH,m,(unsigned long long)count);
    return true;
}

void before_cpu_read(uint32_t addr, uint32_t size) {
    if (!ok || !size) return;
    apply_pending_invalidations();
    uint32_t p = to_physical(addr);
    // draws still in the batch are what the read wants, and a surface only counts as drawn once
    // they're sent: the Yo-kai Lens copies its view out right after drawing it, which otherwise
    // found the view untouched and read the (previous frame's) top screen around it instead
    auto overlaps = [&](const Surface *s) { return p < s->addr + s->bytes() && s->addr < p + size; };
    if (std::any_of(batch.begin(), batch.end(), [&](const DrawRec &d) { return overlaps(d.color); })) flush();
    // A read of exactly one surface's buffer only needs that surface. The Yo-kai Lens draws its
    // small view at the top screen's own address and copies it out every frame; downloading the
    // whole (upscaled, widescreen) top screen along with it each time made the Lens crawl.
    bool exact = std::any_of(surfaces.begin(), surfaces.end(), [&](const std::unique_ptr<Surface> &s) {
        return !s->depth && s->drawn && s->addr == p && s->bytes() == size;
    });
    std::vector<Surface *> to_download;
    for (auto &s : surfaces) {
        if (s->depth || !s->drawn || !overlaps(s.get())) continue;
        if (exact && (s->addr != p || s->bytes() != size)) continue;
        to_download.push_back(s.get());
    }
    if (to_download.empty()) return;
    // flush once before downloading so download_surface()'s flush() won't trim_caches() mid-loop
    flush();
    for (Surface *s : to_download)
        if (!overwritten(s)){
            if(std::getenv("YKW3_TEST_DATA")){
                static unsigned attempts=0;
                if(++attempts<20 || attempts%60==0)
                    LOG("lectureGPU: %08x %08x -> %08x+%08x",s->addr,s->bytes(),p,size);
            }
            download_surface(s);
        }
}

void invalidate(uint32_t addr, uint32_t size) {
    if (!ok) return;
    SDL_LockMutex(lcd_lock);
    pending_invalidations.emplace_back(addr, size);
    // hide the GPU frame without erasing/retiring: display_transfer() may be blitting into it
    if (auto it = lcd.find(addr); it != lcd.end()) it->second.latest = -1;
    if (addr == top_queue.addr) top_queue.reset();
    SDL_UnlockMutex(lcd_lock);
}

bool present_lcd(int screen, uint32_t addr, void (*publish)(int screen, SDL_GPUTexture *tex, int w, int h, const composition::Frame &scene)) {
    if (!ok) return false;
    SDL_LockMutex(lcd_lock);
    SDL_GPUTexture *t = nullptr;
    int w = 0, h = 0;
    composition::Frame frame;
    if (screen == 0) {
        const TopQueue &q = top_queue;
        if (interp_wanted && q.latest >= 0 && vblanks.load() - q.last_push < 8)
            t = q.tex[q.latest], w = q.w, h = q.h, frame = q.scene[q.latest];
    }
    if (!t) {
        if (auto it = lcd.find(addr); it != lcd.end() && it->second.latest >= 0) {
            t = it->second.current();
            frame = it->second.scene[it->second.latest];
            w = it->second.w, h = it->second.h;
        }
    }
    if (t) publish(screen, t, w, h, frame); // lock order: lcd_lock -> frame_lock
    SDL_UnlockMutex(lcd_lock);
    return t != nullptr;
}

void reap_retired_lcd(void (*before_release)(SDL_GPUTexture *tex, void *ctx),
                      void (*get_pending)(SDL_GPUTexture *&p0, SDL_GPUTexture *&p1, void *ctx), void *ctx,
                      SDL_GPUTexture *keep0, SDL_GPUTexture *keep1) {
    if (!ok) return;
    std::vector<SDL_GPUTexture *> to_free;
    SDL_LockMutex(lcd_lock);
    SDL_GPUTexture *p0 = nullptr, *p1 = nullptr;
    if (get_pending) get_pending(p0, p1, ctx); // lock order: lcd_lock -> frame_lock
    for (auto it = retired_lcd.begin(); it != retired_lcd.end();) {
        if (*it == keep0 || *it == keep1 || *it == p0 || *it == p1) {
            ++it;
        } else {
            to_free.push_back(*it);
            it = retired_lcd.erase(it);
        }
    }
    SDL_UnlockMutex(lcd_lock);
    for (SDL_GPUTexture *t : to_free) {
        if (before_release) before_release(t, ctx);
        SDL_ReleaseGPUTexture(dev, t);
    }
}

void vblank() {
    vblanks++;
    if (!ok) return;
    SDL_LockMutex(lcd_lock);
    advance_top_queue();
    SDL_UnlockMutex(lcd_lock);
}

SDL_GPUTexture *top_frame(int *width, int *height) {
    if (!ok) return nullptr;
    SDL_LockMutex(lcd_lock);
    SDL_GPUTexture *t = nullptr;
    const TopQueue &q = top_queue;
    // only while the game's frames keep coming (not when it shows something drawn by the CPU)
    if (interp_wanted && q.latest >= 0 && vblanks.load() - q.last_push < 8)
        t = q.tex[q.latest], *width = q.w, *height = q.h;
    SDL_UnlockMutex(lcd_lock);
    return t;
}

SDL_GPUTexture *lcd_frame(uint32_t addr, int *width, int *height) {
    if (!ok) return nullptr;
    SDL_LockMutex(lcd_lock);
    SDL_GPUTexture *t = nullptr;
    auto it = lcd.find(addr);
    if (it != lcd.end() && it->second.latest >= 0) {
        t = it->second.current();
        *width = it->second.w, *height = it->second.h;
    }
    SDL_UnlockMutex(lcd_lock);
    return t;
}

} // namespace pica::gpu

namespace pica {
void set_frame_interpolation(bool on) { gpu::interp_wanted = on; }
bool toggle_texture_dump() { return !gpu::dumping.exchange(!gpu::dumping.load()); }
} // namespace pica

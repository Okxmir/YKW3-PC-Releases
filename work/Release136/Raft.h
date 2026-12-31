#pragma once
#include "video/composition.h"
#include <algorithm>
#include <cmath>

namespace composition::raft {
// Roles taken from the shared and EN, FR, DE, IT and ES menu sheets.
// The plain colour and font textures also occur in unrelated menus.
enum Part : unsigned { None=0, Assembly=1, Run=2, Title=4 };
inline Part part(uint64_t hash) {
    switch(hash) {
    // rafting_d00 (parts, stats and departure), rafting_u00 (preview)
    case 0xdc8ae9411cd16a8cULL: case 0x0df49e594660a2a3ULL:
    case 0x340607735e946b41ULL: case 0x488b040bd702f54dULL:
    case 0x5cac1ba5ce336d84ULL: case 0x90c816a0a8e542edULL:
    case 0x7098249cf689defeULL: case 0x7376647db707a81cULL:
    case 0x1d211bcca84d58c6ULL: case 0x53e2bf71d07355e8ULL:
    case 0x0d631f6c224759e4ULL: case 0xdd8a4576d5f7eb1aULL:
        return Assembly;
    // rafting_game_d00, rafting_game_u00, durability bar and cooldown
    case 0x10ecfd7627b56e1eULL: case 0x1a5416886ec5d11bULL:
    case 0x76223a61a4a8923aULL: case 0x3d219a94804c543eULL:
    case 0x11f22880a937bb4bULL: case 0x61d2abd9b474c71fULL:
    case 0x3201e4b3e4047a03ULL: case 0x1ec27f3222afd24dULL:
    case 0x7baad599f9ef403cULL: case 0xcc2f2042955cfcbbULL:
    case 0x9e35e3b999695851ULL: case 0xe72a771e94f0a0a1ULL:
    case 0x01c969357599ccdfULL:
        return Run;
    // All three localized rafting_game_telop course titles.
    case 0x252a5ed117fd31aeULL: case 0x259a68bcfc94f174ULL:
    case 0xdfa67ac62ba5e075ULL: case 0x18c2607cef4df40fULL:
    case 0xd6c06503fa80af22ULL: case 0xcc242c830d6c2cefULL:
    case 0xc1f35a5d103d3453ULL: case 0x4df54e4cb43dad9dULL:
    case 0xe677e98b2d647e28ULL: case 0x0ba0e9984367319bULL:
    case 0x98718c0899c774c0ULL: case 0xd4c5962f6242523aULL:
    case 0xf6a231ee04ebc95aULL: case 0xbd8acc0597e0f11aULL:
    case 0x6621ca6448f4efceULL:
        return Title;
    default: return None;
    }
}
inline unsigned parts(const std::vector<Layer>& layers) {
    unsigned result=0;
    for(const auto& a:layers)
        if(!a.perspective && (a.format==13 || a.format==4))
            result|=part(a.hash);
    return result;
}
// The title and PAUSE are rendered into one GPU target, even on separate
// submissions. Reserve the top band before rasterization so pausing on the
// very first frame cannot bake the two legends into the same pixels.
struct Fit { float scale, dx, dy; };
template<class Bounds> Fit banner(const Bounds& box) {
    const float w=box.x1-box.x0,h=box.y1-box.y0;
    if(!(w>0 && h>0))return {1,0,0};
    const float k=std::min({.70f,400.f/w,88.f/h});
    return {k,214.f-k*(box.x0+box.x1)*.5f,50.f-k*(box.y0+box.y1)*.5f};
}
}


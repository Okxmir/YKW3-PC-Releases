#pragma once
#include "video/composition.h"
#include "NetworkAtlas.h"

namespace frontend {
// The two LCDs animate independently. Between Pad apps the lower one can
// contain only its wallpaper, scissor masks, a moving header and old keys.
// Those fragments are not a new menu. Do not present them as one.
inline bool padBetweenApps(const composition::View& view) {
    const auto& b=view.bottom;
    if(b.empty())return false;
    const auto& first=b.front();
    switch(first.hash){
    // mm_cmn_ds00_00 ... _10 / 000.xi
    case 0xf12155f80b9cb510ULL: case 0x564afce51d6ab731ULL:
    case 0x5e7cb0e76156b62fULL: case 0x13301b7743eb85d2ULL:
    case 0x02f907b1dcbc0627ULL: case 0x920eb03b3c2709c3ULL:
    case 0x4b15f2a72e34c2a7ULL: case 0xd6a562358315eff8ULL:
    case 0x9f388370ca23010eULL: case 0xedb0edb01c643f74ULL:
    case 0xe2d9132359929659ULL: break;
    default:return false;
    }
    if(first.x0>1 || first.y0>1 || first.x1<319 || first.y1<239)return false;
    bool keys=false;
    // During the fade the outgoing rows may still exist below a sliding
    // banner. Their geometry is no longer a valid app layout.
    bool sliding=false;
    for(const auto& a:b){
        if(isPadNetworkAtlas(a.hash))return false;
        if(a.width==64 && a.height==128 && a.x0<=1 && a.x1>=319 &&
           a.y0<0 && a.y1>0 && a.y1<24 && a.count==24)sliding=true;
    }
    for(const auto& a:b){
        if(a.x0>=320 || a.x1<=0 || a.y1<=0 || a.y0>=240)continue;
        if(a.hash==0x36de8ba0a39c1b3aULL || a.hash==0xd6bad5a4a915510aULL)
            return false; // modal or live home screen
        if(a.y0>=207){
            keys|=a.hash==0x9f2840c242dda948ULL;
            continue;
        }
        if(sliding)continue;
        // A theme swap fades both LCDs with a solid-color triangle.
        if(!a.hash && a.count==3 && a.x0<=0 && a.y0<=0 && a.x1>=320 && a.y1>=240)continue;
        if(a.y1<=24 || a.hash==0x3c24a5654947aa87ULL)continue;
        if(a.x0<=1 && a.y0<=1 && a.x1>=319 && a.y1>=239 &&
           (a.hash==first.hash || (a.format==13 && a.width<=128 && a.height<=128)))continue;
        if(a.hash==0x9f2840c242dda948ULL && (a.x0>=304 || a.x1<=16))continue;
        return false;
    }
    return keys;
}
}

#pragma once
#include "video/composition.h"

namespace composition::zombie {
// Physical IDs of the Zombie Night sheets, in base, EN, FR, IT, DE, ES order.
// The general-purpose item and map sheets alone must never select this mode.
inline bool objective(uint64_t id) {
    switch(id){
    case 0xe76f2c506b332e41ULL: case 0x97776eccc560e0b6ULL:
    case 0xbf03df47d1c5b2f3ULL: case 0x76fa420ee3ed6890ULL:
    case 0x475abd0f84f4f9d6ULL: case 0x9c4ec406a6ee07c3ULL: return true;
    default: return false;
    }
}
inline bool selector(const Layer& a) {
    switch(a.hash){
    case 0x0a5d588b9fe2aa80ULL: case 0x9a67cb279593c28dULL:
    case 0xbc3dc9f6666e5e8bULL: case 0x16233231ce98d009ULL:
    case 0xd952793aa58d6e6eULL: case 0x628e1e2861ad4f40ULL: return true;
    default: return false;
    }
}
inline bool details(const Layer& a) {
    switch(a.hash){
    // Level preview and chest information (zombie_select_u00).
    case 0xe985630e555f9b69ULL: case 0xf3a45ae02cc0ba20ULL:
    case 0xf568564b793dd2d2ULL: case 0x3a0cfbdbe1714008ULL:
    case 0xe89debb1a117fbbdULL: case 0xba9e83103fdfaf77ULL:
    case 0x3f80748887bd5883ULL: case 0x16403d44f5933b1fULL:
    case 0x2a05283c077e1a9cULL: case 0x2eca629efb8b4c59ULL:
    case 0x79de7bfe0dd5c68dULL: case 0x5c8f2a26893650dbULL:
    // City map shown while choosing a destination.
    case 0xf0c78adc3719166cULL: case 0xb23c75585e79a0f4ULL:
    case 0xfceed6938408df05ULL: case 0x8422b91aca5eb77fULL:
    case 0xffcd5ba9bae87955ULL: case 0x962bec3a0fa85efaULL:
    case 0x444205760fd4e1d6ULL: return true;
    default: return false;
    }
}

// The Z disc occupies (0,200)..(36,236) of rpg_common00/001.
// It may be nine-sliced and batched with unrelated counters.
template<class Vertex> bool dialCell(const Vertex* v){
    for(int j=0;j<6;++j){
        const float u=(1.f-v[j].tc01[1])*256.f, y=v[j].tc01[0]*256.f;
        if(u<-.51f || u>36.51f || y<199.49f || y>236.51f)return false;
    }
    return true;
}
inline bool dialSheet(const Layer& a){
    return !a.perspective && a.width==256 && a.height==256 && a.x1>340 && a.y0<75 &&
        (a.hash==0x5338025df192f34eULL || a.hash==0x497fb5f2febe7be6ULL);
}
}

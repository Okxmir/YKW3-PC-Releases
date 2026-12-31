#pragma once

// Localized mm_cmmu_d00_<language>.xa/003.xi. Title and participant rows
// share this atlas. Its texture is independent of the selected Pad theme.
static constexpr bool isPadNetworkAtlas(uint64_t texture) {
    switch (texture) {
    case 0xe51338eb0ec39f5aULL: // en
    case 0x1d64f4ed8c0896d0ULL: // fr
    case 0x258428dc48cd100fULL: // de
    case 0xf7ffd53fadb6cf64ULL: // it
    case 0xb65c795167f81eb2ULL: // es
        return true;
    default:
        return false;
    }
}

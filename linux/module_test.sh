#!/usr/bin/env bash
# A tiny, original ARM executable exercises extraction, emission, compilation and the module ABI.
set -euo pipefail
app=$(realpath "$1")
temp=$(mktemp -d)
cd "$temp"
python3 - <<'PY'
import struct
from pathlib import Path
image=bytearray(0x1800)
image[0x100:0x104]=b'NCCH'
image[0x18f]=4
struct.pack_into('<I',image,0x180,0x400)
struct.pack_into('<II',image,0x1a0,3,9)
struct.pack_into('<III',image,0x210,0x100000,1,8)
for addr in (0x220,0x230):struct.pack_into('<I',image,addr,0x101000)
struct.pack_into('<8sII',image,0x600,b'.code',0,0x1000)
# mov r0, #42 ; bx lr
struct.pack_into('<II',image,0x800,0xe3a0002a,0xe12fff1e)
Path('test cartridge.cxi').write_bytes(image)
PY
"$app/tools/ctrx" --code-only "test cartridge.cxi" source
"$app/tools/recomp" emit source c
cat > verify.c <<'C'
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include "recomp_module.h"
static void trace(const Ctx *ctx, uint32_t address) {}
int main(void) {
    void *lib=dlopen("./game.so",RTLD_NOW);
    if(!lib){puts(dlerror());return 1;}
    ClockworkModuleEntry entry=(ClockworkModuleEntry)dlsym(lib,CLOCKWORK_MODULE_ENTRY);
    if(!entry)return 2;
    ClockworkHost host={.version=CLOCKWORK_MODULE_VERSION,.trace_enter=trace};
    const ClockworkGame *game=entry(&host);
    if(!game || !game->function_count || game->functions[0].addr!=0x100000)return 3;
    Ctx ctx={0};
    game->functions[0].fn(&ctx);
    printf("Linux module result: %u\n",ctx.r[0]);
    return ctx.r[0]==42?0:4;
}
C
for cc in clang gcc; do
    "$cc" -std=gnu17 -fPIC -fvisibility=hidden -O1 -ffp-contract=off -fwrapv -w -I"$app/sdk" -Ic -shared -Wl,-z,defs "$app"/sdk/*.c c/*.c -lm -o game.so
    "$cc" -std=gnu17 -I"$app/sdk" verify.c -ldl -o verify
    ./verify
done

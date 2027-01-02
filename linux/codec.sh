#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -B Reconstruction/codec.py --prepare
src=work/sources/clockwork/runtime
mkdir -p out
g++ -std=c++20 -fPIC -shared -O2 -Wl,-z,defs -I"$src/src" -I"$src/src/video" -I"$src/include" -Iwork/build linux/pack.cpp "$src/src/level5.cpp" -o out/codec.so
file out/codec.so | grep "ELF 64-bit"

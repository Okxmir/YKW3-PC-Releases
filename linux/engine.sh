#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CMAKE_PREFIX_PATH="$HOME/.local/sdl3:${CMAKE_PREFIX_PATH:-}"
export LD_LIBRARY_PATH="$HOME/.local/sdl3/lib:${LD_LIBRARY_PATH:-}"
cmake -S work/SingleROM/Host -B out/engine -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build out/engine --target clockwork --parallel "${JOBS:-3}" -- -k 0
file out/engine/Engine | grep 'ELF 64-bit'
out/engine/Engine --help
c++ -std=c++20 -O2 work/Release140/test_guard.cpp -o out/guard
out/guard

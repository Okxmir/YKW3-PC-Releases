#!/usr/bin/env bash
set -euo pipefail
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends build-essential python3-venv patchelf ccache ninja-build cmake pkg-config libspng-dev libturbojpeg0-dev libarchive-dev libcurl4-openssl-dev libzstd-dev libjpeg-dev zlib1g-dev libxtst-dev libxkbcommon-x11-dev libx11-dev libxt-dev libxrender-dev libfribidi-dev libusb-1.0-0-dev libdbus-1-dev libibus-1.0-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev libxi-dev libxss-dev libxkbcommon-dev libwayland-dev wayland-protocols libdecor-0-dev libasound2-dev libpulse-dev libudev-dev libdrm-dev libgbm-dev libgl-dev libegl-dev libvulkan-dev xvfb xauth imagemagick libfontconfig1
prefix=$HOME/.local/sdl3
if [[ ! -e "$prefix/lib/cmake/SDL3/SDL3Config.cmake" ]]; then
    tmp=$(mktemp -d)
    curl --fail -LsS --retry 3 https://codeload.github.com/libsdl-org/SDL/tar.gz/4efb4a0d95e8187a77f2574d197e6843e483c5bf | tar xz --strip-components=1 -C "$tmp"
    cmake -S "$tmp" -B "$tmp/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib -DSDL_TEST_LIBRARY=OFF -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF -DSDL_UNIX_CONSOLE_BUILD=ON
    cmake --build "$tmp/build" --parallel 3
    cmake --install "$tmp/build"
fi

#!/bin/sh
set -eu
cd "$(dirname "$0")"
sdk="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local"
"$sdk/gbdk/bin/lcc" -Isrc -Ibuild/gen -Wm-yC -Wl-yt0x1B -Wm-yo256 -Wm-ya1 -Wm-ynMAXMIND -Wl-j -o 'build/Mad Max.gbc' src/*.c build/gen/*.c
"$sdk/pyboy-venv/bin/python" tools/check_cart.py "build/Mad Max.gbc"

mkdir -p build/web/mad-max
cp -R web/. build/web/mad-max/
cp 'build/Mad Max.gbc' build/web/mad-max/mad-max.gbc

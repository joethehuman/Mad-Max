#!/bin/sh
set -eu
cd "$(dirname "$0")"
sdk="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local"
rom='build/Mad Max - Chapters 1 and 2.gbc'
if [ "${CHAPTER_FIVE_REVIEW:-0}" = 1 ]; then
    rom='build/Mad Max - Chapter 5 Review.gbc'
    set -- -DCHAPTER_FIVE_REVIEW
fi
"$sdk/gbdk/bin/lcc" "$@" -Isrc -Ibuild/gen -Wm-yC -Wl-yt0x1B -Wm-yo128 -Wm-ya1 -Wm-ynMAXMIND -Wl-j -o "$rom" src/*.c build/gen/*.c
mkdir -p build/web/mad-max
cp -R web/. build/web/mad-max/
cp "$rom" build/web/mad-max/mad-max.gbc

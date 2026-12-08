#!/bin/sh
set -eu
cd "$(dirname "$0")"
sdk="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local"
if [ "${CHAPTER_SIX_REVIEW:-0}" = 1 ]; then
    set -- -DCHAPTER_SIX_REVIEW
fi
"$sdk/gbdk/bin/lcc" "$@" -Isrc -Ibuild/gen -Wm-yC -Wl-yt0x1B -Wm-yo128 -Wm-ya1 -Wm-ynMAXMIND -Wl-j -o 'build/Mad Max - Chapters 1 and 2.gbc' src/*.c build/gen/*.c
mkdir -p build/web/mad-max
cp -R web/. build/web/mad-max/
cp 'build/Mad Max - Chapters 1 and 2.gbc' build/web/mad-max/mad-max.gbc

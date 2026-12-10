#!/bin/sh
set -eu
cd "$(dirname "$0")"
sdk="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local"
"$sdk/pyboy-venv/bin/python" -B tools/check_generated_c.py
# Only link the declared units even if an orphan appears after validation.
mkdir -p build/films
"$sdk/gbdk/bin/sdasgb" -plosgff build/films/story_raster.rel src/story_raster.s
"$sdk/pyboy-venv/bin/python" -B tools/link_cartridge.py
"$sdk/pyboy-venv/bin/python" -B tools/films/pack.py "build/Mad Max.gbc"
"$sdk/pyboy-venv/bin/python" tools/check_cart.py "build/Mad Max.gbc"
# Verify the actual linked renderer/table ABI before staging the web ROM.
"$sdk/pyboy-venv/bin/python" -B tools/storm_obj_pack.py --check --verify-rom

mkdir -p build/web/mad-max
cp -R web/. build/web/mad-max/
cp 'build/Mad Max.gbc' build/web/mad-max/mad-max.gbc

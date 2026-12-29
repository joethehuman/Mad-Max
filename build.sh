#!/bin/sh
set -eu
cd "$(dirname "$0")"
sdk="${MODRETRO_TOOLCHAIN:-$HOME/Library/Application Support/modretro-chromatic/toolchain/.local}"
export MODRETRO_TOOLCHAIN="$sdk"
py="$sdk/pyboy-venv/bin/python"
ase=${ASEPRITE:-/Applications/Aseprite.app/Contents/MacOS/aseprite}
if [ "$ase" = headless ]; then
    ase="$PWD/tools/export_ase.py"
    PATH="$sdk/pyboy-venv/bin:$PATH"
    export PATH
fi
export ASEPRITE="$ase"
mkdir -p build/gen
"$py" -B tools/prepare.py
# Editable .aseprite files are the artwork of record. Lua art recipes are for re-authoring only.
"$ase" -b art/Max-FINAL-All-Poses.ase --save-as build/final-atlas.png
"$ase" -b 'art/Wheel shadow.aseprite' --save-as build/shadow.png
"$ase" -b 'art/After School.aseprite' --save-as build/ride.png
"$ase" -b 'art/Campaign.aseprite' --save-as build/title.png
"$ase" -b art/Reels.aseprite --sheet build/reels.png --sheet-columns 6 --data build/reels.json --format json-array
"$ase" -b art/Dedication.aseprite --save-as build/dedication.png
"$ase" -b 'art/Tape Liner.aseprite' --save-as build/liner.png
"$ase" -b 'art/Tape Status Glyphs.aseprite' --save-as build/tape-status.png
"$ase" -b 'art/Side B.aseprite' --save-as build/other.png
"$ase" -b 'art/The Fourth Chime.aseprite' --sheet build/rise.png --sheet-columns 5 --data build/rise.json --format json-array
(cd build/gen && "$py" -B ../../tools/sprites.py)
"$py" -B tools/pack.py
"$py" -B tools/mindart.py
"$py" -B tools/piggyart.py
"$py" -B tools/vecnaart.py
"$py" -B art/storm_courses.py
"$py" -B art/first_run.py
"$py" -B art/final_run.py
"$py" -B tools/storm_hit_hud.py
"$py" -B tools/caveart.py
"$py" -B tools/tapeart.py
"$py" -B tools/reunionart.py
"$py" -B art/puzzle_cells.py
"$py" -B art/puzzle_murals.py
"$py" -B art/holly_boards.py
"$py" -B art/maze_rooms.py
./link.sh

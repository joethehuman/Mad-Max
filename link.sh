#!/bin/sh
set -eu
cd "$(dirname "$0")"
sdk="${MODRETRO_TOOLCHAIN:-$HOME/Library/Application Support/modretro-chromatic/toolchain/.local}"
export MODRETRO_TOOLCHAIN="$sdk"
"$sdk/pyboy-venv/bin/python" -B music/compile.py
"$sdk/pyboy-venv/bin/python" -B tools/check_generated_c.py
# Only link the declared units even if an orphan appears after validation.
mkdir -p build/films
"$sdk/gbdk/bin/sdasgb" -plosgff build/films/story_raster.rel src/story_raster.s
"$sdk/pyboy-venv/bin/python" -B tools/link_cartridge.py
"$sdk/pyboy-venv/bin/python" -B tools/films/pack.py "build/Mad Max.gbc"
"$sdk/pyboy-venv/bin/python" tools/check_cart.py "build/Mad Max.gbc"
# Verify the renderer and its banked art in the final, film-packed image.
"$sdk/pyboy-venv/bin/python" -B tools/check_poses.py "build/Mad Max.gbc"
"$sdk/pyboy-venv/bin/python" -B music/compile.py --check "build/Mad Max.gbc"

mkdir -p build/web/mad-max
cp -R web/. build/web/mad-max/
cp 'build/Mad Max.gbc' build/web/mad-max/mad-max.gbc
cp LICENSE build/web/mad-max/
# This export puts the contents of web/ at the root beside NOTICE.md.
sed 's|](web/|](|g' NOTICE.md > build/web/mad-max/NOTICE.md
mkdir -p build/web/mad-max/licenses build/web/mad-max/art/portrait/source
cp licenses/* build/web/mad-max/licenses/
cp art/portrait/source/CREDIT.md build/web/mad-max/art/portrait/source/

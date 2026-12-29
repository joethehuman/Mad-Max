"""Link the game's code and pull referenced generated art from a native archive."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SDK = Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local"
SDK = Path(os.environ.get("MODRETRO_TOOLCHAIN") or DEFAULT_SDK) / "gbdk/bin"
OBJECTS = ROOT / "build/cart-obj"
LCC = SDK / "lcc"


def compile_unit(source):
    target = OBJECTS / (source.parent.name + "_" + source.stem + ".o")
    subprocess.run([LCC, "-Isrc", "-Ibuild/gen", "-c", "-o", target, source], check=True)
    return target


def main():
    OBJECTS.mkdir(parents=True, exist_ok=True)
    units = (ROOT / "tools/generated-c.list").read_text().splitlines()
    with ThreadPoolExecutor(max_workers=4) as pool:
        generated = list(pool.map(compile_unit, [ROOT / "build/gen" / name for name in units]))
        game = list(pool.map(compile_unit, sorted((ROOT / "src").glob("*.c"))))
    archive = OBJECTS / "game_assets.lib"
    archive.unlink(missing_ok=True)
    # Only main is an implicit root. Both chases call draw_max directly.
    # Keep the old assembly mirrors unreferenced, leaving room for movie data.
    roots = [OBJECTS / "src_game.o"]
    library = [obj for obj in game if obj not in roots] + generated
    subprocess.run([SDK / "sdar", "rcs", archive, *library], check=True)
    # Pass the archive to the linker. Passing it to lcc as an input extracts
    # every member, including the earlier versions of entire levels.
    subprocess.run([LCC, "-Wm-yC", "-Wl-yt0x1B", "-Wm-yo256", "-Wm-ya1",
                    "-Wm-ynMAXMIND", "-Wl-j", "-Wl-k" + str(OBJECTS), "-Wl-lgame_assets.lib",
                    "-o", ROOT / "build/Mad Max.gbc", *roots, ROOT / "build/films/story_raster.rel"], check=True)


if __name__ == "__main__":
    main()

"""Pack the editable tape handoff shots. Animation uses resident tile patches."""
from itertools import chain

import numpy as np

from export_ase import frames
from lettering import GLYPHS
from lucas_inks import crown_indices
from palette import GEN, array, color_table, file, rgb555, tilebytes, tileviews
from prepare import ROOT

ART = ROOT / "art/tape"
BEDSIDE = (
    "182030 28384a 415970 618a93", "415970 618a93 8eaab0 bfd1c9",
    "618a93 8eaab0 bfd1c9 e3e7cf", "182030 415970 6c8067 b8bd82",
    "382b3d 624449 b77d5e 415970", "69424a ad6150 d08459 eab68b",
    "182030 69424a eab68b e3e7cf", "182030 415970 8eaab0 efad67",
)
SHAFT = (
    "201927 2c2435 453748 5e4958", "2c2435 453748 5e4958 79606a",
    "453748 5e4958 79606a 977786", "201927 5e4958 80665a e2b783",
    "201927 401b34 782b44 a83d4a", "401b34 782b44 a83d4a d85b55",
    "453748 a83d4a ec8970 fbd5a5", "782b44 d85b55 ec8970 fbd5a5",
)
PATCH_LIMIT = 60
BIT_REVERSE = bytes(int(f"{b:08b}"[::-1], 2) for b in range(256))


def encode_frames(name, colors):
    palettes = np.array([color_table([int(color, 16) for color in row.split()]) for row in colors])
    cels = np.stack([tileviews(im).astype(int) for im, _ in frames(ART / name)])
    error = ((cels[:, :, :, None, None, :] - palettes) ** 2) @ np.array([2, 3, 2])
    # Use one palette per location across all phases, so motion can't recolor static pixels.
    owners = error.min(axis=-1).sum(axis=(0, 2)).argmin(axis=-1)
    pixels = error.argmin(axis=-1)
    packed = [
        [(tilebytes(frame[i, :, p]), int(p)) for i, p in enumerate(owners)]
        for frame in pixels
    ]
    if name == "Bedside.aseprite":
        for y in (5,6):
            for x in range(4,8):
                i=20*y+x
                indices=crown_indices(cels[0,i],palettes[0])
                if indices is not None:
                    for frame in packed:
                        frame[i]=(tilebytes(indices),0)
    return packed,palettes


# Keep the same lower-screen baseline and glyphs as the rest of the game.
# This shot already uses both background maps for clean swaps, so bake the
# caption into the staged rows instead of fighting for the second map via WIN.
SHAFT_CAPTIONS = {
    0: "",
    1: "MAX: I HEAR IT.", 2: "MAX: I HEAR IT.",
    3: "MAX: I HEAR IT.", 4: "MAX: I HEAR IT.",
    5: "HOLLY: I'LL STAY.",
}
CAPTION_ROW, CAPTION_PALETTE = 17, 3


def caption_tiles(text):
    for c in f"{text:20}":
        pixels = [0] * 64
        for y, row in enumerate(bytes.fromhex(GLYPHS[c])):
            for x in range(5):
                if row & (16 >> x):
                    pixels[y * 8 + x + 1] = 3
        yield tilebytes(pixels), CAPTION_PALETTE


def plate(name, bank, master, swatches, changes, full_cels=(), captions=None):
    cels, palettes = encode_frames(master, swatches)
    for index, text in (captions or {}).items():
        assert len(text) <= 20
        start = CAPTION_ROW * 20
        cels[index][start:start + 20] = caption_tiles(text)
    patterns = []
    ids = {}
    for shape, _ in chain.from_iterable(cels):
        if shape in ids:
            continue
        slot = len(patterns)
        patterns.append(shape)
        vertically = b"".join(shape[row:row+2] for row in range(14, -1, -2))
        for flip, pattern in ((0, shape), (0x20, shape.translate(BIT_REVERSE)),
                              (0x40, vertically), (0x60, vertically.translate(BIT_REVERSE))):
            ids.setdefault(pattern, (slot & 255, ((slot >> 8) << 3) | flip))
    if len(patterns) > 512:
        raise ValueError(f"{name} needs {len(patterns)} resident patterns")
    maps = [[(ids[shape][0], color | ids[shape][1]) for shape, color in cel] for cel in cels]

    data = array(f"{name}_patterns", b"".join(patterns))
    data += array(f"{name}_tiles", (tile for tile, _ in maps[0]))
    data += array(f"{name}_attrs", (attr for _, attr in maps[0]))
    data += array(f"{name}_colors", (rgb555(c) for row in palettes for c in row), "uint16_t")
    bank_content = len(patterns) * 16 + 2 * len(maps[0]) + 64
    sizes = []
    for label, before, after in changes:
        patch = []
        for i, (old, new) in enumerate(zip(maps[before], maps[after])):
            if old != new:
                y, x = divmod(i, 20)
                addr = 0x9800 + y*32 + x
                patch.extend((addr & 255, addr >> 8, *new))
        size = len(patch)//4
        if size > PATCH_LIMIT:
            raise ValueError(f"{label}: {size} changed cells exceeds one VBlank")
        data += array(label, [size, *patch])
        sizes.append(size)
        bank_content += len(patch) + 1
    for label, frame in full_cels:
        for suffix, index in (("tiles", 0), ("attrs", 1)):
            data += array(f"{label}_{suffix}", (cell[index] for cell in maps[frame]))
            bank_content += len(maps[frame])
    if bank_content > 16384:
        raise ValueError(f"{name} needs {bank_content} ROM bytes")
    file(bank, name, '#include "tape.h"\n' + data + f"""
const TapePlate {name}_plate = {{
    {len(patterns)}, {name}_patterns, {name}_tiles, {name}_attrs, {name}_colors
}};
""")
    print(f"Tape {name}: {len(patterns)} resident tiles, {max(sizes)} changed cells at most")


plate("bedside", 124, "Bedside.aseprite", BEDSIDE, (
    ("bedside_reach", 0, 1), ("bedside_press", 1, 2), ("bedside_release", 2, 3),
    ("bedside_reel1", 3, 4), ("bedside_reel2", 4, 5),
    ("bedside_reel3", 5, 6), ("bedside_reel0", 6, 3),
))
plate("boulders", 125, "Boulders.aseprite", SHAFT, (
    ("shaft_listen", 0, 1), ("shaft_bright", 1, 2), ("shaft_dim", 2, 1),
), (("shaft_part1", 3), ("shaft_part2", 4), ("shaft_part3", 5)), SHAFT_CAPTIONS)

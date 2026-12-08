"""Pack the layered opening-to-cave paintings into native CGB patterns and maps."""
import os
import subprocess

import numpy as np
from PIL import Image

from palette import BUILD, GEN, ROOT, array, color_table, file, rgb555, tilebytes, tileviews
from levitation import write_vram

STORM = (
    "100d1c 261427 3d192e 602039", "3d192e 602039 852a41 aa384b",
    "602039 852a41 aa384b ce5051", "100d1c 261427 3d192e aa384b",
    "261427 602039 ce5051 ec745b", "aa384b ec745b f39c69 ffd393",
    "ec745b f39c69 ffd393 ffefc5", "f39c69 ffd393 ffefc5 fff9dd",
)
CAVE = (
    "0e1323 172033 243047 314158", "172033 243047 314158 43546a",
    "243047 314158 43546a 627385", "314158 43546a 627385 719fa1",
    "43546a 719fa1 a5c8b1 e0e0bc", "0e1323 172033 43546a 52435d",
    "0e1323 314158 627385 986461", "314158 986461 d09879 f8c997",
)


def export(name, count):
    """Use the same editable art and export path as the rest of the cartridge."""
    sheet = BUILD / (name + ".png")
    subprocess.run([os.environ["ASEPRITE"], "-b", str(ROOT / "art" / (name + ".aseprite")),
                    "--sheet", str(sheet), "--sheet-columns", str(count),
                    "--data", str(sheet.with_suffix(".json")), "--format", "json-array"],
                   check=True)
    image = Image.open(sheet)
    if image.size != (160 * count, 144):
        raise ValueError(f"{name} must contain {count} native 160×144 frames")
    return [image.crop((160*i, 0, 160*(i+1), 144)) for i in range(count)]


def pack(name, bank, images, swatches):
    palettes = np.array([color_table([int(c, 16) for c in row.split()]) for row in swatches])
    tiles = {}
    maps = []
    ordinary = 0
    for frame, image in enumerate(images):
        # The last palette is reserved for the cave pause caption.
        usable = palettes[:7] if name == "stone_art" and frame == 1 else palettes
        ids, attrs = [], []
        for tile in tileviews(image).astype(int):
            error = ((tile[:, None, None, :] - usable) ** 2) @ np.array([2, 3, 2])
            palette = int(error.min(axis=2).sum(axis=0).argmin())
            pattern = tilebytes(error[:, palette].argmin(axis=1))
            index = tiles.setdefault(pattern, len(tiles))
            ids.append(index & 255)
            attrs.append(palette | ((index >> 8) << 3))
        maps.extend(ids + attrs)
        if frame == 1:
            ordinary = len(tiles)
    # The cave pre-laps the existing font into signed BG bank 1 at 208.
    limit = 464 if name == "stone_art" else 512
    if len(tiles) > limit:
        raise ValueError(f"{name} uses {len(tiles)} signed CGB patterns (limit {limit})")
    patterns = list(tiles)
    if name == "stone_art":
        # Keep the two original plate loads byte-identical. The small third
        # visual beat lives in the caller's bank, staged during the old hold.
        assert 384 <= ordinary <= 464 and len(patterns) > ordinary
        late = array("stone_late_patterns", b"".join(patterns[ordinary:])).replace("const ", "static const ")
        late += f"#define STONE_LATE_VRAM {0x8800+16*(ordinary-384)}u\n"
        late += f"#define STONE_LATE_TILES {len(patterns)-ordinary}u\n"
        pairs = []
        for j in range(360):
            if (maps[720+j],maps[1080+j]) != (maps[1440+j],maps[1800+j]):
                r,c = divmod(j,20); address = 0x9800+r*32+c
                pairs.append(f"{{{address&255},{address>>8},{maps[1440+j]},{maps[1800+j]}}}")
        assert 0 < len(pairs) < 24
        late += "static const MapWrite stone_late_map[]={" + ",".join(pairs) + "};\n"
        (GEN / "cave_late.h").write_text(late)
        patterns = patterns[:ordinary]
        maps = maps[:1440]
    encoded = bytearray()
    for vbk in range(2):
        local = patterns[vbk*256:(vbk+1)*256]
        write_vram(encoded, 0x9000, b"".join(local[:128]))
        write_vram(encoded, 0x8800, b"".join(local[128:]))
        encoded.extend((0, 0))
    if len(encoded) + len(maps) > 16000:
        raise ValueError(f"{name} exceeds one native ROM bank")
    file(bank, name, array(name + "_tiles", encoded) + array(name + "_maps", maps))
    colors = array(name + "_colors", [rgb555(c) for row in palettes for c in row], "uint16_t")
    if name == "capture_art":
        # Tint the whole background for a single flash. Max keeps her approved OBJ palette.
        flash = [rgb555(np.minimum(255, c + (73, 21, 17))) for row in palettes for c in row]
        colors += array("capture_flash", flash, "uint16_t")
    print(f"Packed {name} with {len(tiles)} patterns.")
    return colors


wide = export("The Opening", 7)
grip = export("The Grip", 3)
cave = export("The Cave", 2)
colors = pack("capture_art", 145, wide, STORM)
colors += pack("grip_art", 146, grip[:2], STORM)
colors += pack("stone_art", 147, grip[2:] + cave, CAVE)
(GEN / "cave_palettes.h").write_text(colors.replace("const ", "static const "))

"""Compile the layered Chapter 5 Aseprite cels into native CGB plates."""
import os
import subprocess

import numpy as np
from PIL import Image

from max_swatches import PALS
from palette import BUILD, GEN, ROOT, array, classify, color_table, file, rgb555, tilebytes

ART = ROOT / "art/vecna"
OUT = BUILD / "vecna"
OUT.mkdir(exist_ok=True)
ASE = os.environ.get("ASEPRITE", "/Applications/Aseprite.app/Contents/MacOS/aseprite")
NAMES = ("shelter", "school", "playground", "outlook", "ladder", "mine",
         "spyglass", "school_view", "wheel_view", "rim_view")
FRAMES = (2, 3, 5, 4, 1, 1, 8, 3, 5, 4)
# Chapter 4 uses banks 111–117. These plates share the available space
# immediately after the cemetery timeline. The padded live-display maps use
# three separate, asset-only banks in the native four-MiB cartridge.
BANKS = (48, 49, 50, 51, 49, 50, 48, 51, 52, 52)


def export(name, count, w, h):
    png = OUT / (name + ".png")
    subprocess.run([ASE, "-b", str(ART / (name + ".aseprite")),
                    "--sheet", str(png), "--sheet-columns", "1",
                    "--data", str(OUT / (name + ".json")), "--format", "json-array"],
                   check=True)
    im = Image.open(png).convert("RGBA")
    if im.size != (w, h*count):
        raise ValueError(f"{name} requires {count} cels at {w}×{h}")
    return [im.crop((0, i*h, w, (i+1)*h)) for i in range(count)]


def pack_plate(name, frames, bank):
    # The last sixteen pixels belong to the shared cartridge lettering.
    frames = [im.crop((0, 0, 160, 128)) for im in frames]
    tiles, colors = classify(frames, reserve_ui=True)
    patterns = {}
    ids = bytearray()
    attrs = bytearray()
    maps = bytearray()
    native = Image.new("RGB", (160, 128*len(frames)))
    for i, (tile, attr) in enumerate(tiles):
        slot = patterns.setdefault(tile, len(patterns))
        ids.append(slot & 255)
        attrs.append(attr | (8 if slot >= 256 else 0))
        planes = np.unpackbits(np.frombuffer(tile, np.uint8)).reshape(8, 2, 8)
        preview = np.asarray(colors[attr],dtype=np.uint8) & 248
        pixels = preview[planes[:, 0] + 2*planes[:, 1]]
        native.paste(Image.fromarray(pixels), ((i%20)*8, (i//20)*8))
        if len(ids) == 320:
            maps.extend(ids+attrs)
            ids.clear()
            attrs.clear()
    native.save(OUT / (name + "-lcd.png"))
    if len(patterns) > 256+208 or len(patterns)*16+len(maps)+64 > 0x4000:
        raise ValueError(f"{name} exceeds the CGB pattern or ROM bank budget")
    # Sprites occupy unsigned tiles below 128. BG patterns stay in the signed
    # region, with bank 1 tiles 208 upward reserved for the cartridge font.
    key = "vecna_" + name
    file(bank,key,
         array(key+"_patterns", b"".join(patterns)) + array(key+"_maps",maps)
         + array(key+"_colors", (rgb555(c) for row in colors for c in row),"uint16_t"))
    # CGB background maps have a 32-byte stride; retain the compact originals
    # for the scripted C4→C5 wake and in-view patcher. Warm transfers DMA
    # a deliberately padded map, including only off-screen neutral columns.
    padded=b"".join(maps[n:n+20]+bytes(12) for n in range(0,len(maps),20))
    assert len(padded)==len(frames)*2*16*32
    return key, len(patterns), len(patterns)*16+len(maps)+64, padded


def pack_holly():
    # One fixed six-slot grid per cel. Attribute choice never changes palette RAM:
    # even in the shared shot, Max gets exactly the same inks as her master.
    pals = [color_table(int(c, 16) for c in pal) for pal in PALS]
    blocks, attributes = [], []
    for f, im in enumerate(export("holly", 7, 16, 24)):
        canvas = np.asarray(im)
        if not np.isin(canvas[:, :, 3], (0, 255)).all():
            raise ValueError("Holly requires hard-edged cels")
        for y in (0, 8, 16):
            for x in (0, 8):
                tile = canvas[y:y+8, x:x+8]
                visible = tile[:, :, 3] == 255
                for p, colors in enumerate(pals):
                    matches = (tile[:, :, :3, None] == colors.T[None, None, :, :]).all(axis=2)
                    if matches[visible].any(axis=1).all():
                        blocks.append(tilebytes(np.where(visible, matches.argmax(axis=2)+1, 0)))
                        attributes.append(p)
                        break
                else:
                    raise ValueError(f"Holly cel {f+1}, tile {x//8},{y//8} exceeds the shared OBJ inks")
    return array("holly_tiles", b"".join(blocks)) + array("holly_attrs", attributes)


if __name__ == "__main__":
    registry = '#pragma bank 107\n#include "vecna.h"\nBANKREF(holly_tiles)\n' + pack_holly()
    entries = []
    bank_bytes = {}
    live_groups={}
    live_ptrs,live_banks=[],[]
    for name, count, bank in zip(NAMES, FRAMES, BANKS, strict=True):
        key, patterns, size, padded = pack_plate(name, export(name, count, 160, 144), bank)
        bank_bytes[bank] = bank_bytes.get(bank, 0) + size
        if bank_bytes[bank] > 0x4000:
            raise ValueError(f"Chapter 5 graphics exceed ROM bank {bank}")
        group=239 if name in NAMES[:4] else (240 if name in NAMES[4:8] else 241)
        used, data = live_groups.get(group,(0,""))
        if used+len(padded)>0x4000: raise ValueError("Native display map bank overflow")
        live_groups[group]=(used+len(padded), data+array(key+"_stride32",padded))
        live_ptrs.append(key+"_stride32");live_banks.append(group)
        registry+=f"extern const uint8_t {key}_stride32[];\n"
        registry += f"extern const uint8_t {key}_patterns[], {key}_maps[];\n"
        registry += f"extern const uint16_t {key}_colors[];\n"
        entries.append(f"    {{{key}_patterns, {key}_maps, {key}_colors, {patterns}, {bank}}}")
    registry += "const MemoryPlate vecna_plates[]={\n" + ",\n".join(entries) + "\n};\n"
    for bank,(_,data) in live_groups.items(): file(bank,f"vecna_live_{bank}",data)
    registry+="const uint8_t *const vecna_live_maps[]={"+",".join(live_ptrs)+"};\n"
    registry+=array("vecna_live_banks",live_banks)
    (GEN/"vecna_plates.c").write_text(registry)
    print("Packed ten Vecna plates and Holly's actor cels.")
    from pack_journey import pack
    pack()

"""Pack the hospital timeline into resident background tiles and alternating cel slots."""
from pathlib import Path

import numpy as np

from reunion_inks import encode_locked
from palette import GEN, array, file, rgb555
from prepare import ROOT

COMMON_BANK = 118
CEL_BANKS = (119, 127, 95)
WIDTH, HEIGHT = 20, 18
MAP_SIZE = WIDTH * HEIGHT
CREDIT_CELS = 2
VRAM_SLOT = 128
FADE_STEPS = 22


def encode(master: Path):
    # Stable, accepted RGB555 palette plan across every cut/credit. An exact
    # local earpiece fix must not train a different palette for the whole film.
    flat, palettes, milliseconds = encode_locked(master, master.with_name("reunion-parent-inks.json"))
    cels = [flat[i:i + MAP_SIZE] for i in range(0, len(flat), MAP_SIZE)]
    room = cels[:-CREDIT_CELS]
    moving = [i for i in range(MAP_SIZE) if any(cel[i] != room[0][i] for cel in room)]
    rows, cols = zip(*(divmod(i, WIDTH) for i in moving), strict=True)
    left, right = min(cols), max(cols) + 1
    top, bottom = min(rows), max(rows) + 1
    resident = list(dict.fromkeys(
        shape for i, (shape, _) in enumerate(room[0]) if i not in moving
    ))
    ids = {shape: i for i, shape in enumerate(resident)}
    if len(resident) > 256:
        raise ValueError("Hospital room exceeds its two resident pattern blocks")
    for stale in GEN.glob("reunion_cels_*.c"):
        stale.unlink()
    colors = [rgb555(color) for row in palettes for color in row]
    fade = []
    for step in range(FADE_STEPS + 1):
        remaining = FADE_STEPS - step
        fade.extend(sum((((color >> shift) & 31) * remaining // FADE_STEPS) << shift
                        for shift in (0, 5, 10)) for color in colors)
    common = array("reunion_resident", b"".join(resident))
    common += array("reunion_room_map",
                    [ids.get(shape, 0) for shape, _ in room[0]] + [p for _, p in room[0]])
    file(COMMON_BANK, "reunion_common", common)
    registry = '#include "reunion.h"\n'
    registry += array("reunion_palette", fade, "uint16_t")
    registry += f"const uint8_t reunion_resident_first = {min(len(resident), 128)};\n"
    registry += f"const uint8_t reunion_resident_second = {max(0, len(resident) - 128)};\n"
    # Attribute bit 3 selects the cel slot in VRAM bank 1.
    records, bank_data, bank_bytes = [], "", 0
    banks = iter(CEL_BANKS)
    bank = next(banks)
    references = []
    prior_frames = elapsed_ms = 0
    palettes = np.asarray(palettes, np.uint8)
    for i, (cel, ms) in enumerate(zip(cels, milliseconds, strict=True)):
        local = {}
        tiles, attrs = [], []
        x1, y1, x2, y2 = (left, top, right, bottom) if i < len(room) else (0, 0, WIDTH, HEIGHT)
        for shape, p in (cel[y * WIDTH + x]
                         for y in range(y1, y2) for x in range(x1, x2)):
            if shape in ids:
                tiles.append(ids[shape])
                attrs.append(p)
            else:
                tiles.append(local.setdefault(shape, len(local)))
                attrs.append(p | 8)
        if len(local) > VRAM_SLOT:
            raise ValueError(f"Cel {i + 1} needs {len(local)} private tiles (limit {VRAM_SLOT})")
        data = bytes([x1, y1, x2 - x1, y2 - y1] + tiles + attrs) + b"".join(local)
        if bank_bytes + len(data) > 0x4000:
            file(bank, f"reunion_cels_{bank}", bank_data)
            bank = next(banks, None)
            if bank is None:
                raise ValueError("Hospital data exceeded its reserved ROM banks")
            bank_data, bank_bytes = "", 0
        key = f"reunion_cel_{i}"
        bank_data += array(key, data)
        bank_bytes += len(data)
        registry += f"extern const uint8_t {key}[];\n"
        elapsed_ms += ms
        end = round(elapsed_ms * 262144 / 4389000)
        ticks = end - prior_frames
        prior_frames = end
        if not 8 <= ticks <= 255:
            raise ValueError(f"Cel {i + 1} has an invalid display time of {ticks} frames")
        records.append(f"{{{bank}, {ticks}, {len(local)}, {key}}}")
        reference = []
        for bits, palette in cel:
            planes = np.unpackbits(np.frombuffer(bits, np.uint8)).reshape(8, 2, 8)
            reference.append(palettes[palette][planes[:, 0] + 2*planes[:, 1]] & 248)
        references.append(np.array(reference).reshape(18,20,8,8,3).transpose(0,2,1,3,4).reshape(144,160,3))
    file(bank, f"reunion_cels_{bank}", bank_data)
    registry += "const ReunionCel reunion_cels[] = {\n    " + ",\n    ".join(records) + "\n};\n"
    registry += f"const uint8_t reunion_credit_index = {len(room)};\n"
    registry += f"const uint8_t reunion_cel_count = {len(cels)};\n"
    file(COMMON_BANK, "reunion_registry", registry)
    np.savez_compressed(GEN.parent / "reunion-lcd.npz", frames=references)
    print(f"Hospital {len(room)} cels and {CREDIT_CELS} credit cards, banks {COMMON_BANK}, {CEL_BANKS}")


if __name__ == "__main__":
    encode(ROOT / "art/Max Wakes Up.aseprite")

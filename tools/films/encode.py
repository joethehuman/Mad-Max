"""Pack and refine one 160x144 png2hicolorgb image for the double-buffered player."""
from pathlib import Path

import numpy as np
from PIL import Image


TILES_SIZE = 360 * 16
ATTRS_SIZE = 18 * 32
PALETTES_OFFSET = 0x1900
PALETTES_SIZE = 4640
LUT = np.array([(c << 3) | (c >> 2) for c in range(32)], dtype=np.int32)


def scanline_groups():
    """Map each scanline and tile palette attribute to its slot in the palette stream."""
    groups = np.empty((144, 8), dtype=np.int32)
    registers = np.arange(8)
    for y in range(144):
        groups[y] = registers
        start = (y % 2) * 4
        registers[start:start + 4] = np.arange(8 + y * 4, 12 + y * 4)
    return groups


SCANLINE_GROUPS = scanline_groups()


def read_image_data(prefix):
    patterns = prefix.with_suffix(".til").read_bytes()
    stream = prefix.with_suffix(".pal").read_bytes()
    mapping = np.fromfile(prefix.with_suffix(".map"), dtype=np.uint8)
    attrs = np.fromfile(prefix.with_suffix(".atr"), dtype=np.uint8)
    if (len(patterns) != TILES_SIZE or len(stream) != PALETTES_SIZE
            or mapping.shape != (360,) or attrs.shape != (360,)):
        raise ValueError(f"Unexpected full-screen converter output for {prefix.name}")
    if (attrs & 0xf0).any():
        raise ValueError(f"Unexpected tile flags in {prefix.name}")
    tile_ids = mapping.astype(np.int32) + ((attrs.astype(np.int32) & 8) << 5)
    if tile_ids.max() >= 360:
        raise ValueError(f"Native tile ID outside converted patterns for {prefix.name}")

    reordered = np.frombuffer(patterns, np.uint8).reshape(360, 16)[tile_ids]
    padded = np.zeros((18, 32), dtype=np.uint8)
    padded[:, :20] = ((attrs & 7) | ((np.arange(360) >= 180) * 8)).reshape(18, 20)
    bank = bytearray(PALETTES_OFFSET + PALETTES_SIZE)
    bank[:TILES_SIZE] = reordered.tobytes()
    bank[TILES_SIZE:TILES_SIZE + ATTRS_SIZE] = padded.tobytes()
    bank[PALETTES_OFFSET:] = stream
    return bank


def decode(bank):
    """Return each LCD pixel's palette index, pen index and expanded RGB555 color table."""
    raw = np.frombuffer(bank[:TILES_SIZE], np.uint8).reshape(18, 20, 8, 2)
    planes = np.unpackbits(raw[..., None], axis=4)
    indices = (planes[:, :, :, 0] + 2 * planes[:, :, :, 1]).transpose(0, 2, 1, 3).reshape(144, 160)
    attrs = np.frombuffer(bank[TILES_SIZE:TILES_SIZE + ATTRS_SIZE], np.uint8).reshape(18, 32)
    if attrs[:, 20:].any() or ((attrs[:, :20] & 8) != (np.arange(18)[:, None] >= 9) * 8).any():
        raise ValueError("Invalid attributes in packed cel")
    hardware_palettes = (attrs[:, :20] & 7).repeat(8, axis=0).repeat(8, axis=1)

    # The first line uses the seeded 8 palettes. Each subsequent HBlank replaces
    # the four registers whose colors survived the previous scanline.
    groups = SCANLINE_GROUPS[np.arange(144)[:, None], hardware_palettes]
    words = np.frombuffer(bank[PALETTES_OFFSET:], "<u2")
    colors = np.stack([(words >> shift) & 31 for shift in (0, 5, 10)], axis=-1)
    return groups, indices, LUT[colors].reshape(-1, 4, 3)


def write_tiles(bank, indices):
    tiles = indices.reshape(18, 8, 20, 8).transpose(0, 2, 1, 3)
    planes = [np.packbits((tiles >> bit) & 1, axis=-1)[..., 0] for bit in (0, 1)]
    bank[:TILES_SIZE] = np.stack(planes, axis=-1).tobytes()


def write_palettes(bank, palettes):
    colors = palettes >> 3
    words = colors[..., 0] | (colors[..., 1] << 5) | (colors[..., 2] << 10)
    bank[PALETTES_OFFSET:] = words.astype("<u2").tobytes()


def refine(bank, source):
    """Fit native RGB555 pen values and per-pixel pen choices to the approved source."""
    groups, indices, palettes = decode(bank)
    pixels = np.asarray(source, dtype=np.int32).reshape(-1, 3)
    flat_groups = groups.ravel()
    for _ in range(5):
        assignments = flat_groups * 4 + indices.ravel()
        count = np.bincount(assignments, minlength=len(palettes) * 4)
        sums = np.stack([np.bincount(assignments, weights=pixels[:, c], minlength=len(count))
                         for c in range(3)], axis=1)
        used = count > 0
        means = sums[used] / count[used, None]
        pens = palettes.reshape(-1, 3).copy()
        pens[used] = LUT[np.abs(means[:, :, None] - LUT).argmin(axis=2)]
        palettes = pens.reshape(-1, 4, 3)
        errors = ((palettes[flat_groups].astype(np.int32) - pixels[:, None, :])**2).sum(axis=2)
        indices = errors.argmin(axis=1).reshape(144, 160)

    write_tiles(bank, indices)
    write_palettes(bank, palettes)
    # Re-decode the final bank bytes; the validation image must represent the cartridge.
    groups, final_indices, palette = decode(bank)
    return bytes(bank), palette[groups, final_indices].astype(np.uint8)


def pack_frame(prefix):
    with Image.open(prefix.with_suffix(".png")) as frame:
        return refine(read_image_data(prefix), np.asarray(frame.convert("RGB")))

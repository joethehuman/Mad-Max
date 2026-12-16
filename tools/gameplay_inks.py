"""Encode approved 8×8 color cells without substituting a neighboring ink."""

import json
from pathlib import Path

import numpy as np

from palette import tilebytes, tileviews

REGISTRY = Path(__file__).resolve().parents[1] / "art/gameplay-palettes.json"


def swatches(name):
    registry = json.loads(REGISTRY.read_text())
    rows = registry["swatches"][registry["assets"][name]]
    return [[tuple(bytes.fromhex(color)) for color in row] for row in rows]


def exact_cells(image, palettes, name, *, available=None):
    pixels = tileviews(image)
    colors, flat = np.unique(pixels.reshape(-1, 3), axis=0, return_inverse=True)
    indexed = flat.reshape(-1, 64)
    lookup = np.full((len(palettes), len(colors)), -1, dtype=np.int16)
    for p, row in enumerate(palettes):
        for shade, color in enumerate(row):
            lookup[p, np.all(colors == color, axis=1)] = shade
    result = []
    width = image.width // 8
    for offset in range(0, len(indexed), 512):
        options = lookup[:, indexed[offset : offset + 512]]
        allowed = (options >= 0).all(axis=2)
        if available is not None:
            allowed &= available[:, (offset + np.arange(allowed.shape[1])) % width]
        if not allowed.any(axis=0).all():
            cell = offset + int(np.flatnonzero(~allowed.any(axis=0))[0])
            raise ValueError(
                f"{name}: mixed palette at pixel {cell % width * 8},{cell // width * 8}"
            )
        owners = allowed.argmax(axis=0)
        for index, owner in enumerate(owners):
            result.append((tilebytes(options[owner, index]), int(owner)))
    return result


RIDE_ACCENTS = ("tank", "slats", "hoop", "rock", "pine", "ridge", "sky")
TOWER, SLATS, HOOP, RUBBLE, STONE_PINE, STONE_RIDGE, STONE_SKY = range(8, 8 + len(RIDE_ACCENTS))


def ride_slots(stage):
    """Eight hardware rows for this 128px stretch. Slots 0 and 4 keep the sky and curb."""
    # Along the road, keep gray stones in slot 6 and reuse the two other
    # accents only between non-overlapping landmarks.
    rows = list(range(8))
    rows[6] = RUBBLE
    if 3 <= stage <= 4:
        rows[5] = SLATS  # shelter
    elif 5 <= stage <= 7:
        rows[5] = HOOP
    if 4 <= stage <= 6:
        rows[7] = 5   # field house
    elif 7 <= stage <= 11:
        rows[7] = SLATS  # bleachers and bench
    elif 27 <= stage <= 33:
        rows[7] = TOWER
    if 13 <= stage < 46:
        # Past the bicycle shop, replace its brick/sky row with the
        # pharmacy and cones, or the two wooden benches between them.
        rows[1] = SLATS if 22 <= stage <= 29 else 6
    # Switch between the bridge and the cemetery. Return slot 7 to
    # the original gold and ivory for dialogue once the last rock is gone.
    if stage >= 46:
        rows[1], rows[6] = STONE_PINE, STONE_RIDGE
        if stage < 62:
            rows[5] = STONE_SKY  # until the arch comes into view
        if stage < 63:
            rows[7] = RUBBLE
    return rows


def ride_swatches():
    return swatches("ride") + [swatches("ride-" + key)[0] for key in RIDE_ACCENTS]


def ride_column(x):
    """Map palettes to hardware slots that stay fixed while this column is visible."""
    # Max rides 43px from the left of the 160px viewport. Use the last
    # lighting stage for columns preloaded beyond the camera stop.
    views = [ride_slots(stage) for stage in range(64)
             if x + 8 > stage*128 - 43 and x < (stage+1)*128 + 117]
    if not views:
        views = [ride_slots(63)]
    return {inks[0]: slot for slot, inks in enumerate(zip(*views))
            if len(set(inks)) == 1}


def ride_cells(image):
    palettes = ride_swatches()
    width = image.width // 8
    slots = np.full((len(palettes), width), -1, dtype=int)
    for col in range(width):
        for ink, slot in ride_column(col * 8).items():
            slots[ink, col] = slot
    cells = exact_cells(image, palettes, "After School", available=slots >= 0)
    return [(tile, int(slots[ink, i % width])) for i, (tile, ink) in enumerate(cells)]

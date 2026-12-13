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


def exact_cells(image, palettes, name):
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
        if not allowed.any(axis=0).all():
            cell = offset + int(np.flatnonzero(~allowed.any(axis=0))[0])
            raise ValueError(
                f"{name}: mixed palette at pixel {cell % width * 8},{cell // width * 8}"
            )
        owners = allowed.argmax(axis=0)
        for index, owner in enumerate(owners):
            result.append((tilebytes(options[owner, index]), int(owner)))
    return result


def ride_slots(stage):
    """Map the two off-camera accent slots to inks for this 128px stretch."""
    timber = 3 <= stage <= 16 or 22 <= stage <= 29
    tower = 27 <= stage <= 33
    hoop = 5 <= stage <= 12
    return (9 if timber else 6, 8 if tower else 10 if hoop else 7)


def ride_swatches():
    return swatches("ride") + [swatches("ride-" + key)[0] for key in ("tank", "slats", "hoop")]

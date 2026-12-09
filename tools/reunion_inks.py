"""Host-only RGB555 field mapping derived from accepted parent—not candidate-trained."""
import base64
import json
import zlib

import numpy as np
from PIL import Image

from export_ase import layered_frames
from lucas_inks import crown_indices
from palette import tilebytes, tileviews

EAR_CUP = 'A2 · Ear cup stitching'
EAR_CUP_SLOT = 4


def encode_locked(master, ticket_path):
    ticket = json.loads(ticket_path.read_text())
    if ticket['dimensions'] != [160, 144, 27]:
        raise ValueError('Unsupported reunion palette ledger dimensions')
    palettes = np.asarray(ticket['palette_rgb888'], dtype=int)
    attrs = zlib.decompress(base64.b64decode(ticket['attributes_zlib_base64']))
    if palettes.shape != (8, 4, 3) or len(attrs) != 27*360 or max(attrs) >= 8:
        raise ValueError('Incomplete accepted-parent palette ledger')
    tiles = []
    ms = []
    for idx, (size, duration, layers) in enumerate(layered_frames(master)):
        ms.append(duration)
        parent = Image.new('RGBA', size)
        candidate = Image.new('RGBA', size)
        for name, x, y, image in layers:
            candidate.alpha_composite(image, (x, y))
            if name != EAR_CUP:
                parent.alpha_composite(image, (x, y))
        original = tileviews(parent).astype(int)
        final = tileviews(candidate).astype(int)
        for j, (before, after) in enumerate(zip(original, final, strict=True)):
            attr = attrs[idx*360+j]
            difference = (before != after).any(axis=1)
            cost = ((before[:, None, :] - palettes[attr][None, :, :])**2) @ (2, 3, 2)
            indices = cost.argmin(axis=1)
            # As Lucas leans across the bedside, follow only crown/window
            # tiles. Skin, clothing, Max and the credits keep their saved inks.
            if idx < 25 and 4 <= j%20 <= 9 and 5 <= j//20 <= 7:
                crown=crown_indices(before,palettes[1])
                if crown is not None:
                    indices,attr=crown,1
            if difference.any():
                if not (14 <= idx <= 24 and j//20 in (9, 10) and j%20 in (14, 15)):
                    raise ValueError('Ear cup layer escapes its native tile lease')
                ox, oy = (j%20)*8, (j//20)*8
                if any(not(113 <= ox+k%8 < 124 and 75 <= oy+k//8 < 84)
                       for k in np.flatnonzero(difference)):
                    raise ValueError('Ear cup layer escapes approved opaque-pixel region')
                # In a partially changed tile, translate *unchanged* texels to
                # the compatible parent RGB555 ink. Do not refit the pillow,
                # linen or any other texels when the cup's tile uses cool ink.
                colors = palettes[attr][indices] & 248
                colors[difference] = after[difference] & 248
                native = palettes[EAR_CUP_SLOT] & 248
                match = (colors[:, None, :] == native[None, :, :]).all(axis=2)
                exact_new = ((after[difference, None, :] == palettes[EAR_CUP_SLOT][None, :, :]).all(axis=2)).any(axis=1)
                if not match.any(axis=1).all() or not exact_new.all():
                    raise ValueError('Ear cup cannot use the exact accepted palette without changing adjacent pixels')
                indices, attr = match.argmax(axis=1), EAR_CUP_SLOT
            tiles.append((tilebytes(indices), attr))
    if len(ms) != 27:
        raise ValueError('Reunion source has no accepted palette lease for this cel count')
    return tiles, palettes, ms

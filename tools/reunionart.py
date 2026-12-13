"""The two end cards are independent signed CGB pages in one aligned atlas.

The preceding hospital sequence is in the high-color film pack. Keep the
old Max Wakes Up study and its color ledger out of the linked cartridge.
"""
from itertools import combinations
import numpy as np
from export_ase import frames
from palette import GEN, array, file, rgb555, tilebytes, tileviews
from prepare import ROOT


def swatches(groups):
    """Combine subsets of four inks without approximating a single pixel."""
    groups = sorted(set(groups), key=lambda g: (-len(g), sorted(g)))
    used = [group for group in groups if not any(group < other for other in groups)]
    while len(used) > 8:
        pairs = [(len(a | b), i, j) for (i, a), (j, b) in combinations(enumerate(used), 2)]
        n, i, j = min(pairs)
        if n > 4:
            raise ValueError(f"Too many distinct four-color palettes in end card: {used}")
        used[i] |= used.pop(j)
    return [sorted(group) + [0] * (4 - len(group)) for group in used] + [[0]*4] * (8-len(used))


def encode(master):
    cards = list(frames(master))
    if len(cards) != 2:
        raise ValueError("End of Tape requires the dedication and the closing skyline")
    data, fades, lengths, references = bytearray(), [], [], []
    counts = []
    for page, (image, duration) in enumerate(cards):
        if image.size != (160,144) or image.getextrema()[3][0] != 255:
            raise ValueError("Credit pages must be opaque and full-screen")
        source = np.array([[rgb555(c) for c in t] for t in tileviews(image)], np.uint16)
        groups = list(map(frozenset, source))
        for idx, inks in enumerate(groups):
            if len(inks) > 4:
                raise ValueError(f"Credit {page+1} cell {idx%20},{idx//20} needs {len(inks)} inks")
        palettes = swatches(groups)
        patterns, tiles, attrs = {}, [], []
        for colors, row in zip(groups, source, strict=True):
            slot = next(i for i, swatch in enumerate(palettes) if colors.issubset(swatch))
            pattern = tilebytes([palettes[slot].index(word) for word in row])
            tile = patterns.setdefault(pattern, len(patterns))
            if tile >= 256:
                raise ValueError(f"Credit {page+1} exceeds 256 tiles")
            tiles.append(tile ^ 128)
            attrs.append(slot | (page << 3))
        counts.append(len(patterns))
        data.extend(b"".join(patterns))
        for plane in (tiles, attrs):
            for i in range(0,360,20):
                data.extend(bytes(plane[i:i+20]).ljust(32, b"\0"))
        for k in range(9):
            fades.extend(sum(((int(ink) >> shift & 31) * k // 8) << shift
                             for shift in (0,5,10)) for row in palettes for ink in row)
        lengths.append(round(duration * 262144 / 4389000))
        references.append(np.asarray(image.convert("RGB")) & 248)
    if not all(60 <= length <= 255 for length in lengths):
        raise ValueError(f"End card exposure out of bounds: {lengths}")
    if len(data) >= 16384:
        raise ValueError("End card atlas overflows bank 119")
    file(119, "reunion_common", array("end_art", data))
    file(118, "reunion_registry", array("end_palettes", fades, "uint16_t") +
         array("end_patterns", counts, "uint16_t") + array("end_duration", lengths))
    # The final film has already faded out before the first page lights up.
    black = np.zeros_like(references[0])
    np.savez_compressed(GEN.parent / "reunion-lcd.npz", frames=[black, *references])
    print(f"End of Tape: {counts} patterns, {lengths} refreshes, {len(data)} atlas bytes")


if __name__ == "__main__":
    encode(ROOT / "art/End of Tape.aseprite")

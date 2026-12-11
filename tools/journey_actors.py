"""Losslessly pack Max and Holly for the scenes where both share the LCD."""
import json
from pathlib import Path

from max_swatches import ink, copper, rust, skin, shade, teal, ice, gold, navy, off, slate

PALETTES = [(ink, copper, rust), (ink, skin, shade), (teal, ice, gold), (navy, off, slate),
            (ink, 'F4C45B', 'C98642'), (ink, 'AC6539', '804A32'), ('387697', '65ACCE', off),
            (navy, 'A33639', ink)]
LAYOUT = json.loads(Path(__file__).with_name('journey_actor_layout.json').read_text())
MAX_POSES = (*range(12), 32, 33, 34, 35, 36, 38)


def parts(actor, index, image):
    """Each box covers up to three inks. Assign every opaque pixel exactly once."""
    pixels = {}
    for y in range(image.height):
        for x in range(image.width):
            rgba = image.getpixel((x, y))
            if rgba[3] == 255:
                pixels[x, y] = bytes(rgba[:3]).hex().upper()
            elif rgba[3]:
                raise ValueError(f'{actor} cel {index}: translucent pixel at {x},{y}')
    boxes = LAYOUT[actor][str(index)]
    result = []
    for x, y, slot in boxes:
        palette = PALETTES[slot]
        tile = []
        for yy in range(y, y+8):
            for xx in range(x, x+8):
                color = pixels.get((xx, yy))
                tile.append(palette.index(pixels.pop((xx, yy)))+1 if color in palette else 0)
        if any(tile):
            result.append((x, y, slot, tile))
    if pixels:
        raise ValueError(f'{actor} cel {index}: layout misses {len(pixels)} pixels')
    return result

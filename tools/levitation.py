"""Encode the cemetery sequence exactly with signed BG tiles and OBJ spill."""
from functools import lru_cache
from itertools import combinations
import hashlib
import json

import numpy as np
from PIL import Image

from palette import BUILD, ROOT, tilebytes


def write_vram(data, address, values):
    for offset in range(0, len(values), 240):
        chunk = values[offset:offset+240]
        dest = address+offset
        data.extend((dest & 255, dest >> 8, len(chunk)))
        data.extend(chunk)


def encode_levitation():
    art = json.loads((ROOT/'art/levitation-palettes.json').read_text())
    base = [tuple(int(ink, 16) for ink in row) for row in art['palettes_rgb555']]
    # Color zero of an OBJ is transparent. The remaining three inks repair
    # pixels whose colors cannot share the same four-color background tile.
    sky = base[0][0]
    objects = [tuple(ink for ink in row if ink != sky) for row in base[:5]]
    objects += [base[5][:3], (base[5][3], *base[6][:2]), (*base[6][2:], sky)]
    covers = [(frozenset(ink for p in slots for ink in objects[p]), slots)
              for n in range(9) for slots in combinations(range(8), n)]

    @lru_cache(None)
    def spill(inks):
        return next(slots for cover, slots in covers if inks <= cover)

    @lru_cache(None)
    def choice(inks, palette):
        missing = inks.difference(palette)
        return len(spill(missing)), len(missing)

    @lru_cache(None)
    def usual(inks):
        return min(range(7), key=lambda slot: choice(inks, base[slot]))

    sheet = Image.open(BUILD/'rise.png').convert('RGBA')
    metadata = json.loads((BUILD/'rise.json').read_text())['frames']
    if not 2 <= len(metadata) <= 30:
        raise ValueError('Levitation cels must fit ROM banks 25–54')
    donor_slots = [int(c) for row in art['tile_palette_rows'] for c in row]
    live = {}
    pages = [[bytes(360), bytes(360)] for _ in range(2)]
    plates, accents, frames = [], [], []

    for index, entry in enumerate(metadata):
        rect = entry['frame']
        x, y, w, h = (rect[k] for k in ('x', 'y', 'w', 'h'))
        image = np.array(sheet.crop((x, y, x+w, y+h)))
        if image.shape != (144, 160, 4) or np.any(image[:, :, 3] != 255):
            raise ValueError('Each levitation cel must be an opaque 160×144 image')
        if np.any(image[:, :, :3] & 7):
            raise ValueError('Use the original RGB555 inks in the levitation master')
        pix = (image[:, :, :3] >> 3) @ np.array([1, 32, 1024])
        tiles = pix.reshape(18, 8, 20, 8).transpose(0, 2, 1, 3).reshape(360, 8, 8)
        inks = [frozenset(tile.ravel()) for tile in tiles]
        packed, sprites, sprite_upload = [], [], bytearray()
        slots = [usual(colors) for colors in inks]
        accent = base[7]
        if index == len(metadata)-1:
            # Preserve the approved still and its original tile assignments.
            if hashlib.sha256(image[:, :, :3].tobytes()).hexdigest() != art['lcd_rgb_sha256']:
                raise ValueError('The levitation apex must match the approved still')
            slots = donor_slots
        else:
            spills = [colors for colors, slot in zip(inks, slots) if colors.difference(base[slot])]
            candidates = sorted({colors for ink_set in spills for colors in combinations(sorted(ink_set), 4)})
            if candidates:
                accent = min(candidates, key=lambda p: sum(
                    min(choice(colors, base[usual(colors)])[0], choice(colors, p)[0]) for colors in spills))
                slots = [7 if choice(colors, accent) < choice(colors, base[slot]) else slot
                         for colors, slot in zip(inks, slots)]

        row_objects = [0]*18
        page = index % 2
        palettes = base[:7]+[accent]
        for cell, (tile, colors, slot) in enumerate(zip(tiles, inks, slots)):
            row, col = divmod(cell, 20)
            palette = palettes[slot]
            codes = np.zeros((8, 8), np.uint8)
            outstanding = np.ones((8, 8), bool)
            for color, ink in enumerate(palette):
                matches = tile == ink
                codes[matches] = color
                outstanding &= ~matches
            packed.append((tilebytes(codes), slot))
            for obj_palette in spill(colors.difference(palette)):
                indices = np.zeros((8, 8), np.uint8)
                for color, ink in enumerate(objects[obj_palette], 1):
                    matches = (tile == ink) & outstanding
                    indices[matches] = color
                    outstanding &= ~matches
                sprites.extend((row*8+16, col*8+8, page*40+len(sprite_upload)//16, obj_palette))
                sprite_upload.extend(tilebytes(indices))
                row_objects[row] += 1
            if outstanding.any():
                raise ValueError(f'An ink was lost on levitation cel {index+1}, tile {cell}')
        count = len(sprites)//4
        if count > 40 or max(row_objects) > 10 or (slots == donor_slots and count):
            raise ValueError(f'Levitation cel {index+1} needs {count} objects, {max(row_objects)} across')

        # Compile only writes that cannot affect the current map: reuse any
        # unchanged patterns, and place all others in presently unused slots.
        patterns = list(dict.fromkeys(pattern for pattern, _ in packed))
        free = iter(sorted(set(range(512)) - set(live.values())))
        current = {p: live.get(p) for p in patterns}
        new = {}
        for pattern in patterns:
            if current[pattern] is None:
                location = next(free, None)
                if location is None:
                    raise ValueError(f'Levitation cel {index+1} exceeds double-buffered tile VRAM')
                current[pattern] = location
                new[location] = pattern
        live = current
        data = bytearray()
        for bank in (0, 1):
            if bank == 0:
                write_vram(data, 0x8000 + page*40*16, sprite_upload)
            # Signed background tiles start at $9000 for IDs 0–127 and
            # $8800 for IDs 128–255. OBJ tiles use the separate $8000 area.
            updates = sorted((0x8800 + ((loc & 255) ^ 128)*16, pattern)
                             for loc, pattern in new.items() if loc//256 == bank)
            start = 0
            block = bytearray()
            for address, pattern in updates:
                if address != start+len(block):
                    write_vram(data, start, block)
                    start, block = address, bytearray()
                block.extend(pattern)
            write_vram(data, start, block)
            grid = bytes(((live[p] >> 8) << 3) | slot if bank else live[p] & 255 for p, slot in packed)
            previous = pages[page][bank]
            for row in range(18):
                segment = slice(row*20, row*20+20)
                dest = (0x9c00 if page else 0x9800) + row*32
                # Initialize both maps on first use, then update only changed rows.
                if index < 2 or grid[segment] != previous[segment]:
                    write_vram(data, dest, grid[segment])
            pages[page][bank] = grid
            data.extend((0, 0))
        data.append(count)
        data.extend(sprites)
        ticks = round(entry['duration']*59.7275/1000)
        if not 2 <= ticks <= 255:
            raise ValueError(f'Invalid levitation cel duration of {ticks} VBlanks')
        plates.append((ticks, data))
        accents.extend(accent)
        frames.append(image[:, :, :3])

    np.savez_compressed(BUILD/'film-reference.npz', frames=frames,
                        ticks=[ticks for ticks, _ in plates])
    return plates, [c for row in base for c in row], accents, [c for row in objects for c in (0, *row)]

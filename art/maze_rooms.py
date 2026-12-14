"""Pack editable Creel House and school cels into CGB room plates.

The optional --author redraws the illustration masters. Normal builds read
the checked-in cels directly. The floor and door geometry lives in maze_map.py.
"""

import argparse
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from export_ase import frames
import maze_map as m

MASTER = ROOT / 'art/Creel House and school.aseprite'
GEN = ROOT / 'build/gen'
BANKS = (*range(212, 220), 233, 234, 235, 236)
ROOM_IDS = [i for i, r in enumerate(m.rooms) if r and i not in (m.WEST, m.EAST, m.RAFTERS)]
USED = ROOT / 'art/Used thresholds.aseprite'

# Opposite faces of a door share one key. Each one-way descent gets a
# separate session bit, even when a nearby door leads to the same room.
HINGES = {}
for i, room in enumerate(m.rooms):
    if room:
        for d in room.doors:
            if d.style == 'door':
                HINGES.setdefault(tuple(sorted((i, d.destination))), len(HINGES) + 1)
for i, room in enumerate(m.rooms):
    if room:
        for d in room.doors:
            if d.style == 'drop':
                HINGES[i, d.x, 'drop'] = len(HINGES) + 1


def hinge(room, door):
    if door.style == 'drop':
        return HINGES[room, door.x, 'drop']
    return HINGES.get(tuple(sorted((room, door.destination))), 0)


def patches(r, im, after):
    # Compile the smallest changed tile rectangle for each threshold.
    # Indices matter even when two different palettes share the same bits.
    delta = ImageChops.difference(im.convert('RGB'), after.convert('RGB'))
    levels = (r, m.WEST, m.EAST, m.RAFTERS) if r == m.FOYER else (r,)
    for level in levels:
        room = m.rooms[level]
        for door in room.doors:
            if door.style not in ('door', 'drop'):
                continue
            key = hinge(level, door)
            foot = room.feet(door.x)
            top, bottom = (
                (foot - 8, foot + 8)
                if door.style == 'drop'
                else (foot - (26 if r == m.FOYER else 52), foot)
            )
            if level == m.TRUNK and door.style == 'drop':
                top -= 8
            crop = (door.left, top, door.right + 1, bottom)
            bounds = delta.crop(crop).getbbox()
            if not bounds:
                raise ValueError((room.title, door.label, 'missing used state'))
            a, b, c, d = bounds
            delta.paste((0, 0, 0), crop)
            yield key, (door.left + a) // 8, (top + b) // 8, (door.left + c + 7) // 8, (top + d + 7) // 8
    if delta.getbbox():
        raise ValueError(('unassigned threshold', r, delta.getbbox()))


def pack_room(im, r, used):
    from gameplay_inks import exact_cells, swatches

    width = m.rooms[r].width
    pal = np.array(swatches(f'maze-{r}'), dtype=np.int32)
    cells = exact_cells(im.crop((0, 0, width, 144)), pal, m.rooms[r].title)
    lut = {}

    def encode(block):
        ids = []
        attrs = []
        for tile, ink in block:
            n = lut.setdefault(bytes(tile), len(lut))
            ids.append((128 + n) & 255 if n < 256 else n - 256)
            attrs.append(int(ink) | (8 if n >= 256 else 0))
        return ids, attrs

    ids, attrs = encode(cells)
    overlays = []
    occupied = set()
    after = Image.alpha_composite(im, used)
    for key, x, y, x1, y1 in patches(r, im, after):
        patch = exact_cells(after.crop((8 * x, 8 * y, 8 * x1, 8 * y1)), pal, f'{r} threshold {key}')
        slots = {(i, j) for j in range(y, y1) for i in range(x, x1)}
        assert not occupied & slots, (r, key, occupied & slots)
        occupied.update(slots)
        tiles, inks = encode(patch)
        overlays.append((key, x, y, x1 - x, y1 - y, tiles + inks))
    if len(lut) > 464:
        raise ValueError((m.rooms[r].title, len(lut), 'patterns; maximum 464'))
    pal = pal // 8
    words = (pal[:, :, 0] + (pal[:, :, 1] << 5) + (pal[:, :, 2] << 10)).ravel().tolist()
    return b''.join(lut), ids, attrs, words, overlays


def make_layout(assign):
    ds = []
    rs = []
    for index, room in enumerate(m.rooms):
        if room is None:
            rs.append('{0}')
            continue
        first = len(ds)
        for door in room.doors:
            ds.append(
                '{%d,%d,%d,%d,%d,MZ_%s,%d,STRIP_%s}'
                % (
                    door.x,
                    door.left,
                    door.right,
                    door.destination,
                    door.arrival,
                    door.style.upper(),
                    hinge(index, door),
                    door.card,
                )
            )
        g, p = assign[m.FOYER if index in (m.WEST, m.EAST, m.RAFTERS) else index]
        rs.append(
            '{"%s",%d,%d,%d,%d,%d,%d,%d,%d,%d,%d}'
            % (
                room.title,
                room.width,
                room.left,
                room.right,
                room.floor,
                room.stair_start,
                room.rise,
                first,
                len(room.doors),
                g,
                p,
            )
        )
    return (
        'static const MazeDoor doors[]={\n'
        + ',\n'.join(ds)
        + '\n};\nstatic const MazeRoom rooms[]={\n'
        + ',\n'.join(rs)
        + '\n};\n'
    )


def main(author=False):
    if author:
        from maze_illustrate import author_masters

        author_masters(ROOM_IDS, MASTER, USED)
    cels = list(frames(MASTER))
    overlays = list(frames(USED))
    entries = {
        r: pack_room(cell[0], r, patch[0]) for r, cell, patch in zip(ROOM_IDS, cels, overlays, strict=True)
    }
    groups = [[] for _ in BANKS]
    used = [0] * len(BANKS)
    assign = {}

    def size(r):
        pix, ids, attrs, _, patches = entries[r]
        return len(pix) + 2 * len(ids) + 128 + sum(7 + len(p[-1]) for p in patches)

    for r in sorted(ROOM_IDS, key=size, reverse=True):
        g = used.index(min(used))
        assign[r] = (g, len(groups[g]))
        groups[g].append(r)
        used[g] += size(r)
    GEN.mkdir(exist_ok=True, parents=True)
    if max(used) > 15600:
        raise ValueError(('map banks full', used))
    header = f'enum {{ MAZE_HINGES={len(HINGES) + 1} }};\n'
    for g, group in enumerate(groups):
        source = f'#pragma bank {BANKS[g]}\n#include "mind_plates.h"\n'
        rows = []
        for r in group:
            pats, ids, attrs, pal, patches = entries[r]
            doors = []
            for h, x, y, w, t, data in patches:
                name = f'leaf{r}_{h}'
                source += 'static const uint8_t ' + name + '[]={' + ','.join(map(str, data)) + '};\n'
                doors.append(f'{{{h},{x},{y},{w},{t},{name}}}')
            if doors:
                source += f'static const Ajar patches{r}[]={{' + ','.join(doors) + '};\n'
            for name, typ, data in [
                ('pix', 'uint8_t', pats),
                ('ids', 'uint8_t', ids),
                ('attr', 'uint8_t', attrs),
                ('pal', 'uint16_t', pal),
            ]:
                source += 'static const %s %s%d[]={%s};\n' % (typ, name, r, ','.join(map(str, data)))
            rows.append(
                '{pix%d,ids%d,attr%d,pal%d,%d,%d,%d,%s}'
                % (
                    r,
                    r,
                    r,
                    r,
                    len(pats) // 16,
                    m.rooms[r].width // 8,
                    len(doors),
                    f"patches{r}" if doors else "0",
                )
            )
        source += 'static const MazePlate plates[]={' + ','.join(rows) + '};\n'
        fn = f'void maze_plate_{g}(uint8_t index) BANKED'
        source += fn + ' {load_maze_plate(plates+index);}\n'
        header += fn + ';\n'
        (GEN / f'mazerooms_{g}.c').write_text(source)
    (GEN / 'maze_layout.h').write_text(header + make_layout(assign))
    print(
        'Maze plates: %d illustrated rooms / 12 CGB banks; largest group %d bytes.'
        % (len(entries), max(used))
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--author', action='store_true')
    main(parser.parse_args().author)

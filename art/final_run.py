"""Editable course and pixel paintings for the second storm chase."""
from pathlib import Path
from random import Random

from first_run import (
    ROWS, PALETTES, TileSet, array, clock, clouds, ledge, rgb, ruins, stamp, storm,
)

# x, width, warning, lane (0 = shared, 1 = high, 2 = covered)
HAZARDS = (
    (296, 22, 'DEBRIS', 0),
    (488, 36, 'SWEEP', 0),
    (672, 22, 'DEBRIS', 0),
    (728, 36, 'SWEEP', 0),
    (1320, 48, 'CRACK', 1),
    (1216, 34, 'SWEEP', 2),
    (1456, 36, 'SWEEP', 2),
    (1640, 32, 'SWEEP', 2),
    (2016, 40, 'CRACK', 1),
    (2072, 36, 'SWEEP', 1),
    (2024, 160, 'COLLAPSE', 2),
    (2624, 40, 'LAST_GAP', 0),
)
# Divergence, height reached, merge starts, merge ends.
FORKS = ((1088, 1152, 1696, 1760), (1864, 1928, 2192, 2256))
CHECKPOINTS = (72, 554, 968, 1784, 2496)
FINISH = 2696
COLS = (FINISH + 168) // 8

ART_BANK = 120
MAP_BANK = 121
MAP_CHUNK = 192
PORTAL = ('191326', '51466a', '9da8bf', 'fff4d5')


def floor(x, fork, lane):
    start, _, _, end = fork
    extent = min(x - start, 64, end - x)
    return 104 + (extent // 4 if lane == 2 else -(extent * 3 // 8))


def mine(d):
    d.polygon([(0, 0), (111, 0), (122, 16), (108, 29), (102, 46),
               (88, 59), (89, 77), (99, 103), (112, 112), (0, 112)], fill=1)
    d.polygon([(0, 20), (40, 19), (56, 32), (61, 41), (78, 54),
               (80, 73), (88, 89), (94, 104), (0, 104)], fill=0)
    faces = (
        [(0, 0), (60, 0), (55, 19), (29, 22), (14, 13), (0, 15)],
        [(47, 20), (66, 5), (94, 6), (106, 19), (95, 38), (72, 47), (57, 34)],
        [(95, 38), (108, 28), (102, 46), (88, 59), (89, 77), (79, 68), (76, 53)],
        [(2, 92), (26, 88), (34, 95), (55, 94), (66, 99), (84, 93), (97, 103), (3, 108)],
    )
    for face in faces:
        d.polygon(face, fill=2)
        d.line(face[:4], fill=3)
    d.line([(42, 79), (51, 60), (59, 57), (67, 66), (72, 80), (72, 103)], fill=2, width=2)
    d.line([(43, 79), (53, 62), (60, 61), (67, 69), (70, 83)], fill=3)
    d.line([(62, 5), (81, 11), (92, 9)], fill=1)
    d.line([(67, 25), (78, 17), (96, 20)], fill=1)
    d.line((91, 102, 73, 100), fill=3)


def collapse(d):
    d.polygon([(7, 6), (22, 1), (39, 17), (49, 39), (59, 52),
               (58, 70), (68, 88), (75, 110), (66, 129), (8, 129),
               (10, 116), (22, 103), (14, 93), (25, 75), (22, 53)], fill=1)
    seams = (
        [(7, 6), (22, 1), (39, 17), (49, 39), (59, 52), (58, 70), (68, 88)],
        [(20, 41), (32, 33), (44, 40), (45, 57), (34, 68), (52, 79)],
        [(23, 79), (38, 82), (24, 102), (44, 108), (63, 100), (69, 109)],
        [(12, 121), (36, 113), (52, 119), (69, 115)],
    )
    for seam in seams:
        d.line(seam, fill=2, width=2)
    for x, y in ((40, 72), (15, 98), (51, 90), (9, 110), (36, 120)):
        d.line([(x - 3, y + 2), (x, y), (x + 4, y + 3)], fill=3)
    d.line([(18, 16), (24, 10), (34, 21), (42, 38)], fill=3)
    d.line([(29, 88), (38, 82), (48, 87)], fill=3)


def portal(d):
    rim = [(4, 104), (11, 89), (8, 76), (12, 65), (10, 52),
           (15, 41), (14, 31), (26, 18), (27, 8), (43, 1),
           (50, 11), (63, 16), (62, 27), (72, 43), (68, 51),
           (77, 67), (71, 82), (75, 94), (83, 101), (82, 104)]
    d.polygon(rim, fill=1)
    d.line(rim, fill=2, width=2)
    d.polygon([(17, 103), (17, 84), (20, 74), (19, 56), (25, 47), (24, 35),
               (32, 28), (37, 18), (44, 12), (54, 22), (55, 35),
               (62, 43), (62, 64), (69, 78), (65, 94), (72, 103)], fill=3)
    d.polygon([(20, 91), (33, 86), (64, 89), (71, 103), (18, 103)], fill=2)
    # The room beyond the opening, with the window and Lucas reaching toward Max.
    d.line([(27, 40), (32, 34), (55, 34), (55, 55), (28, 55), (28, 42)], fill=2)
    d.line((42, 35, 42, 55), fill=2)
    d.line((29, 46, 55, 46), fill=2)
    d.line([(62, 77), (54, 77), (50, 80), (51, 84), (67, 84)], fill=1)
    d.line((65, 85, 65, 92), fill=1)
    d.polygon([(37, 57), (47, 58), (51, 66), (48, 79), (47, 87),
               (48, 100), (41, 100), (39, 85), (37, 86), (35, 100),
               (29, 100), (31, 85), (29, 74), (27, 70), (19, 74), (17, 70),
               (26, 64), (32, 64)], fill=0)
    d.polygon([(35, 55), (35, 50), (38, 47), (45, 47), (48, 51),
               (47, 58), (44, 61), (38, 60), (36, 57)], fill=0)
    d.line([(37, 55), (37, 57), (40, 59), (44, 58)], fill=1)
    d.line([(34, 64), (31, 69), (33, 80), (44, 81), (47, 66)], fill=1, width=2)
    d.line((39, 65, 38, 78), fill=2)
    d.line((17, 70, 20, 70), fill=1)
    d.point((37, 53), fill=2)
    d.line([(32, 32), (37, 22), (45, 15), (54, 26)], fill=3)
    for x, y in ((6, 84), (9, 57), (15, 33), (22, 20), (63, 31), (74, 57), (79, 87)):
        d.line((x, y, x + 2, y - 3), fill=2)
        d.point((x - 1, y + 2), fill=3)


def lantern(d):
    d.line((7, 30, 7, 12), fill=2, width=2)
    d.polygon([(1, 11), (7, 5), (13, 11), (10, 19), (4, 19)], fill=1)
    d.line([(1, 11), (7, 5), (13, 11)], fill=2)
    d.rectangle((5, 10, 9, 16), fill=3)
    d.point((7, 3), fill=3)


def paint_world(tiles):
    rows = [[None] * COLS for _ in range(ROWS)]

    def apply(im, at, y, palette, transparent=False):
        for x in range(0, im.width, 8):
            for top in range(0, im.height, 8):
                col, row = (at + x) // 8, (y + top) // 8
                if not (0 <= col < COLS and 0 <= row < ROWS):
                    continue
                if transparent and not im.crop((x, top, x + 8, top + 8)).getbbox():
                    continue
                rows[row][col] = im, x, top, palette

    sky = stamp(192, 128, lambda d: clouds(d, Random(11))).crop((24, 0, 120, 128))
    for x in range(0, COLS * 8, sky.width):
        apply(sky, x, 0, 0)
    for x, y, kind in ((144, 32, 2), (272, 40, 0), (512, 40, 1),
                       (632, 32, 1), (896, 32, 2), (1048, 24, 1),
                       (1296, 16, 2), (1440, 24, 0), (1696, 40, 1),
                       (1840, 24, 1), (2072, 16, 2), (2304, 32, 0), (2472, 24, 2)):
        apply(ruins(kind), x, y, 1, True)
    apply(stamp(128, 112, mine).crop((24, 16, 112, 112)), 24, 16, 2, True)
    # A small ivory opening beyond the starting ledge gives the new sightline
    # the same color and shape as the light Max first saw between the rocks.
    def distant_opening(draw):
        draw.polygon([(2, 19), (2, 12), (4, 9), (3, 6), (7, 1),
                      (12, 3), (15, 7), (13, 11), (15, 16), (13, 19)], fill=1)
        draw.polygon([(5, 15), (5, 8), (8, 4), (11, 5), (12, 10),
                      (11, 16), (9, 18)], fill=2)
        draw.polygon([(7, 14), (7, 8), (9, 6), (10, 9), (10, 14),
                      (8, 16)], fill=3)
        draw.line([(2, 22), (7, 20), (10, 21), (13, 20)], fill=1)
    apply(stamp(16, 24, distant_opening), 144, 48, 4, True)
    apply(stamp(40, 96, clock), 352, 8, 3, True)
    apply(stamp(88, 104, portal), 2640, 0, 4, True)

    apply(stamp(80, 136, collapse).crop((0, 88, 80, 136)), 2016, 88, 3, True)

    for col in range(COLS):
        x = col * 8
        fork = next((f for f in FORKS if f[0] <= x < f[3]), None)
        for lane in (2, 1) if fork else (0,):
            top = floor(x, fork, lane) if fork else 104
            top = (top + 1) & ~1
            hazard = next((kind for start, width, kind, route in HAZARDS
                           if start <= x < start + width and lane == route), None)
            if hazard in ('LAST_GAP', 'COLLAPSE'):
                continue
            crack = hazard == 'CRACK'
            thickness = 24 if lane == 1 and fork[1] <= x < fork[2] else 32
            seed = col % 2
            apply(ledge(top, seed, crack, thickness), x, 0, 3 if crack else 2, True)

    apply(stamp(16, 32, lantern), 1776, 72, 3, True)
    apply(stamp(16, 32, lantern), 2488, 72, 3, True)
    # Pale stone before the last drop. Keep the rim aligned with collision.
    lip = stamp(16, 8, lambda d: d.line([(0, 3), (4, 2), (10, 2), (15, 4)], fill=3, width=2))
    apply(lip, 2608, 104, 4)
    return [[tiles.tile(*cell) for cell in row] for row in rows]


def generate(out):
    tiles = TileSet()
    world = paint_world(tiles)
    edge = []
    for row in range(14):
        im = stamp(16, 8, lambda d: storm(d, row, 0))
        edge.extend(tiles.tile(im, x, 0, 5) for x in (0, 8))
    for i in (2, 5):
        edge.append(tiles.tile(stamp(8, 8, lambda d: d.polygon(
            [(0, i), (7, i - 3), (7, i), (0, i + 4)], fill=1)), 0, 0, 5))
    colors = PALETTES[:4] + (PORTAL,) + PALETTES[5:]
    print(f'Final Run: {len(tiles.patterns)} resident background tiles')
    out.joinpath('final_run_art.c').write_text(f'#pragma bank {ART_BANK}\n#include <stdint.h>\n' +
        array('final_patterns', b''.join(tiles.patterns)) +
        array('final_palettes', (rgb(c) for pal in colors for c in pal), 'uint16_t') +
        array('final_storm', (v for cell in edge for v in cell)) +
        array('final_start_tiles', (tile for row in world for tile, _ in row[:22])) +
        array('final_start_attrs', (attr for row in world for _, attr in row[:22])))
    for at in range(0, COLS, MAP_CHUNK):
        block = (v for x in range(at, min(at + MAP_CHUNK, COLS)) for row in world for v in row[x])
        bank = MAP_BANK + at // MAP_CHUNK
        out.joinpath(f'final_run_map{bank}.c').write_text(
            f'#pragma bank {bank}\n#include <stdint.h>\n' + array(f'final_map{bank}', block))
    out.joinpath('final_run_course.h').write_text(
        f'#define FINAL_ART_BANK {ART_BANK}\n#define FINAL_MAP_BANK {MAP_BANK}\n'
        f'#define FINAL_COLS {COLS}u\n#define FINAL_FINISH {FINISH}u\n'
        f'#define FINAL_TILES {len(tiles.patterns)}u\n'
        f'#define FINAL_FORK_HINT {FORKS[1][0] - 136}u\n'
        f'#define FINAL_LIP {HAZARDS[-1][0]}u\n'
        + 'static const RunFork final_forks[] = {\n'
        + ''.join('    {' + ', '.join(map(str, fork)) + '},\n' for fork in FORKS)
        + '};\nstatic const Hazard final_hazards[] = {\n'
        + ''.join(f'    {{{x}, {width}, {kind}, {route}}},\n'
                  for x, width, kind, route in sorted(HAZARDS))
        + '};\nstatic const uint16_t final_checkpoints[] = {' + ', '.join(map(str, CHECKPOINTS)) + '};\n')


if __name__ == '__main__':
    generate(Path(__file__).resolve().parents[1] / 'build/gen')

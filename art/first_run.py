"""Editable tile paintings and course layout for First Run."""
from pathlib import Path
import sys
from random import Random
from PIL import Image, ImageDraw

FINISH = 6752
FORK_START, FORK_TOP, MERGE_START, MERGE_END = 2232, 2296, 3856, 3920
ROWS = 16

# The two fork paths share the approach and the clock beyond the fork.
# x, width, tell, path (0 = shared, 1 = exposed, 2 = covered)
HAZARDS = (
    (264, 24, 'CRACK', 0), (512, 38, 'SWEEP', 0), (808, 22, 'DEBRIS', 0),
    (1080, 32, 'CRACK', 0), (1376, 36, 'SWEEP', 0), (1592, 22, 'DEBRIS', 0),
    (1784, 32, 'CRACK', 0), (1992, 38, 'SWEEP', 0),
    (2592, 40, 'CRACK', 1), (2816, 32, 'SWEEP', 2),
    (3232, 48, 'CRACK', 1), (3536, 36, 'SWEEP', 2),
    (4080, 24, 'DEBRIS', 0), (4304, 32, 'CRACK', 0), (4472, 36, 'SWEEP', 0),
    (4720, 32, 'CRACK', 0), (4856, 22, 'DEBRIS', 0), (4984, 36, 'SWEEP', 0),
    (5200, 40, 'CRACK', 0), (5344, 34, 'SWEEP', 0), (5496, 22, 'DEBRIS', 0),
    (5696, 32, 'CRACK', 0), (5832, 36, 'SWEEP', 0), (5960, 24, 'DEBRIS', 0),
    (6136, 40, 'CRACK', 0), (6256, 34, 'SWEEP', 0), (6384, 22, 'DEBRIS', 0),
    (6480, 32, 'SWEEP', 0), (6592, 40, 'CRACK', 0),
)
CHECKPOINTS = (72, 688, 1248, 1704, 2120, 2456, 3064, 3960, 4616, 5104, 5600, 6056, 6416)
COLS = (FINISH + 168) // 8

PALETTES = (
    ('261221', '401829', '602035', '902d40'),  # cloud strata
    ('261221', '3b1929', '662638', '8a3a4b'),  # distant ruins
    ('201323', '452332', '814050', 'c67573'),  # ground
    ('321927', '744454', 'b47569', 'f1ba8a'),  # unstable ground / clock
    ('261221', '63465b', 'bdaaab', 'fff4d5'),  # light and its violet halo
    ('250e21', '64192c', 'b82c42', 'fa7467'),  # storm
    ('17172a', '343050', '6f5390', 'd3c4ec'),  # Snow Ball
    ('1e1728', '4e364d', 'ae7283', 'fff1d7'),  # captions
)

def fork_floor(x, route):
    extent = min(max(x - FORK_START, 0), 64, max(MERGE_END - x, 0))
    return 104 + (extent // 4 if route == 2 else -(extent * 3 // 8))


def pack_tile(tile):
    out = []
    for y in range(8):
        pixels = [tile.getpixel((x, y)) for x in range(8)]
        out.extend(sum(((p >> b) & 1) << (7 - x) for x, p in enumerate(pixels)) for b in (0, 1))
    return bytes(out)


def runner_master(name):
    # These are the editable 1:1 Aseprite masters. No resize or color fitting.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
    from export_ase import frames
    return next(frames(Path(__file__).parent / 'runner' / (name + '.aseprite')))[0]


def exact_index(sheet, colors):
    inks = {tuple(bytes.fromhex(c)) + (255,): i for i,c in enumerate(colors)}
    data = [inks[p] if p[3] else 0 for p in sheet.getdata()]
    indices = Image.new('L', sheet.size)
    indices.putdata(data)
    return indices


def unpack_cell(bits):
    im = Image.new('L', (8,8))
    im.putdata([sum(((bits[y*2+b] >> (7-x)) & 1) << b for b in (0,1))
                for y in range(8) for x in range(8)])
    return im


def place_clock(apply, underneath, cx, cy):
    # Composite into the actual native world cells. Clock hands and pendulum
    # are opaque ink 0, not sky. Keep the original warm palette on every
    # enclosed tile; the thin outer silhouette picks up the red sky light.
    case = runner_master('Clock case')
    assert case.size == (40,96)
    alpha, indexed = case.getchannel('A'), exact_index(case, PALETTES[3])
    assert set(alpha.getdata()) == {0,255}
    for y in range(0,96,8):
        for x in range(0,40,8):
            rect=(x,y,x+8,y+8); mask=alpha.crop(rect)
            if not mask.getbbox():
                continue
            ink=indexed.crop(rect); a,b=cx+x,cy+y
            if mask.getextrema()[0]:
                apply(ink,a,b,3)
            else:
                bg,pal=underneath(a,b)
                assert pal == 0, 'Clock rim must use its registered sky inks'
                bg.paste(ink, (0,0), mask)
                apply(bg,a,b,pal)


def stamp(w, h, draw):
    im = Image.new('L', (w, h))
    draw(ImageDraw.Draw(im))
    return im


def clouds(d, rng):
    for y in (16, 32, 48, 64):
        rise = rng.randrange(6, 16)
        d.polygon([(0, y), (44, y - rise), (70, y - rise + 2), (116, y - 5),
                   (156, y - 12), (191, y), (156, y - 5), (112, y + 2),
                   (64, y - rise + 7), (38, y - rise + 8)], fill=1)
    for _ in range(39):
        x, y = rng.randrange(182), rng.randrange(62)
        d.line((x, y, x + rng.randrange(1, 8), y - 1), fill=rng.choice((1, 2)))
    d.line([(130, 0), (120, 8), (132, 10), (115, 21), (119, 21), (111, 28)], fill=2)
    d.line([(130, 0), (120, 8), (132, 10), (124, 15)], fill=3)


def legacy_ceiling(apply, width, order, legacy_crop):
    """Recover legacy slot identities used by the LCD rows below the world."""
    src = stamp(192,128,lambda d: clouds(d,Random(11))).crop(
        (legacy_crop[0],0,legacy_crop[1],128))
    for x in range(0,width,src.width):
        apply(src,x,0,0)


def storm_ceiling(apply, width, order, legacy_crop):
    """Arrange the three painted 128px shelves, then layer the retained lower haze.

    The layered .aseprite is the native master. Each join shares nine pixels of
    dusk at the top; the broken streamers terminate before the panel edges.
    The old painting is only used below world y64 to preserve the lower sky.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
    from export_ase import frames
    rgba, _ = next(frames(Path(__file__).with_name('Storm ceiling.aseprite')))
    inks = {tuple(bytes.fromhex(c)) + (255,): i for i,c in enumerate(PALETTES[0])}
    assert rgba.size == (384, 64), 'Storm ceiling must retain its three native panels'
    atlas = Image.new('L', rgba.size)
    atlas.putdata([inks[rgba.getpixel((x,y))] for y in range(64) for x in range(384)])
    panels = [atlas.crop((x,0,x+128,64)) for x in (0,128,256)]
    for i,x in enumerate(range(0,width,128)):
        apply(panels[order[i % len(order)]], x, 0, 0)
    ext = stamp(192,128,lambda d: clouds(d,Random(11))).crop(
        (legacy_crop[0],64,legacy_crop[1],128))
    for x in range(0,width,ext.width):
        apply(ext,x,64,0)


def ruins(kind):
    def draw(d):
        if kind == 0:
            d.polygon([(2, 33), (8, 15), (26, 13), (42, 2), (53, 13), (61, 15),
                       (57, 39), (31, 44), (21, 42)], fill=1)
            d.line([(8, 15), (26, 13), (42, 2), (53, 13), (61, 15)], fill=2)
            d.polygon([(30, 17), (42, 7), (53, 18), (51, 34), (30, 38)], fill=2)
            d.rectangle((38, 20, 44, 29), fill=0)
            d.line((41, 20, 41, 29), fill=3)
            d.line((38, 24, 44, 24), fill=3)
            d.line([(9, 34), (30, 31), (30, 17)], fill=3)
            d.polygon([(20, 44), (25, 48), (16, 47)], fill=2)
        elif kind == 1:
            d.polygon([(0, 13), (22, 9), (34, 1), (63, 6), (59, 18), (43, 23),
                       (38, 32), (24, 29), (18, 34), (6, 27)], fill=1)
            d.line([(0, 13), (22, 9), (34, 1), (63, 6), (49, 12), (30, 13)], fill=2)
            d.line([(3, 16), (23, 13), (30, 13), (49, 12), (63, 6)], fill=3)
            d.line([(20, 18), (36, 17), (40, 23), (51, 20)], fill=2)
            d.line((28, 34, 25, 42), fill=2)
        else:
            d.polygon([(1, 18), (6, 12), (24, 14), (27, 10), (24, 3), (28, 1),
                       (37, 11), (55, 5), (62, 15), (62, 23), (48, 25), (40, 21),
                       (21, 27), (13, 24)], fill=1)
            d.line([(2, 17), (14, 18), (27, 15), (38, 15), (55, 5), (61, 14)], fill=2)
            d.line((26, 4, 31, 13), fill=3)
            d.line((45, 28, 39, 38), fill=2)
    return stamp(64, 48, draw)


def ledge(top, seed, crack=False, thickness=32):
    rng = Random(seed)

    def draw(d):
        if crack:
            d.polygon([(0, top + 2), (2, top - 2), (5, top + 4), (7, top + 2),
                       (7, top + 5), (3, top + 6), (0, top + 9)], fill=2)
            d.line([(0, top + 2), (2, top - 2), (5, top + 4), (7, top + 2)], fill=3)
            d.point((rng.randrange(8), top + 10 + rng.randrange(8)), fill=2)
            return
        d.rectangle((0, top, 7, top + thickness - 1), fill=1)
        ridge = [(0, top), (3, top + rng.randrange(-1, 2)), (7, top)]
        d.line(ridge, fill=3)
        d.polygon([(0, top + 1), (4, top + 1), (7, top + 4), (4, top + 5),
                   (2, top + 9), (0, top + 6)], fill=2)
        d.line((0, top + 15, 7, top + 13), fill=2)
        d.line((0, top + 19, 7, top + 25), fill=0)
        d.line((rng.randrange(4), top + 7, 6, top + 9), fill=0)
        d.point((rng.randrange(8), top + 11), fill=3)
        if thickness == 24:
            d.polygon([(0, top + 21), (2, top + 21), (4, top + 23),
                       (7, top + 20), (7, top + 23), (0, top + 23)], fill=0)
    return stamp(8, 128, draw)


def clock(d):
    d.polygon([(1, 87), (4, 72), (6, 23), (3, 19), (3, 13), (8, 10), (10, 4),
               (23, 2), (29, 5), (30, 13), (35, 16), (32, 22), (27, 78),
               (32, 84), (34, 91)], fill=1)
    d.line([(1, 87), (4, 72), (6, 23), (3, 19), (3, 13), (8, 10), (10, 4),
            (23, 2), (29, 5), (30, 13), (35, 16)], fill=2, width=2)
    d.ellipse((8, 11, 28, 32), fill=3, outline=2, width=2)
    d.line([(16, 14), (18, 21), (23, 23)], fill=0, width=2)
    d.ellipse((11, 37, 23, 73), fill=0, outline=2)
    d.line((17, 40, 16, 64), fill=2)
    d.ellipse((12, 60, 19, 66), fill=3)
    d.line((5, 84, 31, 86), fill=3)


def rift(d):
    rim = [(35, 102), (25, 90), (19, 94), (12, 79), (15, 67), (7, 61),
           (12, 47), (9, 32), (17, 30), (15, 17), (24, 23), (31, 7),
           (39, 3), (45, 15), (56, 25), (53, 39), (60, 52), (54, 68),
           (59, 77), (49, 80), (47, 96)]
    d.polygon(rim, fill=1)
    d.line(rim + [rim[0]], fill=2, width=2)
    d.polygon([(33, 98), (19, 78), (23, 67), (15, 57), (23, 45), (21, 32),
               (29, 36), (39, 10), (42, 23), (51, 29), (48, 43), (55, 51),
               (47, 64), (51, 75), (42, 85), (45, 93)], fill=3)
    d.polygon([(29, 73), (31, 52), (38, 40), (40, 55), (46, 62), (42, 79)], fill=2)
    for x, y in ((5, 34), (6, 68), (13, 86), (27, 8), (53, 17), (62, 41), (57, 88)):
        d.line((x - 2, y, x + 2, y), fill=2)
        d.point((x, y - 1), fill=3)


class TileSet:
    def __init__(self):
        self.patterns = []
        self.lookup = {}

    def tile(self, image, x, y, palette):
        bits = pack_tile(image.crop((x, y, x + 8, y + 8)))
        if bits not in self.lookup:
            self.lookup[bits] = len(self.patterns)
            self.patterns.append(bits)
        index = self.lookup[bits]
        assert index < 464, f'tile limit at {x}, {y}: {index}'
        return index & 255, palette | (8 if index >= 256 else 0)


def paint_world(tiles, sky=storm_ceiling):
    rows = [[(0, 0)] * COLS for _ in range(ROWS)]

    def apply(im, at, y, palette, transparent=False):
        for x in range(0, im.width, 8):
            for top in range(0, im.height, 8):
                col, row = (at + x) // 8, (y + top) // 8
                if not (0 <= col < COLS and 0 <= row < ROWS):
                    continue
                if transparent and not im.crop((x, top, x + 8, top + 8)).getbbox():
                    continue
                rows[row][col] = tiles.tile(im, x, top, palette)

    # Light breaks for the clock, and a low shelf pushes back before the false exit.
    sky(apply, COLS * 8, (0, 2, 1, 2, 0, 1, 0, 2, 1, 0, 1, 2, 1), (0,192))
    formations = [ruins(k) for k in range(3)]
    for i, (x, y) in enumerate((
        (104, 32), (376, 48), (680, 24), (928, 32), (1176, 48), (1480, 32),
        (1696, 24), (1928, 40), (2192, 24), (2424, 16), (2776, 16),
        (3040, 16), (3424, 16), (3712, 16), (4144, 40), (4432, 24),
        (4664, 48), (4944, 32), (5232, 24), (5512, 40), (5792, 40),
        (6112, 16), (6368, 32),
    )):
        apply(formations[i % 3], x, y, 1, True)

    # Pale signals appear nearer the ground as the opening comes into view.
    for at, y, size in ((960, 48, 4), (2112, 48, 4), (4064, 48, 5),
                        (5136, 40, 7), (5664, 40, 9), (6080, 40, 12), (6432, 32, 15)):
        def glimmer(d):
            cy = size + 1
            d.polygon([(15, 0), (17, cy - 3), (15 + size, cy), (17, cy + 2),
                       (15, cy + size), (13, cy + 2), (15 - size, cy), (13, cy - 3)], fill=1)
            d.line((15 - size // 2, cy, 15 + size // 2, cy), fill=2)
            d.line((15, 3, 15, cy + size - 3), fill=2)
            d.line((15, cy - 2, 15, cy + 2), fill=3)
        apply(stamp(32, 32, glimmer), at, y, 4, True)

    if sky is legacy_ceiling:  # recover the immutable pre-weather upload/slot allocation
        apply(stamp(40, 96, clock), 3920, 16, 3, True)
    else:
        def under(x,y):
            t,attr=rows[y//8][x//8]
            return unpack_cell(tiles.patterns[t + (256 if attr & 8 else 0)]), attr & 7
        place_clock(apply,under,3920,16)
    apply(stamp(64, 104, rift), FINISH - 16, 0, 4, True)

    # In the sheltered line, the rock above leaves a cave mouth visible
    # between the ridge and the lower floor.
    ribs = []
    for variant in range(4):
        def cave(d):
            if variant == 0:
                d.polygon([(0, 0), (7, 0), (6, 8), (3, 13), (1, 11), (0, 13)], fill=1)
                d.line([(7, 1), (5, 7), (2, 11), (0, 12)], fill=2)
            elif variant == 1:
                d.polygon([(0, 0), (7, 0), (7, 5), (3, 7), (0, 12)], fill=1)
                d.line([(7, 6), (3, 7), (0, 12)], fill=2)
            else:
                d.line([(0, variant), (3, variant + 1), (7, variant - 1)], fill=1)
        ribs.append(stamp(8, 16, cave))
    for x in range(2320, 3840, 8):
        kind = (x // 8) % 21
        apply(ribs[kind if kind < 2 else 2 + (kind & 1)], x, 104, 1, True)

    gaps = {(x // 8 + i, route) for x, width, kind, route in HAZARDS if kind == 'CRACK'
            for i in range(width // 8)}
    for col in range(COLS):
        at = col * 8
        split = FORK_START <= at < MERGE_END
        for route in ((1, 2) if split else (0,)):
            top = fork_floor(at, route) if split else 104
            crack = (col, route) in gaps
            seed = col % (2 if split or crack else 8)
            thickness = 24 if route == 1 else 32
            im = ledge(top, seed, crack, thickness)
            apply(im, at, 0, 3 if crack else 2, True)
    return rows


def snow_ball(d):
    d.rectangle((0, 92, 159, 127), fill=1)
    d.polygon([(0, 92), (26, 76), (133, 76), (159, 92)], fill=0)
    for x in range(-80, 250, 21):
        d.line((80 + (x - 80) // 4, 76, x, 127), fill=2)
    for y in (89, 98, 111, 123):
        d.line((0, y, 159, y), fill=2)
    d.polygon([(0, 0), (47, 0), (31, 17), (27, 43), (30, 80), (0, 92)], fill=1)
    d.polygon([(159, 0), (113, 0), (128, 17), (132, 43), (129, 80), (159, 92)], fill=1)
    for x in (7, 15, 21, 137, 144, 151):
        d.line([(x, 0), (x, 66), (x + (4 if x < 80 else -4), 87)], fill=2)
    chain = [(20, 8), (42, 18), (66, 22), (94, 22), (118, 18), (139, 8)]
    d.line(chain, fill=2)
    for x, y in ((26, 11), (41, 18), (54, 20), (68, 22), (81, 22),
                 (96, 22), (110, 20), (123, 16), (136, 10)):
        d.line((x, y, x, y + 4), fill=3)
    d.ellipse((64, 26, 95, 50), fill=1, outline=2)
    d.ellipse((74, 27, 86, 48), outline=2)
    d.line((65, 38, 94, 38), fill=2)
    d.rectangle((78, 31, 81, 34), fill=3)
    for x, y in ((42, 29), (51, 49), (61, 57), (106, 30), (104, 59), (118, 51)):
        d.line((x - 1, y, x + 1, y), fill=3)
        d.line((x, y - 2, x, y + 2), fill=3)
    # Eleven's silhouette, holding back the darkness to Max's left.
    d.ellipse((39, 55, 51, 68), fill=2)
    d.polygon([(40, 65), (49, 66), (55, 73), (67, 64), (70, 66), (58, 80),
               (51, 79), (49, 96), (43, 96), (39, 83), (35, 81)], fill=0)
    d.line((43, 95, 40, 111), fill=0, width=4)
    d.line((47, 94, 51, 110), fill=0, width=4)
    d.line([(42, 59), (49, 60), (50, 64)], fill=3)
    d.line((67, 65, 70, 63), fill=3)
    d.line([(40, 68), (38, 78), (43, 86), (43, 95), (40, 107)], fill=2)
    d.line([(48, 71), (55, 76), (67, 66)], fill=2)
    d.line((47, 95, 50, 108), fill=1)
    d.point((46, 63), fill=3)


def storm(d, row):
    wave = (0, 3, 6, 7, 5, 1, 0, 4, 7, 4, 0, 2, 6, 7, 5, 2)[row]
    d.polygon([(0, 0), (5 + wave, 0), (11 + wave, 3), (7 + wave, 4),
               (13 + wave // 2, 6), (5 + wave, 7), (0, 7)], fill=2)
    d.line([(5 + wave, 0), (11 + wave, 3), (7 + wave, 4),
            (13 + wave // 2, 6)], fill=3)
    d.line((0, 5, 5 + wave, 3), fill=1)
    d.point((14 + (row & 1), 1 + (row % 5)), fill=3)


def objects():
    im = Image.new('L', (8, 8 * 16))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 5), (2, 2), (5, 0), (7, 2), (7, 5), (4, 7), (1, 7)], fill=2)
    d.line([(2, 2), (5, 0), (7, 2)], fill=3)
    d.line((1, 6, 7, 4), fill=1)
    d.polygon([(0, 2), (5, 2), (7, 4), (4, 5), (0, 6)], fill=2)
    d.line((0, 2, 5, 2), fill=3)
    for y in (16, 24):
        d.ellipse((0, y + 2, 7, y + 6), fill=1, outline=2)
    d.line((2, 29, 5, 29), fill=3)
    d.polygon([(0, 38), (2, 34), (7, 32), (7, 36), (3, 39)], fill=2)
    d.line([(0, 36), (3, 33), (7, 32)], fill=3)
    d.polygon([(0, 32+8), (7, 42), (7, 45), (2, 45), (0, 44)], fill=2)
    d.line((0, 40, 7, 42), fill=3)
    d.polygon([(0, 50), (4, 49), (7, 53), (6, 55), (2, 53), (0, 54)], fill=2)
    d.line([(0, 50), (4, 49), (7, 53)], fill=3)
    d.polygon([(0, 59), (6, 56), (3, 61), (0, 63)], fill=2)
    d.line((2, 58, 6, 56), fill=3)
    for i in range(4):
        y = 64 + 8 * i
        d.point((i + 2, y + 3), fill=3)
        d.line((0, y + 5, i + 1, y + 4), fill=2)
    d.line([(1, 100), (4, 97), (7, 100)], fill=3)
    d.line([(1, 98+8), (4, 101+8), (7, 98+8)], fill=3)
    d.line([(1, 117), (3, 119), (7, 114)], fill=3)
    # The left piece, both shadow cels and every later OBJ are the originals.
    # Tile 73 must stay blank: the incoming scene can still present an old
    # owner for a field. Use the already resident, previously unused tile 87.
    pair = runner_master('Debris pair')
    assert pair.size == (16,8)
    index = exact_index(pair, ('000000','292039','de7b41','e6c541'))
    assert im.crop((0,0,8,8)).tobytes() == index.crop((0,0,8,8)).tobytes()
    assert not im.crop((0,120,8,128)).getbbox()
    im.paste(index.crop((8,0,16,8)), (0,120))
    return b''.join(pack_tile(im.crop((0, y, 8, y + 8))) for y in range(0, im.height, 8))


def rgb(word):
    r, g, b = bytes.fromhex(word)
    return (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)


def array(name, values, ctype='uint8_t', cols=24):
    values = list(values)
    lines = ['    ' + ','.join(map(str, values[i:i+cols])) for i in range(0, len(values), cols)]
    return f'const {ctype} {name}[] = {{\n' + ',\n'.join(lines) + '\n};\n'


def fixed_sky_slots(painter, tiles, world, edge, inherited):
    """Reuse only retired weather slots; leave native tile IDs stable.

    The course maps cover exactly 16 rows. The 2 rows underneath can retain
    tile IDs from the preceding chapter, pause/retry or developer menu. They
    are not covered by the 16xN world-map test. Preserve their tile bytes,
    all other still-used patterns (including storm/VBK), and the original
    transfer extent. This remap happens *only* in the asset build.
    """
    previous = TileSet()
    painter(previous, legacy_ceiling)
    def tile_index(cell):
        ident, attr = cell
        return ident + (256 if attr & 8 else 0)
    for cell in edge:
        bits = tiles.patterns[tile_index(cell)]
        if bits not in previous.lookup:
            previous.lookup[bits] = len(previous.patterns)
            previous.patterns.append(bits)
    occupied = {bits: old for bits,old in previous.lookup.items() if bits in tiles.lookup}
    free = [i for i,bits in enumerate(previous.patterns) if bits not in occupied and i not in inherited]
    for bits in tiles.patterns:
        if bits not in occupied:
            if not free:
                raise ValueError('Native storm art exceeds the unchanged transfer allocation')
            slot = free.pop()  # Prefer higher IDs; keep low common UI tile indices intact.
            previous.patterns[slot] = bits
            occupied[bits] = slot
    def mapped(cell):
        ix = occupied[tiles.patterns[tile_index(cell)]]
        return ix & 255, (cell[1] & ~8) | (8 if ix >= 256 else 0)
    return previous.patterns, [[mapped(cell) for cell in row] for row in world], list(map(mapped,edge))


def generate(out):
    tiles = TileSet()
    world = paint_world(tiles)
    intro_tiles = TileSet()
    intro = stamp(160, 128, snow_ball)
    intro_cells = [intro_tiles.tile(intro, x, y, 6) for y in range(0, 128, 8) for x in range(0, 160, 8)]
    storm_cells = []
    for row in range(14):
        im = stamp(16, 8, lambda d: storm(d, row))
        storm_cells.extend(tiles.tile(im, x, 0, 5) for x in (0, 8))
    solid = [tiles.tile(stamp(8, 8, lambda d: d.polygon(
        [(0, i), (7, i - 3), (7, i), (0, i + 4)], fill=1)), 0, 0, 5) for i in (2, 5)]
    protected = set(range(35)) | {41, 50, 126}
    patterns, world, storm_cells = fixed_sky_slots(
        paint_world, tiles, world, storm_cells + solid, protected)
    resident = len(patterns)
    print(f'First Run: {len(tiles.patterns)} unique / {resident} uploaded background tiles')
    out.joinpath('first_run_art.c').write_text('#pragma bank 112\n#include <stdint.h>\n' +
        array('run_patterns', b''.join(patterns)) +
        array('run_palettes', (rgb(c) for pal in PALETTES for c in pal), 'uint16_t') +
        array('run_objects', objects()) +
        array('run_intro_patterns', b''.join(intro_tiles.patterns)) +
        array('run_intro', (v for cell in intro_cells for v in cell)) +
        array('run_storm', (v for cell in storm_cells for v in cell)))
    chunk = 192
    for at in range(0, COLS, chunk):
        block = (v for x in range(at, min(at + chunk, COLS)) for row in world for v in row[x])
        bank = 113 + at // chunk
        out.joinpath(f'first_run_map{bank}.c').write_text(
            f'#pragma bank {bank}\n#include <stdint.h>\n' + array(f'run_map{bank}', block))
    out.joinpath('first_run_course.h').write_text(
        f'#define RUN_COLS {COLS}\n#define RUN_FINISH {FINISH}u\n'
        f'#define RUN_INTRO_TILES {len(intro_tiles.patterns)}u\n'
        f'#define RUN_TILES {resident}u\n#define RUN_FORK {FORK_START}u\n'
        f'#define RUN_FORK_TOP {FORK_TOP}u\n#define RUN_MERGE {MERGE_START}u\n#define RUN_MERGE_END {MERGE_END}u\n'
        f'#define RUN_MAP_CHUNK {chunk}u\n'
        + 'static const Hazard hazards[] = {\n'
        + ''.join(f'    {{{x}, {width}, {kind}, {route}}},\n' for x, width, kind, route in HAZARDS)
        + '};\nstatic const uint16_t checkpoints[] = {' + ', '.join(map(str, CHECKPOINTS)) + '};\n')


if __name__ == '__main__':
    generate(Path(__file__).resolve().parents[1] / 'build/gen')

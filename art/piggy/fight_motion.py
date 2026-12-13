"""Native arena artwork. Repaint Vecna's cels without touching the other actors.

The same skull, collar and large left hand register across the 24 and 32 px
sheets. Each frame looks left. The game reflects the whole pose at the far wall.
"""

from PIL import Image, ImageDraw

from paint import HERE, SPRITE_INKS, save
from export_ase import frames

# Dark contour and sockets, living tissue, warm rim light.
SKULL = (
    '...######...',
    '..#++++rr#..',
    '.#++r+++rr#.',
    '.#+rr++r+rr#',
    '#+rr+rrrr#r#',
    '#rr#rrr##rr#',
    '##+###+##r#.',
    '#rrr#rrr+r#.',
    '.#r####rr##.',
    '.#r++r+r##..',
    '..#rrr#rr#..',
    '...#######..',
)
COLLAR = (
    '....########....',
    '..##rr#r#rrr###.',
    '.#r+rr#rrr+r+rr#',
    '#r+r#rr#+++rrr##',
    '#rr++rr##rrr#r#.',
    '.##rrr#rr##rrr#.',
    '..#r++r##r++r#..',
    '..##rrr#rrrr##..',
    '...#rr##r#r##...',
    '....#+rr#rr#....',
    '....#rr#rrr#....',
    '....##r#rr##....',
    '...#rr##rrr#....',
    '...##########...',
)
GRIP = (
    '...####.',
    '..#rr+r#',
    '.#r+rrr#',
    '#rrr#rr#',
    '#+r##rr#',
    '#r#rr#r#',
    '.##r###.',
    '...#....',
)
TALONS = (
    '...#r#.',
    '..#rr#.',
    '.#r+r##',
    '#rr#rr#',
    '#r#r#.#',
    'r.#r...',
    '..r....',
)


def mark(im, x, y, rows):
    for v, row in enumerate(rows):
        for u, c in enumerate(row):
            if c != '.':
                im.putpixel((x + u, y + v), '.#r+'.index(c))


def cord(im, points, width=4, light=()):
    d = ImageDraw.Draw(im)
    d.line(points, 1, width=width, joint='curve')
    d.line(points, 2, width=width - 2, joint='curve')
    if light:
        d.line(light, 3)


def stance(im, x, y=19):
    mark(
        im,
        x,
        y,
        (
            '.....######.......',
            '....#rrr#rrr#.....',
            '...#r+r###r+r#....',
            '...#rr#..#rrr#....',
            '..#rrr#...#rrr#...',
            '..#r+##...#rr+#...',
            '..##rr#....#rr#...',
            '...#r##....##r#...',
            '..#rr#......#rr#..',
            '..#rr#......#rr#..',
            '..#rr#......#r##..',
            '#r++r##....#rr+r#.',
            '#######....######.',
        ),
    )


def skull(im, x, y):
    mark(im, x, y, SKULL)


def hanging(im, x, y):
    mark(
        im,
        x,
        y,
        (
            '..####...',
            '.#r++r#..',
            '#r+r#rr#.',
            '#rr##rr#.',
            '.###rrr#.',
            '...##r+#.',
            '....#rr#.',
            '...#rr##.',
            '..#rr#r#.',
            '..#+#rr#.',
            '.#rr#r##.',
            '.#r#rr#..',
            '.#rr##...',
        ),
    )
    mark(im, x, y + 10, GRIP)


def stand():
    im = Image.new('L', (24, 32))
    stance(im, 3)
    cord(im, [(9, 12), (6, 13), (5, 17), (3, 19)], 4, [(5, 15), (4, 16)])
    mark(im, 0, 18, TALONS)
    mark(im, 4, 8, COLLAR)
    hanging(im, 16, 8)
    skull(im, 4, 0)
    return im


def ceiling():
    im = Image.new('L', (24, 32))
    stance(im, 3)
    cord(im, [(8, 11), (4, 11), (2, 5)], 4, [(2, 7), (3, 10)])
    mark(
        im,
        0,
        0,
        (
            '..+..r.',
            'r.r.r..',
            'r#r#r..',
            '#rr+r#.',
            '#rrr##.',
            '.#rr#..',
            '.###...',
        ),
    )
    mark(im, 4, 8, COLLAR)
    cord(im, [(15, 12), (20, 10), (20, 5)], 5, [(21, 9), (20, 7)])
    mark(im, 16, 0, GRIP)
    skull(im, 5, 0)
    return im


def lunge(im):
    # The lower half fits into two tiles per line. The lead foot edges
    # forward while his weight stays on the flexed rear knee.
    mark(
        im,
        4,
        18,
        (
            '....#########...',
            '..##rrr##rrr##..',
            '.#rr+r###rr+r#..',
            '.#+rr##.##rrr#..',
            '.#rr##...#rrr#..',
            '.#rr#.....#rrr#.',
            '..#r#......#rr#.',
            '..#rr#.....#r##.',
            '..#rr#.....#r#..',
            '..#r##.....#r#..',
            '..#r#......#rr#.',
            '.#rr#......#rr#.',
            '#r+r##....#rr+r#',
            '######....######',
        ),
    )


def sweep(cast):
    im = Image.new('L', (24, 32))
    lunge(im)
    if cast:
        cord(im, [(14, 11), (17, 14), (17, 18)], 4)
        mark(im, 13, 16, TALONS)
        mark(im, 4, 8, COLLAR)
        # Uncurl the striking hand, palm toward the floor.
        cord(im, [(18, 12), (14, 15), (9, 14), (4, 14)], 4, [(17, 11), (13, 14), (9, 13)])
        mark(
            im,
            0,
            9,
            (
                '...r....',
                '..rr#...',
                '+.#rr##.',
                'r+r++rr#',
                '.rrr#rr#',
                'r#rrr##.',
                '.r.#r...',
            ),
        )
        skull(im, 5, 0)
    else:
        # Lean into the drawing stroke. Curl the large arm down and
        # across his shins. Keep both legs clear of the emerging vine.
        cord(im, [(10, 14), (6, 17), (6, 21)], 4)
        mark(im, 5, 10, COLLAR)
        cord(im, [(17, 13), (17, 17), (14, 19), (9, 20)], 5, [(17, 12), (18, 16)])
        mark(
            im,
            4,
            17,
            (
                '.....###rr#',
                '...##r+rrr#',
                '..#r+rr#r#.',
                '.#rrr#rr#..',
                '#rr#rr##...',
                '#r#r##r#...',
                '#r.rr.r....',
                'r...r......',
            ),
        )
        skull(im, 3, 3)
    return im


def kneel(recoil=False):
    im = Image.new('L', (24, 32))
    # Knee on the floor. The weight-bearing hand remains planted through
    # a normal hit, so damage never looks like an immediate stand-up.
    mark(
        im,
        1,
        21,
        (
            '.....########........',
            '...##rr+r##rr###.....',
            '..#r++rr###r+rrr#....',
            '..#rrr##..#rr+rr#....',
            '...#rr#....###rr#....',
            '...#rr#......#rrr#...',
            '...#r##......##rr#...',
            '...#r#......#rrrr###.',
            '..#rr#......#r####rr#',
            '.#rrr##....#rrrrrrr##',
            '#######....#########.',
        ),
    )
    dy = -2 if recoil else 0
    dx = 1 if recoil else 0
    cord(im, [(9, 17), (6, 19), (3, 21)], 3)
    mark(
        im,
        0,
        18,
        (
            '....#rr#',
            '..##rrr#',
            '.#r+r##.',
            '#rr##...',
            '#r#r#...',
            'r.r.r...',
        ),
    )
    mark(im, 5, 12 + dy, COLLAR)
    cord(im, [(16, 15 + dy), (20, 20), (19, 26)], 5, [(17, 15 + dy), (20, 19)])
    mark(
        im,
        16,
        17,
        (
            '..#rrr#.',
            '...#rrr#',
            '...##rr#',
            '...#rr##',
            '..#rr#r#',
            '..#r#rr#',
            '.#r+rr#.',
            '.#rr##..',
        ),
    )
    mark(im, 16, 24, GRIP)
    mark(
        im,
        3,
        24,
        (
            '..#rr#...',
            '..#rr#...',
            '..#r##...',
            '..#rr#...',
            '.#rr#....',
            '.#rr#....',
            '#r+r##...',
            '######...',
        ),
    )
    skull(im, 3 + dx, 6 + dy)
    return im


def leap(flying):
    im = Image.new('L', (32, 32))
    if flying:
        # Front knee high and toes trailing, with the heavy hand tucked
        # behind the skull. The body is contained in a 24 px arc.
        mark(
            im,
            8,
            16,
            (
                '....########.........',
                '..##rrr#rrr###.......',
                '.#r++rr##rr+rr#......',
                '.#rrr##..#rr+r##.....',
                '..#rr#....##rrr#...#.',
                '...#rr#....#rrr####r#',
                '....#rr#....#rrr+rrr#',
                '.....#r#.....####r##.',
                '.....#rr#........#...',
                '.....#rr###..........',
                '.....#r+r+r#.........',
                '......######.........',
            ),
        )
        cord(im, [(12, 11), (9, 14), (6, 14)], 4, [(8, 14), (6, 13)])
        mark(
            im,
            4,
            8,
            (
                '.r..r..',
                '..r.#r.',
                'r.#rr#.',
                '#r#r+r#',
                '.#rrr##',
                '..###..',
            ),
        )
        mark(im, 10, 7, COLLAR)
        cord(im, [(19, 11), (24, 14), (24, 10)], 5, [(19, 10), (23, 12)])
        mark(im, 20, 4, GRIP)
        skull(im, 7, 0)
    else:
        # Both heels stay planted until the rise begins.
        mark(
            im,
            4,
            20,
            (
                '........########........',
                '....####rrr#rrr####.....',
                '..##rrr+rr##rr+rrrr#....',
                '..#r++rr##..####r+r#....',
                '...##rr#.......#rrr#....',
                '....#rrr#.....#rrr#.....',
                '.....##r#.....#rr#......',
                '......#r#....#rr#.......',
                '.....#rr#....#rr#.......',
                '....#rr##.....#rr#......',
                '..##r+r#.....#rr+r##....',
                '..######.....#######....',
            ),
        )
        cord(im, [(13, 15), (8, 17), (8, 23)], 4, [(8, 17), (8, 20)])
        mark(im, 4, 22, TALONS)
        mark(im, 10, 11, COLLAR)
        cord(im, [(20, 16), (24, 19), (23, 25)], 6, [(19, 14), (24, 18)])
        mark(im, 20, 24, GRIP)
        skull(im, 7, 5)
    return im


def punch(extended):
    im = Image.new('L', (32, 32))
    if extended:
        # Shoulder behind the fist. Knuckles meet the extended vine at
        # world X - 13, Y 93..97 in the unreflected pose.
        mark(
            im,
            4,
            18,
            (
                '.......########...........',
                '.....##rrr#rrr#...........',
                '....#r++r#rrr+r##.........',
                '...#rrr###.##rrr##........',
                '...#rr#......##rrr#.......',
                '...#r+#.......#rrr#.......',
                '...#rr#........#rrr#..',
                '...#r#..........##r#..',
                '..#rr#..........#rr#..',
                '..#rr#..........#rr#..',
                '..#r#............#r#..',
                '.#rr#............#rr#.',
                '#r+r##..........#r+r##',
                '######..........######',
            ),
        )
        cord(im, [(18, 13), (21, 19), (23, 18)], 4)
        mark(
            im,
            20,
            16,
            (
                '...r.r',
                '.r.#r#',
                '.#rrr#',
                '#r+r#.',
                '#rr##.',
                '.###..',
            ),
        )
        mark(im, 8, 7, COLLAR)
        skull(im, 10, 0)
        cord(im, [(19, 13), (13, 14), (7, 11), (4, 9)], 5, [(18, 12), (14, 13), (8, 10)])
        mark(
            im,
            0,
            6,
            (
                '..#####.',
                '.#r++rr#',
                '#r+r#rr#',
                '#rrr#rr#',
                '#+rr#rr#',
                '.#rrr###',
                '..###...',
            ),
        )
    else:
        stance(im, 6)
        cord(im, [(12, 11), (9, 16), (6, 15)], 4, [(11, 12), (8, 15)])
        mark(
            im,
            3,
            11,
            (
                'r..+....',
                '.r.r....',
                '.#rrr##.',
                '#rr+r##.',
                'r#rrr#..',
                '..rr#...',
            ),
        )
        mark(im, 9, 8, COLLAR)
        cord(im, [(17, 12), (22, 15), (23, 9)], 5, [(19, 12), (22, 14)])
        mark(im, 18, 2, GRIP)
        skull(im, 8, 0)
    return im


def reel():
    im = Image.new('L', (24, 32))
    stance(im, 3)
    cord(im, [(8, 11), (5, 14), (3, 11)], 4, [(4, 14), (3, 12)])
    mark(
        im,
        0,
        6,
        (
            '..+..r..',
            '..r.r...',
            'r#r#r...',
            '#rr+r#..',
            '#rrr##..',
            '.#rr#...',
            '.###....',
        ),
    )
    mark(im, 5, 8, COLLAR)
    cord(im, [(17, 12), (21, 14), (20, 18)], 5, [(17, 12), (20, 13)])
    mark(im, 15, 16, GRIP)
    skull(im, 9, 0)
    return im


def fracture(age):
    """Pull the last recoil apart along the ridges of the chest and skull."""
    source = Image.new('L', (32, 32))
    source.paste(reel(), (4, 0))
    cracks = (
        [(11, 12), (15, 14), (17, 13), (22, 7), (21, 5), (23, 2)],
        [(16, 14), (14, 17), (16, 20), (13, 25), (12, 31)],
        [(17, 14), (19, 15), (22, 14), (25, 17), (28, 17)],
        [(15, 14), (10, 15), (7, 12), (3, 11)],
    )
    if age == 0:
        draw = ImageDraw.Draw(source)
        for line in cracks:
            draw.line(line, 3)
        draw.polygon([(12, 14), (15, 13), (16, 10), (17, 13), (21, 14), (17, 15), (16, 18), (15, 15)], 3)
        return source
    if age == 1:
        out = Image.new('L', source.size)
        # Each shard keeps its outer contour. Expose a hot, jagged inner
        # edge where the crack has opened. The two feet remain on the court.
        for offset, shape in (
            ((-3, 0), [(12, 0), (21, 0), (19, 4), (20, 6), (17, 9), (16, 11), (13, 9)]),
            ((1, 1), [(23, 0), (26, 0), (26, 10), (22, 9), (20, 11), (21, 8), (23, 6), (22, 4)]),
            ((-3, -3), [(4, 5), (11, 6), (12, 9), (10, 10), (11, 13), (8, 14), (4, 11)]),
            ((-3, 1), [(11, 12), (14, 14), (12, 17), (15, 18), (13, 20), (11, 20), (8, 15)]),
            ((1, -2), [(21, 10), (26, 12), (27, 23), (23, 21), (23, 18), (21, 16), (18, 16)]),
            ((-2, 0), [(7, 19), (12, 22), (14, 21), (12, 26), (15, 31), (6, 31)]),
            ((1, 0), [(17, 18), (21, 19), (24, 27), (25, 31), (16, 31), (18, 27), (16, 23)]),
        ):
            mask = Image.new('1', source.size)
            ImageDraw.Draw(mask).polygon(shape, 1)
            out.paste(source, offset, mask)
        for x, y in ((16, 4), (19, 9), (21, 14), (9, 17), (11, 22), (17, 23)):
            mark(out, x, y, ('.r', '+.'))
        mark(out, 13, 12, ('..+..', '..+..', '+++++', '..+..', '..+..'))
        return out
    out = Image.new('L', source.size)
    # Leave progressively fewer, lower embers. No palette flash.
    if age == 2:
        for x, y in ((8, 6), (22, 5), (2, 15), (15, 18), (24, 16), (5, 24), (20, 25)):
            mark(out, x, y, ('.rr#', 'r+#.', '#r..'))
        for x, y in ((4, 10), (14, 2), (18, 9), (26, 12), (11, 21), (21, 16), (10, 28), (24, 28)):
            mark(out, x, y, ('r+', '#.'))
        mark(out, 5, 29, ('...rr#.', '.#r++rr', '#####..'))
        mark(out, 20, 29, ('rrr#..', '#r+r##', '.#####'))
    else:
        for x, y in ((4, 20), (11, 13), (23, 16), (14, 27), (19, 21), (25, 27)):
            mark(out, x, y, ('r.', '.+'))
        for x in (6, 21):
            mark(out, x, 30, ('..r+..', '#rr##.'))
    return out


def colored(im):
    inks = [(0, 0, 0, 0), *[tuple(bytes.fromhex(c[1:])) + (255,) for c in SPRITE_INKS[3]]]
    cel = Image.new('RGBA', im.size)
    cel.putdata([inks[index] for index in im.tobytes()])
    return cel


def layer(sheet, width, cels):
    """Keep a separate editable layer for Vecna on both atlases."""
    out = Image.new('RGBA', sheet.size)
    for i, pose in cels.items():
        x = i * width % sheet.width
        y = 32 * (i * width // sheet.width)
        sheet.paste((0, 0, 0, 0), (x, y, x + width, y + 32))
        out.paste(colored(pose), (x, y))
    return out


def fighters(sheet):
    poses = [stand(), sweep(False), ceiling(), sweep(True), kneel(True), reel()]
    actor = layer(sheet, 24, dict(enumerate(poses, 22)))
    eleven = Image.new('RGBA', sheet.size)
    eleven.paste(sheet.crop((0, 0, 192, 32)), (0, 0))
    sheet.paste((0, 0, 0, 0), (0, 0, 192, 32))
    save(
        HERE / 'School fighters.aseprite',
        [('Eleven', [eleven]), ('School enemies', [sheet]), ('Vecna on the floor', [actor])],
        sheet.size,
    )


def movements(sheet):
    poses = [leap(False), leap(True), punch(False), punch(True), kneel()]
    actor = layer(sheet, 32, dict(enumerate(poses)))
    broken = layer(sheet, 32, {16 + i: fracture(i) for i in range(4)})
    save(
        HERE / 'Vines and recoil.aseprite',
        [('Vines and enemy reactions', [sheet]), ('Vecna in motion', [actor]), ('Final recoil', [broken])],
        sheet.size,
    )


if __name__ == '__main__':
    fighters(next(frames(HERE / 'School fighters.aseprite'))[0])
    movements(next(frames(HERE / 'Vines and recoil.aseprite'))[0])

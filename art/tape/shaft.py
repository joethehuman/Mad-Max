"""Paint the red opening and the layered boulders around it."""
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw

from bedside import Layer, aseprite

INK = "#201927"
DEEP = "#2c2435"
SLATE = "#453748"
STONE = "#5e4958"
FACE = "#79606a"
STRATA = "#977786"
DUST = "#ad9195"
WOOD = "#80665a"
LAMP = "#b99879"
BRASS = "#e2b783"
VOID = "#401b34"
RED = "#782b44"
SCARLET = "#a83d4a"
ORANGE = "#d85b55"
EMBER = "#ec8970"
PALE = "#fbd5a5"

SEAM = [(132, 40), (129, 54), (133, 63), (128, 78), (132, 85), (128, 102), (129, 114)]


def facets(layer, colors, points, folds):
    dark, mid, light = colors
    layer.poly(dark, points)
    for fold in folds:
        layer.poly(mid, fold)
        layer.line(light, fold[:3])


def shell():
    a = Layer()
    a.box(INK, 0, 0, 159, 143)
    a.poly(DEEP, [(0, 38), (15, 27), (49, 24), (90, 28), (107, 48), (109, 98),
                  (136, 118), (0, 129)])
    a.poly(SLATE, [(0, 77), (20, 70), (56, 73), (71, 70), (100, 77), (125, 97),
                   (146, 118), (10, 124), (0, 122)])
    a.poly(DEEP, [(0, 93), (19, 86), (28, 98), (50, 101), (80, 94), (106, 101),
                  (120, 120), (15, 125), (0, 118)])
    a.poly(STONE, [(0, 0), (124, 0), (107, 21), (97, 37), (82, 34), (69, 39),
                   (49, 29), (29, 35), (10, 49), (0, 51)])
    a.poly(SLATE, [(0, 0), (113, 0), (90, 15), (73, 23), (58, 15), (38, 25),
                   (23, 21), (0, 39)])
    a.poly(FACE, [(0, 35), (23, 20), (38, 23), (57, 15), (69, 19), (49, 26), (28, 31), (0, 49)])
    a.line(STRATA, [(0, 43), (18, 30), (32, 26), (42, 26), (55, 19), (66, 19)])
    a.line(SLATE, [(50, 29), (65, 24), (78, 31), (89, 28), (93, 21)], 2)
    a.poly(INK, [(0, 66), (10, 57), (9, 46), (20, 40), (23, 48), (17, 59), (21, 70),
                 (12, 85), (14, 97), (22, 105), (19, 114), (0, 119)])
    a.line(STONE, [(0, 65), (12, 55), (13, 46), (20, 42)])
    a.line(FACE, [(0, 91), (12, 85), (15, 72)])
    # Abandoned timber ribs, ground and a pair of floor rails.
    a.poly(SLATE, [(22, 32), (29, 26), (83, 37), (93, 45), (88, 49), (30, 37),
                   (23, 48), (18, 109), (12, 115), (12, 104)])
    a.line(WOOD, [(14, 103), (22, 45), (30, 33), (86, 42)], 2)
    a.line(FACE, [(87, 43), (90, 53), (94, 103)], 2)
    a.poly(STONE, [(0, 113), (16, 111), (32, 114), (43, 111), (64, 113), (82, 110),
                   (101, 112), (131, 118), (159, 115), (159, 143), (0, 143)])
    a.poly(SLATE, [(0, 132), (37, 126), (55, 128), (80, 121), (106, 122),
                   (137, 119), (159, 122), (159, 143), (0, 143)])
    a.line(INK, [(6, 143), (45, 134), (69, 129), (104, 125), (139, 121)], 3)
    a.line(WOOD, [(9, 141), (54, 132), (76, 128), (111, 124), (141, 121)])
    a.line(INK, [(64, 143), (87, 137), (114, 131), (137, 124)], 3)
    a.line(FACE, [(69, 143), (90, 137), (118, 130), (138, 124)])
    for x1, y1, x2, y2 in [(26, 134, 81, 139), (52, 130, 94, 135), (75, 126, 107, 131),
                           (94, 123, 116, 128), (112, 121, 126, 125)]:
        a.line(DEEP, [(x1, y1), (x2, y2)])
    r = Random(77)
    for _ in range(90):
        x, y = r.randrange(8, 103), r.randrange(15, 142)
        current = a.image.getpixel((x, y))
        length = r.randrange(1, 6)
        if all(a.image.getpixel((k, y)) == current for k in range(x, x+length)):
            flash = {tuple(bytes.fromhex(c[1:]))+(255,): v for c, v in
                     [(SLATE, DEEP), (STONE, SLATE), (DEEP, SLATE), (FACE, STONE)]}
            if current in flash:
                a.line(flash[current], [(x, y), (x+length-1, y)])
    a.line(DEEP, [(27, 50), (29, 60), (28, 63)], 2)
    a.box(INK, 25, 61, 33, 71)
    a.box(WOOD, 26, 63, 32, 69)
    a.box(BRASS, 28, 64, 30, 67)
    a.draw.point((29, 65), fill=PALE)
    return a.image


def storm():
    a = Layer()
    a.box(VOID, 102, 40, 159, 119)
    a.poly(RED, [(105, 97), (113, 52), (128, 40), (159, 46), (159, 118), (103, 117)])
    a.poly(SCARLET, [(102, 81), (121, 72), (142, 71), (159, 59), (159, 90),
                     (139, 92), (125, 87), (102, 91)])
    a.poly(ORANGE, [(110, 84), (124, 79), (142, 82), (159, 70), (159, 80),
                    (148, 86), (139, 85), (127, 82)])
    a.line(EMBER, [(125, 54), (136, 51), (145, 55), (154, 53)])
    a.line(SCARLET, [(118, 57), (127, 58), (140, 54), (145, 57), (157, 56)])
    a.poly(VOID, [(104, 115), (117, 101), (129, 101), (136, 94), (145, 94), (159, 91),
                  (159, 119), (102, 119)])
    a.poly(RED, [(108, 119), (125, 108), (135, 108), (144, 101), (157, 97),
                 (159, 100), (147, 107), (138, 108), (130, 114), (124, 119)])
    a.line(EMBER, [(129, 115), (140, 108), (148, 107), (158, 101)])
    a.poly(EMBER, [(141, 88), (142, 79), (146, 73), (152, 72), (155, 77),
                   (155, 83), (152, 88)])
    a.poly(PALE, [(143, 85), (145, 78), (149, 75), (152, 77), (152, 83), (149, 86)])
    a.line(ORANGE, [(135, 99), (140, 95), (146, 94)])
    return a.image


def rocks():
    left = Layer()
    right = Layer()
    facets(left, (INK, STONE, FACE),
           [(94, 40), (111, 31), (123, 37), (131, 49), (128, 62), (132, 68),
            (126, 82), (132, 88), (125, 106), (130, 119), (96, 123), (85, 114),
            (97, 101), (93, 88), (98, 73), (92, 59)],
           [[(97, 41), (110, 34), (122, 41), (127, 53), (119, 57), (105, 49), (95, 53)],
            [(100, 69), (113, 57), (127, 64), (131, 68), (125, 80), (113, 84), (97, 77)],
            [(97, 89), (116, 85), (128, 88), (123, 101), (113, 104), (102, 99)],
            [(90, 114), (102, 105), (119, 108), (126, 115), (105, 119), (96, 121)]])
    left.line(SLATE, [(105, 44), (112, 42), (120, 47), (123, 54)], 2)
    left.line(SLATE, [(100, 74), (114, 68), (120, 73), (120, 80)], 2)
    left.line(DUST, [(103, 68), (113, 61), (121, 65)])
    left.line(SLATE, [(103, 93), (116, 91), (121, 95)])
    left.line(DUST, [(99, 113), (105, 109), (118, 111)])
    facets(right, (INK, SLATE, STONE),
           [(125, 28), (159, 22), (159, 122), (130, 120), (126, 111), (131, 96),
            (132, 88), (129, 82), (133, 67), (129, 58), (132, 49)],
           [[(128, 36), (144, 28), (159, 33), (159, 51), (147, 52), (133, 46)],
            [(132, 58), (148, 54), (159, 58), (159, 72), (148, 79), (136, 72)],
            [(130, 83), (144, 79), (159, 83), (159, 100), (142, 103), (132, 97)],
            [(130, 106), (144, 105), (159, 107), (159, 120), (135, 118)]])
    right.line(FACE, [(133, 59), (144, 55), (156, 58)])
    right.line(FACE, [(135, 83), (143, 81), (154, 83)])
    right.line(DEEP, [(142, 87), (149, 91), (155, 89)], 2)
    right.line(DEEP, [(138, 40), (145, 36), (154, 38)], 2)
    return left.image, right.image


def opening(left, right, stage):
    a = Layer()
    offset = (0, 4, 8, 16)[stage]
    a.image.alpha_composite(left, (-offset, 0))
    a.image.alpha_composite(right, (offset, 0))
    if stage >= 2:
        a.line(SCARLET, [(124-stage*3, 101), (126-stage*3, 94), (129-stage*3, 85)])
        a.line(EMBER, [(129+stage*4, 78), (132+stage*4, 69), (129+stage*4, 59)])
    # The outer lip is stationary. The moving slabs stay behind it.
    a.poly(DEEP, [(89, 38), (102, 30), (118, 30), (133, 24), (159, 21), (159, 43),
                  (149, 46), (144, 40), (133, 39), (128, 43), (121, 40), (108, 42), (97, 44)])
    a.line(STONE, [(90, 38), (107, 32), (123, 31), (137, 28), (153, 25)])
    a.poly(SLATE, [(90, 117), (103, 116), (111, 118), (115, 121), (131, 122), (148, 118),
                   (159, 115), (159, 126), (145, 128), (126, 126), (107, 128), (90, 124)])
    if stage == 3:
        a.line(EMBER, [(114, 118), (125, 121), (137, 121), (147, 117)])
    return a.image


def glow(level):
    a = Layer()
    if level:
        a.line(RED, SEAM, 3)
        a.line(SCARLET if level == 1 else EMBER, SEAM)
    if level == 2:
        a.line(PALE, [(129, 76), (128, 78), (131, 84)])
        a.draw.point((132, 62), fill=PALE)
        a.draw.point((129, 101), fill=EMBER)
    return a.image


if __name__ == "__main__":
    cave, beyond = shell(), storm()
    left, right = rocks()
    poses = [(0, 0), (0, 1), (0, 2), *((stage, 0) for stage in range(1, 4))]
    aseprite(Path(__file__).with_name("Boulders.aseprite"),
             ("Shaft and abandoned rails", "Red storm beyond", "Moving boulders", "Light seam"),
             [(cave, beyond, opening(left, right, stage), glow(level)) for stage, level in poses])

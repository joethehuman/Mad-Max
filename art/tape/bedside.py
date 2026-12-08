"""Draw the editable hospital shot and its transport cels at cartridge resolution."""
from pathlib import Path
from struct import pack
from zlib import compress

from PIL import Image, ImageDraw

SIZE = (160, 144)
NIGHT = "#182030"
DARK = "#28384a"
BLUE = "#415970"
TEAL = "#618a93"
FOG = "#8eaab0"
LINEN = "#bfd1c9"
WHITE = "#e3e7cf"
GREEN = "#6c8067"
GOLD = "#b8bd82"
PLUM = "#382b3d"
UMBER = "#69424a"
COPPER = "#ad6150"
HAIR = "#d08459"
SKIN = "#eab68b"
LUCAS_DARK = "#624449"
LUCAS_LIGHT = "#b77d5e"
BUTTON = "#efad67"


class Layer:
    def __init__(self):
        self.image = Image.new("RGBA", SIZE)
        self.draw = ImageDraw.Draw(self.image)

    def poly(self, ink, points):
        self.draw.polygon(points, fill=ink)

    def box(self, ink, x, y, right, bottom):
        self.draw.rectangle((x, y, right, bottom), fill=ink)

    def line(self, ink, points, width=1):
        self.draw.line(points, fill=ink, width=width)


def room():
    a = Layer()
    a.box(DARK, 0, 0, 159, 143)
    a.poly(BLUE, [(0, 0), (151, 0), (151, 104), (0, 117)])
    a.poly(NIGHT, [(0, 104), (159, 105), (159, 143), (0, 143)])
    a.poly(DARK, [(0, 116), (159, 106), (159, 143), (0, 143)])
    # A little moonlight reaches past the window, leaving the corners in shade.
    a.poly(TEAL, [(20, 7), (88, 5), (117, 75), (40, 75), (24, 55)])
    a.poly(BLUE, [(59, 5), (88, 5), (117, 75), (101, 75)])
    a.box(DARK, 13, 9, 70, 59)
    a.box(NIGHT, 16, 12, 66, 55)
    a.box(BLUE, 19, 14, 63, 51)
    a.box(DARK, 20, 32, 63, 51)
    a.poly(TEAL, [(21, 14), (44, 14), (56, 23), (62, 24), (62, 32),
                  (48, 26), (35, 24)])
    a.box(BLUE, 20, 48, 63, 51)
    a.box(DARK, 40, 12, 42, 54)
    a.box(DARK, 16, 30, 67, 33)
    a.line(TEAL, [(15, 55), (67, 55)])
    a.line(BLUE, [(10, 60), (71, 60), (75, 57)], 2)
    # Wall protection strip and a simple bedside monitor.
    a.line(DARK, [(0, 76), (159, 75)], 2)
    a.line(TEAL, [(0, 73), (159, 72)])
    a.box(DARK, 125, 17, 152, 46)
    a.box(NIGHT, 126, 18, 151, 39)
    a.box(DARK, 128, 20, 149, 36)
    a.line(TEAL, [(130, 29), (135, 29), (137, 24), (139, 32), (141, 28), (148, 28)])
    a.box(GREEN, 147, 41, 149, 42)
    a.line(NIGHT, [(143, 46), (143, 50), (137, 56), (137, 78)], 2)
    a.line(TEAL, [(115, 25), (115, 58)], 2)
    a.line(FOG, [(110, 25), (120, 25)])
    a.box(TEAL, 109, 28, 116, 42)
    a.box(FOG, 110, 28, 115, 37)
    a.line(DARK, [(112, 42), (112, 51), (119, 57), (118, 67)])
    return a.image


def patient():
    a = Layer()
    # The headboard and rail give the bed a recognizable profile at native size.
    a.poly(NIGHT, [(88, 65), (135, 57), (150, 62), (152, 113), (147, 143), (75, 143)])
    a.poly(BLUE, [(91, 61), (136, 55), (147, 59), (149, 77), (88, 82)])
    a.line(FOG, [(90, 76), (91, 62), (136, 55), (144, 57), (147, 62)], 2)
    a.poly(FOG, [(84, 70), (125, 62), (142, 70), (146, 81), (99, 92), (84, 84)])
    a.poly(LINEN, [(89, 69), (126, 62), (140, 70), (140, 76), (98, 86), (86, 82)])
    a.line(WHITE, [(92, 70), (126, 64), (135, 69)], 2)
    a.poly(PLUM, [(94, 74), (98, 65), (108, 60), (119, 61), (125, 66), (126, 78),
                  (122, 86), (105, 91), (94, 82)])
    a.poly(UMBER, [(95, 72), (100, 65), (108, 61), (119, 63), (125, 70),
                   (124, 78), (120, 84), (108, 89), (95, 82)])
    a.poly(COPPER, [(98, 70), (105, 64), (114, 63), (121, 67), (123, 72),
                    (121, 80), (116, 82), (115, 72), (108, 68), (103, 71)])
    a.line(HAIR, [(99, 70), (106, 66), (114, 65), (119, 69)])
    a.poly(SKIN, [(101, 72), (107, 69), (112, 71), (114, 75), (113, 79), (107, 83),
                  (103, 82), (101, 79), (98, 79), (98, 77)])
    a.line(COPPER, [(99, 76), (102, 76), (105, 75)])
    a.line(UMBER, [(104, 74), (107, 73)])
    a.line(HAIR, [(101, 81), (105, 81)])
    a.poly(HAIR, [(108, 78), (114, 75), (117, 82), (111, 85), (106, 83)])
    # Headphones and a thin lead to the player.
    a.line(NIGHT, [(116, 66), (119, 70), (119, 75)], 2)
    a.box(UMBER, 114, 74, 120, 81)
    a.box(BUTTON, 115, 75, 119, 79)
    a.line(DARK, [(116, 81), (115, 85), (108, 88), (99, 91), (85, 99)], 2)
    # Cotton draped down the front edge. Foreground lines follow the mattress.
    a.poly(TEAL, [(117, 84), (133, 78), (144, 78), (152, 90), (156, 144),
                  (82, 144), (86, 112), (94, 94)])
    a.poly(LINEN, [(117, 86), (133, 79), (143, 79), (151, 92), (152, 116),
                   (145, 122), (88, 133), (92, 109), (99, 93)])
    a.poly(FOG, [(141, 85), (149, 93), (154, 116), (145, 126), (87, 135), (91, 123),
                 (134, 114), (146, 111), (144, 98)])
    a.poly(WHITE, [(119, 85), (132, 80), (140, 82), (140, 85), (127, 85),
                   (116, 93), (100, 100), (107, 91)])
    a.line(FOG, [(136, 88), (127, 95), (118, 97), (106, 108)], 2)
    a.line(TEAL, [(151, 104), (146, 111), (129, 117), (119, 117), (106, 123)])
    a.line(DARK, [(85, 139), (151, 127), (154, 124)], 3)
    a.line(FOG, [(86, 136), (150, 124), (153, 121)], 2)
    a.poly(SKIN, [(87, 88), (99, 85), (104, 86), (104, 88), (100, 91), (88, 93)])
    a.line(HAIR, [(89, 92), (98, 90), (103, 87)])
    return a.image


def lucas():
    a = Layer()
    # Lucas sits turned toward the bed. His other arm stays beside her.
    a.poly(NIGHT, [(21, 98), (19, 125), (34, 133), (57, 127), (62, 111), (49, 97)])
    a.poly(BLUE, [(28, 102), (48, 99), (62, 113), (54, 124), (35, 127), (22, 122)])
    a.line(TEAL, [(22, 124), (34, 130), (49, 125)], 2)
    a.line(NIGHT, [(26, 128), (23, 143)], 3)
    a.poly(DARK, [(31, 106), (55, 105), (73, 120), (68, 137), (62, 143),
                  (51, 143), (54, 131), (50, 124), (31, 122)])
    a.poly(BLUE, [(44, 109), (55, 109), (68, 120), (65, 130), (59, 133), (60, 123)])
    a.poly(GREEN, [(28, 73), (39, 67), (52, 67), (62, 73), (63, 93), (54, 113),
                   (35, 114), (26, 106), (27, 91), (22, 83)])
    a.poly(DARK, [(24, 81), (31, 82), (38, 96), (49, 101), (55, 101), (52, 112),
                  (35, 112), (28, 106), (29, 91)])
    a.poly(GOLD, [(29, 74), (39, 69), (43, 71), (40, 75), (33, 78), (31, 83), (25, 84)])
    a.line(TEAL, [(41, 79), (44, 83), (45, 93), (51, 100)])
    a.poly(DARK, [(49, 72), (56, 70), (62, 75), (71, 83), (82, 84), (86, 90),
                  (68, 92), (55, 83)])
    a.poly(GREEN, [(55, 72), (61, 75), (70, 83), (78, 84), (78, 89), (68, 89), (58, 81)])
    a.poly(LUCAS_DARK, [(78, 85), (84, 85), (88, 87), (90, 90), (86, 93), (79, 91)])
    a.line(LUCAS_LIGHT, [(80, 86), (85, 87), (88, 89)])
    a.poly(PLUM, [(35, 44), (41, 40), (52, 40), (58, 44), (61, 50), (59, 58),
                  (56, 63), (55, 70), (49, 73), (42, 68), (38, 64), (36, 58)])
    a.poly(LUCAS_DARK, [(44, 55), (49, 50), (56, 50), (58, 55), (62, 59),
                       (59, 60), (59, 64), (56, 67), (52, 68), (51, 72), (44, 70)])
    a.poly(LUCAS_LIGHT, [(49, 52), (55, 51), (57, 54), (58, 58), (60, 59),
                        (57, 60), (57, 64), (53, 65), (50, 63), (48, 59)])
    a.box(LUCAS_LIGHT, 44, 57, 47, 61)
    a.line(NIGHT, [(53, 55), (56, 56)])
    a.line(UMBER, [(55, 62), (57, 62)])
    a.line(DARK, [(37, 48), (43, 43), (52, 42), (56, 45)], 2)
    for x, y in [(40, 46), (44, 45), (48, 43), (50, 46), (54, 45), (39, 51), (43, 50)]:
        a.draw.point((x, y), fill=BLUE)
    return a.image


def deck(take, spinning):
    a = Layer()
    # Nightstand and recorder sit close to camera. The top and face stay aligned across cels.
    a.poly(DARK, [(42, 106), (80, 98), (94, 106), (91, 144), (47, 144)])
    a.poly(TEAL, [(40, 108), (77, 100), (94, 106), (88, 113), (48, 120)])
    a.poly(BLUE, [(48, 120), (88, 112), (88, 144), (47, 144)])
    a.line(FOG, [(41, 108), (48, 117), (87, 110), (94, 106)])
    a.line(DARK, [(51, 128), (84, 122), (84, 138), (51, 143)])
    a.line(TEAL, [(61, 129), (72, 127)], 2)
    a.poly(NIGHT, [(42, 95), (49, 87), (81, 87), (86, 93), (86, 110), (43, 115)])
    a.poly(TEAL, [(43, 95), (50, 88), (80, 88), (84, 92), (79, 95)])
    a.poly(BLUE, [(43, 96), (79, 94), (84, 93), (84, 110), (43, 114)])
    a.poly(DARK, [(46, 97), (81, 95), (81, 108), (46, 111)])
    a.poly(NIGHT, [(48, 98), (79, 96), (79, 105), (48, 108)])
    a.line(FOG, [(46, 111), (80, 108)])
    a.line(TEAL, [(53, 98), (76, 96)])
    for x, y in [(55, 103), (71, 102)]:
        a.box(TEAL, x-3, y-3, x+3, y+3)
        a.box(NIGHT, x-2, y-2, x+2, y+2)
        spokes = [((0, -2), (2, 1), (-2, 1)), ((1, -2), (2, 2), (-2, 0)),
                  ((2, -2), (1, 2), (-2, -1)), ((2, -1), (0, 2), (-1, -2))]
        for dx, dy in spokes[max(0, spinning)]:
            a.line(LINEN, [(x, y), (x+dx, y+dy)])
        a.draw.point((x, y), fill=WHITE)
    a.line(BUTTON if spinning >= 0 else TEAL, [(80, 98), (80, 99)])
    a.box(FOG, 52, 88, 55, 89)
    a.box(FOG, 57, 88, 60, 89)
    top = 88 if take >= 2 else 86
    a.box(DARK, 65, top, 75, 91)
    a.box(BUTTON, 65, top, 74, 89)
    a.poly(UMBER, [(68, top), (68, top+2), (71, top+1)])
    return a.image


def hand(take):
    a = Layer()
    wrist = [(48, 90), (54, 87), (57, 86), (50, 86)][take]
    x, y = wrist
    a.poly(DARK, [(30, 80), (36, 78), (44, 80), (x, y-2), (x-2, y+4),
                  (39, 92), (33, 88)])
    a.poly(GREEN, [(31, 79), (37, 77), (43, 80), (x, y-2), (x-1, y+1), (39, 88)])
    tip = [(55, 89), (63, 82), (70, 88), (57, 83)][take]
    u, v = tip
    a.poly(LUCAS_DARK, [(x-1, y-2), (x+3, y-4), (u-2, v-2), (u, v-2),
                        (u+1, v), (u-1, v+1), (x+3, y+3), (x, y+3)])
    a.line(LUCAS_LIGHT, [(x+1, y-2), (x+4, y-3), (u-2, v-1), (u, v-1)])
    return a.image


def aseprite(path, names, frames):
    """Write full RGBA cels, with each scene element on its own editable layer."""
    def chunk(kind, data):
        return pack("<IH", len(data)+6, kind) + data

    def layer(name):
        label = name.encode()
        return chunk(0x2004, pack("<6HB3xH", 3, 0, 0, 0, 0, 0, 255, len(label)) + label)

    def cel(index, image):
        bounds = image.getbbox()
        if not bounds:
            return b""
        cropped = image.crop(bounds)
        return chunk(0x2005, pack("<HhhBHh5xHH", index, *bounds[:2], 255, 2, 0,
                                  *cropped.size) + compress(cropped.tobytes()))

    data = bytearray()
    for frame_index, images in enumerate(frames):
        chunks = [layer(name) for name in names] if frame_index == 0 else []
        chunks.extend(cel(i, im) for i, im in enumerate(images))
        chunks = [piece for piece in chunks if piece]
        length = sum(map(len, chunks))
        data += pack("<I3H6x", length+16, 0xf1fa, len(chunks), 100)
        data += b"".join(chunks)
    header = pack("<I5HIH8xB3xHBBhhHH", 128+len(data), 0xa5e0, len(frames),
                  *SIZE, 32, 1, 100, 0, 0, 1, 1, 0, 0, 0, 0)
    path.write_bytes(header.ljust(128, b"\0") + data)


if __name__ == "__main__":
    base = (room(), patient(), lucas())
    poses = [(0, -1), (1, -1), (2, 0), *((3, i) for i in range(4))]
    aseprite(Path(__file__).with_name("Bedside.aseprite"),
             ("Hospital", "Max and bed", "Lucas", "Cassette and reels", "Play hand"),
             [(*base, deck(take, spin), hand(take)) for take, spin in poses])

"""Draw the layered Snow Ball lighting plates and chapter card. Run with the project's Pillow Python."""
import struct
import sys
import zlib
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from lettering import centered
from snowball_palettes import LIGHTING, TITLE, gym_palette

SIZE = (160, 144)
LAYERS = ('Gym and court', 'Paper snowflakes', 'String lights', 'Bleachers and floor shadows',
          'Chapter title')


def canvas():
    return Image.new('RGBA', SIZE)


def gym_layers(light):
    # Paint in palette indices so a light change never changes the geometry.
    def ink():
        return Image.new('L', SIZE, 255)

    gym, paper, lamps, foreground = (ink() for _ in range(4))
    d = ImageDraw.Draw(gym)
    d.rectangle((0, 0, 159, 143), fill=0)
    d.rectangle((0, 49, 159, 79), fill=1)
    d.polygon([(0, 0), (159, 0), (159, 17), (115, 11), (48, 11), (0, 24)], fill=1)
    for x in (-14, 11, 43, 82, 122, 158):
        d.line([(x, 0), (78 + (x-78)//2, 24)], fill=2, width=2)
    d.polygon([(0, 17), (25, 21), (54, 24), (102, 24), (135, 21), (159, 16),
               (159, 22), (104, 29), (54, 29), (0, 23)], fill=2)
    d.line([(0, 23), (54, 29), (104, 29), (159, 22)], fill=0)
    for x in (6, 30, 114, 151):
        d.rectangle((x, 48, x+3, 79), fill=0)
        d.line((x+4, 48, x+4, 76), fill=2)
    for y in (60, 67, 74):
        for x in range(-(y % 3)*4, 160, 16):
            d.line((x, y, x+12, y), fill=0)
            d.line((x+13, y+1, x+13, y+5), fill=0)
    # Retracted backboard, rim and net sit behind the decorations.
    d.line((79, 29, 79, 45), fill=2, width=2)
    d.rectangle((68, 44, 90, 57), fill=0, outline=2)
    d.rectangle((75, 49, 83, 55), outline=2)
    d.line((73, 56, 85, 56), fill=3)
    d.line([(74, 57), (77, 64), (81, 64), (84, 57)], fill=2)
    d.line([(77, 57), (81, 63), (82, 57)], fill=2)
    # Narrow gaps between varnished planks follow the vanishing point.
    d.rectangle((0, 80, 159, 143), fill=1)
    for x in range(-128, 304, 12):
        d.line([(75+(x-75)//5, 80), (x, 143)], fill=0)
    for i in range(63):
        y = 82 + (i*17) % 60
        x = (i*43 + i//5*7) % 160
        d.line((x, y, x+1+(i%4), y), fill=2)
    for y, offset in ((88, 0), (98, 3), (115, 7), (135, 4)):
        for x in range(offset, 159, 14):
            d.line((x, y, x+4, y), fill=0)
    d.polygon([(123, 80), (138, 80), (154, 109), (128, 99)], fill=2)
    for y in range(82, 109, 3):
        left = 123+(y-80)//4
        right = 138+(y-80)//2
        for x in range(left+((y*7)%5), right, 5):
            d.line((x,y,x+2,y),fill=1)
    d.line([(0, 95), (35, 82), (123, 82), (159, 96)], fill=3)
    d.line([(8, 143), (36, 103), (52, 85)], fill=3, width=2)
    d.line([(159, 139), (120, 101), (105, 85)], fill=3)
    d.ellipse((52, 93, 104, 119), outline=3, width=2)
    d.arc((27, 87, 129, 131), 15, 165, fill=2)
    d.line((0, 108, 159, 108), fill=2)

    # The open gym doors leave a quiet, tile-aligned opening behind Vecna.
    # His held cast fits inside it without covering Max's hardware sprites.
    d.rectangle((96,48,143,87),fill=0)
    d.line([(98,87),(98,49),(142,49),(142,87)],fill=1,width=2)
    d.line((100,51,100,85),fill=2)
    d.polygon([(132,53),(140,51),(140,86),(132,82)],fill=1)
    d.line((134,66,139,65),fill=2)
    d.line((97,88,143,88),fill=0)
    d.rectangle((121,44,134,47),fill=2)
    d.line((124,45,131,45),fill=3)

    d = ImageDraw.Draw(paper)
    for x, y, size in ((18, 49, 6), (42, 57, 10), (59, 46, 5),
                       (98, 38, 5), (149, 54, 6)):
        d.line((x, y-13, x, y-size), fill=2)
        for dx, dy in ((0, size), (size, 0), (size*2//3, size*2//3),
                       (size*2//3, -size*2//3)):
            d.line((x-dx, y-dy, x+dx, y+dy), fill=3)
        for dx in (-1, 1):
            for dy in (-1, 1):
                h = size//2
                d.line([(x+dx, y+dy*(h+2)), (x+dx*3, y+dy*h),
                        (x+dx*(h+2), y+dy)], fill=3)

    d = ImageDraw.Draw(lamps)
    strand = [(0, 27), (24, 37), (48, 40), (74, 38), (99, 40), (125, 35), (159, 24)]
    d.line(strand, fill=0)
    for x0, x1, y0, y1 in zip((v[0] for v in strand), (v[0] for v in strand[1:]),
                             (v[1] for v in strand), (v[1] for v in strand[1:])):
        for x in range(x0+4, x1, 7):
            y = round(y0 + (y1-y0)*(x-x0)/(x1-x0))
            d.point((x, y+1), fill=2)
            d.rectangle((x-1, y+2, x+1, y+3), fill=2)
            d.point((x, y+2), fill=3)

    d = ImageDraw.Draw(foreground)
    d.polygon([(0, 84), (25, 93), (31, 109), (35, 122), (41, 137), (0, 137)], fill=0)
    for x, y in ((26, 94), (30, 106), (34, 119), (40, 132)):
        d.polygon([(0, y-6), (x, y), (x, y+4), (0, y-1)], fill=1)
        d.line((0, y-6, x, y), fill=2)
        d.line((x, y+5, x, y+9), fill=0)
    d.line([(25, 94), (30, 107), (33, 117), (40, 133)], fill=2)
    d.line([(26, 97), (32, 114), (38, 132)], fill=1)
    d.polygon([(159, 119), (145, 126), (138, 144), (159, 144)], fill=0)
    d.line([(159, 119), (145, 126), (140, 139)], fill=1, width=2)

    def colored(layer):
        result = canvas()
        result.putdata([
            LIGHTING[light][gym_palette(i % 160, i // 160)][value] + (255,)
            if value != 255 else (0, 0, 0, 0)
            for i, value in enumerate(layer.get_flattened_data())
        ])
        return result
    return [colored(layer) for layer in (gym, paper, lamps, foreground)]


def chapter_card():
    im = Image.new('RGBA', SIZE, TITLE[0])
    d = ImageDraw.Draw(im)
    d.line((56, 54, 103, 54), fill=TITLE[1])
    d.line((71, 55, 88, 55), fill=TITLE[2])
    centered(d,'CHAPTER 3',63,TITLE[2])
    centered(d,'PIGGY BACK',78,TITLE[3],2,2)
    return im


def chunk(kind, data):
    return struct.pack('<IH',len(data)+6,kind)+data


def layer(name):
    s=name.encode()
    return chunk(0x2004,struct.pack('<6HB3xH',3,0,0,0,0,0,255,len(s))+s)


def cel(index, image, x=0, y=0):
    return chunk(0x2005,struct.pack('<HhhBHh5xHH',index,x,y,255,2,0,*image.size)
                 +zlib.compress(image.tobytes()))


def save():
    stages = [gym_layers(i) for i in range(len(LIGHTING))]
    encoded = []
    for i,stage in enumerate(stages+[None]):
        chunks = [layer(name) for name in LAYERS] if i==0 else []
        if stage is None:
            chunks.append(cel(len(LAYERS)-1,chapter_card()))
        else:
            chunks.extend(cel(j,im) for j,im in enumerate(stage))
        data=b''.join(chunks)
        encoded.append(struct.pack('<I3H6x',len(data)+16,0xf1fa,len(chunks),100)+data)
    payload=b''.join(encoded)
    header=struct.pack('<I5HI',len(payload)+128,0xa5e0,len(encoded),*SIZE,32,1)
    (ROOT/'art/Snow Ball.aseprite').write_bytes(header.ljust(128,b'\0')+payload)


if __name__=='__main__':
    save()

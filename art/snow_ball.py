"""Draw the layered Snow Ball master. Run with the project's Pillow Python."""
import struct
import sys
import zlib
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from lettering import centered
from snowball_palettes import BACKGROUND, LIGHTING, OBJECTS, TITLE, gym_palette

SIZE = (160, 144)
LAYERS = ('Gym and court', 'Paper snowflakes', 'String lights', 'Bleachers and floor shadows',
          'Max', 'Vecna', 'Eleven', 'Chapter title')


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
    # Open exit at rear right, with the second door leaf and push bar.
    d.rectangle((120, 49, 143, 79), fill=0)
    d.rectangle((121, 50, 142, 79), outline=2)
    d.line((122, 51, 122, 78), fill=3)
    d.polygon([(134, 53), (141, 51), (141, 79), (134, 77)], fill=1)
    d.line((135, 66, 140, 65), fill=3)
    d.rectangle((126, 44, 136, 47), fill=2)
    for x in (127, 128, 130, 132, 134, 135):
        d.point((x, 45), fill=3)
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

    d = ImageDraw.Draw(paper)
    for x, y, size in ((18, 49, 6), (42, 57, 10), (59, 46, 5),
                       (99, 54, 8), (111, 47, 5), (149, 54, 6)):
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


def actor(name, pose, face):
    # Draw right-facing on a stable object grid. Coordinates below use heel as origin.
    anchor = 16 if name == 'Vecna' else 20
    im = Image.new('RGBA', (40, 64))
    d = ImageDraw.Draw(im)
    outline, fabric, highlight, skin = [(*v, 255) for v in OBJECTS[name][:4]]
    hair = (*OBJECTS[name][-1], 255)

    def point(pt):
        x, y = pt
        return (anchor + (x if face else -x), 56+y)

    def form(points, color, edge=None):
        d.polygon([point(p) for p in points], fill=color, outline=edge)

    def line(points, color, width=1):
        d.line([point(p) for p in points], fill=color, width=width)

    def dot(x, y, color):
        d.point(point((x, y)), fill=color)

    def limb(hip, knee, foot, color, edge=outline, width=5):
        line([hip, knee, foot], edge, width+2)
        line([hip, knee, foot], color, width)
        line([(foot[0]-2, foot[1]), (foot[0]+4, foot[1])], edge, 3)
        line([(foot[0]+1, foot[1]), (foot[0]+4, foot[1])], color)

    if name == 'Max':
        walk = {'stride': (-5, 7, 0), 'pass': (1, 3, -2), 'heel': (7, -5, 0),
                'back': (6, -7, -1), 'back pass': (2, -1, -3)}
        a, b, bob = walk.get(pose, (4, -4, 0))
        if pose == 'cornered':
            a, b, bob = 7, -7, 2
        # Dark soles and two distinct denim legs.
        limb((0, -14+bob), (a//2, -7), (a, -2), fabric, width=3)
        limb((-3, -14+bob), (b//2-1, -8), (b-1, -2-(pose in ('pass','back pass'))*2), highlight, width=3)
        form([(-7,-27+bob),(-2,-30+bob),(5,-29+bob),(8,-25+bob),(5,-19+bob),
              (4,-13+bob),(-5,-13+bob),(-7,-17+bob)], fabric, outline)
        line([(-4,-27+bob),(-4,-22+bob),(-3,-17+bob)], highlight, 2)
        line([(2,-27+bob),(3,-19+bob),(4,-17+bob)], outline)
        line([(-4,-15+bob),(4,-15+bob)], highlight)
        # Hand and cuff stay forward as she feels for the bleachers.
        hand = (-11, -17) if pose == 'cornered' else ((9, -20) if pose.startswith('back') else
               (0 if pose == 'stride' else 6, -15))
        line([(-5,-25+bob),(-6,-20+bob),hand], outline, 5)
        line([(-5,-25+bob),(-6,-20+bob),hand], fabric, 3)
        dot(*hand, skin)
        form([(-7,-33+bob),(-4,-39+bob),(2,-40+bob),(6,-38+bob),(8,-33+bob),
              (6,-30+bob),(3,-28+bob),(-4,-28+bob),(-8,-26+bob),(-10,-29+bob)], hair, outline)
        form([(1,-37+bob),(5,-36+bob),(6,-34+bob),(8,-33+bob),(6,-31+bob),
              (4,-30+bob),(4,-28+bob),(1,-29+bob)], skin, outline)
        line([(-5,-34+bob),(-6,-29+bob),(-8,-27+bob)], hair, 2)
        dot(5, -34+bob, outline)

    elif name == 'Vecna':
        a, b = {'stride': (-7, 8), 'heel': (8,-6), 'pass': (3,-1)}.get(pose, (4,-6))
        turn = pose in ('turn', 'stare')
        bob = 1 if pose == 'pass' else 0
        limb((3,-22), (a//2+2,-11), (a+3,-2), fabric, width=5)
        limb((-4,-22), (b//2-3,-11), (b-2,-2), fabric, width=5)
        line([(0,-19),(b//2-1,-12),(b-1,-4)], highlight)
        form([(-9,-41+bob),(-3,-44+bob),(4,-43+bob),(10,-38+bob),(8,-31),(5,-25),
              (6,-20),(0,-19),(-7,-21),(-8,-30),(-12,-36)], fabric, outline)
        line([(-9,-39),(-5,-38),(-2,-34),(-2,-27),(2,-23)], highlight, 2)
        for off in (0, 4, 8):
            line([(-8,-39+off),(-5,-36+off),(0,-35+off),(5,-37+off),(8,-37+off)], outline)
            line([(-7,-39+off),(-4,-37+off),(-1,-36+off)], highlight)
        # Reach changes as the head and ribs pivot toward Eleven.
        wrist = (10,-25) if turn else (9,-21)
        line([(8,-38),(10,-32),wrist], outline, 8)
        line([(8,-38),(10,-32),wrist], fabric, 6)
        line([(9,-38),(11,-32),wrist], highlight, 2)
        for dx, dy in ((2,5),(4,4),(5,2)):
            line([wrist,(wrist[0]+dx,wrist[1]+dy)], highlight)
        line([(-9,-39),(-12,-32),(-12,-23),(-13,-19)], outline, 6)
        line([(-9,-39),(-12,-32),(-12,-23),(-13,-19)], fabric, 4)
        line([(-10,-38),(-13,-31),(-13,-22)], highlight)
        hx = 1 if turn else 0
        form([(-5+hx,-45+bob),(-5+hx,-52+bob),(-1+hx,-55+bob),
              (4+hx,-54+bob),(7+hx,-51+bob),(7+hx,-46+bob),
              (4+hx,-42+bob),(-1+hx,-41+bob)], highlight, outline)
        line([(-2+hx,-53+bob),(1+hx,-54+bob),(4+hx,-53+bob)], skin)
        form([(2+hx,-51+bob),(6+hx,-50+bob),(6+hx,-46+bob),
              (3+hx,-44+bob),(1+hx,-47+bob)], skin)
        line([(3+hx,-50+bob),(6+hx,-49+bob)], outline)
        line([(2+hx,-46+bob),(4+hx,-45+bob),(5+hx,-46+bob)], fabric)
        dot(5+hx,-49+bob, skin)
        if turn:
            # Bring the far eye and shoulder into view as he squares up to Eleven.
            form([(-3,-51),(0,-53),(4,-52),(7,-49),(6,-44),(2,-42),(-3,-44)],
                 highlight,outline)
            line([(-2,-50),(0,-49),(2,-50),(5,-50),(6,-49)],skin,2)
            line([(-2,-48),(0,-48)],outline)
            line([(3,-48),(6,-48)],outline)
            line([(2,-48),(3,-46),(2,-45)],skin)
            line([(-1,-44),(4,-44)],outline)
            line([(-9,-38),(-5,-39),(0,-38),(4,-37),(8,-38)],highlight,2)

    else:
        a, b, bob = {'stride': (-5, 7, 0), 'heel': (6,-5,0), 'pass': (0,2,-2)}.get(pose, (6,-6,0))
        limb((1,-16+bob),(a//2,-8),(a,-2),fabric,width=4)
        limb((-3,-16+bob),(b//2-1,-9),(b-1,-2),highlight,width=4)
        form([(-8,-29+bob),(-4,-32+bob),(2,-32+bob),(7,-29+bob),(8,-25+bob),
              (5,-17+bob),(3,-15+bob),(-5,-15+bob),(-7,-18+bob)], fabric, outline)
        line([(-6,-28+bob),(-3,-29+bob),(0,-27+bob),(5,-27+bob)], highlight, 2)
        line([(-3,-25+bob),(4,-25+bob)], outline)
        line([(-5,-17+bob),(4,-17+bob)], highlight)
        hand = (9,-17+bob) if pose == 'plant' else (6,-18+bob)
        line([(-5,-28+bob),(-8,-23+bob),(-9,-16+bob)], outline, 5)
        line([(-5,-28+bob),(-8,-23+bob),(-9,-17+bob)], fabric, 3)
        dot(-9,-16+bob,skin)
        line([(6,-28+bob),(7,-22+bob),hand], outline, 5)
        line([(6,-28+bob),(7,-22+bob),hand], fabric, 3)
        dot(*hand, skin)
        form([(-5,-37+bob),(-4,-42+bob),(1,-43+bob),(5,-42+bob),(7,-39+bob),
              (7,-37+bob),(9,-36+bob),(7,-34+bob),(4,-32+bob),(3,-30+bob),
              (0,-30+bob),(-2,-34+bob)], skin, outline)
        form([(-5,-38+bob),(-4,-42+bob),(0,-43+bob),(5,-42+bob),(6,-40+bob),
              (2,-41+bob),(-1,-39+bob),(-2,-36+bob)], outline)
        line([(-4,-39+bob),(-3,-41+bob),(1,-42+bob)], fabric)
        dot(6,-37+bob, outline)
    # Keep each sixteen-line band within one three-ink object palette.
    pixels = im.load()
    for y in range(im.height):
        if name == 'Max':
            swaps = {fabric:outline, highlight:outline} if y<32 else {skin:fabric, hair:fabric}
        elif name == 'Vecna':
            swaps = {fabric:highlight} if y<16 else {skin:highlight}
        else:
            swaps = {highlight:fabric} if y<32 else {skin:highlight}
        for x in range(im.width):
            pixels[x,y] = swaps.get(pixels[x,y],pixels[x,y])
    return im


def sequence():
    # Each tuple is held for real LCD frames. An actor is (x, heel, pose, faces right).
    def m(x, y, pose='stand', right=True):
        return x,y,pose,right

    def travel(ticks, light, actors, last):
        # Keep the authored gait cels. Shift their anchors once between footfalls.
        halfway = []
        for current,previous in zip(actors,last):
            if current and previous:
                x,y,pose,right = current
                halfway.append(((x+previous[0])//2,(y+previous[1])//2,pose,right))
            else:
                halfway.append(current)
        if tuple(halfway) != actors:
            yield ticks//2,light,*halfway
            ticks -= ticks//2
        yield ticks,light,*actors

    last = (None,None,None)
    for i, (x, y) in enumerate(((134,85),(131,88),(127,91),(123,95),(118,99),
                                (113,102),(109,105),(105,107),(103,108))):
        actors=(m(x,y,('stride','pass','heel')[i%3],False),None,None)
        yield from travel(6,0,actors,last)
        last=actors
    yield (42, 0, m(103,108,'stand',False),None,None)
    yield (40, 0, m(103,108,'stand',True),None,None)
    for ticks,light in ((3,1),(3,0),(19,1),(3,2),(3,1),(20,2),(3,3),(3,2),(12,3)):
        yield (ticks,light,m(103,108),None,None)
    paths = ((139,88,103,108),(137,90,103,108),(134,92,100,108),(131,94,96,109),
             (127,96,91,109),(123,98,86,110),(120,100,80,110),(117,101,75,110),
             (114,102,70,110),(112,103,64,110),(111,104,58,111),(111,104,52,111),
             (111,104,46,112),(111,104,41,111))
    last=(m(103,108),None,None)
    for i,(vx,vy,mx,my) in enumerate(paths):
        actors=(m(mx,my,('back','back pass')[i%2] if i>=2 else 'stand'),
                m(vx,vy,('stride','pass','heel')[i%3] if i<10 else 'stand',False),None)
        yield from travel(11,3,actors,last)
        last=actors
    corner=m(40,112,'cornered')
    threat=m(111,104,'stand',False)
    last=(corner,threat,None)
    yield (44,3,*last)
    for i,(x,y) in enumerate(((59,151),(63,146),(66,140),(70,134),(73,127),
                              (77,121),(79,116),(80,113))):
        actors=(corner,threat,m(x,y,('stride','pass','heel')[i%3]))
        yield from travel(8,3,actors,last)
        last=actors
    eleven=m(81,112,'plant')
    yield (26,3,corner,threat,eleven)
    yield (24,3,corner,m(112,105,'turn',False),eleven)
    yield (138,3,corner,m(113,105,'stare',False),eleven)
    yield (134,None,None,None,None)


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
    for i,(ticks,light,*actors) in enumerate(sequence()):
        chunks = [layer(name) for name in LAYERS] if i==0 else []
        if light is None:
            chunks.append(cel(7,chapter_card()))
        else:
            chunks.extend(cel(j,im) for j,im in enumerate(stages[light]))
            for j,(name,spec) in enumerate(zip(LAYERS[4:7],actors),4):
                if spec:
                    x,y,pose,face=spec
                    chunks.append(cel(j,actor(name,pose,face),x-(16 if name == 'Vecna' else 20),y-56))
        data=b''.join(chunks)
        encoded.append(struct.pack('<I3H6x',len(data)+16,0xf1fa,len(chunks),round(ticks*1000/60))+data)
    payload=b''.join(encoded)
    header=struct.pack('<I5HI',len(payload)+128,0xa5e0,len(encoded),*SIZE,32,1)
    (ROOT/'art/Snow Ball.aseprite').write_bytes(header.ljust(128,b'\0')+payload)


if __name__=='__main__':
    save()

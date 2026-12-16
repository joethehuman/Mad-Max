"""Repaint the skate panorama from its native studies and matching course geometry."""
from pathlib import Path
from math import sin, pi
import struct
import sys
import random
import zlib
from PIL import Image, ImageColor, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from gameplay_inks import STONE_SKY, ride_cells, ride_column
from lettering import GLYPHS
from prepare import ROUTE, rise_at

SIZE = (8384, 136)
WIDTH, HEIGHT = SIZE
STUDIES = ROOT / "art/ride"
SKY, LIGHT, RIDGE = "#dfab83", "#f9cf9c", "#939381"
PINE, DISTANT_GREEN, INK = "#56635d", "#45484a", "#30343a"
STEEL = "#aaa9a6"
GRANITE, STONE_LIGHT = "#787880", "#b8b8c0"
BARK, BRICK, ORANGE = "#765850", "#aa785f", "#df843e"

TREE_POSITIONS = [269,476,657,973,1284,1459,1840,1912,2247,2488,2857,
                          3205,3348,3528,3690,3935,4010,5970,6117,6240,6377,
                          6553,6649,6800,6925,7120,7268,7422,7536,7720,7906]

CEMETERY_PINES = [(15,85,14),(50,95,16),(146,65,10),(315,87,14)]

def layer():
    return Image.new("RGBA", SIZE)

def atmosphere():
    rng = random.Random(43)
    im = Image.new("RGBA", SIZE, SKY)
    d = ImageDraw.Draw(im)
    x = -18
    while x < WIDTH:
        y = rng.randint(8, 40)
        span = rng.randint(34, 80)
        # Scalloped tops and one low shelf leave open sky behind the landmarks.
        points = [(0, 4), (.13, 3), (.22, 0), (.36, 0), (.44, -4),
                  (.63, -4), (.72, -1), (.81, -1), (.87, 2), (1, 3), (.94, 4)]
        nearby = [101-(51+(i*17)%37) for i,cx in enumerate(TREE_POSITIONS)
                  if x-48 <= cx <= x+span+48]
        gate_left = WIDTH-336-80
        nearby.extend(97-height for offset,height,radius in CEMETERY_PINES
                      if x-radius-8 <= gate_left+offset <= x+span+radius+8)
        if nearby:
            y = min(y, min(nearby)//8*8 - 6)
        if y >= 4:
            d.polygon([(x+round(t*span), y+h) for t,h in points], fill=LIGHT)
        x += span + rng.randint(37, 122)
    skyline = [(x,round(62 + 6*sin(x/119) + 2*sin(x/34))) for x in range(0,WIDTH+8,4)]
    d.polygon(skyline+[(WIDTH,HEIGHT),(0,HEIGHT)],fill=RIDGE)
    return im

def valley():
    rng = random.Random(85)
    im = layer()
    d = ImageDraw.Draw(im)
    x = -25
    while x < WIDTH:
        y = round(83+3*sin(x/111))
        w = rng.randint(18,39)
        d.rounded_rectangle((x,y,x+w+10,HEIGHT+10), radius=8, fill=DISTANT_GREEN)
        x += w
    # A low meadow rolls into the creek. Let one bank travel smoothly
    # through the whole span. Groups of reflections sit above the railing.
    edge = []
    for x in range(0,WIDTH+6,4):
        # The verge rises behind the wagon, keeping its saffron body in one palette.
        rise = max(0,min(1,(x-2484)/36,(2608-x)/36))
        edge.append((x,round(93+3*sin(x/106)+2*sin(x/49)-17*rise)))
    d.polygon(edge+[(WIDTH,HEIGHT),(0,HEIGHT)],fill=RIDGE)
    for x in range(3700,6180):
        taper = max(0,min(1,(x-3700)/340,(6180-x)/280))
        bank = 102-round(taper*(30+3*sin(x/112)))
        d.line((x,bank,x,103),fill=RIDGE)
        if taper > .5:
            d.point((x,bank),fill=PINE)
    for x in range(4064,5920,39):
        y = rng.randint(79,88)
        d.line((x,y,x+rng.randrange(5,17),y),fill=PINE)
        d.line((x+3,y+2,x+7,y+2),fill=PINE)
    # Keep the bus against a single grassy bank so its yellow/glass palette fits.
    for x in range(170,660):
        taper = min(1,(x-170)/100,(660-x)/130)
        top = 102-round(taper*(39+2*sin(x/53)))
        d.line((x,top,x,104),fill=RIDGE)
    for x in range(216,625):
        y = 69+round(2*sin(x/75))
        d.point((x,y),fill=INK)
        if x%23==0:
            d.line((x,y-2,x,y+2),fill=INK)
    return im

def tree(d,x,ground,height,seed):
    rng = random.Random(seed)
    w = round(height*rng.uniform(.32,.44))
    y = ground-height
    # Distinct elm, oak and upright maple contours. The lit planes follow
    # the outside profile and the branching trunk is visible below the crown.
    profiles = [
        [(-100,48),(-99,34),(-87,27),(-68,25),(-60,14),(-42,10),(-32,3),
         (-8,0),(13,4),(28,1),(46,5),(52,13),(72,17),(77,25),(92,30),
         (100,41),(94,51),(74,58),(49,56),(33,63),(5,60),(-13,66),(-35,58),(-65,59),(-88,55)],
        [(-100,47),(-95,34),(-75,29),(-70,21),(-55,17),(-43,18),(-35,8),
         (-18,1),(5,0),(25,6),(32,16),(47,12),(62,17),(69,27),(87,31),
         (98,42),(92,52),(65,54),(43,60),(19,55),(0,61),(-23,56),(-43,62),(-65,54),(-81,56)],
        [(-88,45),(-80,32),(-67,29),(-62,17),(-43,16),(-31,6),(-12,3),(0,0),
         (16,4),(27,14),(46,17),(51,24),(66,24),(74,34),(85,39),(81,51),
         (64,58),(39,57),(24,64),(7,61),(-13,66),(-34,59),(-54,62),(-75,54)]]
    shape = profiles[seed % len(profiles)]
    lean = (seed % 5)-2
    def pt(u,v):
        return (x+lean+round(w*u/100), y+round(height*v/100))
    def leaf(points, ink):
        d.polygon([pt(u,v) for u,v in points],fill=ink)
    d.polygon([(x-5,ground),(x-2,ground-5),pt(-8,46),pt(6,43),
               (x+2,ground-6),(x+5,ground)],fill=INK)
    for side in (-1,1):
        d.line([(x,ground-9),pt(12*side,72),pt(42*side,58),pt(62*side,37)],fill=INK,width=3)
    leaf(shape, PINE)
    leaf([(-80,36),(-68,28),(-51,25),(-42,18),(-33,17),(-39,24),
          (-55,31),(-65,31),(-72,38)],RIDGE)
    leaf([(-26,12),(-15,6),(0,4),(12,7),(3,8),(-12,8),(-19,13)],RIDGE)
    d.line((x-4,ground,x+5,ground),fill=INK)


def props():
    warm=layer();cool=layer()
    # Each fixture has its own space on the sidewalk. In particular, reserve
    # the full silhouette and crown widths when placing street lamps.
    def place(name,x,bottom):
        obj=Image.open(STUDIES/(name+".png")).convert("RGBA")
        sidewalk = name in ("Shelter","Street lamp","Bench","Station wagon",
                         "Pharmacy","Bicycle shop","Bleachers","Basketball")
        if sidewalk:
            cool.alpha_composite(obj,(x,bottom-obj.height))
        else:
            warm.alpha_composite(obj,(x//8*8,bottom+3-obj.height))
    for name,x in [
        ("School",0),("Shelter",557),
        ("Field house",726),("Basketball",871),("Bleachers",1042),
        ("Bench",1383),("Bicycle shop",1510),("Diner",1621),("Street lamp",1745),
        ("Records",1960),("Hardware",2051),("Street lamp",2202),("Arcade",2287),
        ("Pharmacy",2390),("Station wagon",2525),("Theater",2620),
        ("Street lamp",2802),("Radio shop",2920),("Bench",3150),
        ("Street lamp",3290),("Bench",3618)]:
        place(name,x,101)
    trees=layer();d=ImageDraw.Draw(trees)
    for n,x in enumerate(TREE_POSITIONS):
        tree(d,x,101,51+(n*17)%37,831+n)
    return trees,warm,cool

def steelwork():
    im=layer();d=ImageDraw.Draw(im)
    cx=3811
    # Every pair of legs and every tank radius shares the same vertical axis.
    for side in (-1,1):
        for upper,lower in ((17,31),(10,18)):
            d.line([(cx+side*upper,32),(cx+side*lower,98)],fill=INK,width=3)
        d.rectangle((cx+side*31-3,97,cx+side*31+3,100),fill=INK)
    for top,bottom in ((49,64),(64,80),(80,95)):
        a=17+(top-32)*14//66
        b=17+(bottom-32)*14//66
        for side in (-1,1):
            d.line([(cx+side*a,top),(cx-side*b,bottom)],fill=INK)
        d.line((cx-b,bottom,cx+b,bottom),fill=INK)
    # The standpipe is visible between the four supports.
    d.rectangle((cx-2,36,cx+2,97),fill=INK)
    d.line((cx-1,48,cx-1,96),fill=RIDGE)
    # Curved bottom, a narrow gallery and a low weather cap, in strict bilateral pairs.
    for y,radius in enumerate([1,2,5,11,17,22,25,27,28]+[28]*18+[28,27,26,24,21,17,12,7,3],5):
        d.line((cx-radius,y,cx+radius,y),fill=INK)
        if radius>4:d.line((cx-radius+2,y,cx+radius-2,y),fill=STEEL)
        if radius>11:
            d.point((cx-radius+3,y),fill=INK)
            d.point((cx+radius-3,y),fill=INK)
    for y,r in [(9,14),(10,18),(11,22)]:
        d.line((cx-r,y,cx+r,y),fill=INK)
    for y in (14,31):
        d.line((cx-28,y,cx+28,y),fill=INK,width=2)
    d.rounded_rectangle((cx-31,33,cx+31,36),radius=2,fill=INK)
    d.line((cx-25,34,cx+25,34),fill=STEEL)
    for dx in (-21,-8,8,21):
        d.line((cx+dx,32,cx+dx,34),fill=INK)
    for i,ch in enumerate("HAWKINS"):
        for row,bits in enumerate(bytes.fromhex(GLYPHS[ch])):
            for col in range(5):
                if bits & (16>>col):d.point((cx-20+6*i+col,20+row),fill=INK)
    # All diagonals, flanges and rivets use two invariant steel inks.
    left,right=4056,5928
    seat=lambda x:102-rise_at(x)
    # The bottom chord is also the deck fascia. All diagonal feet and railing
    # posts terminate inside it, including on a raised or sagging deck panel.
    for base in range(left,right,144):
        end=base+144
        for a,b in [((base,seat(base)-3),(base,32)),((base,seat(base)-3),(base+72,32)),
                    ((base+72,32),(end,seat(end)-3))]:
            d.line([a,b],fill=INK,width=5)
            d.line([(a[0]-1,a[1]),(b[0]-1,b[1])],fill=RIDGE)
        xx=base+72
        d.polygon([(xx-7,33),(xx+7,33),(xx,40)],fill=INK)
        for dx in (-4,0,4):d.point((xx+dx,35),fill=RIDGE)
    d.line((right,32,right,seat(right)),fill=INK,width=4)
    d.rectangle((left,29,right,33),fill=INK)
    d.line((left,30,right,30),fill=RIDGE)
    for x in range(left+4,right-1,9):d.point((x,32),fill=RIDGE)
    for x in range(left-72,right+73):
        ramp=max(0,min(1,(x-left+72)/72,(right+72-x)/72))
        h=round(ramp*12);bottom=seat(x)
        d.line((x,bottom-4,x,bottom),fill=INK)
        d.point((x,bottom-3),fill=RIDGE)
        d.line((x,bottom-h-3,x,bottom-h-2),fill=INK)
        if (x-left)%12<2:d.line((x,bottom-h-2,x,bottom-3),fill=INK)
    # Riveted gussets tie each pair of diagonal flanges into a seated shoe.
    for x in range(left,right+1,144):
        bottom=seat(x)
        d.polygon([(x-8,bottom-9),(x+8,bottom-9),(x+5,bottom-2),(x-5,bottom-2)],fill=INK)
        for dx,dy in ((-5,-8),(5,-8),(-3,-5),(3,-5)):
            d.point((x+dx,bottom+dy),fill=RIDGE)
    for x in (left,right):
        d.rectangle((x-7,seat(x)-3,x+7,seat(x)-1),fill=INK)
        d.line((x-7,seat(x)-3,x+7,seat(x)-3),fill=RIDGE)
    return im

def school_bus():
    im=layer()
    # Preserve the silhouette from the study. Register small-scale livery, glass,
    # fenders, hub caps and horizontal rub rails in one four-ink palette.
    bus=Image.new("RGBA",(66,28));d=ImageDraw.Draw(bus)
    yellow="#ecb651"
    d.rounded_rectangle((1,2,49,23),3,fill=INK)
    d.rounded_rectangle((2,3,48,21),2,fill=yellow)
    d.line((5,3,45,3),fill=LIGHT)
    d.polygon([(46,10),(51,10),(53,14),(62,14),(64,16),(64,22),(46,22)],fill=INK)
    d.polygon([(49,12),(51,14),(61,15),(63,16),(63,20),(49,20)],fill=yellow)
    for x in range(4,39,6):
        d.rectangle((x,6,x+4,12),fill=INK);d.rectangle((x+1,7,x+3,10),fill=RIDGE)
        d.point((x+1,7),fill=LIGHT)
    d.rectangle((40,6,46,21),outline=INK);d.line((43,7,43,20),fill=INK)
    for x in (41,44):d.line((x,7,x,12),fill=RIDGE)
    for y in (15,18):d.line((3,y,38,y),fill=INK)
    for x in (12,54):
        d.ellipse((x-5,17,x+5,27),fill=INK)
        d.ellipse((x-2,20,x+2,24),fill=RIDGE);d.point((x-1,21),fill=LIGHT)
        d.arc((x-6,16,x+6,29),189,346,fill=yellow)
    d.rectangle((61,16,63,17),fill=LIGHT);d.line((60,22,65,22),fill=INK,width=2)
    im.alpha_composite(bus,(313,74))
    return im

def pines():
    gate = Image.open(STUDIES / "Cemetery gate.png").convert("RGBA")
    trees = layer()
    d = ImageDraw.Draw(trees)
    start = WIDTH - gate.width - 80
    for offset, height, radius in CEMETERY_PINES:
        cx, base = start+offset, 97
        top = base-height
        # Long tapered crowns with three layered skirts and a single lit shoulder.
        for dy, half, bottom in [(height//3,radius,base-7),(height//6,radius-3,base-21),(0,radius-6,base-40)]:
            d.polygon([(cx,top+dy),(cx+half-2,top+dy+16),(cx+half,bottom-5),
                       (cx+half-2,bottom),(cx-half+1,bottom),(cx-half,bottom-5),
                       (cx-half+2,top+dy+16)],fill=PINE)
        d.polygon([(cx-1,top+7),(cx-4,top+18),(cx-4,top+25),
                   (cx-2,top+22),(cx-2,top+16)],fill=RIDGE)
        for dy in (height//3,height//2):
            yy=top+dy
            d.line([(cx-radius//2,yy+6),(cx-3,yy+3),(cx-1,yy+4)],fill=RIDGE,width=2)
        d.line((cx-radius+4,base-27,cx-radius+4,base-17),fill=RIDGE)
    return trees, gate

def architecture(gate):
    rng=random.Random(104);im=layer();d=ImageDraw.Draw(im)
    # School playing fields: diamond, chain-link backstop, grass stripes and a low dugout.
    # Wide diamonds, set against one bank so the wire never vanishes.
    d.rectangle((832,86,1039,97),fill=PINE)
    for x in range(832,1040,8):
        d.line((x,86,x+7,93),fill=RIDGE)
        d.line((x,93,x+7,86),fill=RIDGE)
        d.line((x,94,x+3,97),fill=RIDGE)
        d.line((x+4,97,x+7,94),fill=RIDGE)
    # At the one tile row shared with the net, keep the mesh in silhouette.
    d.rectangle((880,80,895,87),fill=RIDGE)
    for x in range(832,1041,26):
        if x!=884:d.line((x,84,x,100),fill=INK)
    d.line((831,85,1041,85),fill=INK)
    d.line((832,98,1040,98),fill=INK)
    # Lower houses on the cross streets keep a second plane behind the shops.
    for x,y,w in [(438,84,36),(1198,79,52),(1334,83,41),(1798,80,47),
                  (3084,81,46),(3451,83,44),(3558,79,50)]:
        # A gabled porch and a grounded step distinguish the house from the lawn.
        left=(x+4)//8*8
        right=(x+w)//8*8-1
        sill=95
        d.rectangle((left,80,right,sill),fill=BRICK)
        d.line((left,81,right,81),fill=BARK)
        d.line((left,sill,right,sill),fill=BARK)
        d.polygon([(left-3,79),(left+7,y-10),(right-7,y-10),(right+3,79)],fill=INK)
        d.line((left+8,y-9,right-8,y-9),fill=PINE)
        door=right-9
        d.rectangle((door,84,door+5,sill),fill=BARK)
        d.point((door+4,90),fill=RIDGE)
        for pane in range(left+4,door-4,9):
            d.rectangle((pane,85,pane+4,90),fill=INK)
            d.line((pane+1,86,pane+3,86),fill=RIDGE)
            d.line((pane,91,pane+4,91),fill=BARK)
    campus=im;im=layer();d=ImageDraw.Draw(im)
    gate_x=WIDTH-gate.width-80
    # Step the low wall up in complete stone courses as the road reaches the gate.
    for x in range(6016,WIDTH):
        if gate_x<=x<gate_x+gate.width:continue
        top = 96 if x < 6080 else 88 if x < 6160 else 80
        offset = (x-gate_x) % 96
        stone = gate.crop((offset,78,offset+1,78+102-top))
        im.alpha_composite(stone,(x,top))
    # A recessed face, a lit shoulder and a projecting foot read at dusk.
    # Stagger little family groups behind the continuous ironwork.
    profiles = ((16, 6, 20), (52, 8, 26), (78, 6, 18),
                (129, 7, 23), (161, 6, 19), (207, 8, 24))
    def headstone(x, i):
        _, w, height = profiles[i]
        top = 80-height
        if i in (1, 4):
            # Stepped cap with clipped corners.
            d.rectangle((x-w,top+4,x+w,78), fill=INK)
            d.rectangle((x-w+2,top+2,x+w-2,top+4), fill=INK)
            d.rectangle((x-w+4,top,x+w-4,top+2), fill=INK)
            d.line((x-w+1,top+5,x+w-2,top+5),fill=STONE_LIGHT)
            d.line((x-w+3,top+3,x+w-3,top+3),fill=GRANITE)
            # Reflect the skyline along the one-pixel top lip where the
            # tallest caps meet the treetops in the tile row above.
            d.line((x-w+4,top+1,x+w-5,top+1),fill=RIDGE if top < 56 else STONE_LIGHT)
        else:
            d.rounded_rectangle((x-w,top,x+w,80),radius=w,fill=INK)
            d.arc((x-w+1,top+1,x+w-1,top+2*w-1),180,315,fill=STONE_LIGHT)
        d.rectangle((x-w+1,top+6,x+w-2,76),fill=GRANITE)
        d.line((x-w+1,top+6,x-w+1,76),fill=STONE_LIGHT)
        if height>=23:
            d.line((x-1,top+7,x-1,top+13),fill=STONE_LIGHT)
            d.line((x-3,top+9,x+1,top+9),fill=STONE_LIGHT)
            d.line((x-4,top+15,x+2,top+15),fill=INK)
        else:
            d.line((x-3,top+8,x+2,top+8),fill=INK)
            d.line((x-2,top+10,x+1,top+10),fill=INK)
        d.rectangle((x-w-2,76,x+w+2,79),fill=INK)
        d.line((x-w-1,76,x+w,76),fill=STONE_LIGHT)

    for row in range(6208, gate_x, 240):
        for i, (offset, w, _) in enumerate(profiles):
            x = row + offset
            if x+w+3 >= gate_x:
                break
            headstone(x, i)

    # The gate plate supplies only the arch and wall. The last six stones
    # share their profiles and foreground fence with the rest of the ride.
    for offset, i in ((23, 3), (63, 5), (86, 2), (110, 4), (143, 1), (319, 3)):
        headstone(gate_x + offset, i)
    for x in range(6210,WIDTH-12,8):
        if gate_x+175 <= x < gate_x+304:continue
        d.line((x,74,x,82),fill=INK)
        d.line((x-1,74,x,72,x+1,74),fill=INK)
        d.line((x,77,x+8,77),fill=INK)
    # Beyond the open leaves the gate path narrows towards two distant yews.
    cx = gate_x+239
    for dx, height in [(-19,18),(18,14)]:
        d.polygon([(cx+dx,87-height),(cx+dx+5,84),(cx+dx+4,87),
                   (cx+dx-4,87),(cx+dx-5,84)],fill=PINE)
    d.polygon([(cx-2,83),(cx+2,83),(cx+17,101),(cx-20,101)],fill=RIDGE)
    for y, half in [(86,2),(90,4),(96,9),(101,15)]:
        d.line((cx-half,y,cx+half,y),fill=PINE)
    im.alpha_composite(gate,(WIDTH-gate.width-80,2))
    return campus,im

def stone_edges(sky, crowns, trees, masonry):
    # A stone takes three of the four colors in an 8px cell. Carry the
    # surrounding tree or hill behind its edge instead of tinting the stone.
    backdrop = Image.alpha_composite(sky, crowns)
    backdrop.alpha_composite(trees)
    ink, ridge, pine, sunset, face, light = (
        ImageColor.getcolor(color, "RGBA")
        for color in (INK, RIDGE, PINE, SKY, GRANITE, STONE_LIGHT)
    )
    stone = {face, light}
    edge = layer()
    for x in range(6208, WIDTH, 8):
        fields = (ridge, pine, sunset) if STONE_SKY in ride_column(x) else (ridge, pine)
        for y in range(48, 80, 8):
            cell = [(i, j) for i in range(x, x+8) for j in range(y, y+8)]
            if not any(masonry.getpixel(pos) in stone for pos in cell):
                continue
            visible = [pos for pos in cell if not masonry.getpixel(pos)[3]
                       and backdrop.getpixel(pos) != ink]
            colors = [backdrop.getpixel(pos) for pos in visible]
            field = max(fields, key=colors.count)
            for pos, color in zip(visible, colors):
                if field != color:
                    edge.putpixel(pos, field)
    return edge


def pavement():
    im=layer();d=ImageDraw.Draw(im);rng=random.Random(211)
    for x in range(WIDTH):
        rise=rise_at(x)
        d.line((x,102-rise,x,135),fill=BRICK)
        d.line((x,102-rise,x,106-rise),fill=RIDGE)
        d.point((x,107-rise),fill=BARK)
        if 4056<=x<5928:
            d.line((x,108-rise,x,131-rise),fill=BRICK)
            if x%13==0:
                d.line((x,108-rise,x-3,130-rise),fill=BARK)
                d.line((x-1,108-rise,x-2,114-rise),fill=INK)
            if x%13==3:d.point((x,111-rise),fill=INK)
    for x in range(2,WIDTH-2,9):
        y=rng.randrange(110,131)-rise_at(x)
        if 4056<=x<5928:
            d.line((x,y,x+rng.randint(2,6),y),fill=BARK)
        elif rng.random()<.35:d.line((x,y,x+rng.choice([1,2]),y),fill=BARK)
    # The approach cones use one orange/cream palette; lay the same dark nails
    # and warm decking underneath all three, even at the ends of the rail.
    d.rectangle((4056,112,4087,127),fill=BRICK)
    for xx in (4060,4073,4086):
        d.line((xx,112,xx-2,127),fill=INK)
    return im

def hazards():
    im=layer()
    for x,kind,w in ROUTE:
        if kind in ('clear','bird'):continue
        obj=Image.new('RGBA',(w+12,35));d=ImageDraw.Draw(obj);l,r=5,w+4
        rng=random.Random(x)
        if kind=='gap':
            # The void follows torn board ends. Its middle is the true unrideable span.
            shape=[(l-2,15),(l+3,14),(l+6,10),(l+10,12),(l+13,5),
                   (r-4,6),(r-8,10),(r+1,8),(r-3,14),(r+3,15),
                   (r-3,19),(r-5,24),(r-12,22),(r-16,28),(l+4,26),
                   (l+7,22),(l,23),(l+3,19),(l-3,20)]
            d.polygon(shape,fill=INK)
            for a,b,yy in [(l-4,l+6,14),(l,l+10,10),(r-7,r+5,9),
                            (l-4,l+5,21),(r-12,r+1,22),(l+4,l+14,25)]:
                d.polygon([(a,yy),(b,yy-3),(b-3,yy),(a,yy+2)],fill=BARK)
                d.line((a,yy,b-1,yy-3),fill=BRICK)
            for i in range(max(2,w//9)):
                ox=rng.randrange(l+5,r-4);oy=rng.randrange(15,21)
                d.line((ox,oy,ox+3,oy-1),fill=BARK)
        elif kind=='cones':
            # Three feet cross the lane in depth within one jumpable 32-pixel span.
            for offset, base, width, height in ((0,20,8,6),(11,25,9,9),(21,31,11,11)):
                a = l+offset
                mid = a+width//2
                d.polygon([(a+1,base-2),(mid-1,base-height),(mid,base-height),
                           (a+width-2,base-2)],fill=ORANGE)
                stripe = base-height//2-1
                d.line((mid-1,stripe,mid+1,stripe),fill=LIGHT,width=2)
                d.rectangle((a,base-1,a+width-1,base),fill=INK)
        elif kind=='rubble':
            # Separate rounded stones: a broad exposed face, a darker shoulder,
            # and small loose chips at the feet. Vary the profile at each mark.
            for dx,h,ww in [(0,4,w//3),(w//4,10,w//2),(w*2//3,6,w//3)]:
                a=l+dx
                h=max(3,h+rng.randrange(-2,2))
                crown=a+max(2,ww//3)
                d.polygon([(a-1,21),(a,21-h//2),(crown,22-h),
                           (a+ww-2,22-h),(a+ww,20-h//3),(a+ww-1,22),(a+1,23)],fill=INK)
                d.polygon([(a,20),(a+1,21-h//2),(crown,22-h),
                           (a+ww-3,22-h),(crown+1,20)],fill=STONE_LIGHT)
                d.line((crown,22-h,crown+2,22-h),fill=STONE_LIGHT)
            # Keep the narrow crown in shadow in the cell shared with
            # the curb. Its four pavement inks are already in use.
            seam = 107 - rise_at(x)
            top = (seam // 8 + 1) * 8 - (98 - rise_at(x))
            cap = obj.crop((0, 0, obj.width, top))
            obj.paste(INK, (0, 0, obj.width, top), cap)
            d.point((l-2,22),fill=INK);d.line((r,23,r+2,22),fill=INK)
        else:
            for _ in range(2*w):
                a=rng.randint(l,r);yy=22+round(rng.uniform(-4,4)*sin(pi*(a-l)/w))
                d.line((a,yy,a+rng.randrange(1,3),yy),fill=rng.choice([BARK,INK,STONE_LIGHT]))
            # The deck's nail marks are almost as dark as individual
            # grains. Group a few into small, lit chips across the lane.
            if 4056 <= x < 5928:
                for off,dy in [(3,1),(7,-1),(11,2),(14,-3),(17,0),(22,-2),(25,1),(w-2,0)]:
                    xx,yy=l+off,22+dy
                    d.line((xx-1,yy,xx+1,yy),fill=INK)
                    d.line((xx,yy-1,xx+1,yy-1),fill=STONE_LIGHT)
        for col in range(obj.width):
            at=x+col-l
            im.alpha_composite(obj.crop((col,0,col+1,obj.height)),(at,98-rise_at(at)))
    return im

def save(layers):
    def chunk(kind,data):
        return struct.pack('<IH',len(data)+6,kind)+data
    chunks=[]
    for name,_ in layers:
        label=name.encode()
        chunks.append(chunk(0x2004,struct.pack('<6HB3xH',3,0,0,0,0,0,255,len(label))+label))
    for i,(_,image) in enumerate(layers):
        x,y,r,b=image.getbbox()
        cel=struct.pack('<HhhBH7xHH',i,x,y,255,2,r-x,b-y)
        chunks.append(chunk(0x2005,cel+zlib.compress(image.crop((x,y,r,b)).tobytes(),9)))
    frame=struct.pack('<I3H6x',16+sum(map(len,chunks)),0xf1fa,len(chunks),100)+b''.join(chunks)
    head=struct.pack('<I5HI',128+len(frame),0xa5e0,1,*SIZE,32,1)
    (ROOT/'art/After School.aseprite').write_bytes(head.ljust(128,b'\0')+frame)


def scene_layers():
    trees, warm, cool = props()
    crowns, gate = pines()
    campus, masonry = architecture(gate)
    sky = atmosphere()
    curb = layer()
    d = ImageDraw.Draw(curb)
    d.rectangle((0,132,WIDTH-1,135), fill=INK)
    d.line((0,132,WIDTH-1,132), fill=RIDGE)
    return [
        ("Clouds and distant ridge", sky),
        ("River valley", valley()),
        ("Riveted water tower and bridge", steelwork()),
        ("Cemetery canopies", crowns),
        ("School bus", school_bus()),
        ("Playing field and cross streets", campus),
        ("Sidewalk trees", trees),
        ("Ridge behind headstones", stone_edges(sky, crowns, trees, masonry)),
        ("Cemetery masonry and gate", masonry),
        ("School and brick shopfronts", warm),
        ("Street furniture and small shopfronts", cool),
        ("Skate deck and curb", pavement()),
        ("Rubble, gravel, cones and broken boards", hazards()),
        ("Unbroken near curb", curb),
    ]


if __name__ == "__main__":
    layers = scene_layers()
    finished = layer()
    for _, part in layers:
        finished.alpha_composite(part)
    # Reject the specific cell if it cannot encode the artist's exact colors.
    ride_cells(finished.convert("RGB"))
    save(layers)

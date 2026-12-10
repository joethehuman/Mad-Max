"""Repaint the skate panorama from its native studies and matching course geometry."""
from pathlib import Path
from math import sin, cos, pi
import struct
import sys
import random
import zlib
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from gameplay_inks import swatches
from lettering import GLYPHS
from prepare import ROUTE, rise_at

SIZE = (8384, 136)
WIDTH, HEIGHT = SIZE
STUDIES = ROOT / "art/ride"
SKY, LIGHT, HAZE, RIDGE = "#dfab83", "#f9cf9c", "#bd8974", "#939381"
PINE, SHADE, INK = "#56635d", "#45484a", "#30343a"
BARK, BRICK, ORANGE = "#765850", "#aa785f", "#df843e"

def layer():
    return Image.new("RGBA", SIZE)

def cluster(d, x, y, w, h, rng, color):
    # Asymmetric contour built from small connected leaf masses.
    points = []
    for n in range(22):
        ang = n * 2*pi / 22
        r = rng.uniform(.84, 1.08)
        points.append((round(x+w*r*cos(ang)), round(y+h*r*sin(ang))))
    d.polygon(points, fill=color)

def atmosphere():
    rng = random.Random(43)
    im = Image.new("RGBA", SIZE, SKY)
    d = ImageDraw.Draw(im)
    # Individual cloud banks have tapered edges and a broken sunlit top.
    x = -54
    while x < WIDTH:
        w = rng.randint(36, 112)
        y = rng.randint(9, 42)
        for _ in range(w//8):
            cx = x+rng.randrange(w)
            bulge = sin(pi*(cx-x)/w)
            r = rng.randint(4,12)
            cy = y-round(5*bulge)+rng.randrange(-2,3)
            cluster(d,cx,cy,r+3,1+int(4*bulge),rng,LIGHT)
        for _ in range(w//17):
            cx=x+rng.randrange(w)
            d.line((cx,y+3,cx+rng.randrange(4,13),y+3),fill=HAZE)
        x += w + rng.randint(25,110)
    # Broken, low bands of haze knit the far ridge into the warmer horizon.
    x=-30
    while x<WIDTH:
        w=rng.randrange(32,130);y=46+round(5*sin(x/260))+rng.randrange(-3,4)
        for k in range(0,w,3):
            yy=y+round(1.6*sin(k/15))
            d.line((x+k,yy,x+k+3,yy),fill=HAZE)
            if w*.2<k<w*.74 and (k//3)%8!=0:d.line((x+k,yy+1,x+k+3,yy+1),fill=HAZE)
        x+=w+rng.randrange(40,145)
    points=[(x,round(60+7*sin(x/113)+3*sin(x/37)+3*cos(x/61))) for x in range(-4,WIDTH+8,4)]
    d.polygon(points+[(WIDTH,HEIGHT),(0,HEIGHT)],fill=RIDGE)
    return im

def valley():
    rng=random.Random(85);im=layer();d=ImageDraw.Draw(im)
    yfun=lambda x: int(74+5*sin(x/87)+3*cos(x/26))
    d.polygon([(x,yfun(x)) for x in range(0,WIDTH+8,4)]+[(WIDTH,HEIGHT),(0,HEIGHT)],fill=PINE)
    for x in range(-6,WIDTH,7):
        y=yfun(x);r=rng.randrange(4,9)
        cluster(d,x,y,r,r*.76,rng,PINE)
        d.line((x-r+2,y-r//2,x-r+5,y-r//2-1),fill=RIDGE)
    # The creek is visible through the truss and from both approaching banks.
    d.polygon([(3630,102),(3850,87),(4200,81),(4780,85),(5360,82),(5810,85),
               (6080,92),(6250,104),(6250,135),(3630,135)],fill=RIDGE)
    for x in range(3790,6140,7):
        y=rng.randrange(88,104)
        d.line((x,y,x+rng.randint(2,14),y),fill=PINE if rng.randrange(5) else SKY)
    # Layer the valley into distant woodland, meadow banks and reflected water.
    for x in range(-16,WIDTH,11):
        h=rng.randrange(4,12); base=yfun(x)+h
        cluster(d,x,base-h,8,h,rng,PINE)
        for _ in range(9):
            xx=x+rng.randrange(-7,7); yy=base-h+rng.randrange(-h//2,4)
            d.line((xx,yy,xx+2,yy-1),fill=RIDGE)
    for x in range(WIDTH):
        horizon=int(89+4*sin(x/96)+2*sin(x/33))
        d.line((x,horizon,x,103),fill=RIDGE)
    for x in range(2,WIDTH,6):
        yy=rng.randrange(88,102)
        d.line((x,yy,x+rng.randrange(1,5),yy-1),fill=PINE)
    for x in range(3710,6160):
        factor=max(0,min(1,(x-3710)/320,(6160-x)/240))
        top=101-round(factor*(26+3*sin(x/110)))
        d.line((x,top,x,103),fill=RIDGE)
        if factor>.2:
            d.point((x,top),fill=SHADE)
    for x in range(3800,6070,5):
        cy=rng.randrange(82,103)
        if cy>102-min(1,(x-3710)/320,(6160-x)/240)*(26+3*sin(x/110)):
            d.line((x,cy,x+rng.randrange(2,13),cy),fill=rng.choice([PINE,PINE,SKY]))
    # A grassy schoolyard rises gently behind the parked bus. The visible
    # grass and its etched blades use colors shared with the bus palette.
    for x in range(0,768):
        taper=min(1,x/140,(768-x)/200)
        top=round(103-taper*(39+2*sin(x/53)+sin(x/11)))
        d.line((x,top,x,104),fill=RIDGE)
        if x%9==0 and top<96:
            y=rng.randint(top+1,100);d.line((x,y,x+2,y-1),fill=INK)
    # The far touchline and low fence are deliberately well behind the bus.
    for x in range(214,625):
        y=69+round(2*sin(x/75))
        d.point((x,y),fill=INK)
        if x%23==0:d.line((x,y-2,x,y+3),fill=INK)
    return im

def tree(d,x,ground,height,seed):
    rng=random.Random(seed);w=height*rng.uniform(.30,.47);crown=ground-height*.65
    # A branching trunk passes behind the separate crowns. The branch forks
    # remain visible through the gaps between the masses.
    d.polygon([(x-5,ground),(x-2,crown-1),(x+1,crown-5),(x+3,ground-4),(x+6,ground)],fill=INK)
    d.line((x-2,ground-2,x,crown+1),fill=BARK,width=2)
    crowns=[]
    for i in range(18):
        dx=w*(i/17*2-1)*rng.uniform(.83,1.05)
        cy=crown-height*(.30*(1-(dx/w)**2)+rng.uniform(-.08,.06))
        cx=x+dx
        bend=x+dx*rng.uniform(.3,.56)
        d.line([(x,ground-7),(x+(bend-x)*.42,crown+16),(bend,cy+14),(cx,cy)],fill=INK,width=2)
        d.line([(bend,cy+14),(cx-3,cy+6),(cx-7,cy+2)],fill=SHADE)
        crowns.append((cx,cy,rng.uniform(.31,.50)*w))
    # Draw the shaded canopy as a single mass before adding the lit leaf clusters.
    for cx,cy,r in crowns:
        cluster(d,cx,cy,r,r*.84,rng,SHADE)
    for cx,cy,r in sorted(crowns,key=lambda c:-c[1]):
        cluster(d,cx-1,cy-2,r*.91,r*.70,rng,PINE)
        for _ in range(round(r*4)):
            u,v=rng.uniform(-1,1),rng.uniform(-1,1)
            if u*u+v*v>1:continue
            xx=cx+u*r; yy=cy+v*r*.8
            ink=RIDGE if v<-.2 and rng.random()<.6 else rng.choice([PINE,SHADE,INK])
            d.line((xx,yy,xx+rng.choice([1,2,3]),yy-1),fill=ink)
    d.line((x-6,ground,x+6,ground),fill=SHADE)

def props():
    warm=layer();cool=layer()
    # Each fixture has its own space on the sidewalk. In particular, reserve
    # the full silhouette and crown widths when placing street lamps.
    def place(name,x,bottom):
        obj=Image.open(STUDIES/(name+".png")).convert("RGBA")
        if name=="School":
            # Return the brick clock wing around a real corner at the end of
            # the facade. Preserve its cast shadows and the front columns.
            wide=Image.new("RGBA",(obj.width+9,obj.height))
            wide.alpha_composite(obj);pen=ImageDraw.Draw(wide)
            end=obj.width-1
            pen.polygon([(end,2),(end+9,8),(end+9,obj.height-5),(end,obj.height-1)],fill=BARK)
            pen.line((end,2,end,obj.height-2),fill=INK)
            for yy in range(9,obj.height-4,5):
                pen.line((end+1,yy,end+8,yy+3),fill=BRICK)
            wide.paste(obj.crop((22,0,42,obj.height)),(0,0))
            obj=wide
        signs={"Records":[(38,12,"RECORDS")],"Arcade":[(41,19,"ARCADE")],
               "Radio shop":[(36,18,"RADIO")],"Theater":[(42,36,"THE HAWK")],
               "Hardware":[(30,20,"HARDWARE"),(87,20,"VARIETY")]}
        for center,top,text in signs.get(name,()):
            pen=ImageDraw.Draw(obj)
            left=center-(len(text)*6-1)//2
            for i,ch in enumerate(text):
                for row,bits in enumerate(bytes.fromhex(GLYPHS[ch])):
                    for col in range(5):
                        if bits & (16>>col):pen.point((left+i*6+col,top+row),fill=INK)
        # Register the entire surface in one material ramp. A tile crossing a
        # neighboring material may share an ink, but cannot borrow its hue.
        green=name in ("Shelter","Street lamp","Bench","Station wagon",
                       "Pharmacy","Bicycle shop","Bleachers","Basketball")
        material=[INK,PINE,RIDGE,SKY] if green else [INK,BARK,BRICK,SKY]
        colors=np.array([tuple(bytes.fromhex(c[1:])) for c in material])
        a=np.array(obj)
        match=((a[:,:,:3,None].transpose(0,1,3,2)-colors)**2) @ np.array([2,3,2])
        a[:,:,:3]=colors[match.argmin(2)]
        (cool if green else warm).alpha_composite(Image.fromarray(a),(x,bottom-obj.height))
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
    for n,x in enumerate([269,476,657,973,1284,1459,1840,1912,2247,2488,2857,
                          3205,3348,3528,3690,3935,4010,5970,6117,6240,6377,
                          6553,6649,6800,6925,7120,7268,7422,7536,7720,7906]):
        tree(d,x,101,51+(n*17)%37,831+n)
    return trees,warm,cool

def steelwork():
    im=layer();d=ImageDraw.Draw(im)
    cx=3811
    # Every pair of legs and every tank radius shares the same vertical axis.
    for side in (-1,1):
        for upper,lower in ((17,31),(10,18)):
            d.line([(cx+side*upper,32),(cx+side*lower,98)],fill=INK,width=2)
        d.rectangle((cx+side*31-3,97,cx+side*31+3,100),fill=INK)
    for top,bottom in ((49,64),(64,80),(80,95)):
        a=17+(top-32)*14//66
        b=17+(bottom-32)*14//66
        for side in (-1,1):
            d.line([(cx+side*a,top),(cx-side*b,bottom)],fill=INK)
        d.line((cx-b,bottom,cx+b,bottom),fill=INK)
    # The standpipe is visible between the four supports.
    d.rectangle((cx-2,36,cx+2,97),fill=INK)
    d.line((cx-1,36,cx-1,96),fill=RIDGE)
    # Curved bottom, a narrow gallery and a low weather cap, in strict bilateral pairs.
    for y,radius in enumerate([1,2,5,11,17,22,25,27,28]+[28]*18+[28,27,26,24,21,17,12,7,3],5):
        d.line((cx-radius,y,cx+radius,y),fill=INK)
        if radius>4:d.line((cx-radius+2,y,cx+radius-2,y),fill=RIDGE)
        if radius>11:
            d.point((cx-radius+3,y),fill=INK)
            d.point((cx+radius-3,y),fill=INK)
    # Continuous central face with a darker turned side and horizontal rivet seams.
    # The stipple follows the tank radius and its lower rolled seam.
    for y in range(15,31):
        for dx in (-25,-24,24,25):
            if (dx+y)%3==0:d.point((cx+dx,y),fill=INK)
    for dx in range(-23,24,5):
        d.point((cx+dx,16),fill=INK)
        d.point((cx+dx,29),fill=INK)
    for y in (13,31,34):
        d.line((cx-29,y,cx+29,y),fill=INK)
    for dx in range(-27,28,6):d.line((cx+dx,31,cx+dx,34),fill=INK)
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
    gate=Image.open(STUDIES/'Cemetery gate.png').convert('RGBA')
    pixels=np.asarray(gate).copy()
    # Keep the original ironwork and masonry in the foreground. Separate the
    # canopy with its actual alpha contour, including the sky holes between limbs.
    yy,xx=np.indices(pixels.shape[:2])
    inside = (yy < 72) & ((xx<177)|(xx>301))
    # These are the two canopy inks in the original registered gate painting.
    # The oaks between the left cypresses are rebuilt from the same foliage
    # study as the road. Keep original iron crosses and tombstones below.
    pixels[(xx>72)&(xx<145)&(yy<54),3]=0
    pixels[(xx>291)&(xx<306)&(yy<47),3]=0
    canopy=inside & (pixels[:,:,3]!=0) & (pixels[:,:,0]<=77)
    leaves=Image.new('RGBA',SIZE)
    a=np.zeros_like(pixels)
    a[:,:,:3]=np.where((pixels[:,:,0]>50)[:,:,None],[147,147,129],[48,52,58])
    a[:,:,3]=np.uint8(canopy)*255
    leaves.alpha_composite(Image.fromarray(a),(WIDTH-gate.width-80,2))
    pixels[canopy,3]=0
    return leaves, Image.fromarray(pixels)

def architecture(gate):
    rng=random.Random(104);im=layer();d=ImageDraw.Draw(im)
    # School playing fields: diamond, chain-link backstop, grass stripes and a low dugout.
    for x in range(582,1413):
        y=90+round(3*sin((x-582)/194))
        d.line((x,y,x,101),fill=PINE)
    d.polygon([(879,96),(936,86),(1008,91),(948,102)],fill=BRICK)
    d.line([(889,96),(938,88),(994,91)],fill=SKY)
    for x in range(833,1041,6):
        d.line((x,86,min(1040,x+14),99),fill=RIDGE)
        d.line((x,99,min(1040,x+14),86),fill=RIDGE)
    for x in range(832,1041,26):d.line((x,84,x,100),fill=SHADE)
    d.line((831,85,1041,85),fill=SHADE)
    # Lower houses on the cross streets keep a second plane behind the shops.
    for x,y,w in [(438,84,36),(1198,79,52),(1334,83,41),(1798,80,47),
                  (3084,81,46),(3451,83,44),(3558,79,50)]:
        d.rectangle((x,y,x+w,98),fill=RIDGE)
        d.polygon([(x-3,y+1),(x+12,y-10),(x+w-9,y-10),(x+w+3,y+1)],fill=SHADE)
        d.line((x+12,y-10,x+w-9,y-10),fill=BRICK)
        for i in range(x+6,x+w-3,12):
            d.rectangle((i,y+4,i+4,y+9),fill=PINE)
            d.line((i-1,y+10,i+5,y+10),fill=SKY)
    campus=im;im=layer();d=ImageDraw.Draw(im)
    # Low stone courses lead into the original wrought-iron cemetery gate.
    gate_x=WIDTH-gate.width-80
    # Converge on the original stone wall; leave its gate opening clear.
    # Continue the authored gate wall around the grounds. Its uneven courses
    # and coping stones stay in register with the last section at the gate.
    for x in range(6016,WIDTH):
        if gate_x<=x<gate_x+gate.width:continue
        h=min(23,1+(x-6016)//10)
        offset=(x-gate_x)%96
        material=gate.crop((offset,77,offset+1,100))
        im.alpha_composite(material.resize((1,h),Image.Resampling.NEAREST),(x,102-h))
    for x in range(6210,WIDTH-12,8):
        if gate_x-4<=x<gate_x+gate.width:continue
        d.line((x,74,x,82),fill=INK)
        d.line((x-1,74,x,72,x+1,74),fill=SHADE)
        d.line((x,77,x+8,77),fill=SHADE)
    for x in range(6216,WIDTH-65,53):
        if gate_x-5<=x<gate_x+gate.width:continue
        y=rng.randrange(59,72);w=rng.randrange(3,6)
        d.rounded_rectangle((x-w,y,x+w,81),radius=w,fill=SHADE)
        d.line((x-w+1,y+4,x-w+1,78),fill=RIDGE)
        d.line((x-2,y+6,x+2,y+6),fill=PINE)
    im.alpha_composite(gate,(WIDTH-gate.width-80,2))
    return campus,im

def pavement():
    im=layer();d=ImageDraw.Draw(im);rng=random.Random(211)
    for x in range(WIDTH):
        rise=rise_at(x)
        d.line((x,102-rise,x,135),fill=BRICK)
        d.line((x,103-rise,x,106-rise),fill=RIDGE)
        d.point((x,107-rise),fill=BARK)
        if 4056<=x<5928:
            d.line((x,108-rise,x,131-rise),fill=BRICK)
            if x%13==0:
                d.line((x,108-rise,x-3,130-rise),fill=BARK)
                d.line((x-1,108-rise,x-2,114-rise),fill=INK)
            if x%13==3:d.point((x,111-rise),fill=INK)
        else:
            if x%57==0:d.line((x,105-rise,x+2,106-rise),fill=SHADE)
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
    # A continuous, straight near curb leaves the actual skate line clear.
    d.rectangle((0,132,WIDTH-1,135),fill=SHADE)
    d.line((0,132,WIDTH-1,132),fill=RIDGE)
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
                d.line((a,yy,b-1,yy-3),fill=SKY)
            for i in range(max(2,w//9)):
                ox=rng.randrange(l+5,r-4);oy=rng.randrange(15,21)
                d.line((ox,oy,ox+3,oy-1),fill=PINE)
        elif kind=='cones':
            for off in (0,11,22):
                a=l+off
                d.polygon([(a,24),(a+4,14),(a+5,14),(a+9,24)],fill=ORANGE)
                d.rectangle((a+3,19,a+6,20),fill=LIGHT)
                d.line((a,25,a+9,25),fill=INK,width=2)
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
                           (a+ww-3,22-h),(crown+1,20)],fill=RIDGE)
                d.line((crown,22-h,crown+2,22-h),fill=SKY)
            d.point((l-2,22),fill=INK);d.line((r,23,r+2,22),fill=SHADE)
        else:
            for _ in range(2*w):
                a=rng.randint(l,r);yy=22+round(rng.uniform(-4,4)*sin(pi*(a-l)/w))
                d.line((a,yy,a+rng.randrange(1,3),yy),fill=rng.choice([BARK,SHADE,RIDGE]))
        for col in range(obj.width):
            at=x+col-l
            im.alpha_composite(obj.crop((col,0,col+1,obj.height)),(at,98-rise_at(at)))
    return im

def fit_layers(layers):
    # Preserve every uncovered pixel during palette selection. At a silhouette
    # edge, only rows containing ALL exposed background colors are candidates.
    rows=np.asarray(swatches('ride'),dtype=np.int32)
    def cells(a):
        return a.reshape(17,8,WIDTH//8,8,-1).transpose(0,2,1,3,4).reshape(-1,64,a.shape[-1])
    def canvas(a):
        return a.reshape(17,WIDTH//8,8,8,3).transpose(0,2,1,3,4).reshape(136,WIDTH,3)
    prev=np.zeros((17*(WIDTH//8),64,3),dtype=np.uint8)
    result=[]
    materials={"Sidewalk trees":[INK,RIDGE,PINE,SHADE],
               "School and brick shopfronts":[INK,BARK,BRICK,SKY],
               "Painted metal and green shopfronts":[INK,PINE,RIDGE,SKY]}
    for name,im,allowed,exact in layers:
        options=rows[allowed]
        permitted=materials.get(name)
        if permitted:
            pigment=np.asarray([tuple(bytes.fromhex(c[1:])) for c in permitted])
            valid=(options[:,:,None,:]==pigment[None,None,:,:]).all(axis=3).any(axis=2)
        a=cells(np.asarray(im))
        for start in range(0,len(a),128):
            before=prev[start:start+128];src=a[start:start+128];mask=src[:,:,3]>127
            target=np.where(mask[:,:,None],src[:,:,:3],before)
            dist=(((target[:,None,:,None,:]-options[None,:,None,:,:])**2)*[2,3,2]).sum(4)
            if permitted:
                dist=np.where(mask[:,None,:,None] & ~valid[None,:,None,:],2**36,dist)
            near=dist.argmin(3);err=dist.min(3)
            cost=err.sum(2)
            cost[np.any((err!=0)&~mask[:,None,:],axis=2)]=2**60
            owner=cost.argmin(1)
            assert np.all(cost[np.arange(len(owner)),owner]<2**60)
            before[:]=options[owner[:,None],near[np.arange(len(owner)),owner]]
            if exact:
                if not np.array_equal(before[mask],src[:,:,:3][mask]):
                    raise ValueError(f"{name}: protected material changed in tile batch {start}")
        img=Image.fromarray(canvas(prev).copy()).convert('RGBA')
        img.putalpha(im.getchannel('A'))
        result.append((name,img))
    # The bottom four rows cross every tile column, including the timber span.
    # Match those pixels exactly, retaining the shape of plank ends above them.
    curb=Image.new("RGBA",SIZE)
    finished=Image.new("RGBA",SIZE)
    for _,part in result:finished.alpha_composite(part)
    strip=np.array(finished.crop((0,128,WIDTH,136)).convert("RGB"),dtype=int)
    ramp=rows[4]
    nearest=((strip[:,:,None,:]-ramp)**2).sum(3).argmin(2)
    strip=ramp[nearest].astype("uint8")
    strip[4]=ramp[2];strip[5:]=ramp[3]
    curb.paste(Image.fromarray(strip),(0,128))
    result.append(("Unbroken near curb",curb))
    return result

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


if __name__=="__main__":
    trees,warm,cool=props()
    crowns,gate=pines()
    campus,masonry=architecture(gate)
    outside=[0,1,2,3]
    all_rows=list(range(8))
    save(fit_layers([
        ("Clouds and distant ridge",atmosphere(),outside,False),
        ("River valley",valley(),outside,False),
        ("Riveted water tower and bridge",steelwork(),outside,True),
        ("Cemetery canopies",crowns,outside,True),
        ("School bus",school_bus(),[0,1,2,3,7],True),
        ("Playing field and cross streets",campus,all_rows,False),
        ("Sidewalk trees",trees,all_rows,False),
        ("Cemetery masonry and gate",masonry,all_rows,False),
        ("School and brick shopfronts",warm,all_rows,False),
        ("Painted metal and green shopfronts",cool,all_rows,False),
        ("Skate deck and curb",pavement(),all_rows,False),
        ("Rubble, gravel, cones and broken boards",hazards(),all_rows,False)]))

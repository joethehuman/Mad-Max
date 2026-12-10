"""Draw the clock drawer, telescope landscape and rock board directly on Game Boy pixels."""
import sys
from pathlib import Path
from math import pi, sin, cos
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
from lettering import lettering, centered
from creel_rose import rose

out = root / "build/gen"
out.mkdir(parents=True, exist_ok=True)
# Pixel values are shade numbers. Every eight-pixel square has a separate CGB palette.
palettes = [
    ("211926", "5e3740", "a16655", "e5ad7a"),  # turned walnut
    ("29212b", "78514b", "c7965c", "ffe3a1"),  # antique brass
    ("24232e", "4a5962", "85a4a8", "e2ebce"),  # steel & moon
    ("1b1d30", "454152", "84617a", "dba298"),  # velvet
    ("1d2433", "3c445a", "738691", "bdd7bf"),  # cave limestone
    ("1d2433", "78604e", "738691", "ffe19c"),  # loose stones
    ("1d2433", "405e6b", "738691", "fcf5b4"),  # player / shaft rim
    ("171b2c", "46445c", "8c8190", "fff2d1"),  # UI text
]
scope_palettes = [
    ("161923","302937","78544d","c9a16d"), ("1e2939","574449","a78061","eed49b"),
    ("202738","3d465a","738396","d5c9bc"), ("1e2939","425967","789998","c6d8c3"),
    ("202738","3d465a","738396","d5c9bc"), ("152333","514b54","948077","f0d4a6"),
    ("1e2939","425967","789998","c6d8c3"), palettes[7],
]
def rgb555(code):
    r,g,b = bytes.fromhex(code)
    return r//8 + (g//8)*32 + (b//8)*1024
def pat(image):
    p=image.tobytes()
    return bytes(sum(((p[y*8+x] >> n)&1)<<(7-x) for x in range(8)) for y in range(8) for n in (0,1))
def arr(name, seq, t="uint8_t"):
    seq=list(seq)
    return f"static const {t} {name}[{len(seq)}] = {{\n" + "".join("    "+",".join(map(str,seq[n:n+24]))+",\n" for n in range(0,len(seq),24)) + "};\n"
class Atlas:
    def __init__(self):
        self.ids={};self.tiles=[];self.output=[]
    def frame(self, img, ink):
        ids=[];attrs=[]
        for y in range(0,img.height,8):
            for x in range(0,img.width,8):
                data=pat(img.crop((x,y,x+8,y+8)))
                if data not in self.ids:
                    self.ids[data]=len(self.tiles);self.tiles.append(data)
                index=self.ids[data]
                ids.append(index%256)
                attrs.append(ink(x,y) | (8 if index>=256 else 0))
        return ids,attrs
    def item(self,name,img,ink):
        data,attrs=self.frame(img,ink);self.output.extend((arr(name+"_map",data),arr(name+"_attr",attrs)))
    def finish(self,filename):
        assert len(self.tiles) <= 464, (filename,len(self.tiles))
        tiles=b"".join(self.tiles)
        (out/filename).write_text(f"#define BOARD_TILE_COUNT {len(self.tiles)}\n"+arr("board_patterns",tiles)+"".join(self.output))
        print(filename,len(self.tiles),"tiles")
def panel():
    img=Image.new("L",(160,120)); d=ImageDraw.Draw(img)
    d.rectangle((0,0,159,119), fill=1)
    # Sliding faces, inset brass rails and two chased end pieces.
    for x in [0,4,8,151,155,159]:
        d.line((x,0,x,119),fill=2 if x in (4,155) else 0)
    for y in (2,13,16,65,68,113,116):
        d.line((4,y,155,y),fill=2 if y%2 else 0)
    for x in [5,154]:
        for y in (8,61,108):
            d.ellipse((x-2,y-2,x+2,y+2),fill=0);d.line((x-1,y-1,x+1,y-1),fill=3)
    return img,d
def symbol(d,x,y,s,ink=3):
    if s==0:
        d.polygon([(x+3,y+5),(x+8,y+1),(x+10,y+1),(x+10,y+12),
                   (x+13,y+12),(x+13,y+14),(x+3,y+14),(x+3,y+12),
                   (x+7,y+12),(x+7,y+5),(x+4,y+7)], fill=ink)
    elif s==1:
        # Four bent legs on either side of the narrow waist.
        legs = [((6,5),(4,4),(3,1)), ((6,7),(2,5),(1,3)),
                ((6,8),(2,8),(0,11)), ((6,10),(4,12),(3,14))]
        for leg in legs:
            for mirror in (False,True):
                d.line([(x+(15-px if mirror else px),y+py) for px,py in leg],fill=ink)
        d.ellipse((x+6,y+3,x+9,y+7),fill=ink)
        d.ellipse((x+5,y+7,x+10,y+12),fill=ink)
    elif s==2:
        d.ellipse((x+1,y+1,x+14,y+14),outline=ink,width=2)
        d.line([(x+7,y+4),(x+7,y+8),(x+10,y+10)],fill=ink)
        d.point((x+8,y+8),fill=ink)
    else:
        rose(d,x+3,y+1,ink,ink)
atlas=Atlas()
clock,d=panel()
centered(d,"HENRY'S CLOCK",4,3)
d.rectangle((4,18,155,64),fill=2,outline=0)
for x in (61,97): d.line((x,18,x,64),fill=1)
lettering(d,"TRIES",17,20,0);lettering(d,"EXACT",66,20,0);lettering(d,"ELSEWHERE",100,20,0)
for idx,(seq,n) in enumerate([((0,1,2),3),((1,2,3),2)]):
    y=31+idx*16
    for j,s in enumerate(seq):symbol(d,8+j*17,y,s,0)
    lettering(d,"0",78,y+3,0);lettering(d,str(n),127,y+3,0)
for x in [30,70,110]:
    d.rounded_rectangle((x-2,75,x+20,99),3,fill=2,outline=0)
    d.rectangle((x,78,x+17,96),fill=0)
    d.line((x,97,x+17,97),fill=3)
d.line((60,112,99,112),fill=0);d.line((64,113,95,113),fill=3)
def clock_ink(x,y):
    if 16<=y<64:return 1
    if 72<=y<=104:return 1
    return 0
atlas.item("clock_lid",clock,clock_ink)
for name,s in zip(("one","spider","clock_face","rose"),range(4)):
    im=Image.new("L",(16,16));symbol(ImageDraw.Draw(im),0,0,s);atlas.item(name,im,lambda x,y:1)
for name,selected in [('caret_on',True),('caret_off',False)]:
    im=Image.new('L',(8,8),1);dl=ImageDraw.Draw(im)
    if selected:dl.polygon([(0,6),(3,2),(6,6)],3)
    atlas.item(name,im,lambda x,y:1)
won,d=panel()
centered(d,"THE DRAWER OPENS",4,3)
d.rectangle((9,18,150,66),fill=0,outline=2)
for x in (23,62,106):
    d.line((x,19,x+10,55),fill=1)
d.polygon([(15,54),(142,54),(153,91),(6,91)],fill=2,outline=3)
d.polygon([(20,57),(138,57),(144,84),(13,84)],fill=0,outline=1)
# Nested brass telescope, the wider objective at right.
d.polygon([(36,76),(101,57),(105,68),(39,84)],fill=2,outline=1)
for x,y in [(37,73),(56,68),(77,62),(98,55)]:
    d.line((x,y,x+3,y+10),fill=3,width=3);d.line((x+3,y,x+6,y+9),fill=1,width=2)
d.ellipse((99,53,109,68),fill=2,outline=3);d.ellipse((103,55,108,65),fill=0)
d.rectangle((7,91,152,112),fill=1,outline=0);d.line((10,93,149,93),fill=3)
d.rounded_rectangle((61,97,98,104),3,fill=0,outline=2)
atlas.item("open_drawer",won,lambda x,y:1 if 48<=y<=88 else 0)

# A single cell-sized token signals the player's position in the top-view diagram.
def rock_cell(name):
    im=Image.new('L',(16,16));p=ImageDraw.Draw(im)
    if name.startswith('wall'):
        variant=int(name[-1]);p.rectangle((0,0,15,15),fill=0)
        p.polygon([(0,1+variant),(7,1),(12,3),(8,8),(1,7)],fill=1)
        p.line([(0,2+variant),(6,1),(10,3)],fill=2)
        p.polygon([(9,8),(15,4),(15,12),(13,14),(6,15)],fill=1)
    else:
        p.rectangle((0,0,15,15),fill=2);p.line((0,15,15,15),fill=1)
    if name=="boulder":
        pts=[(1,6),(4,2),(10,1),(14,5),(15,11),(11,14),(4,14),(1,11)]
        p.polygon(pts,fill=1,outline=0);p.polygon([(3,7),(6,3),(10,3),(12,6),(8,9)],fill=3)
        p.line([(3,10),(6,12),(10,12),(13,9)],fill=0)
    if name in ("cap","hole"):
        p.ellipse((0,0,15,15),fill=3,outline=0);p.ellipse((2,2,13,13),fill=0,outline=1)
        p.line((4,5,4,12),fill=2);p.line((9,5,9,10),fill=2);p.line((4,6,9,6),fill=2);p.line((4,9,9,9),fill=2)
        if name=="cap":
            p.polygon([(0,7),(3,3),(13,3),(15,6),(14,12),(2,13),(0,11)],fill=1,outline=0)
            p.line([(2,7),(4,5),(12,5)],fill=3);p.line([(4,10),(13,9)],fill=2)
    if name=="player":
        # A map pin with an open center and a single continuous outline.
        p.polygon([(2,3),(5,0),(10,0),(13,3),(13,7),(8,14),(7,14),(2,7)],fill=0)
        p.polygon([(4,4),(6,2),(9,2),(11,4),(11,7),(8,11),(7,11),(4,7)],fill=3)
        p.rectangle((6,4,9,7),fill=0)
    return im
for name,palette in [('wall0',4),('wall1',4),('floor',4),('boulder',5),('cap',6),('hole',6),('player',6)]:
    atlas.item("rock_"+name,rock_cell(name),lambda x,y:palette)
atlas.output.append(arr("board_colors",[rgb555(c) for row in palettes for c in row],"uint16_t"))
atlas.finish("holly_drawer_art.h")

# Each zoom keeps all pan positions resident. Only the map inside the scope moves.
# The sighting cap is drawn on the object plane, fixed in screen space.
def scope_view(zoom,pan,obscured=False,closeup=False):
    w,h=160,120
    plate=Image.new("L",(w,h),0);d=ImageDraw.Draw(plate)
    d.rectangle((0,0,159,119),outline=1,width=2)
    for r,ink in [(64,1),(61,2),(59,0),(58,3),(56,1)]:
        d.ellipse((80-r,59-r,80+r,59+r),fill=ink)
    view=Image.new("L",(w,h),3);p=ImageDraw.Draw(view)
    # Large coherent shapes survive even on the smallest zoom stop.
    shift=(pan-6)*4
    cx,cy=74+shift,48
    def point(x,y):return (cx+x*zoom,cy+y*zoom)
    def land(points,col):
        p.polygon([point(x,y) for x,y in points]+[(255,143),(-98,143)],fill=col)
    land([(-130,23),(-58,6),(-38,10),(-18,-2),(-11,4),(0,2),(20,3),(35,0),(48,6),(78,-3),(110,3)],2)
    land([(-130,25),(-28,12),(-16,9),(-9,1),(-5,-5),(0,0),(5,-5),(10,5),(18,9),(27,10),(46,3),(120,14)],1)
    # One lighter face stops below the notch so both peaks keep their dark contour.
    p.polygon([point(-5,-4),point(-7,3),point(-11,6)],fill=2)
    # Narrow stone needle and its footing sit down and right of the fork.
    p.polygon([point(8,18),point(10,15),point(12,8),point(13,10),point(13,14),point(16,18)],fill=0)
    p.polygon([point(12,10),point(12,15),point(10,17)],fill=3)
    land([(-120,37),(-26,21),(-18,14),(-11,15),(-7,20),(3,25),(9,19),(22,14),(30,19),(120,24)],2)
    # White shelf and cave. At middle zoom it sits in the third port.
    p.polygon([point(-22,18),point(-19,14),point(-13,13),point(-9,15),point(-12,17)],fill=3)
    p.polygon([point(-19,18),point(-17,15),point(-15,15),point(-14,18)],fill=0)
    if closeup:
        # A final optical closeup preserves the white overhang above the black door.
        p.rectangle((0,0,159,119), fill=3)
        p.polygon([(-5,57),(23,32),(43,40),(54,24),(64,31),(80,20),(103,35),(130,22),(170,42),(170,119),(-5,119)], fill=2)
        p.polygon([(-6,110),(19,72),(37,65),(46,55),(65,47),(100,44),(119,49),(141,70),(167,63),(167,119),(-6,119)],fill=1)
        p.polygon([(34,67),(51,51),(80,41),(105,43),(122,50),(116,55),(84,53),(65,57),(49,66)],fill=3)
        p.polygon([(56,83),(59,68),(66,57),(76,53),(90,55),(97,65),(99,83)],fill=0)
        p.line([(61,69),(67,59),(77,54),(91,56)],fill=2,width=2)
        p.polygon([(10,108),(22,89),(54,80),(79,78),(96,79),(115,73),(139,70),(150,85),(160,110)],fill=2)
        p.line([(37,103),(54,90),(67,85),(78,81)],fill=3)
    if obscured:
        p.line([(28,118),(92,52),(139,-5)],fill=0,width=10)
        for x,y in [(60,82),(79,65),(100,40)]:
            p.line([(x,y),(x-22,y-17),(x-27,y-39)],fill=0,width=5)
            p.line([(x+4,y-4),(x+33,y+2),(x+45,y-5)],fill=0,width=4)
    mask=Image.new("1",(w,h));ImageDraw.Draw(mask).ellipse((25,4,135,114),fill=1)
    plate.paste(view,(0,0),mask)
    for x in (7,152):
        for y in (9,109):
            d.ellipse((x-3,y-3,x+3,y+3),fill=2,outline=1);d.line((x-1,y+1,x+1,y-1),fill=0)
    def ink(x,y):
        r=(x+4-80)**2+(y+4-59)**2
        return 1 if r>65**2 else 3
    return plate,ink
for zoom in range(1,4):
    atlas=Atlas();maps=[];attrs=[]
    for pan in range(13):
        m,a=atlas.frame(*scope_view(zoom,pan));maps.extend(m);attrs.extend(a)
    if zoom==1:
        m,a=atlas.frame(*scope_view(1,6,True));maps.extend(m);attrs.extend(a)
    if zoom==2:
        m,a=atlas.frame(*scope_view(2,6,closeup=True));maps.extend(m);attrs.extend(a)
    atlas.output.extend((arr("scope_maps",maps),arr("scope_attrs",attrs)))
    atlas.finish(f"holly_zoom_{zoom}.h")

def reticle(size,radius,needle=False):
    im=Image.new('L',(size,size));q=ImageDraw.Draw(im);m=size//2
    q.ellipse((m-radius,m-radius,m+radius-1,m+radius-1),outline=1,width=2)
    q.ellipse((m-radius+1,m-radius+1,m+radius-2,m+radius-2),outline=3)
    if needle:q.line((m-1,m-radius,m+1,m-radius),fill=2)
    return im
sprites=[];parts=[]
for name,size,rad in [('fork',32,13),('needle',16,8),('port',16,6)]:
    im=reticle(size,rad,name=='needle');cells=[]
    for y in range(0,size,8):
        for x in range(0,size,8):
            b=pat(im.crop((x,y,x+8,y+8)))
            if any(b):
                cells.extend((x,y,len(sprites)));sprites.append(b)
    parts.append(f"#define {name.upper()}_PARTS {len(cells)//3}\n"+arr(name+"_parts",cells))
(out/"holly_reticle.h").write_text(arr("sight_patterns",b"".join(sprites))+"".join(parts)+arr("scope_colors",[rgb555(c) for row in scope_palettes for c in row],"uint16_t"))

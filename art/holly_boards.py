"""Draw the clock drawer, telescope landscape and rock board directly on Game Boy pixels."""
import sys
from pathlib import Path
from math import pi, sin, cos
from PIL import Image, ImageDraw
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
from lettering import lettering, centered
from creel_rose import rose
from export_ase import frames
from functools import lru_cache
@lru_cache(None)
def details(asset):
    source=root/'art/vecna/journey'/(asset+'.aseprite')
    return [im.getchannel('R').point(lambda v:v//85) for im,_ in frames(source)]


out = root / "build/gen"
out.mkdir(parents=True, exist_ok=True)
# Pixel values are shade numbers. Every eight-pixel square has a separate CGB palette.
palettes = [
    ("211926", "5e3740", "a16655", "e5ad7a"),  # turned walnut
    ("29212b", "78514b", "c7965c", "ffe3a1"),  # antique brass
    ("24232e", "4a5962", "85a4a8", "e2ebce"),  # steel & moon
    ("1b1d30", "454152", "84617a", "dba298"),  # velvet
    ("201e2b", "574b50", "928178", "edc99d"),  # cave limestone
    ("1d2433", "78604e", "738691", "ffe19c"),  # loose stones
    ("1d2433", "405e6b", "738691", "fcf5b4"),  # player / shaft rim
    ("171b2c", "46445c", "8c8190", "fff2d1"),  # UI text
]
scope_palettes = [
    ("161923","302937","78544d","c9a16d"), ("262330","655148","ab875c","eac399"),
    ("262330","ab875c","544656","eac399"), ("262330","544656","947979","eac399"),
    ("202738","3d465a","738396","d5c9bc"), ("152333","514b54","948077","f0d4a6"),
    ("262330","544656","947979","eac399"), palettes[7],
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
clock=details('Clock mechanism')[0].copy();d=ImageDraw.Draw(clock)
d.rectangle((34,1,126,12),fill=1,outline=0)
centered(d,"HENRY'S CLOCK",4,3)
# The third line is a permanent record of the player's last submission.
# It lines up exactly with the two engraved clues above, including the totals.
d.rectangle((4,16,155,80),fill=2,outline=0)
d.rectangle((5,64,154,79),fill=0)
for x in (81,114): d.line((x,17,x,79),fill=1)
lettering(d,"TRIES",41,22,0)
lettering(d,"IN",93,17,0)
lettering(d,"PLACE",83,25,0)
lettering(d,"OUT OF",119,17,0)
lettering(d,"PLACE",120,25,0)
for idx,(seq,n) in enumerate([((0,1,2),3),((1,2,3),2)]):
    y=32+idx*16
    for j,s in enumerate(seq):symbol(d,32+j*16,y,s,0)
    lettering(d,str(idx+1)+".",14,y+4,0)
    lettering(d,"0",94,y+4,0);lettering(d,str(n),134,y+4,0)
lettering(d,"LAST",7,68,3)
for x in (38,54,70,94,134):lettering(d,"-",x,68,2)
# Round the lower rail and keep its highlights clear of the moving hands.
d.rectangle((5,81,154,119),fill=0)
d.rounded_rectangle((6,82,153,118),4,fill=1,outline=2)
for x in (12,147):
    d.ellipse((x-2,97,x+2,101),fill=2,outline=0)
    d.line((x-1,100,x+1,98),fill=3)
for x in [30,70,110]:
    d.rounded_rectangle((x-2,83,x+20,108),3,fill=2,outline=0)
    d.rectangle((x,86,x+17,104),fill=0)
    d.line((x,105,x+17,105),fill=3)
def clock_ink(x,y):
    return 1 if 16<=y else 0
atlas.item("clock_lid",clock,clock_ink)
for name,s in zip(("one","spider","clock_face","rose"),range(4)):
    im=Image.new("L",(16,16));symbol(ImageDraw.Draw(im),0,0,s);atlas.item(name,im,lambda x,y:1)
for n in range(4):
    im=Image.new("L",(16,16))
    lettering(ImageDraw.Draw(im),str(n),6,4,3)
    atlas.item("total_"+str(n),im,lambda x,y:1)
for name,selected in [('caret_on',True),('caret_off',False)]:
    im=Image.new('L',(8,8),1);dl=ImageDraw.Draw(im)
    dl.line((0,6,7,6),fill=2);dl.line((0,7,7,7),fill=0)
    if selected:dl.polygon([(0,5),(3,1),(6,5)],3)
    atlas.item(name,im,lambda x,y:1)
won=details('Clock mechanism')[1].copy();d=ImageDraw.Draw(won)
d.rectangle((15,1,144,13),fill=0,outline=2)
centered(d,"THE DRAWER OPENS",4,3)
atlas.item("open_drawer",won,lambda x,y:1 if 48<=y<=88 else 0)

atlas.output.append(arr("board_colors",[rgb555(c) for row in palettes for c in row],"uint16_t"))
atlas.finish("holly_drawer_art.h")
# The static floor is entirely background. Max and the six loose stones
# slide above it on the object plane. Never redraw the plate during a push.
from gameplay_inks import exact_cells
from shaft_layout import WIDTH, CELLS, START, SHAFT, ROCKS, FLOOR, TERRAIN, PIECES

def inks(rows):
    return [[tuple(bytes.fromhex(c)) for c in row.split()] for row in rows]

def stone_colors(rows):
    return [rgb555(c) for row in rows for c in row.split()]

atlas=Atlas()
journey=root/"art/vecna/journey"
floor=next(frames(journey/"Shaft floor.aseprite"))[0]
assert floor.size==(160,120) and len(CELLS)==70 and WIDTH==10
ids=[];attrs=[]
for data,ink in exact_cells(floor,inks(TERRAIN),"Shaft floor"):
    if data not in atlas.ids:
        atlas.ids[data]=len(atlas.tiles)
        atlas.tiles.append(data)
    index=atlas.ids[data]
    ids.append(index & 255)
    attrs.append(ink | (8 if index>=256 else 0))
atlas.output.extend((arr("floor_map",ids),arr("floor_attr",attrs)))
parts=[]
for i,(im,_) in enumerate(frames(journey/"Shaft pieces.aseprite")):
    assert im.size==(16,16) and (i<8 or (im.getbbox()[2]<=8 and im.getbbox()[3]<=8))
    # The first eight frames occupy four consecutive tiles. The rest are
    # the two faces, dust, the reflection, and the impact star.
    cells=exact_cells(im,inks(PIECES),"Shaft pieces")
    expected=([0,0,1,1] if i<2 else [2,2,3,3]) if i<8 else [[4],[4],[5],[6],[7]][i-8]
    for (data,ink),owner in zip(cells,expected):
        assert ink==owner,(i,ink,owner)
        parts.append(data)
assert len(parts)==37
atlas.output.extend((arr("board_colors",stone_colors(TERRAIN),"uint16_t"),
                     arr("piece_colors",stone_colors(PIECES),"uint16_t"),
                     arr("piece_patterns",b"".join(parts))))
atlas.finish("holly_stone_art.h")
assert 1<=len(ROCKS)<=8 and all(0<i%WIDTH<WIDTH-1 and WIDTH<i<len(CELLS)-WIDTH for i in FLOOR)
(out/"holly_stone_layout.h").write_text(
    f"enum {{ START_CELL={START}, SHAFT={SHAFT}, STONES={len(ROCKS)}, COLUMNS={WIDTH} }};\n"
    + arr("stone_start",ROCKS)
    + arr("cave_floor",(int(i in FLOOR) for i in range(len(CELLS))))
    + arr("cell_x",(i%WIDTH*16 for i in range(len(CELLS))))
    + arr("cell_y",(i//WIDTH*16 for i in range(len(CELLS)))))

# Each zoom keeps all pan positions resident. Only the map inside the scope moves.
# The sighting cap is drawn on the object plane, fixed in screen space.
def scope_view(zoom,pan,obscured=False,closeup=False):
    w,h=160,120
    plate=details('Telescope housing')[0].copy();d=ImageDraw.Draw(plate)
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
    p.polygon([point(5,-4),point(8,3),point(12,6),point(9,2)],fill=2)
    # A pale high-altitude cloud bank and two wind-scoured foothill strata.
    p.polygon([(25,25),(43,24),(51,21),(64,22),(70,19),(80,20),(90,24),(110,25)],fill=2)
    p.line([(39,27),(56,25),(69,25)],fill=2)
    # Narrow stone needle and its footing sit down and right of the fork.
    p.polygon([point(8,18),point(10,15),point(12,8),point(13,10),point(13,14),point(16,18)],fill=0)
    p.polygon([point(12,10),point(12,15),point(10,17)],fill=3)
    land([(-120,37),(-26,21),(-18,14),(-11,15),(-7,20),(3,25),(9,19),(22,14),(30,19),(120,24)],2)
    # White shelf and cave. At middle zoom it sits in the third port.
    p.polygon([point(-22,18),point(-19,14),point(-13,13),point(-9,15),point(-12,17)],fill=3)
    p.polygon([point(-19,18),point(-17,15),point(-15,15),point(-14,18)],fill=0)
    if closeup:
        view=details('Confirmed cave')[0].copy();p=ImageDraw.Draw(view)
    if obscured:
        p.line([(28,118),(92,52),(139,-5)],fill=0,width=10)
        for x,y in [(60,82),(79,65),(100,40)]:
            p.line([(x,y),(x-22,y-17),(x-27,y-39)],fill=0,width=5)
            p.line([(x+4,y-4),(x+33,y+2),(x+45,y-5)],fill=0,width=4)
    mask=Image.new("1",(w,h));ImageDraw.Draw(mask).ellipse((25,4,135,114),fill=1)
    aperture=np.asarray(mask,dtype=bool)
    for x in (7,152):
        for y in (9,109):
            d.ellipse((x-3,y-3,x+3,y+3),fill=2,outline=1);d.line((x-1,y+1,x+1,y-1),fill=0)
    # Four shared inks at the curved edge keep the metal bezel fixed while panning.
    art=np.array(plate);landscape=np.asarray(view)
    owners=np.empty((15,20),dtype=np.uint8)
    for y in range(0,h,8):
        for x in range(0,w,8):
            box=np.s_[y:y+8,x:x+8];inside=aperture[box]
            if inside.all():
                art[box]=landscape[box];owner=3
            elif inside.any():
                metal=np.take([0,0,1,3],art[box])
                field=np.take([0,2,2,3],landscape[box])
                art[box]=np.where(inside,field,metal);owner=2
            else:owner=1
            owners[y//8,x//8]=owner
    return Image.fromarray(art),lambda x,y:int(owners[y//8,x//8])
# Signed and unsigned BG modes share tiles 128..255 at $8800. Keep the
# housing and overlapping landscape there, 1x/2x details at $9000, and
# 3x details at $8000. Reserve bank 1's font and the sight's OBJ slots.
reverse=bytes(int(f"{value:08b}"[::-1],2) for value in range(256))
def folded(pattern):
    vertical=b"".join(pattern[i:i+2] for i in range(14,-1,-2))
    return min((pattern,0),(pattern.translate(reverse),32),
               (vertical,64),(vertical.translate(reverse),96))

def pack_scope():
    views=[]
    for zoom in range(1,4):
        cells=[]
        for pan in range(13):
            image,ink=scope_view(zoom,pan)
            for y in range(0,120,8):
                for x in range(0,160,8):
                    tile,flip=folded(pat(image.crop((x,y,x+8,y+8))))
                    cells.append((tile,ink(x,y)|flip))
        views.append(cells)
    near={tile for layer in views[:2] for tile,_ in layer}
    far={tile for tile,_ in views[2]}
    common=near&far
    # Fill out the shared area deterministically if either private page spills.
    for page,capacity in ((near,256),(far,192)):
        extra=sorted(page-common)
        common.update(extra[capacity:])
    slots={}
    groups=((common,128,0,128,208),(near-common,0,0,0,256),(far-common,0,1,64,192))
    for tiles,base,bank,second,capacity in groups:
        assert 128<len(tiles)<=capacity, (len(tiles),capacity)
        for i,tile in enumerate(sorted(tiles)):
            slots[tile]=(base+i,bank*8) if i<128 else (second+i-128,(1-bank)*8)
    for zoom,((tiles,base,bank,second,_),view) in enumerate(zip(groups,views),1):
        maps=[slots[t][0] for t,_ in view]
        attrs=[ink|slots[t][1] for t,ink in view]
        addr=0x9000 if zoom==2 else 0x8000
        (out/f"holly_zoom_{zoom}.h").write_text(
            f"#define SCOPE_BANK {bank}\n#define SCOPE_FIRST 0x{addr+16*base:04x}u\n"+
            f"#define SCOPE_SECOND 0x{addr+16*second:04x}u\n"+
            arr("scope_patterns",b"".join(sorted(tiles)))+arr("scope_maps",maps)+arr("scope_attrs",attrs))
        print("Scope group",zoom,len(tiles),"tiles")

pack_scope()
atlas=Atlas()
m,a=atlas.frame(*scope_view(2,6,closeup=True))
blocked,inks=atlas.frame(*scope_view(1,6,True))
atlas.output.extend((arr("scope_maps",m+blocked),arr("scope_attrs",a+inks)))
atlas.finish("holly_confirm.h")

def reticle(size,radius,needle=False):
    index=0 if size==32 else 1 if needle else 2
    im=details('Optical gauges')[index].crop((0,0,size,size))
    if needle:ImageDraw.Draw(im).line((7,0,8,2),fill=3)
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
assert len(sprites)<=64
(out/"holly_reticle.h").write_text(arr("sight_patterns",b"".join(sprites))+"".join(parts)+arr("scope_colors",[rgb555(c) for row in scope_palettes for c in row],"uint16_t"))

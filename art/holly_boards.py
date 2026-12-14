"""Draw the clock drawer, telescope landscape and rock board directly on Game Boy pixels."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
from lettering import lettering, centered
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
# 16x16 engraved silhouettes. The identical matrices are struck dark into
# the brass history and in ivory on both the tumblers and the memory strip.
INLAYS = (
    (
        "................",
        ".......###......",
        "......####......",
        ".....#####......",
        "....######......",
        "....##.###......",
        ".......###......",
        ".......###......",
        ".......###......",
        ".......###......",
        ".......###......",
        ".......###......",
        "......#####.....",
        "...##########...",
        "...##########...",
        "................",
    ),
    (
        "................",
        "...#........#...",
        "...#........#...",
        "...##..##..##...",
        ".#..########..#.",
        ".##...####...##.",
        "..############..",
        "......####......",
        "...##########...",
        "..##.######.##..",
        ".##..######..##.",
        ".#..########..#.",
        "...##.####.##...",
        "...#........#...",
        "...#........#...",
        "................",
    ),
    (
        "................",
        ".....######.....",
        "...##########...",
        "..###......###..",
        "..##...#....##..",
        ".##....#.....##.",
        ".##....#.....##.",
        ".##....##....##.",
        ".##....###...##.",
        ".##......##..##.",
        ".##..........##.",
        "..##........##..",
        "..###......###..",
        "...##########...",
        ".....######.....",
        "................",
    ),
    (
        "................",
        ".....######.....",
        "....##....##....",
        "...##..##..##...",
        "..##.##...####..",
        "..###..###..##..",
        "...#####...##...",
        "....###..###....",
        "......####......",
        ".......##.......",
        "..###..##..###..",
        "...###.##.###...",
        ".....######.....",
        ".......##.......",
        ".......##.......",
        "................",
    ),
    (  # Henry's serif monogram
        "................",
        "..#####..#####..",
        "..#####..#####..",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...##########...",
        "...##########...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "...###....###...",
        "..#####..#####..",
        "..#####..#####..",
        "................",
    ),
    (  # Winding key
        "................",
        ".....######.....",
        "....########....",
        "....##....##....",
        "....##....##....",
        "....##....##....",
        "....########....",
        ".....######.....",
        ".......##.......",
        ".......##.......",
        ".......######...",
        ".......######...",
        ".......##.......",
        ".......#####....",
        ".......#####....",
        "................",
    ),
)
def symbol(d,x,y,s,ink=3):
    rows=INLAYS[s]
    assert len(rows)==16 and all(len(row)==16 for row in rows)
    for dy,row in enumerate(rows):
        for dx,ch in enumerate(row):
            if ch=="#":d.point((x+dx,y+dy),ink)

def label(draw, text, cx, top, ink):
    # This typeface trims the left and right sidebearings of narrow letters.
    width=lettering(ImageDraw.Draw(Image.new("L",(1,1))),text,0,0,1)-1
    lettering(draw,text,cx-width//2,top,ink)

atlas=Atlas()
clock=Image.new("L",(160,120))
d=ImageDraw.Draw(clock)
# Raised walnut pediment, incised brass table, recessed last-try strip.
for y,left,c in ((0,13,2),(1,11,1),(2,9,1),(3,8,1),(4,7,2),(5,6,1),
                 (6,5,1),(7,5,1),(8,5,2),(9,5,1),(10,5,1),(11,5,2)):
    d.line((left,y,159-left,y),fill=c)
d.rectangle((32,0,127,12),0)
d.rectangle((33,1,126,11),1)
centered(d,"HENRY'S CLOCK",3,3)
for x in (20,139):
    d.rectangle((x-5,4,x+5,8),1)
    d.line((x-4,6,x+4,6),2)
    d.rectangle((x-1,5,x+1,7),3)
d.rectangle((3,14,156,80),1)
d.rectangle((5,16,154,63),2)
d.rectangle((5,64,154,79),0)
for x in (80,113):d.line((x,16,x,79),fill=1)
label(d,"YOUR TRIES",43,20,0)
for x,word in ((96,"IN"),(136,"OUT OF")):
    label(d,word,x,17,0)
    label(d,"PLACE",x,25,0)
label(d,"LAST",18,68,3)
for y in (32,48,64):
    if y!=64:
        # Inset chevrons point down the history toward the newest try.
        for i in range(4):
            d.line((14+i,y+6+i,21-i,y+6+i),1)
    for x in (40,56,72,96,136):label(d,"-",x,y+4,2 if y==64 else 1)

# Dial centers are half-pixels: 39.5, 79.5 and 119.5. The two-pixel
# highlight breaks only at the bevels. Keep 2px of air inside every rim.
d.rectangle((3,81,156,117),1)
d.line((3,81,156,81),2)
d.line((4,117,155,117),2)
for x in (14,145):
    for dy,row in enumerate(('0022200','0211120','2111312','2113112','2131112','0211120','0022200')):
        for i,c in enumerate(row):d.point((x+i-3,93+dy),int(c))
for x in (40,80,120):
    for dy,cut in enumerate([3,1,1]+[0]*20+[1,1,3]):
        y=83+dy
        d.line((x-13+cut,y,x+12-cut,y),0)
    for dy,cut in enumerate([2,1]+[0]*20+[1,2]):
        y=84+dy
        d.line((x-12+cut,y,x+11-cut,y),3 if dy==0 else 2)
        if 2<=dy<22:d.line((x-10,y,x+9,y),0)
def clock_ink(x,y):
    return 1 if y>=16 else 0
atlas.item("clock_lid",clock,clock_ink)
for prefix,paper,ink in (("",0,3),("old_",2,0)):
    for n in range(len(INLAYS)):
        im=Image.new("L",(16,16),paper)
        symbol(ImageDraw.Draw(im),0,0,n,ink)
        atlas.item(prefix+"sign_"+str(n),im,lambda x,y:1)
    for n in range(4):
        im=Image.new("L",(16,16),paper)
        label(ImageDraw.Draw(im),str(n),8,4,ink)
        atlas.item(prefix+"total_"+str(n),im,lambda x,y:1)
for name,selected in [('caret_on',True),('caret_off',False)]:
    im=clock.crop((32,112,48,120));dl=ImageDraw.Draw(im)
    if selected:
        for y in range(4):dl.line((7-y,y,8+y,y),3)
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
# Keep the poses fully painted in the master. At most one eight-pixel
# detail strip overlaps each half of Max, even while she is pushing.
parts=[]
detail_tiles=[]
detail_x=[]
piece_inks=inks(PIECES)
for i,(im,_) in enumerate(frames(journey/"Shaft pieces.aseprite")):
    assert im.size==(16,16)
    if i==0 or i>=7:
        expected=(0,0,1,1) if i==0 else ((5,5,7)[i-7],)
        if i>=7:
            assert im.getbbox()[2]<=8 and im.getbbox()[3]<=8
            im=im.crop((0,0,8,8))
        for (data,ink),owner in zip(exact_cells(im,piece_inks,"Shaft pieces"),expected):
            assert ink==owner,(i,ink,owner)
            parts.append(data)
        continue
    for half,accent in enumerate((4,6)):
        base=Image.new("L",(16,8))
        extra=Image.new("L",(16,8))
        primary=piece_inks[2+half]
        for y in range(8):
            for x in range(16):
                *color,alpha=im.getpixel((x,y+8*half))
                assert alpha in (0,255)
                if not alpha:continue
                color=tuple(color)
                if color in primary[1:]:
                    base.putpixel((x,y),primary.index(color))
                else:
                    assert color in piece_inks[accent][1:],(i,x,y,color)
                    extra.putpixel((x,y),piece_inks[accent].index(color))
        box=extra.getbbox() or (0,0,0,0)
        assert box[2]-box[0]<=8,("Max detail too wide",i,half)
        left=min(8,box[0])
        detail_x.append(left)
        detail_tiles.append(pat(extra.crop((left,0,left+8,8))))
        parts.extend(pat(base.crop((x,0,x+8,8))) for x in (0,8))
assert len(parts)==31 and len(detail_tiles)==12
parts.extend(detail_tiles)
atlas.output.extend((arr("board_colors",stone_colors(TERRAIN),"uint16_t"),
                     arr("piece_colors",stone_colors(PIECES),"uint16_t"),
                     arr("piece_patterns",b"".join(parts))))
atlas.finish("holly_stone_art.h")
assert 1<=len(ROCKS)<=8 and all(0<i%WIDTH<WIDTH-1 and WIDTH<i<len(CELLS)-WIDTH for i in FLOOR)
(out/"holly_stone_layout.h").write_text(
    f"enum {{ START_CELL={START}, SHAFT={SHAFT}, STONES={len(ROCKS)}, COLUMNS={WIDTH} }};\n"
    + arr("detail_x",detail_x)
    + arr("stone_start",ROCKS)
    + arr("cave_floor",(int(i in FLOOR) for i in range(len(CELLS))))
    + arr("cell_x",(i%WIDTH*16 for i in range(len(CELLS))))
    + arr("cell_y",(i//WIDTH*16 for i in range(len(CELLS)))))

# Each zoom keeps all pan positions resident. Only the map inside the scope moves.
# The sighting cap is drawn on the object plane, fixed in screen space.
def scope_view(zoom,pan,obscured=False,closeup=False):
    w,h=160,120
    plate=details('Telescope housing')[0].copy()
    view=Image.new("L",(w,h),3);p=ImageDraw.Draw(view)
    # Large coherent shapes survive even on the smallest zoom stop.
    shift=(pan-6)*4
    cx,cy=80+shift,56
    def point(x,y):return (cx+x*zoom,cy+y*zoom)
    def face(points,ink):
        p.polygon([point(x,y) for x,y in points],fill=ink)
    def land(points,col):
        p.polygon([point(x,y) for x,y in points]+[(300,180),(-180,180)],fill=col)
    # All three landmarks are attached to the same piece of terrain.
    # Behind it, more distant hills meet a bank of thin evening cloud.
    land([(-130,23),(-51,5),(-38,8),(-19,-3),(-13,1),(-6,3),
          (18,1),(27,-2),(36,4),(54,0),(120,6)],2)
    land([(-120,11),(-20,11),(-12,5),(-5,-4),(0,0),
          (5,-4),(10,3),(22,9),(32,9),(120,4)],1)
    # Two broken slopes on either side of the saddle. Avoid introducing
    # isolated bright dots that could be mistaken for a separate target.
    face([(-5,-4),(-7,2),(-10,5),(-9,2)],2)
    face([(5,-4),(7,1),(11,5),(8,4),(6,2)],2)
    face([(-5,-4),(-4,-2),(-3,0),(-5,5),(-4,1)],0)
    face([(5,-4),(4,-1),(2,2),(0,3),(2,3),(0,6),(4,3)],0)
    p.polygon([(27,26),(42,25),(49,22),(59,22),(64,20),(76,20),
               (81,22),(85,22),(90,25),(107,26)],fill=2)
    p.line([(49,28),(60,27),(67,28)],fill=2)
    p.line([(90,29),(103,29),(109,31)],fill=2)
    # A thin spire, sun on its western face, stands clear of the scree.
    face([(7,16),(10,12),(11,8),(12,6),(13,7),(14,12),(17,15)],0)
    face([(9,15),(11,11),(12,7),(12,12)],3)
    land([(-120,20),(-32,20),(-22,15),(-15,14),(-8,18),
          (0,23),(8,20),(19,13),(31,19),(120,19)],2)
    # The pale shelf wraps the cave mouth. A small dark base keeps it
    # distinct when the bright edge runs past one of the etched rings.
    face([(-23,17),(-19,13),(-14,12),(-10,13),(-8,14),(-12,15),(-13,17)],3)
    face([(-18,17),(-17,14),(-16,13),(-14,13),(-13,14),(-12,17)],0)
    face([(-19,18),(-16,17),(-12,17),(-14,18)],1)
    if zoom==1:
        land([(-120,24),(-33,31),(-20,36),(-9,43),(2,42),(14,36),(27,34),(39,28),(120,25)],1)
    if closeup:
        view=details('Confirmed cave')[0].copy();p=ImageDraw.Draw(view)
    if obscured:
        p.line([(28,118),(92,52),(139,-5)],fill=0,width=10)
        for x,y in [(60,82),(79,65),(100,40)]:
            p.line([(x,y),(x-22,y-17),(x-27,y-39)],fill=0,width=5)
            p.line([(x+4,y-4),(x+33,y+2),(x+45,y-5)],fill=0,width=4)
    mask=Image.new("1",(w,h));ImageDraw.Draw(mask).ellipse((25,5,134,114),fill=1)
    aperture=np.asarray(mask,dtype=bool)
    # Two cast brass halves. Slotted screws are inset into the mounting lugs.
    plane=np.array(plate)
    plane[:,80:]=plane[:,:80][:,::-1]
    plane[60:]=plane[:60][::-1]
    # Four shared inks at the curved edge keep the metal bezel fixed while panning.
    art=plane;landscape=np.asarray(view)
    owners=np.empty((15,20),dtype=np.uint8)
    for y in range(0,h,8):
        for x in range(0,w,8):
            box=np.s_[y:y+8,x:x+8];inside=aperture[box]
            if inside.all():
                art[box]=landscape[box];owner=3
            elif inside.any():
                metal=np.take([0,0,1,3],art[box])
                field=landscape[box]
                art[box]=np.where(inside,field,metal);owner=3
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

sprites=[];parts=[]
for i,(name,size) in enumerate([('fork',32),('needle',16),('port',16)]):
    im=details('Optical gauges')[i].crop((0,0,size,size));cells=[]
    for y in range(0,size,8):
        for x in range(0,size,8):
            b=pat(im.crop((x,y,x+8,y+8)))
            if any(b):
                cells.extend((x,y,len(sprites)));sprites.append(b)
    parts.append(f"#define {name.upper()}_PARTS {len(cells)//3}\n"+arr(name+"_parts",cells))
assert len(sprites)<=64
(out/"holly_reticle.h").write_text(arr("sight_patterns",b"".join(sprites))+"".join(parts)+arr("scope_colors",[rgb555(c) for row in scope_palettes for c in row],"uint16_t"))

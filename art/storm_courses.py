"""Editable native pixel motifs and landing sequences for the two storm courses.

Run with the build Python after editing. All cells are 8x8 at native resolution.
The two checked-in includes let the cartridge build without any image resampling.
"""
from pathlib import Path
from random import Random
from PIL import Image, ImageDraw
from first_run import pack_tile, runner_master, exact_index
from final_run import PORTAL

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'

# Each landing is (surface, gap from preceding platform, width, height measured
# from top of LCD). Gaps, including moving rock travel, are in world pixels.
FIRST = [
('S',16,160,104),('S',24,168,104),('S',24,184,96),('S',48,160,96),('M',32,32,96),('S',40,224,104),
('C',24,48,104),('S',24,240,104),('C',32,48,96),('C',24,40,96),('S',32,240,104),('M',32,32,104),('S',40,240,104),
('S',24,200,96),('S',32,192,88),('C',32,48,88),('S',32,224,96),('M',32,32,96),('M',32,32,96),('S',32,240,104),
('S',32,208,96),('C',24,48,96),('M',24,32,96),('S',32,240,104),('S',24,208,104),('C',24,40,104),('M',24,32,96),('S',32,232,104),
('S',32,200,96),('S',24,216,104),('M',32,32,104),('C',24,48,96),('S',32,192,104),('S',40,184,104),('T',40,128,104)]
FINAL = [
('S',24,200,104),('S',32,216,104),('S',40,192,88),('M',32,32,88),('S',40,184,96),('S',32,192,88),('C',32,48,88),
('S',32,240,88),('M',40,32,80),('S',32,240,96),('S',32,224,88),('M',40,32,80),('S',40,240,96),('C',24,40,104),('S',40,248,104),
('C',32,40,104),('C',32,40,96),('S',32,240,96),('S',40,224,104),('S',40,240,96),('C',32,48,104),('C',24,48,104),('S',40,216,88),('S',40,240,96),
('S',32,224,88),('M',40,32,96),('C',32,40,96),('S',40,224,96),('S',32,48,80),('C',32,48,88),('S',32,240,96),('M',40,32,96),('S',40,232,88),
('M',32,32,88),('S',40,232,96),('C',32,48,104),('C',32,40,104),('S',40,224,96),('S',48,232,104),('T',40,160,104)]

def geometry(final):
    defs = FINAL if final else FIRST
    main = [(0,192,104,'S',0)]
    for i,(kind,gap,width,y) in enumerate(defs,1):
        x = main[-1][0]+main[-1][1]+gap
        main.append((x,width,y,kind,[0,38,72,113,20,87,51][i%7]))
    extra=[]
    if final:
        for i in (9,12):
            launch=main[i-1][0]+main[i-1][1]
            extra += [(launch,48,112,'S',0),(launch+72,48,120,'S',0)]
        launch=main[28][0]+main[28][1]
        extra += [(launch+16,32,120,'M',46),(launch+72,56,128,'S',0),(launch+152,56,112,'S',0)]
    else:
        for i in (4,16):
            launch=main[i-1][0]+main[i-1][1]
            extra += [(launch-8,96 if i==16 else 64,120,'S',0)]
    return main,extra

def course_headers():
    lines=['/* Authored by art/storm_courses.py. */']
    for final in (False,True):
        main,extra=geometry(final)
        name='last' if final else 'first'
        for key,group in [('steps',main),('shelves',extra)]:
            lines.append(f'static const Rock {name}_{key}[] = {{')
            for n,(x,width,y,kind,phase) in enumerate(group):
                typ={'S':'SOLID','M':'MOVER','C':'CRUMBLE','T':'THRESHOLD'}[kind]
                lines.append(f'    {{{x},{width},{y},{typ},{phase}}}, /* {n} */')
            lines.append('};')
    (SRC/'storm_courses.h').write_text('\n'.join(lines)+'\n')

# The scene map uses separate inks for the far sky, silhouettes and lit windows.
def scene(theme):
    img=Image.new('L',(256,80)); d=ImageDraw.Draw(img)
    rng=Random(22+theme)
    # A distant backlit horizon, overlapping scalloped cloud banks and fine
    # bands of reflected light. The crop wraps at the 256-pixel tile boundary.
    d.polygon([(0,41),(17,39),(33,41),(48,42),(68,37),(96,39),(118,43),
               (143,40),(169,37),(189,39),(211,43),(234,40),(255,41),
               (255,79),(0,79)],fill=1)
    for x,y in [(0,4),(82,12),(164,1)]:
        d.polygon([(x-9,y+4),(x+2,y+5),(x+8,y+2),(x+17,y+1),(x+24,y+4),
                   (x+32,y+2),(x+46,y+6),(x+52,y+10),(x+66,y+10),
                   (x+70,y+12),(x+83,y+13),(x+60,y+14),(x+48,y+12),
                   (x+38,y+14),(x+25,y+10),(x+13,y+11),(x+5,y+8),(x-9,y+7)],fill=1)
        d.line([(x+1,y+6),(x+8,y+6),(x+14,y+4),(x+20,y+4)],fill=2)
        d.line([(x+34,y+8),(x+43,y+9),(x+49,y+11)],fill=2)
    for x,y in [(9,23),(102,31),(174,22),(229,30)]:
        d.line([(x,y+3),(x+12,y+2),(x+20,y),(x+31,y)],fill=1)
    sunx=183 if theme in (0,1,2) else 80
    d.ellipse((sunx,29,sunx+30,59),fill=2)
    for a,b in [(32,5),(36,3),(41,1)]:d.line((sunx+b,a,sunx+30-b,a),fill=1)
    # One uninterrupted low range behind the buildings and a broken tangent
    # of warm light at its rim. Irregular crests avoid platform-like lines.
    ridge=[(0,61),(12,59),(28,49),(37,52),(48,50),(59,56),(75,54),
           (98,43),(109,45),(124,54),(139,52),(154,57),(173,48),
           (180,46),(193,51),(204,49),(227,58),(245,52),(255,56)]
    d.polygon(ridge+[(255,80),(0,80)],fill=0)
    # Leave the far crest in silhouette; a bright contour reads as a landing.
    if theme in (2,4,6):
        d.line([(158,0),(147,14),(153,12),(138,29),(145,16),(141,17)],fill=3)
    if theme==0:  # school gable, sash windows, chainlink diamond fence
        d.rectangle((12,53,109,79),fill=0); d.line((57,52,109,52),fill=1)
        d.rectangle((135,50,137,78),fill=2);d.polygon([(138,51),(151,51),(147,54),(150,55),(138,55)],fill=2)
        d.polygon([(8,54),(33,39),(57,53)],fill=2);d.line([(11,52),(33,40),(52,51)],fill=2)
        for x in (19,35,51,69,85):
            for y in (57,67): d.rectangle((x,y,x+7,y+4),fill=2);d.line((x+3,y,x+3,y+4),fill=1)
        for x in range(120,249,8):
            d.line((x,66,x+7,73),fill=1);d.line((x,73,x+7,66),fill=1)
        d.line((120,65,250,65),fill=1)
    elif theme==1:  # leaning water tower and staggered rooftop chimney stacks
        for x,w,y in [(0,26,62),(32,53,58),(92,43,66),(173,78,59)]:
            d.rectangle((x,y,x+w,79),fill=1);d.line((x,y,x+w,y),fill=1)
            d.rectangle((x+8,y-9,x+14,y),fill=1)
            for q in range(x+5,x+w-4,12): d.rectangle((q,y+6,q+3,y+8),fill=2)
        d.polygon([(136,43),(146,36),(157,42),(156,53),(137,53)],fill=2)
        d.line((138,53,133,76),fill=2);d.line((154,53,160,76),fill=2)
        d.line((137,57,155,69),fill=1);d.line((156,56,136,69),fill=1)
    elif theme in (2,3):  # fractured basalt ridges / mine timber
        near=[(0,77),(15,69),(28,64),(34,55),(46,56),(51,49),(56,48),
              (70,64),(82,66),(99,73),(112,65),(121,64),(132,51),
              (144,43),(151,47),(157,57),(175,65),(187,61),(202,63),
              (211,55),(220,57),(225,68),(239,65),(255,72)]
        d.polygon(near+[(255,79),(0,79)],fill=1)
        # Two short lit planes describe the basalt without tracing its whole rim.
        d.polygon([(34,57),(45,58),(39,64),(41,61),(29,66)],fill=2)
        d.polygon([(144,47),(149,50),(142,53),(136,63),(138,54)],fill=2)
        if theme==3:
            for x in (17,106,206):
                d.polygon([(x,78),(x+1,46),(x+5,44),(x+5,78)],fill=0)
                d.line((x+1,45,x+28,49),fill=2,width=3)
                d.line((x+3,62,x+18,49),fill=2,width=2)
                d.line((x+26,51,x+24,67),fill=1,width=2)
    elif theme==4:  # broken suspension bridge and snapped hangers
        for x in (28,139,218):
            d.rectangle((x,47,x+4,78),fill=1); d.rectangle((x+11,47,x+15,78),fill=1)
            d.rectangle((x-2,46,x+17,49),fill=2)
        for x,y,w in ((0,53,28),(44,50,63),(155,51,46),(233,51,23)):
            d.line([(x,y),(x+w//2,y+11),(x+w,y+3)],fill=2)
            d.line((x,72,x+w,72),fill=1,width=2)
            for q in range(7,w,10):d.line((x+q,y+8,x+q,71),fill=1)
    elif theme==5:  # broken clock tower, no platform-bright tops
        d.polygon([(36,78),(40,39),(51,30),(61,39),(64,78)],fill=1)
        d.line([(36,77),(38,61),(38,43),(51,29),(63,43)],fill=2);d.line((61,43,62,77),fill=2);d.ellipse((42,42,58,58),fill=2);d.ellipse((44,44,56,56),fill=1)
        d.line((49,46,50,51,54,52),fill=3)
        for x in (21,79,119,174):
            d.polygon([(x,78),(x+4,64),(x+9,60),(x+23,70),(x+27,78)],fill=1)
    else:  # storm opening with wind-stripped spires
        for x in (14,63,178,219):
            d.polygon([(x,79),(x+16,53),(x+12,67),(x+25,64),(x+26,77)],fill=1)
            d.line((x+9,67,x+15,57),fill=2)
    return img

def make_art(final):
    cells=[];ids={}
    def add(img):
        bits=pack_tile(img)
        if bits not in ids:ids[bits]=len(cells);cells.append(bits)
        return ids[bits]
    def glyph(rows):
        img=Image.new('L',(8,8));img.putdata([int(c) for r in rows for c in r]);return add(img)
    def named(key,rows):
        n=glyph(rows); macros.append(f'#define {key} {n}')
    macros=[]
    named('VOID_TILE',['00000000']*8)
    for k,rows in {
        'ROCK_TOP':['33333333','22233222','22222222','11222212','11122111','12111111','11101112','10001111'],
        'ROCK_L':['03333333','02223322','01222222','00121112','00112111','00011111','00001221','00000111'],
        'ROCK_R':['33333330','32222220','22222100','22111100','21211000','11111000','11210000','11100000'],
        'ROCK_LEFT_FACE':['00122111','00012211','00012111','00001112','00000121','00000011','00000001','00000000'],
        'ROCK_RIGHT_FACE':['11111200','11121100','12111000','11111000','01110000','11100000','01000000','00000000'],
        'PORTAL_FLOOR':['33333333','23233323','22222222','22211222','12111121','11110111','01100110','00100100'],
        'STORM_EDGE':['11100000','12110000','11211000','11121000','11210000','12100000','11000000','11000000'],
        'STORM_BODY':['12111111','11211121','11121211','11112111','11121111','11211112','12111121','11111211']
        }.items():named(k,rows)
    # Sixteen-pixel shale plates. Follow the same cut from the surface to
    # the underside, opening it in place while both shoulders keep their shape.
    stages = (
        ('FINE', ('3333333313333333','2222222122222222','1222222122222211','1112222212222111',
                  '0111122211111110','0011112112111100','0001100111110000','0000000011000000')),
        ('SPLIT',('3333333003333333','2222220022222222','1222220022222211','1112222002222111',
                  '0111122001111110','0011110002111100','0001100001110000','0000000001000000')),
        ('OPEN', ('3333330000333333','2222200000222222','1222200000222211','1112220000022111',
                  '0111120000011110','0011100000211100','0001100000110000','0000000000100000')),
    )
    for stage,rows in stages:
        for off,side in ((0,'L'),(8,'R')):
            named('CRACK_'+stage+'_'+side,[row[off:off+8] for row in rows])
    # One continuous piece of stratified rock across eight columns. Veins
    # cross cell boundaries and the underside tapers at irregular intervals.
    cliff=Image.new('L',(64,32));d=ImageDraw.Draw(cliff)
    hull=[(0,0),(63,0),(63,17),(57,18),(54,24),(47,20),(39,22),
          (36,28),(31,24),(28,23),(25,18),(19,20),(16,16),(10,17),(7,22),(2,19),(0,17)]
    d.polygon(hull,fill=1)
    d.polygon([(0,0),(63,0),(63,3),(55,5),(45,4),(39,7),(23,6),(15,4),(4,6),(0,5)],fill=2)
    d.line([(0,0),(13,0),(14,1),(21,1),(22,0),(42,0),(43,1),(51,1),(52,0),(63,0)],fill=3)
    d.polygon([(2,6),(13,4),(18,7),(14,9),(8,9)],fill=2)
    d.polygon([(22,7),(31,8),(36,11),(30,10),(27,12),(24,11)],fill=2)
    d.line([(37,8),(43,6),(49,7),(53,5),(59,5)],fill=2)
    d.polygon([(0,14),(7,12),(13,12),(17,10),(23,9),(18,12),(10,14),(0,16)],fill=0)
    d.polygon([(25,17),(30,14),(34,14),(40,11),(45,11),(39,13),(34,16),(29,16)],fill=0)
    d.line([(43,17),(48,15),(53,15),(59,10),(63,11)],fill=0)

    facets=[add(cliff.crop((x,y,x+8,y+8))) for y in range(0,32,8) for x in range(0,64,8)]
    # All seven positions of a sub-tile mover share a continuous outline.
    moving=[]
    slab=Image.new('L',(32,16));d=ImageDraw.Draw(slab)
    d.polygon([(0,0),(31,0),(30,4),(26,6),(24,9),(18,8),(16,12),(11,11),(5,7),(2,5)],fill=1)
    d.rectangle((0,0,31,0),fill=3);d.line((2,1,29,1),fill=2)
    d.line([(5,3),(9,6),(15,5),(19,8)],fill=2);d.line([(21,3),(24,5),(27,3)],fill=2)
    for shift in range(8):
        row=[]; im=Image.new('L',(40,16));im.paste(slab,(shift,0))
        for y in (0,8):
            for x in range(0,40,8):row.append(add(im.crop((x,y,x+8,y+8))))
        moving.append(row)
    playable_count=len(cells)
    def scenery_cell(im):
        for flip,bits in ((Image.Transpose.FLIP_LEFT_RIGHT,0x1000),
                          (Image.Transpose.FLIP_TOP_BOTTOM,0x2000),
                          (Image.Transpose.ROTATE_180,0x3000)):
            b=pack_tile(im.transpose(flip))
            if b in ids:return ids[b]|bits
        return add(im)
    motifs=[]
    for theme in ((3,4,5,2,6) if final else (0,1,1,2,6)):
        im=scene(theme)
        motifs.append([scenery_cell(im.crop((x,y,x+8,y+8))) for x in range(0,256,8) for y in range(0,80,8)])

    assert len(cells)<=464, ("sky",len(cells))
    # The final light retains the original hand-drawn Lucas at the window.
    true=exact_index(runner_master('True door Lucas'),PORTAL)
    false=Image.new('L',(88,104));d=ImageDraw.Draw(false)
    for b,k in [(0,1),(6,2),(16,3)]:
        x=19+b//2
        d.polygon([(x,103),(x,39+b),(34+b//2,15+b),(50,8+b),(62-b//2,27+b),(68-b//2,42+b),(68-b//2,103)],fill=k)
    portals=[]
    for im in [true if final else false]:
        portals.append([scenery_cell(im.crop((x,y,x+8,y+8))) for x in range(0,88,8) for y in range(0,104,8)])
    # Final-only portal patterns can reuse address slots once their early
    # scenery has scrolled away. Never evict an actor, surface or visible sky
    # tile. A single tile uploads per movement update during the fourth sector.
    protected=set(range(playable_count))
    for row in motifs[2:]+portals:
        protected.update(v&4095 for v in row)
    free=[v for v in range(464) if v not in protected]
    extra=max(0,len(cells)-464)
    assert extra<=len(free),(extra,len(free))
    slots=free[:extra]
    def native(v):
        n=v&4095
        return (n if n<464 else slots[n-464]) | ((v&0x3000)>>3)
    def arr(name,seq,typ='uint8_t'):
        return f'static const {typ} {name}[] = {{\n'+''.join('    '+','.join(str(v) for v in seq[i:i+20])+',\n' for i in range(0,len(seq),20))+'};\n'
    output='/* Native storm tiles and scene motifs from art/storm_courses.py. */\n'
    output+=arr('storm_pixels',b''.join(cells))
    output+=arr('storm_scenery',list(map(native,sum(motifs,[]))),'uint16_t')
    output+=arr('storm_doors',list(map(native,sum(portals,[]))),'uint16_t')
    output+=arr('storm_gate_slots',slots or [0],'uint16_t')
    name='final' if final else 'first'
    (SRC/f'storm_{name}_art.inc').write_text(f'#define STORM_TILE_COUNT {min(464,len(cells))}\n#define GATE_UPLOADS {extra}\n'+output)
    (SRC/'storm_tiles.h').write_text('/* Native tile indices. */\n'+'\n'.join(macros)+'\n')
    (SRC/'storm_mover.inc').write_text(arr('moving_cells',sum(moving,[]))+arr('cliff_cells',facets))
    print('storm tiles',len(cells),'lengths',[geometry(f)[0][-1][0] for f in (0,1)])

if __name__=='__main__':
    make_art(False);make_art(True);course_headers()

"""Editable native pixel motifs and landing sequences for the two storm courses.

Run with the build Python after editing. All cells are 8x8 at native resolution.
The build reads registered 1x Aseprite masters and emits per-sector CGB graphics.
"""
from pathlib import Path
import math
import sys
import numpy as np
from PIL import Image
from first_run import pack_tile


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'

# (kind, gap from previous ledge, width, contact y, oscillator phase).
# Coordinates are LCD pixels. A rising lift has a centreline of 96.
# The entrance and the threshold are part of the main route.
# S stone, M quick shuttle, D wide shuttle, V lift, C fracture, T threshold.
FIRST = [
    # Warm-up, catch a shuttle, tap to the low step, spring off orange.
    ('S',  0, 152, 104,   0),  # 0
    ('S', 40, 144,  96,   0),  # 1
    ('D', 48,  48,  96,   0),  # 2
    ('S', 48, 160, 104,   0),  # 3
    ('S', 16,  40, 112,   0),  # 4
    ('M', 40,  48, 104,  11),  # 5
    ('S', 48, 168,  96,   0),  # 6
    ('C', 40,  40, 104,   0),  # 7
    # Ride up to the roof. Drop short, then run across the convoy.
    ('S', 24, 184,  96,   0),  # 8
    ('D', 56,  48,  96,  40),  # 9
    ('S', 40, 160, 104,   0),  # 10
    ('V', 48,  48,  96,  84),  # 11
    ('S', 48, 160,  80,   0),  # 12
    ('S', 16,  32,  96,   0),  # 13
    ('M', 48,  48, 104,  18),  # 14
    ('M', 56,  48, 104, 115),  # 15
    ('S', 48, 176, 112,   0),  # 16
    ('C', 40,  40, 104,   0),  # 17
    ('C', 24,  40,  96,   0),  # 18
    # Long strides alternate with small drops. Climb out via the lift.
    ('S', 24, 168,  88,   0),  # 19
    ('S', 56, 152,  96,   0),  # 20
    ('C', 24,  32, 112,   0),  # 21
    ('S', 32, 160, 104,   0),  # 22
    ('D', 48,  48, 104,  70),  # 23
    ('C', 56,  40, 104,   0),  # 24
    ('S', 24, 184,  96,   0),  # 25
    ('S', 16,  32, 112,   0),  # 26
    ('C', 48,  32, 104,   0),  # 27
    ('V', 32,  48,  96,  50),  # 28
    # Carry speed over the crest, brake low, launch from the high point.
    ('S', 56, 160,  88,   0),  # 29
    ('S', 56, 152,  96,   0),  # 30
    ('M', 48,  48,  88,   4),  # 31
    ('C', 56,  32,  96,   0),  # 32
    ('M', 32,  48, 104,  14),  # 33
    ('S', 56, 152, 112,   0),  # 34
    ('S', 16,  32, 112,   0),  # 35
    ('V', 48,  48,  96,  19),  # 36
    ('C', 56,  40,  88,   0),  # 37
    ('S', 24, 128,  88,   0),  # 38
    # Link the lift and shuttle, then bounce twice into the false light.
    ('S', 56, 160,  96,   0),  # 39
    ('S', 16,  32, 112,   0),  # 40
    ('C', 48,  32, 104,   0),  # 41
    ('V', 32,  48,  96,  61),  # 42
    ('M', 48,  48,  88,  32),  # 43
    ('S', 48, 152,  96,   0),  # 44
    ('D', 48,  48,  88,  46),  # 45
    ('C', 56,  40,  96,   0),  # 46
    ('C', 24,  40, 104,   0),  # 47
    ('S', 32, 136, 112,   0),  # 48
    ('T', 48, 128, 104,   0),  # 49
]

FINAL = [
    # Short drop into a crossing, low lift to high shuttle, broken bridge.
    ('S',  0, 192, 104,   0),  # 0
    ('S', 16,  32, 112,   0),  # 1
    ('D', 56,  48, 104,  42),  # 2
    ('C', 56,  40,  96,   0),  # 3
    ('S', 40, 200, 112,   0),  # 4
    ('S', 64, 176, 112,   0),  # 5
    ('V', 56,  48,  96,  51),  # 6
    ('M', 48,  48,  80,  26),  # 7
    ('S', 64, 224,  88,   0),  # 8
    ('C', 24,  32, 104,   0),  # 9
    ('M', 32,  48, 104,  56),  # 10
    ('C', 56,  40,  96,   0),  # 11
    # Launch ahead of the shuttle, ride high and spring across the low pair.
    ('S', 32, 224,  96,   0),  # 12
    ('S', 16,  32, 112,   0),  # 13
    ('D', 56,  48, 104,   8),  # 14
    ('V', 48,  48,  96, 123),  # 15
    ('C', 64,  32,  88,   0),  # 16
    ('M', 32,  48,  96,   4),  # 17
    ('S', 56, 208,  96,   0),  # 18
    ('S', 64, 184, 104,   0),  # 19
    ('C', 56,  40, 104,   0),  # 20
    ('C', 32,  40,  96,   0),  # 21
    ('S', 32, 200,  88,   0),  # 22
    ('S', 16,  32, 104,   0),  # 23
    # Five in motion. A short drop leads to two staggered carriers.
    ('S', 56, 216,  88,   0),  # 24
    ('M', 64,  48, 104,  69),  # 25
    ('C', 64,  32, 104,   0),  # 26
    ('V', 32,  48,  96,  38),  # 27
    ('M', 48,  48,  88,   2),  # 28
    ('C', 56,  40,  96,   0),  # 29
    ('S', 32, 232, 104,   0),  # 30
    ('S', 24,  32, 112,   0),  # 31
    ('M', 56,  48, 104,  24),  # 32
    ('M', 56,  48,  96,  65),  # 33
    ('C', 64,  40,  88,   0),  # 34
    ('S', 40, 168,  96,   0),  # 35
    # Climb the breaking stair. A second low approach feeds the high exit.
    ('S', 64, 248, 104,   0),  # 36
    ('S', 16,  32, 112,   0),  # 37
    ('V', 56,  48,  96, 105),  # 38
    ('D', 48,  48,  88,  10),  # 39
    ('C', 56,  40,  96,   0),  # 40
    ('C', 40,  40,  88,   0),  # 41
    ('S', 32, 224,  80,   0),  # 42
    ('S', 24,  40, 104,   0),  # 43
    ('M', 56,  48, 104,  48),  # 44
    ('C', 56,  32, 104,   0),  # 45
    ('V', 32,  48,  96, 112),  # 46
    ('S', 64, 200,  80,   0),  # 47
    # Two climbs with a low step between. Save a short hop for the last slab.
    ('S', 64, 232,  96,   0),  # 48
    ('D', 56,  48, 104,  36),  # 49
    ('V', 56,  48,  96,  39),  # 50
    ('C', 64,  40,  88,   0),  # 51
    ('S', 40, 208,  96,   0),  # 52
    ('S', 16,  32, 112,   0),  # 53
    ('C', 56,  32, 104,   0),  # 54
    ('M', 32,  48, 104,  75),  # 55
    ('V', 56,  48,  96,  92),  # 56
    ('C', 56,  32,  80,   0),  # 57
    ('M', 32,  48,  96,  38),  # 58
    ('S', 56, 160,  88,   0),  # 59
    ('C', 24,  32, 104,   0),  # 60
    ('T', 48, 160, 104,   0),  # 61
]

# Four Easy restart sites and one Medium site. The tape records only
# the ordinal, so existing saves follow the same fifth or halfway point.
CHECKPOINTS = ((8,19,29,39,25), (12,24,36,48,30))


def wave(radius, period):
    table = [round(-radius*math.cos(t*math.tau/period)) for t in range(period)]
    assert max(abs(n-table[t-1]) for t,n in enumerate(table)) == 1
    return table


QUICK = wave(18,128)
WIDE = wave(24,160)
LIFT = wave(16,128)


def drift(rock,t):
    _,_,_,kind,phase = rock
    table = QUICK if kind=='M' else WIDE if kind=='D' else None
    return table[(phase+t)%len(table)] if table else 0


def geometry(final):
    main = []
    end = 0
    for kind, gap, width, y, phase in (FINAL if final else FIRST):
        x = end + gap
        main.append((x, width, y, kind, phase))
        end = x + width

    # Keep at least one tile clear at the extremes, including the extra
    # cell used to draw the sub-tile shift. Paired shuttles move together.
    for a,b in zip(main,main[1:]):
        assert min(b[0]+drift(b,t)-a[0]-a[1]-drift(a,t) for t in range(640)) >= 8
    assert len(main) <= 64 and len(FIRST) <= len(FINAL)
    for x,w,y,kind,phase in main:
        assert not ((x | w | y) & 7) and 80 <= y <= 120
        if kind in ('M','D','V'):
            assert w == 48
        if kind == 'C':assert w<=56
        if kind == 'V':
            # One contiguous six-cell strip, even on a camera reversal.
            assert y == 96 and x % 256 + w <= 256
            # Only lift patterns share VRAM with the bottom of the door.
            # Leave room for prefetch and a reversal under pursuit.
            assert main[-1][0] - x - w >= 448
    for i in CHECKPOINTS[final]:
        assert main[i][3] == 'S' and main[i][1] >= 128
    return main, []


def course_headers():
    lines=['/* Authored by art/storm_courses.py. */']
    for final in (False,True):
        main,_=geometry(final)
        name='last' if final else 'first'
        anchors = CHECKPOINTS[final]
        for label, values in [('SECTORS', (0, *anchors[:4])), ('CHECKPOINTS', anchors)]:
            lines.append(f'#define {name.upper()}_{label} {{' + ','.join(map(str, values)) + '}')
        lines.append(f'static const Rock {name}_steps[] = {{')
        for n,(x,width,y,kind,phase) in enumerate(main):
            typ={'S':'SOLID','M':'MOVER','D':'WIDE','C':'CRUMBLE','T':'THRESHOLD','V':'LIFT'}[kind]
            lines.append(f'    {{{x},{width},{y},{typ},{phase}}}, /* {n} */')
        lines.append('};')
    (SRC/'storm_courses.h').write_text('\n'.join(lines)+'\n')

sys.path.insert(0,str(ROOT/'tools'))
from export_ase import frames
from gameplay_inks import exact_cells, swatches
from palette import array, tilebytes

GEN=ROOT/'build/gen'
def master(name):
    return [im for im,_ in frames(ROOT/'art/runner'/(name+'.aseprite'))]

# The lettered, 8px-wide columns of Fracture faces. Matching depths let
# several columns form one plane. Spaces separate individual outcrops.
JOINS = ('01','10','11','12','21','22','23','32','33','00',
         '11','22','02','20','12','21','11','01','10','00')
# Keys are the platform indices.
OUTCROPS = (
    {
         0: 'RCKB MGIHN ADGHPB RCKB',
         1: 'RDES MGIHPB ROFLPB MN',
         3: 'MGIHPB RQKB ROFLPS RS AB',
         4: 'MGIHN',
         6: 'MGIHFES RCKB AOFPB RQS AB',
         8: 'ADGHPB MGIHPB T RDES TJ RCKB',
        10: 'MGIHFES RCKOFPB RCQB AB',
        12: 'MGIHFES J RCDGIHFPB RQS',
        13: 'RCKB',
        16: 'MGIHN RCKB RCDES RQKB T AB J',
        19: 'AQKCS MGIHPB ACDES RS RQS',
        20: 'RCKB MGIHN ADGHPB RCKB',
        22: 'MFGIHLFN RCKB J RCQB RQS',
        25: 'MGIIHPB AKDFLFPB AOFPB J AB',
        26: 'RCKB',
        29: 'MGIHFES RCDFFES ADGHPB',
        30: 'RCDGIHFPB RQS ROFPB J J',
        34: 'RCDFFES MGIHFES MGIHN',
        35: 'RCKB',
        38: 'RCDFFES RQS ADGHPB',
        39: 'RQKCDES MFGIHLFN T J RQS',
        40: 'RCKB',
        44: 'ADGIHFPB RCKB MGIHN AB',
        48: 'MGIHFES ACDES ADPB J',
        49: 'AQKCS ADGIHFPB RS T',
    },
    {
         0: 'AOFLFES ADGIHFPB MN AB RCQB J',
         1: 'RCKB',
         4: 'ADGHPB MGIHFES MGIHES MN J RQS',
         5: 'MGIHFES AOFPB ROFPB TJ RQS',
         8: 'ADGIHFPB RQKCDES MGIHN ADGHPB MN',
        12: 'MGIHES RS ACB MLFN ADFES ADGHPB AB',
        13: 'RCKB',
        18: 'ROFGIHFPS RCDFFES RS J ADGHPB J',
        19: 'AOFLFES AQCKS MGIIHPB J RQS',
        22: 'ADGIHFES RDES AON AOFPB AB RQS',
        23: 'RCKB',
        24: 'AQKCS ACDES MGIHPB AOFPB ADGHPB',
        30: 'MGIHFES RCDGIHFPB ADGHPB AQKCS AB',
        31: 'RCKB',
        35: 'MGIHES ADPB RCKB MGIHN AB',
        36: 'MGIHFES RQDFLFPB AQCKS J MGIHN AB RQS',
        37: 'RCKB',
        42: 'AQCKS MGIHPB ROFLPS J MN T ADGHPB J',
        43: 'RCKB J',
        47: 'RCDFFES ADGIHFPB MGIHPB ADPB',
        48: 'ADPB ROFGIHFPS RCKB MN RS T MGIHFES',
        52: 'RQKCDES RCDGIHFPB MN RS ADGHPB',
        53: 'RCKB',
        59: 'RCDGIHFPB AQKCS ADGHPB',
        61: 'MGIHES MGIHN T AOFLFES J',
    },
)


def surfaces():
    art=master('Storm surfaces')
    def indexed(im):
        a=np.asarray(im);return Image.fromarray(np.uint8((a[:,:,0]//85)*(a[:,:,3]>127)))
    _,_,fine,split,opened,_,_,_=map(indexed,art)
    cells={};macros=[]
    def add(im,x=0,y=0):
        bits=pack_tile(im.crop((x,y,x+8,y+8)));return cells.setdefault(bits,len(cells))
    def name(key,im,x=0,y=0):macros.append(f'#define {key} {add(im,x,y)}')
    name('VOID_TILE',Image.new('L',(8,8)))
    for label,img in [('FINE',fine),('SPLIT',split),('OPEN',opened)]:
        name('CRACK_'+label+'_L',img);name('CRACK_'+label+'_R',img,8)
    atlas = indexed(master('Fracture faces')[0])
    assert atlas.size == (8 * len(JOINS), 32)
    depth = np.asarray(atlas)
    assert np.all(depth[0] >= 2), 'Missing landing lip'
    faces = [add(atlas, i*8, y) for i in range(len(JOINS)) for y in (0,8,16,24)]
    columns, starts = [], []
    for final, artwork in enumerate(OUTCROPS):
        main, _ = geometry(final)
        offsets = [0] * len(main)
        rocks = dict(enumerate(main))
        assert artwork.keys() == {i for i,r in rocks.items() if r[3] in ('S','T')}
        for key, span in artwork.items():
            _, width, top, _, _ = rocks[key]
            profile = [ord(letter)-ord('A') for letter in span if letter != ' ']
            assert len(profile)*8 == width and all(0 <= p < len(JOINS) for p in profile)
            assert JOINS[profile[0]][0] == JOINS[profile[-1]][1] == '0'
            assert all(JOINS[a][1] == JOINS[b][0] for a,b in zip(profile,profile[1:]))
            assert all(not depth[144-top:, p*8:p*8+8].any() for p in profile)
            offsets[key] = len(columns)
            columns.extend(p*4 for p in profile)
        starts.append(offsets)
    motion=[];reverse=[]
    shards=master('Drifting shards')
    # Assemble the landing from the original four native columns,
    # reusing the two central columns. Shift after assembly so both
    # teeth move together at every sub-tile offset, including mirrors.
    shard=indexed(shards[0])
    assert shard.size == (32, 16) and np.asarray(shard)[0].all()
    for shift in range(8):
        im=Image.new('L',(56,16))
        for j,col in enumerate((0,1,2,1,2,3)):
            im.paste(shard.crop((col*8,0,col*8+8,16)),(j*8+shift,0))
        motion.extend(add(im,x,y) for y in (0,8) for x in range(0,56,8))
    for shift in range(8):
        first=len(motion)-112+((8-shift)&7)*14
        for row in (0,7):
            line=motion[first+row:first+row+7]
            reverse.extend(line[::-1] if shift else line[5::-1]+[0])
    motion+=reverse
    # Bank 0 always holds every horizontal position. Only lift cells use
    # the slots in bank 1 that the opening can reclaim at the finish.
    assert len(cells) <= 128
    # Use the same backwards tile/attribute pairs as the storm lip.
    # This keeps the wrapped and unwrapped shuttles on one copy path.
    motion=[v for row in range(0,len(motion),7)
            for tile in reversed(motion[row:row+7])
            for v in (tile, 4 | (32 if row>=8*14 else 0))]
    half=indexed(shards[1]).crop((0,0,24,16))
    lifts=[]
    for down in range(17):
        canvas=Image.new('L',(24,32))
        canvas.paste(half,(0,down))
        for y in range(0,32,8):
            line=[]
            for x in range(0,24,8):
                bits=pack_tile(canvas.crop((x,y,x+8,y+8)))
                line.append(cells.setdefault(bits,len(cells)))
            line+=line[::-1]
            lifts.extend(line)
            lifts.extend(4 | (8 if tile>=128 else 0) | (32 if j>=3 else 0)
                         for j,tile in enumerate(line))
    assert 128<len(cells)<=161, len(cells)
    (GEN/'storm_tiles.h').write_text('\n'.join(macros)+'\n')
    (GEN/'storm_mover.inc').write_text('static '+array('moving_cells',motion)
        +'static '+array('lift_cells',lifts)+'static '+array('lift_motion',LIFT,'int8_t')
        +'static '+array('quick_motion',QUICK,'int8_t')+'static '+array('wide_motion',WIDE,'int8_t')+'static '+array('face_cells',faces)+'static '+array('rock_profiles',columns)
        +'static '+array('first_faces',starts[0],'uint16_t')+'static '+array('last_faces',starts[1],'uint16_t'))
    return b''.join(cells)

def cloud_cells(frames):
    """Assign one stable VRAM pattern to every occupied cell of the storm."""
    assert len(frames)==12 and all(im.size==(64,104) for im in frames)
    alpha=np.asarray(frames[0])[:,:,3]
    assert all(np.array_equal(np.asarray(im)[:,:,3],alpha) for im in frames)
    body=[];mixed=[];layout=np.full((13,8),255,dtype=int)
    for y in range(13):
        for x in range(8):
            mask=alpha[y*8:y*8+8,x*8:x*8+8]
            if not mask.any():continue
            group=body if mask.all() else mixed
            layout[y,x]=len(group)+(0 if mask.all() else 128)
            group.append((x,y))
    # Twelve sky columns in bank 0 and eleven in bank 1 leave two
    # contiguous runs for the whole leading edge. A changed shape needs
    # a corresponding review of the VBlank budget and map allocations.
    assert (len(body),len(mixed))==(46,21)
    slots=[(1,n) for n in range(110,128)]+[(0,n) for n in range(248,251)]
    body_bits=b''.join(tilebytes(np.asarray(im)[8*y:8*y+8,8*x:8*x+8,0]//85)
                       for im in frames for x,y in body)
    (GEN/"pursuit.inc").write_text(array('rolling',body_bits))
    (GEN/"storm_mix.inc").write_text(f'#define MIX_COUNT {len(mixed)}\n#define BODY_CELLS {len(body)}\n')
    limits=[np.flatnonzero(line)[-1] for line in alpha]
    # Mirror whole opaque rows behind the bank. This keeps a wide, continuous
    # shelf at the top and short wind-swept wisps at ground level.
    rear_width=[next((i for i,cell in enumerate(row) if cell>=128),8) for row in layout]
    assert min(rear_width)>0
    # Expand the mirrored tail ahead of time, walking from the nose to
    # the left. Store static tile/attribute pairs, with 128+i standing in
    # for the actual palette at transparent edge cell i.
    strip=[]
    for row,width in zip(layout,rear_width):
        for i in range(20):
            flip=0
            if i<8:cell=row[7-i]
            else:
                j=(i-8)%(2*width)
                cell=row[j if j<width else 2*width-1-j]
                if j<width:flip=32
            if cell==255:strip.extend([0,0])
            elif cell<128:strip.extend([161+cell,10|flip])
            else:strip.extend([slots[cell-128][1],cell])
    (GEN/"pursuit_shape.inc").write_text('static '+array('cloud_strip',strip)+
        'static '+array('row_inset',[7-np.flatnonzero(row!=255)[-1] for row in layout])+
        'static '+array('cloud_right',limits))
    return mixed,slots

# Widest reach of the transparent leading edge behind the storm head.
OVERLAP = 6


def storm_brush(animation, mixed, slots):
    """Only the upper 14 cutout tiles move over scenery. The rest sit over void."""
    pixels = np.asarray(animation[0])
    lower, inks, brush = bytearray(), [], []
    for i, ((x, y), (bank, _)) in enumerate(zip(mixed, slots, strict=True)):
        box = (8*x, 8*y, 8*x+8, 8*y+8)
        cel = pixels[8*y:8*y+8, 8*x:8*x+8]
        assert all(np.array_equal(cel, np.asarray(im.crop(box))) for im in animation)
        alpha = cel[:, :, 3] != 0
        src = np.where(alpha, cel[:, :, 0] // 85, 0)
        bits = tilebytes(src)
        if y >= 10:
            lower.extend(bits)
            inks.append(bank << 3)
            continue
        # Sky ramps share shades 1..3. Shade zero is the lightning core
        # in the brighter ramp and must never leak onto an opaque cloud.
        assert not lower and bank and np.all(src[alpha]), (x, y)
        offset = ((OVERLAP+x-7)*10+y)*2
        assert 0 <= offset < 255
        brush.extend([offset, i])
        # The same alpha bits mask both planes of each native tile row.
        for mask, paint in zip(np.repeat(np.packbits(alpha,axis=1),2), bits, strict=True):
            brush.extend([255-int(mask), paint])
    (GEN/'storm_brush.inc').write_text('static '+array('storm_brush',brush+[255]))
    with (GEN/'pursuit_shape.inc').open('a') as out:
        out.write('static '+array('edge_lower',lower)+'static '+array('edge_attrs',inks))
    with (GEN/'storm_mix.inc').open('a') as out:
        out.write(f'#define SKY_LEAD {OVERLAP}\n#define EDGE_UPPER {len(mixed)-len(inks)}\n')


# A single seven-bank atlas spans both runs. A native tile address uses
# bits 4..13. Fold the pattern bank into 15,14,3 and keep 2..0 for ink.
# Both render paths (hidden-column DMA and the storm cutout) use this word.
SKY_PAGES = 7
ATLAS_BANK = 184
MAP_BANK = 176
MAP_SPLIT = 512


def boundaries(final):
    # Cache one column beyond the last position of the 23-column ring.
    return [0, MAP_SPLIT, geometry(final)[0][-1][0]//8 + 24]


def tile_reference(patterns, cell):
    tile, ink = cell
    address, page = divmod(patterns.setdefault(tile, len(patterns)), SKY_PAGES)
    if address >= 1024:
        raise ValueError('Hawkins sky atlas exceeds seven banks')
    return ((page & 3) << 14) | (address << 4) | ((page & 4) << 1) | ink


def write_atlas(patterns):
    tiles = list(patterns)
    for page in range(SKY_PAGES):
        bits = b''.join(tiles[page::SKY_PAGES])
        code = f'#pragma bank {ATLAS_BANK+page}\n#include <stdint.h>\n'
        code += array(f'storm_tiles_{page}', bits)
        (GEN/f'storm_tiles_{page}.c').write_text(code)
    print(f'  shared skies: {len(patterns)} distinct patterns, {16 * len(patterns)} bytes')


def landscape(final, rows, patterns):
    """Store each skyline once at its full scrolling length, including the gate."""
    sky, = master('Return skies' if final else 'Outbound skies')
    door, = master('Ward opening' if final else 'Empty opening')
    last = geometry(final)[0][-1][0]//8 - 2
    bounds = boundaries(final)
    width = bounds[-1]
    assert sky.size == (8*width,80) and door.size == (88,104)
    assert rows[0][1:] == rows[1][1:] == rows[2][1:]
    assert rows[0][0] == rows[3][0]
    bg = exact_cells(sky, rows[:2], 'storm panorama')
    # The registered overlays use exact cartridge colors, even where
    # their thin contours share cells with the rolling skyline.
    assert set(np.unique(np.asarray(door)[:,:,3])) <= {0,255}
    merged = Image.new('RGB',door.size,rows[3][0])
    merged.paste(sky.crop((last*8,0,last*8+88,80)),(0,0))
    merged.paste(door,(0,0),door)
    opening = exact_cells(merged, rows[:7], 'opening')
    for y in range(10):
        bg[y*width+last:y*width+last+11] = opening[11*y:11*y+11]
    gate = [opening[11*y+x] for x in range(11) for y in range(10,13)]

    # Repeat the six columns immediately before the split. The transparent
    # contour can read its complete footprint with the map bank unchanged.
    for sector, (start, stop) in enumerate(zip(bounds,bounds[1:])):
        key = int(final)*2 + sector
        cells = [tile_reference(patterns, bg[y*width+max(0, x)])
                 for x in range(start-OVERLAP, stop) for y in range(10)]
        lower = [tile_reference(patterns, cell) for cell in gate] if sector else []
        size = (len(cells)+len(lower))*2 + 6 + (0 if key else 2*SKY_PAGES)
        if size > 16384:
            raise ValueError(f'Storm map {key} needs {size} bytes')
        code = f'#pragma bank {MAP_BANK+key}\n#include "storm_landscape.h"\n'
        code += 'static ' + array('sky_cells',cells,'uint16_t')
        if lower:
            code += 'static ' + array('door_cells',lower,'uint16_t')
        gate_ptr = 'door_cells' if lower else '0'
        code += (f'const StormSky storm_sector_{key}={{sky_cells+{OVERLAP*10}, '
                 f'{gate_ptr}, {start}}};\n')
        if not key:
            # Keep a catalog of the actual objects in the native archive.
            # check_cart rejects any link that shifts a pattern bank.
            names = [f'storm_tiles_{n}' for n in range(SKY_PAGES)]
            code += ''.join(f'extern const uint8_t {n}[];\n' for n in names)
            code += 'const uint8_t * const storm_pages[]={' + ','.join(names) + '};\n'
        (GEN/f'storm_sector_{key}.c').write_text(code)
        print(f'  sky map {key}: {stop-start} columns, {size} bytes')


def main():
    course_headers()
    GEN.mkdir(exist_ok=True,parents=True)
    tiles=surfaces();colors=[]
    animation=master('Rolling thunderheads')
    mixed,slots=cloud_cells(animation)
    storm_brush(animation, mixed, slots)
    patterns = {}
    for final in (False,True):
        rows=swatches('storm-'+('return' if final else 'outbound'));colors+=sum(rows,[])
        landscape(final, rows, patterns)
    write_atlas(patterns)
    (GEN/'storm_solid.inc').write_text(f'#define SURFACE_COUNT {len(tiles)//16}\n'
        +'static '+array('surface_tiles',tiles))
    (GEN/'storm_inks.inc').write_text('static '+array('storm_inks',[r//8+(g//8)*32+(b//8)*1024 for r,g,b in colors],'uint16_t'))
if __name__=='__main__':main()

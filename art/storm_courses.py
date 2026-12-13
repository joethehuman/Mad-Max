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
# S stone, M shuttle, V lift, C fracture, T threshold.
FIRST = [
    # A rising street and the first safety shelf. Learn one carrier and one crack.
    ('S',  0, 176, 104,   0),  # 0
    ('S', 40, 144, 104,   0),  # 1
    ('M', 32,  48,  96,  30),  # 2
    ('S', 32, 144,  88,   0),  # 3
    ('S', 40, 144,  96,   0),  # 4
    ('M', 32,  48,  96,   6),  # 5
    ('S', 40, 152, 104,   0),  # 6
    ('C', 40,  48, 104,   0),  # 7
    ('S', 24, 152,  96,   0),  # 8
    # The first lift. Cross two linked shuttles, then two short fractures.
    ('M', 40,  48,  96,  44),  # 9
    ('S', 40, 144, 104,   0),  # 10
    ('V', 40,  48,  96,  84),  # 11
    ('S', 40, 136,  96,   0),  # 12
    ('S', 40,  72,  88,   0),  # 13
    ('M', 32,  48,  96,  18),  # 14
    ('M', 40,  48, 104,  26),  # 15
    ('S', 40, 152, 112,   0),  # 16
    ('C', 40,  40, 104,   0),  # 17
    ('C', 24,  40,  96,   0),  # 18
    ('S', 24, 144,  88,   0),  # 19
    # Last catch below the broken stair. Alternate which ledge moves first.
    ('S', 48, 160,  88,   0),  # 20
    ('C', 32,  48,  88,   0),  # 21
    ('S', 24, 136,  96,   0),  # 22
    ('M', 32,  48, 104,  40),  # 23
    ('C', 32,  48, 104,   0),  # 24
    ('S', 24, 168,  96,   0),  # 25
    ('S', 40, 128,  88,   0),  # 26
    ('C', 32,  40,  96,   0),  # 27
    ('M', 32,  48, 104,   8),  # 28
    ('S', 32, 136, 104,   0),  # 29
    # A short crossing in three beats, then a lift into a falling slab.
    ('S', 40, 144,  96,   0),  # 30
    ('M', 32,  48,  88,  52),  # 31
    ('C', 40,  40,  96,   0),  # 32
    ('M', 32,  48, 104,  14),  # 33
    ('S', 40, 152, 112,   0),  # 34
    ('S', 40, 136,  96,   0),  # 35
    ('V', 40,  48,  96,  19),  # 36
    ('C', 40,  40, 104,   0),  # 37
    ('S', 24,  80,  96,   0),  # 38
    ('S', 40, 136,  88,   0),  # 39
    # Two triples with one roof between them. One last jump to the light.
    ('S', 48, 144,  96,   0),  # 40
    ('C', 40,  40, 104,   0),  # 41
    ('V', 24,  48,  96,  61),  # 42
    ('M', 32,  48,  88,  32),  # 43
    ('S', 40, 160,  96,   0),  # 44
    ('M', 32,  48,  88,  46),  # 45
    ('C', 40,  40,  96,   0),  # 46
    ('C', 32,  40, 104,   0),  # 47
    ('S', 40, 128, 112,   0),  # 48
    ('T', 40, 128, 104,   0),  # 49
]

FINAL = [
    # Reprise. A descending pair, a rising pair and a short run of three.
    ('S',  0, 184, 104,   0),  # 0
    ('S', 48, 168,  96,   0),  # 1
    ('M', 40,  48,  88,  42),  # 2
    ('C', 40,  48,  96,   0),  # 3
    ('S', 40, 176, 112,   0),  # 4
    ('S', 48, 152,  96,   0),  # 5
    ('V', 48,  48,  96,  22),  # 6
    ('M', 40,  48,  88,  26),  # 7
    ('S', 48, 160,  96,   0),  # 8
    ('C', 48,  40,  96,   0),  # 9
    ('M', 40,  48, 104,  56),  # 10
    ('C', 40,  40,  96,   0),  # 11
    ('S', 32, 160,  96,   0),  # 12
    # Four across the river. Two quick breaks, then climb to the high roof.
    ('S', 56, 152,  96,   0),  # 13
    ('M', 40,  48,  88,   8),  # 14
    ('V', 48,  48,  96, 100),  # 15
    ('C', 48,  40, 104,   0),  # 16
    ('M', 40,  48, 104,   4),  # 17
    ('S', 40, 152,  96,   0),  # 18
    ('S', 56, 160,  88,   0),  # 19
    ('C', 56,  40,  96,   0),  # 20
    ('C', 40,  40,  96,   0),  # 21
    ('S', 40, 160, 104,   0),  # 22
    ('S', 48,  80,  88,   0),  # 23
    ('S', 56, 168,  80,   0),  # 24
    # Five from the rooftop, a breath, then climb against the shuttles.
    ('M', 48,  48,  96,  32),  # 25
    ('C', 48,  40, 104,   0),  # 26
    ('V', 32,  48,  96,  38),  # 27
    ('M', 40,  48,  96,   2),  # 28
    ('C', 40,  40,  88,   0),  # 29
    ('S', 48, 192,  96,   0),  # 30
    ('S', 56, 152, 104,   0),  # 31
    ('M', 40,  48,  96,  24),  # 32
    ('M', 48,  48,  88,  36),  # 33
    ('C', 40,  48,  96,   0),  # 34
    ('S', 40,  80, 104,   0),  # 35
    ('S', 56, 168, 104,   0),  # 36
    # A long drop to the lift and a broken staircase back to the high ground.
    ('S', 56, 152,  96,   0),  # 37
    ('V', 48,  48,  96, 105),  # 38
    ('M', 48,  48, 104,  10),  # 39
    ('C', 40,  40,  96,   0),  # 40
    ('C', 40,  40,  88,   0),  # 41
    ('S', 40, 168,  80,   0),  # 42
    ('S', 56, 160,  96,   0),  # 43
    ('M', 48,  48, 104,  48),  # 44
    ('C', 48,  40, 104,   0),  # 45
    ('V', 32,  48,  96, 112),  # 46
    ('S', 48, 168,  96,   0),  # 47
    ('S', 56, 176,  88,   0),  # 48
    # Three, then five. Catch the high shuttle and spring off the last fracture.
    ('M', 48,  48,  96,  36),  # 49
    ('V', 40,  48,  96,  39),  # 50
    ('C', 40,  48, 104,   0),  # 51
    ('S', 40, 160, 112,   0),  # 52
    ('S', 48, 152,  96,   0),  # 53
    ('C', 48,  40,  88,   0),  # 54
    ('M', 40,  48,  96,  12),  # 55
    ('V', 40,  48,  96,  92),  # 56
    ('C', 48,  40, 104,   0),  # 57
    ('M', 32,  48,  96,  38),  # 58
    ('S', 40, 112,  88,   0),  # 59
    ('C', 56,  40,  96,   0),  # 60
    ('T', 48, 160, 104,   0),  # 61
]

# Four Easy restart sites and one Medium site. The tape records only
# the ordinal, so existing saves follow the same fifth or halfway point.
CHECKPOINTS = ((8,19,29,39,25), (12,24,36,48,30))


def geometry(final):
    main, extra = [], []
    end = 0
    for kind, gap, width, y, phase in (FINAL if final else FIRST):
        x = end + gap
        main.append((x, width, y, kind, phase))
        end = x + width
    if not final:
        for i, width in ((3,72), (20,104)):
            launch = main[i][0] + main[i][1]
            extra.append((launch-8, width, 120, 'S', 0))

    # The low six bits are the main index. Bit 6 selects a lower shelf.
    assert len(main) <= 64 and len(FIRST) <= len(FINAL)
    for x,w,y,kind,phase in main + extra:
        assert not ((x | w | y) & 7) and 80 <= y <= 120
        if kind in ('M','V'):
            assert w == 48
        if kind == 'V':
            # One contiguous six-cell strip, even on a camera reversal.
            assert y == 96 and x % 256 + w <= 256
            # Only lift patterns share VRAM with the bottom of the door.
            # Leave room for prefetch and a reversal under pursuit.
            assert main[-1][0] - x - w >= 448
    for i in CHECKPOINTS[final]:
        assert main[i][3] == 'S' and main[i][1] >= 128
    return main, extra


def course_headers():
    lines=['/* Authored by art/storm_courses.py. */']
    for final in (False,True):
        main,extra=geometry(final)
        name='last' if final else 'first'
        anchors = CHECKPOINTS[final]
        for label, values in [('SECTORS', (0, *anchors[:4])), ('CHECKPOINTS', anchors)]:
            lines.append(f'#define {name.upper()}_{label} {{' + ','.join(map(str, values)) + '}')
        for key,group in [('steps',main),('shelves',extra)]:
            if not group:continue
            lines.append(f'static const Rock {name}_{key}[] = {{')
            for n,(x,width,y,kind,phase) in enumerate(group):
                typ={'S':'SOLID','M':'MOVER','C':'CRUMBLE','T':'THRESHOLD','V':'LIFT'}[kind]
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
# Keys are the existing platform IDs. The two low shelves are 64 and 65.
OUTCROPS = (
    {
         0: 'RQKCDES ADGIHFPB MGIHN T J',
         1: 'RDES MGIHPB ROFLPB MN',
         3: 'MGIHPB RQKB ROFLPS RS',
         4: 'ADPB AOFPB RCQB AQKCS',
         6: 'MGIHFES RCKB AOFPB RQS',
         8: 'ADGHPB MGIHPB T RDES TJ',
        10: 'MGIHFES RCKOFPB RCQB',
        12: 'MGIHFES J RCDGIHFPB',
        13: 'MGIIHPB RS',
        16: 'MGIHN RCKB RCDES RQKB T',
        19: 'AQKCS MGIHPB ACDES RS',
        20: 'RCQB MGIHN RQKCDES RS AB',
        22: 'MFGIHLFN RCKB J RCQB',
        25: 'MGIIHPB AKDFLFPB AOFPB J',
        26: 'MGIIHPB ADGHPB T J T',
        29: 'MGIHN MFGIHLFN RCQB',
        30: 'RCDGIHFPB RQS ROFPB J',
        34: 'MGIHN ADPB AOFPB RCQB J',
        35: 'ADGIHFPB AKDFLFLPB',
        38: 'RCDFFES RQS',
        39: 'RQKCDES MFGIHLFN T J',
        40: 'AB ADGIHFES MGIHES RS',
        44: 'MGIHFES MFGIHLFN AQKCS',
        48: 'MGIHFES ACDES ADPB',
        49: 'AQKCS ADGIHFPB RS T',
        64: 'ADPB RCKB J',
        65: 'RCKB J MES AQKCS',
    }, {
         0: 'AOFLFES ADGIHFPB MN AB RCQB',
         1: 'MGIHN MGIHFES AKDFES ACB',
         4: 'ADGHPB MGIHFES MGIHES MN J',
         5: 'MGIHFES AOFPB ROFPB TJ',
         8: 'AQCKS MGIHFES RQDFLFPB',
        12: 'MGIHES RS ACB MLFN ADFES',
        13: 'MGIHN AOFPB RQS RCQB TJ',
        18: 'ROFGIHFPS RCDFFES RS J',
        19: 'AOFLFES AQCKS MGIIHPB J',
        22: 'ADGIHFES RDES AON AOFPB',
        23: 'ADGHPB RCKB',
        24: 'AQKCS ACDES MGIHPB AOFPB',
        30: 'ADGHPB RCKB ROFPB AKDFLFLPB',
        31: 'AON RDES MGIHPB AKDFES',
        35: 'MGIHES ADPB',
        36: 'MGIHFES RQDFLFPB AQCKS J',
        37: 'MGIIHPB AOFLFES MES TJ',
        42: 'AQCKS MGIHPB ROFLPS J MN T',
        43: 'RCDGIHFPB RQKCDES MN T J',
        47: 'ADGIHFES AOFLFES ROFLPB',
        48: 'ADPB ROFGIHFPS RCKB MN RS T',
        52: 'RQKCDES RCDGIHFPB MN RS',
        53: 'ADGIHFES RCDES RCKB J T',
        59: 'RCDGIHFPB AQKCS',
        61: 'MGIHES MGIHN T AOFLFES J',
    }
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
        main, shelves = geometry(final)
        offsets = [0] * (64 + len(shelves))
        rocks = dict(enumerate(main))
        rocks.update(enumerate(shelves, 64))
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
    tide=[round(-8*math.cos(i*math.pi/64)) for i in range(128)]
    assert max(abs(n-tide[i-1]) for i,n in enumerate(tide))==1
    # Store the first obstructing shelf row for every fragment so a
    # simultaneous jump and break never needs a per-tile shelf search.
    limits=[]
    for final in (False,True):
        main,shelves=geometry(final)
        offsets=[]
        for i,(x,w,y,kind,_) in enumerate(main):
            if kind!='C':continue
            assert w<=56
            starts[int(final)][i]=len(limits)
            for pos in range(x,x+w,8):
                levels=[sy//8 for sx,sw,sy,sk,_ in shelves if sk=='S' and sy>y and sx<=pos<sx+sw]
                limits.append(min(levels,default=18))
    (GEN/'storm_tiles.h').write_text('\n'.join(macros)+'\n')
    (GEN/'storm_mover.inc').write_text('static '+array('moving_cells',motion)
        +'static '+array('lift_cells',lifts)+'static '+array('lift_motion',tide,'int8_t')
        +'static '+array('fall_limits',limits)+'static '+array('face_cells',faces)+'static '+array('rock_profiles',columns)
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

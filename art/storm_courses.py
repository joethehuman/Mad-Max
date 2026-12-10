"""Editable native pixel motifs and landing sequences for the two storm courses.

Run with the build Python after editing. All cells are 8x8 at native resolution.
The build reads registered 1x Aseprite masters and emits per-sector CGB graphics.
"""
from pathlib import Path
import random
import sys
import numpy as np
from PIL import Image
from first_run import pack_tile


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

sys.path.insert(0,str(ROOT/'tools'))
from export_ase import frames
from gameplay_inks import exact_cells, swatches
from palette import array, tilebytes

GEN=ROOT/'build/gen'
def master(name):
    return [im for im,_ in frames(ROOT/'art/runner'/(name+'.aseprite'))]

def surfaces():
    art=master('Storm surfaces')
    def indexed(im):
        a=np.asarray(im);return Image.fromarray(np.uint8((a[:,:,0]//85)*(a[:,:,3]>127)))
    _,_,fine,split,opened,edge,_,_=map(indexed,art)
    cells={};macros=[]
    def add(im,x=0,y=0):
        bits=pack_tile(im.crop((x,y,x+8,y+8)));return cells.setdefault(bits,len(cells))
    def name(key,im,x=0,y=0):macros.append(f'#define {key} {add(im,x,y)}')
    name('VOID_TILE',Image.new('L',(8,8)))
    name('STORM_EDGE',edge)
    body=Image.new('L',(8,8),1);body.paste(edge.crop((0,0,4,8)).resize((8,8),Image.Resampling.NEAREST))
    name('STORM_BODY',body)
    for label,img in [('FINE',fine),('SPLIT',split),('OPEN',opened)]:
        name('CRACK_'+label+'_L',img);name('CRACK_'+label+'_R',img,8)
    # Each eight-pixel face joins two depth marks. The course map chooses
    # neighboring marks per landing, so the underside never restarts mid-rock.
    atlas=indexed(master('Fracture faces')[0])
    pairs=[(0,1),(1,0),(1,1),(1,2),(2,1),(2,2),(2,3),(3,2),(3,3),(0,0),(1,1),(2,2)]
    faces=[add(atlas,i*8,y) for i in range(len(pairs)) for y in (0,8,16,24)]
    columns=[];starts=[]
    for final in (False,True):
        offsets=[]
        main,shelves=geometry(final)
        for group in (main,shelves):
            for x,width,height,kind,phase in group:
                offsets.append(len(columns) if kind in ('S','T') else 0)
                if kind not in ('S','T'):continue
                rng=random.Random(x+101*height+int(final))
                n=width//8;depth=0
                for j in range(n):
                    # Make both lips thin and keep lower rescue shelves clear of the screen edge.
                    limit=min(3,(143-height)//9,n-1-j)
                    choices=[i for i,(left,right) in enumerate(pairs)
                             if left==depth and right<=limit and (j!=0 or left!=right)]
                    profile=rng.choice(choices)
                    columns.append(profile*4);depth=pairs[profile][1]
            if group is main:
                # Extra shelves use IDs starting at EXTRA (64) in the controller.
                offsets.extend([0]*(64-len(main)))
        starts.append(offsets)
    motion=[]
    for original in master('Drifting shards'):
        mover=indexed(original)
        for shift in range(8):
            im=Image.new('L',(40,16));im.paste(mover,(shift,0))
            motion.extend(add(im,x,y) for y in (0,8) for x in range(0,40,8))
    assert len(cells)<=128, len(cells)
    (GEN/'storm_tiles.h').write_text('\n'.join(macros)+'\n')
    (GEN/'storm_mover.inc').write_text('static '+array('moving_cells',motion)
        +'static '+array('face_cells',faces)+'static '+array('rock_profiles',columns)
        +'static '+array('first_faces',starts[0],'uint16_t')+'static '+array('last_faces',starts[1],'uint16_t'))
    return b''.join(cells),art[5].crop((0,0,8,8))

def composite(background,over,palettes):
    # Choose among ramps that preserve EVERY uncovered native background pixel.
    base=np.asarray(background.convert('RGB')).reshape(64,3)
    rgba=np.asarray(over).reshape(64,4);covered=rgba[:,3]>127
    candidates=[]
    for ink,row in enumerate(palettes[:7]):
        pal=np.asarray(row,int)
        if not (base[~covered,None]==pal).all(2).any(1).all():continue
        target=np.where(covered[:,None],rgba[:,:3],base)
        dist=((target[:,None]-pal)**2)@np.array([2,4,2])
        indices=dist.argmin(1)
        assert np.array_equal(pal[indices][~covered],base[~covered])
        candidates.append((dist.min(1).sum(),ink,indices))
    if not candidates:raise ValueError('Overlay changed a background color')
    _,ink,indices=min(candidates,key=lambda v:(v[0],v[1]))
    return tilebytes(indices),ink

def sector_data(final,sector,sky,edge,rows):
    last=geometry(final)[0][-1][0]//8-2
    door=master('Ward opening' if final else 'Empty opening')[0]
    key=int(final)*5+sector
    bg=exact_cells(sky,rows[:2],'sky')
    sections={}
    for mode,width,height in [('sky',32,10),('edge',32,10)]+([('door',11,13)] if sector==4 else []):
        patterns=[];attrs=[]
        for x in range(width):
            col=((last+x)%32 if mode=='door' else x)*8
            for y in range(height):
                if mode=='sky':tile,ink=bg[y*32+x]
                else:
                    base=sky.crop((col,y*8,col+8,y*8+8)) if y<10 else Image.new('RGB',(8,8),rows[3][0])
                    over=door.crop((x*8,y*8,x*8+8,y*8+8)) if mode=='door' else edge
                    tile,ink=composite(base,over,rows)
                patterns.extend(tile);attrs.append(ink)
        sections[mode]=(patterns,attrs)
    code=f'#pragma bank {184+key}\n#include "storm_landscape.h"\n'
    for mode,(bits,attrs) in sections.items():
        code+='static '+array(mode+'_bits',bits)+'static '+array(mode+'_inks',attrs)
    code+=f'#define SECTOR_COLUMN storm_sector_{key}\n'
    if sector==4:code+='#define WITH_OPENING\n'
    (GEN/f'storm_sector_{key}.c').write_text(code+'#include "storm_sector.inc"\n')

def main():
    course_headers()
    GEN.mkdir(exist_ok=True,parents=True)
    tiles,edge=surfaces();colors=[]
    for final in (False,True):
        rows=swatches('storm-'+('return' if final else 'outbound'));colors+=sum(rows,[])
        skies=master('Return skies' if final else 'Outbound skies')
        tinted=edge.copy();pix=tinted.load()
        for y in range(8):
            for x in range(8):
                v=pix[x,y];pix[x,y]=(*rows[2][v[0]//85],v[3])
        for n,sky in enumerate(skies):sector_data(final,n,sky,tinted,rows)
    (GEN/'storm_solid.inc').write_text(f'#define SURFACE_COUNT {len(tiles)//16}\nstatic '+array('surface_tiles',tiles))
    (GEN/'storm_inks.inc').write_text('static '+array('storm_inks',[r//8+(g//8)*32+(b//8)*1024 for r,g,b in colors],'uint16_t'))
if __name__=='__main__':main()

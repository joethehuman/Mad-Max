import sys, json, struct, os
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw
def arr(n,vals,t='uint8_t',storage='const'):
    vals=list(vals)
    return f'{storage} {t} {n}[] = {{' + ','.join(map(str,vals))+'};\n'
def cfile(p,s,bank=None):
    Path(p).write_text((f'#pragma bank {bank}\n' if bank else '')+'#include <gb/gb.h>\n'+s)
from max_swatches import PALS as pals
import journey_actors
rgb=lambda c:int(c[0:2],16)//8+(int(c[2:4],16)//8)*32+(int(c[4:6],16)//8)*1024
def bits(cell):
    return bytes(q for y in range(0,64,8) for q in [sum(((cell[y+i]>>b)&1)<<(7-i) for i in range(8)) for b in (0,1)])
def solve_row(px,y):
    px={(x,yy):c for (x,yy),c in px.items() if y<=yy<y+8}
    if not px:return []
    keys=sorted({(x,c) for (x,yy),c in px.items()})
    covers={}
    for x0 in range(25):
      for p,pal in enumerate(pals):
        k=sum(1<<i for i,(x,c) in enumerate(keys) if x0<=x<x0+8 and c in pal)
        if k:covers[k]=x0,p
    masks=sorted(covers,key=int.bit_count,reverse=True)
    useful=[]
    for k in masks:
        if not any(k&m==k for m in useful):useful.append(k)
    buckets=[[k for k in useful if k>>j&1] for j in range(len(keys))]
    @lru_cache(None)
    def solve(rem,n):
        if not rem:return ()
        if n==0:return None
        opts=min((buckets[j] for j in range(len(keys)) if rem>>j&1),key=len)
        for m in sorted(opts,key=lambda m:-(m&rem).bit_count()):
            rest=solve(rem&~m,n-1)
            if rest is not None:return (m,)+rest
        return None
    for n in range(1,11):
        sol=solve((1<<len(keys))-1,n)
        if sol:break
    assert sol, y
    out=[]
    for m in sol:
        x0,p=covers[m]; tile=[]
        for yy in range(y,y+8):
            for xx in range(x0,x0+8):
                c=px.get((xx,yy))
                tile.append(pals[p].index(c)+1 if c in pals[p] else 0)
                if c in pals[p]:del px[xx,yy]
        out.append((x0,y,p,bits(tile)))
    assert not px
    return out
# These box layouts leave three OBJ slots on every scanline for a swallow.
# The master supplies every actual pixel. Reject a stale cover at build time.
skate_boxes=json.loads(Path('../../tools/skate_layout.json').read_text())
def cover(d,boxes):
    pending=dict(d)
    parts=[]
    for x,y,p in boxes:
        tile=[]
        for yy in range(y,y+8):
            for xx in range(x,x+8):
                c=pending.get((xx,yy))
                if c in pals[p]:
                    tile.append(pals[p].index(c)+1)
                    del pending[xx,yy]
                else:tile.append(0)
        assert any(tile)
        parts.append((x,y,p,bits(tile)))
    assert not pending
    return parts

im=Image.open('../final-atlas.png').convert('RGBA')
assert im.size==(256,400)
# Export all user-authored cels, using only lossless OBJ splitting before the hardware RGB555 conversion.
fmap=json.loads(Path('../../art/animation-map.json').read_text())['frames']
parts=[]; packstats=[]
for i,f in enumerate(fmap):
    x,y,w,hh=f['rect']; sub=im.crop((x,y,x+w,y+hh))
    d={(xx,yy):'%02X%02X%02X'%v[:3] for yy in range(40) for xx in range(32) if (v:=sub.getpixel((xx,yy)))[3]}
    assert all(v[3] in (0,255) for v in sub.getdata())
    boxes=skate_boxes.get(str(i))
    out=cover(d,boxes) if boxes else sum((solve_row(d,j) for j in range(0,40,8)),[])
    sl=max(sum(y<=row<y+8 for x,y,p,b in out) for row in range(40))
    if boxes:assert sl<=7 and len(out)<=32
    packstats.append({'pose':i+1,'oam':len(out),'scanline':sl})
    assert len(out)<=40 and sl<=10
    recon={}
    for x,y,p,data in out:
        for j in range(8):
            for k in range(8):
                z=7-k; v=((data[j*2]>>z)&1)+2*((data[j*2+1]>>z)&1)
                if v:recon[x+k,y+j]=pals[p][v-1]
    assert d==recon
    parts.append((out,f['anchor']))
decl=[]; table=[]
for i,(out,(ax,ay)) in enumerate(parts):
    decl.extend([f'extern const uint8_t p{i}[], t{i}[];'])
    table.append('{'+f'{1+i//10},{len(out)},{ax},{ay},p{i},t{i}'+'}')
for base in range(0,len(parts),10):
    # Patterns lead each bank and are whole 16-byte tiles for CGB DMA.
    s=coords=''
    for i,(out,anchor) in enumerate(parts[base:base+10],base):
        coords+=arr('p'+str(i),(v for x,y,p,b in out for v in (x,y,p)))
        s+=arr('t'+str(i),(v for x,y,p,b in out for v in b))
    cfile(f'pose{base//10}.c',s+coords,1+base//10)
# Scene-specific Max descriptors follow the original 50. Append each tile payload
# outside the action stream. These poses keep their regular GBDK uploads.
for i in journey_actors.MAX_POSES:
    x,y,w,h = fmap[i]['rect']
    alt = journey_actors.parts('max', i, im.crop((x,y,x+w,y+h)))
    ax,ay = fmap[i]['anchor']
    assert len(alt) <= 24
    decl.append(f'extern const uint8_t jp{i}[], jt{i}[];')
    table.append(f'{{{1+i//10},{len(alt)},{ax},{ay},jp{i},jt{i}}}')
    with Path(f'pose{i//10}.c').open('a') as unit:
        unit.write(arr(f'jp{i}', (v for xx,yy,p,_ in alt for v in (xx,yy,p))))
        unit.write(arr(f'jt{i}', (v for _,_,_,tile in alt for v in bits(tile))))
cfile('sheet.c','#include "game.h"\n'+'\n'.join(decl)+'\nconst Pose poses[]={'+','.join(table)+'};\n'+arr('pal', (v for p in pals for v in (0,*(rgb(c) for c in p))),'uint16_t'))
Path('packing-report.json').write_text(json.dumps(packstats,indent=2))

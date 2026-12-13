"""Pack Max’s pinned, standing and running cels at native scale for the gym."""
from functools import lru_cache
import json
from PIL import Image
from export_ase import frames as ase_frames

# The two school-enemy palettes are unused in the gym; the old Max slot is the third.
# Closest shared shades for the moving cels. Pose geometry and transparency are unchanged.
COLORS=(('984030','d87840','f8c098'),('282038','278eb5','e4c345'),('282038','384860','f0e8d8'))
SLOTS=(1,2,4)
SHADES={'d88868':'d87840','a0d0e8':'278eb5','304878':'384860'}
BOUND_WORLD=(124,88)

def load(root):
    frames=json.loads((root/'art/animation-map.json').read_text())['frames']
    im=Image.open(root/'build/final-atlas.png').convert('RGBA')
    pinned,_=next(ase_frames(root/'art/piggy/Max pinned.aseprite'))
    assert pinned.size==(32,40)
    cels=[pinned]
    for i in (0,12,15):
        x,y,w,h=frames[i]['rect']; assert frames[i]['anchor']==[16,36]
        cels.append(im.crop((x,y,x+w,y+h)))
    out=[]
    for cel in cels:
        w,h=cel.size
        out.append({(xx,yy):bytes(p[:3]).hex() for yy in range(h) for xx in range(w)
                    if (p:=cel.getpixel((xx,yy)))[3]})
    return out

# Below the truss and lights, the three banner palettes hold Max's
# jacket, skin and hair. Her trainers reuse the cool doorway palette.
WALL_PALETTES=(
    ('252940','282038','984030','f8c098'),
    ('252940','282038','278eb5','384860'),
    ('252940','282038','984030','d87840'),
)
WALL_GROUPS=[tuple((*bytes.fromhex(ink),255) for ink in pal) for pal in WALL_PALETTES]


def bound_base(cell,ox,oy,slot,groups,master,accents):
    group=groups[slot]
    keys=[(ox+i%8-BOUND_WORLD[0]+16,oy+i//8-BOUND_WORLD[1]+36) for i in range(64)]
    if not any(k in master for k in keys):
        return slot,[group.index(c) for c in cell]
    exposed={c for c,k in zip(cell,keys) if k not in master}
    target=[(*bytes.fromhex(master[k]),255) if k in master else c for c,k in zip(cell,keys)]
    available=[groups[3],*WALL_GROUPS]
    choices=[(slot,group)]+[(3+i,g) for i,g in enumerate(available) if exposed.issubset(g)]
    # Prefer the fewest overlay objects, then the least overdraw. Two gold
    # sleeve pixels can otherwise require an entire extra object per arm.
    def cost(pair):
        remaining={k:master[k] for k,c in zip(keys,target) if c not in pair[1]}
        return len(row(remaining,oy-52)),len(remaining)
    slot,group=min(choices,key=cost)
    packed=[]
    for k,c in zip(keys,target):
        if c not in group:
            accents[k]=master[k]
            c=min(group,key=lambda ink:sum((a-b)**2 for a,b in zip(ink,c)))
        packed.append(group.index(c))
    return slot,packed

def row(pixels,y,palettes=COLORS,starts=range(-2,32)):
    # Small exact interval cover: layer ink groups without allocating whole blank OAM
    # tiles. Identical dark outline colors can live in either neighboring palette.
    pts={(x,yy):v for (x,yy),v in pixels.items() if y<=yy<y+8}
    keys=sorted({(x,c) for (x,_),c in pts.items()})
    if not keys:return []
    available={}
    for x0 in starts:
        for p,pal in enumerate(palettes):
            mask=sum(1<<j for j,(x,c) in enumerate(keys) if x0<=x<x0+8 and c in pal)
            if mask:available[mask]=(x0,p)
    keep=[]
    for m in sorted(available,key=int.bit_count,reverse=True):
        if not any(m&k==m for k in keep):keep.append(m)
    options=[[k for k in keep if k>>j&1] for j in range(len(keys))]
    @lru_cache(None)
    def solve(rem,n):
        if not rem:return ()
        if not n:return None
        choices=min((options[j] for j in range(len(keys)) if rem>>j&1),key=len)
        for m in sorted(choices,key=lambda k:-(k&rem).bit_count()):
            tail=solve(rem&~m,n-1)
            if tail is not None:return (m,)+tail
    for n in range(1,11):
        masks=solve((1<<len(keys))-1,n)
        if masks is not None:break
    assert masks is not None
    parts=[]
    for m in masks:
        xx,p=available[m];pal=palettes[p];tile=[]
        for dy in range(8):
            for dx in range(8):
                k=xx+dx,y+dy
                if pts.get(k) in pal:tile.append(pal.index(pts.pop(k))+1)
                else:tile.append(0)
        parts.append((xx,y,p,tile))
    assert not pts
    return parts

def encode(masters,tile):
    patterns={};alternates={};cels=[]
    for master in masters:
        pixels={k:SHADES.get(c,c) for k,c in master.items()}
        # Align the object strips to the native scanline grid at both feet anchors.
        parts=[]
        for y in range(-4,40,8):
            strip=row(pixels,y)
            assert len(strip)<=8
            for x,y,p,indices in strip:
                key=tile(indices)
                if key not in alternates:
                    idx=patterns.setdefault(key,len(patterns))
                    for flip in (0,32,64,96):
                        ys=range(7,-1,-1) if flip&64 else range(8)
                        xs=range(7,-1,-1) if flip&32 else range(8)
                        alt=tile([indices[yy*8+xx] for yy in ys for xx in xs])
                        alternates.setdefault(alt,(idx,flip))
                idx,flip=alternates[key]
                parts.extend((x+16,y+4,idx,SLOTS[p]|flip|8))
        cels.append([len(parts)//4,*parts])
    assert len(patterns)<=128, ('Max OBJ pool',len(patterns))
    return [v for pat in patterns for v in pat],cels


def check_release(poses,eleven):
    """Prove the fixed two-actor release works without flicker for every tick."""
    el=[88+y for x,y,i in zip(*[iter(eleven[1:])]*3)]
    peak=pieces=0
    for t in range(233):
        feet=min(120,88+t);run=max(0,t-48)
        pose=2+((run>>2)&1) if run else 1
        ys=el+[feet+y-40 for x,y,i,p in zip(*[iter(poses[pose][1:])]*4)
               if run<58 and 124+run+x-32<160 and feet+y-40<120]
        peak=max(peak,max(sum(y<=scan<y+8 for y in ys) for scan in range(120)))
        pieces=max(pieces,len(ys))
    assert peak<=10 and pieces<=40, ('Piggy Back exit OAM',peak,pieces)
    print(f'Piggy Back: Max exit verified at {peak}/10 per line and {pieces}/40 objects')

from itertools import combinations
from functools import lru_cache
import hashlib,json
import numpy as np
from PIL import Image
from palette import BUILD,ROOT,tilebytes

def write_vram(data,address,values):
    for offset in range(0,len(values),240):
        p=address+offset;c=values[offset:offset+240];data.extend((p&255,p>>8,len(c)));data.extend(c)

def update_patterns(data, base_address, updates):
    start = 0
    block = bytearray()
    for index, pattern in sorted(updates):
        address = base_address + index * 16
        if address != start + len(block):
            write_vram(data, start, block)
            start = address
            block = bytearray()
        block.extend(pattern)
    write_vram(data, start, block)

def rgb(s):
    return sum(((int(s[k:k+2],16)>>3)<<(5*i)) for i,k in enumerate((0,2,4)))
def palette(*cs):return tuple(rgb(c) for c in cs)
def working(bg,obj):
    covers=[(set().union(*(obj[p] for p in group)),group) for n in range(9) for group in combinations(range(8),n)]
    @lru_cache(None)
    def spill(s):
        return next((group for cover,group in covers if s<=cover),None)
    @lru_cache(None)
    def score(inks,p):
        m=inks.difference(p);v=spill(m);return (100 if v is None else len(v),len(m))
    @lru_cache(None)
    def choose(inks):return min(range(len(bg)),key=lambda k:score(inks,bg[k]))
    return spill,score,choose
def schedule(sprites,palette_jobs):
    initial=sprites[:40];jobs=list(palette_jobs);slotline=[s[0]-16+7 for s in initial]
    for s in sprites[40:]:
        k=min(range(40),key=slotline.__getitem__)
        jobs.append((max(4,slotline[k]),s[0]-16-2,k,bytes(s)))
        slotline[k]=s[0]-16+7
    # Earliest deadline first. HBlank writes change only expired objects.
    remaining=sorted(jobs,key=lambda e:e[1]);steps=[]
    last=-5
    for line in range(3,142):
        if line-last<2:continue
        k=next((k for k,j in enumerate(remaining) if j[0]<=line),None)
        if k is None:continue
        start,due,op,data=remaining.pop(k)
        if due<line:raise ValueError(('raster schedule',line,start,due,op))
        last=line
        steps.extend((line,op,*data))
    if remaining:raise ValueError(('unscheduled',remaining))
    return bytes([len(initial)])+b''.join(bytes(s) for s in initial)+bytes([len(steps)//6])+bytes(steps)

def encode_levitation():
    art=json.loads((ROOT/'art/levitation-palettes.json').read_text());base=[tuple(int(v,16) for v in q) for q in art['palettes_rgb555']]
    topobj=[tuple(v for v in row if v!=base[0][0]) for row in base[:5]]+[base[5][:3],(base[5][3],*base[6][:2]),(*base[6][2:],base[0][0])]
    low=base[:];low[2]=palette('282828','382820','503028','684038');low[3]=palette('783830','b86848','e89868','f0b080');low[7]=palette('282020','483028','684030','885838')
    objlow=topobj.copy();objlow[1]=palette('602828','883828','a04830');objlow[2]=palette('884830','b06848','c88860')
    scriptpal=[low[n] for n in (2,3,7)]+[(0,*objlow[n]) for n in (1,2)]
    (BUILD/'gen'/'witness_inks.c').write_text('#include "game.h"\nconst uint16_t witness_inks[] = {'+','.join(str(x) for p in scriptpal for x in p)+'};\n')
    regions=[2,3,7,9,10]
    sheet=Image.open(BUILD/'rise.png').convert('RGB');meta=json.loads((BUILD/'rise.json').read_text())['frames']
    pages=[[bytes(360),bytes(360)] for _ in range(2)];live={};plates=[];accents=[];frames=[]
    object_pages = [{}, {}]
    _,upper_cost,_=working(base,topobj)
    for i,entry in enumerate(meta):
        r=entry['frame'];x,y=r['x'],r['y'];frame=np.array(sheet.crop((x,y,x+160,y+144)));frames.append(frame)
        if (frame%8).any():raise ValueError('Non-native ink')
        pix=(frame>>3)@np.array([1,32,1024]);tiles=pix.reshape(18,8,20,8).transpose(0,2,1,3).reshape(360,8,8)
        kws=[frozenset(t.ravel()) for t in tiles]
        upper=[(s,min(upper_cost(s,p)[0] for p in base[:7])) for s in kws[:240]]
        over=[(s,n) for s,n in upper if n];cands=sorted({p for s,_ in over for p in combinations(sorted(s),4)})
        accent=min(cands,key=lambda p:sum(min(n,upper_cost(s,p)[0]) for s,n in over)) if cands else base[7]
        top=base[:7]+[accent];accents.extend(accent)
        sets=[(top,topobj,*working(top,topobj)),(low,objlow,*working(low,objlow))]
        used={n:[[],[]] for n in regions};packed=[];sprites=[];rowcount=[0]*18
        page = i % 2
        object_patterns = []
        for j,(t,inks) in enumerate(zip(tiles,kws)):
            row,col=divmod(j,20);side=int(row>=12);bg,obj,spill,score,choose=sets[side];slot=choose(inks);pal=bg[slot]
            remain=np.ones((8,8),bool);codes=np.zeros((8,8),np.uint8)
            for code,v in enumerate(pal):
                m=t==v;codes[m]=code;remain &= ~m
                if slot in used and v!=(top if side else low)[slot][code]:
                    used[slot][side].extend((row*8+np.flatnonzero(m.any(axis=1))).tolist())
            packed.append((tilebytes(codes),slot))
            for h in spill(inks.difference(pal)):
                mask=np.zeros((8,8),np.uint8)
                for code,v in enumerate(obj[h],1):
                    m=(t==v)&remain;mask[m]=code;remain &=~m
                    if h+8 in used and v!=(topobj if side else objlow)[h][code-1]:
                        used[h+8][side].extend((row*8+np.flatnonzero(m.any(axis=1))).tolist())
                object_patterns.append(tilebytes(mask))
                sprites.append((row*8+16, col*8+8, h | (page << 3)))
                rowcount[row]+=1
            assert not remain.any()
        if max(rowcount)>10 or len(sprites)>128:raise ValueError((i,len(sprites),rowcount))
        jobs=[]
        for k,n in enumerate(regions):
            if not used[n][1]:continue
            a=max(used[n][0],default=4);b=min(used[n][1])-1
            jobs.append((max(a,35),b,40+k,bytes(4)))
        # Reuse object tiles already in this inactive VRAM bank. Their palette
        # and position are selected by OAM, so neither affects tile identity.
        previous_objects = object_pages[page]
        distinct_patterns = dict.fromkeys(object_patterns)
        object_tiles = {p: previous_objects[p] for p in distinct_patterns if p in previous_objects}
        unused_slots = iter(sorted(set(range(128)) - set(object_tiles.values())))
        object_updates = []
        for pattern in distinct_patterns:
            if pattern not in object_tiles:
                slot = next(unused_slots)
                object_tiles[pattern] = slot
                object_updates.append((slot, pattern))
        object_pages[page] = object_tiles
        stream=schedule([(y, x, object_tiles[pat], attr)
                         for (y, x, attr), pat in zip(sprites, object_patterns)], jobs)
        pats=list(dict.fromkeys(p for p,_ in packed));free=iter(sorted(set(range(512))-set(live.values())))
        current={p:live.get(p) for p in pats};new={};data=bytearray()
        for pat in pats:
            if current[pat] is None:
                loc=next(free);current[pat]=loc;new[loc]=pat
        live=current
        for bank in (0,1):
            if bank==page:
                update_patterns(data, 0x8000, object_updates)
            update_patterns(data, 0x8800, [((loc & 255) ^ 128, pat)
                                          for loc, pat in new.items() if loc // 256 == bank])
            grid=bytes(((live[p]>>8)<<3)|slot if bank else live[p]&255 for p,slot in packed)
            for row in range(18):
                ss=slice(row*20,row*20+20)
                if i<2 or grid[ss]!=pages[page][bank][ss]:write_vram(data,(0x9c00 if page else 0x9800)+row*32,grid[ss])
            pages[page][bank]=grid;data.extend((0,0))
        data.extend(stream);plates.append((round(entry['duration']*59.7275/1000),data))
        print(i,'objects',len(sprites),'object uploads',len(object_updates),'scanline peak',max(rowcount),'events',stream[1+stream[0]*4],flush=True)
    np.savez_compressed(BUILD/'film-reference.npz',frames=frames,ticks=[t for t,_ in plates])
    return plates,[c for p in base for c in p],accents,[c for p in topobj for c in (0,*p)]

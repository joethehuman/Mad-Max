"""Pack the punch, twining vines and recoil images from their editable master."""
from export_ase import frames

SHAFT, HORIZONTAL = 7,8
LANES=(20,44,68,92,116,140)


def cels(art,inks):
    sheet,_=next(frames(art/'Vines and recoil.aseprite'))
    assert sheet.size==(20*32,32)
    out=[]
    for i in range(20):
        group=1 if i in (9,10) else 2 if i in (11,12) else 3
        pal=[(0,0,0,0),*[tuple(bytes.fromhex(c[1:]))+(255,) for c in inks[group]]]
        im=sheet.crop((i*32,0,i*32+32,32))
        out.append([pal.index(c) for c in im.getdata()])
    return out


def objects(cels,tile,data,cameo_count,base_tiles,obj_base):
    pools=[{},{},{}]
    poses=[]
    banks=[{tuple(raw[i:i+16]):obj_base+i//16 for i in range(0,len(raw),16)} for raw in base_tiles]
    for i,cel in enumerate(cels):
        hall=9<=i<=12
        pool=pools[2 if i>=16 else int(hall)]
        borrowed=banks[int(hall)]
        parts=[]
        for y in range(0,32,8):
            occupied={x for x in range(32) if any(cel[32*j+x] for j in range(y,y+8))}
            while occupied:
                x=min(min(occupied),24)
                # Reuse an existing eight-pixel silhouette when it also covers
                # the next occupied column, regardless of its transparent inset.
                for candidate in range(max(0,x-7),x):
                    key=tile([cel[j*32+k] for j in range(y,y+8) for k in range(candidate,candidate+8)])
                    if (key in borrowed or key in pool) and not any(
                        cel[j*32+k] for j in range(y,y+8) for k in range(candidate,x)
                    ):
                        x=candidate
                        break
                bits=tile([cel[j*32+k] for j in range(y,y+8) for k in range(x,x+8)])
                occupied-=set(range(x,x+8))
                if bits in borrowed:
                    parts.extend((x,y,borrowed[bits]))
                else:
                    idx=pool.setdefault(bits,len(pool))
                    parts.extend((x|128,y,(4 if hall else cameo_count)+idx))
        poses.append([len(parts)//3,*parts])
    text=''
    for name,pool,start in zip(('arena','recoil','defeat'),pools,(cameo_count,4,cameo_count)):
        assert start+len(pool)<=128,(name,start,len(pool))
        text+=data('pig_'+name+'_tiles',[v for bits in pool for v in bits])
        text+=f'const uint8_t pig_{name}_count={len(pool)};\n'
    for i,pose in enumerate(poses):text+=data(f'pig_motion_{i}',pose)
    text+='const uint8_t *const pig_motion[]={'+','.join(f'pig_motion_{i}' for i in range(len(poses)))+'};\n'
    print(f'Fight motion: {len(pools[0])} gym and {len(pools[1])} school OBJ tiles')
    return text


def vines(patterns,maps,master,cels,tile,data):
    """The most common wall tile has two cool inks. A duplicate of both
    preserves the wall while leaving two slots for the lit bark. Other tiles
    retain their palette and can receive a matched, optional OBJ accent."""
    ids={pattern:i for i,pattern in enumerate(patterns)}
    cells=[]
    for phase,map_index in enumerate((0,1,2)):
        for num in range(130):
            vertical=num<90
            x,y=(LANES[num//15]//8,num%15) if vertical else ((num-90)%20,11+(num-90)//20)
            ident,attr=maps[map_index][18*x+y]
            bg=patterns[ident+(128 if attr&8 else 0)]
            # One branching and one shallow turn per sixteen pixels.
            cel=cels[(15 if y&1 else SHAFT) if vertical else (14 if x&1 else HORIZONTAL)]
            pixels=[]
            bark=[]
            covers_max=False
            for j in range(8):
                lo,hi=bg[2*j:2*j+2]
                source_y=24+j if vertical else 8*y+j-67
                for k in range(8):
                    pixels.append(((lo>>(7-k))&1)+2*((hi>>(7-k))&1))
                    protected=phase<2 and (x*8+k-108,y*8+j-52) in master
                    covers_max |= protected
                    bark.append(cel[source_y*32+12+k] if not protected and 0<=source_y<32 else 0)
            palette=attr&7
            # Any uncovered pixel will duplicate its source color exactly.
            # The outline uses the existing wall shadow, exactly as in the
            # object below it. Zero remains transparent in the sprite master.
            duplex=palette==2 and set(p for p,v in zip(pixels,bark) if not v)<={1,2}
            if duplex:
                pixels=[({1:0,2:2,3:3}[v] if v else p-1) for p,v in zip(pixels,bark)]
                palette=1
            elif not vertical:
                # Court markings use the spare palette slot. Keep a shadow
                # under the flesh-colored OBJ wherever all wall inks are needed.
                pixels=[0 if v else p for p,v in zip(pixels,bark)]
            else:
                pixels=[(0 if v==1 else v) if v else p for p,v in zip(pixels,bark)]
            pattern=tile(pixels)
            idx=ids.setdefault(pattern,len(patterns))
            if idx==len(patterns):patterns.append(pattern)
            accent=not duplex and palette!=4 and not covers_max
            cells.extend((ident,attr,idx if idx<128 else idx-128,palette|(8 if idx>=128 else 0)|(16 if accent else 0)))
    assert len(patterns)<=326,('Vines overlap the HUD',len(patterns))
    return data('pig_vine_cells',cells)

"""Export editable Aseprite rooms and compile native column graphics and fixture states."""
from palette import *
import subprocess,os,base64,json,zlib
ase=os.environ.get('ASEPRITE','/Applications/Aseprite.app/Contents/MacOS/aseprite')
art=ROOT/'art/mind';out=BUILD/'mind';out.mkdir(exist_ok=True)
rooms={}
for line in (art/'fixtures.tbl').read_text().splitlines():
    vals=line.split()
    if vals[0].isalpha():current=vals[0];rooms[current]=[]
    else:rooms[current].append(tuple(map(int,vals)))
# These three restored rooms are deliberately registered to their approved atlas.
# Every 8x8 tile retains its accepted four inks (including fixture variants); local
# corrections in one room must not retrain distant tiles or change another fixture.
registered=json.loads((art/'registered-palettes.json').read_text())['rooms']
def fixed_tiles(frames,record):
    w,h=frames[0].size
    if [w,h,len(frames)]!=record['dimensions']:raise ValueError('registered room dimensions changed')
    ids=np.frombuffer(zlib.decompress(base64.b64decode(record['owners'])),dtype=np.uint8)
    pals=np.asarray(record['palette'],np.int32)
    samples=np.concatenate([tileviews(im).reshape(-1,64,3) for im in frames]).astype(np.int32)
    if len(ids)!=len(samples) or np.any(ids>=len(pals)):raise ValueError('invalid registered tile ownership')
    # Same weighted nearest-ink rule as classify(); exact inks survive untouched.
    idx=(((samples[:,:,None,:]-pals[ids][:,None,:,:])**2)@np.array([2,3,2])).argmin(axis=2)
    return [(tilebytes(t),int(i)) for t,i in zip(idx,ids)],list(pals)
registry='#pragma bank 58\n#include "mind.h"\n'
entries=[]
bank=64
for (name,patches),path in zip(rooms.items(),[next(art.glob(f'{i:02d} *.aseprite')) for i in range(1,len(rooms)+1)],strict=True):
    png=out/(name+'.png')
    subprocess.run([ase,'-b',str(path),'--sheet',str(png),'--sheet-columns','1','--data',str(out/(name+'.json')),'--format','json-array'],check=True)
    im=Image.open(png).convert('RGB');w=im.width;frames=[im.crop((0,i*128,w,(i+1)*128)) for i in range(im.height//128)]
    tiles,pals=(fixed_tiles(frames,registered[name]) if name in registered else
                classify(frames,palette_count=6 if name=='gym' else 7))
    if name=='gym':
        # Keep the ball inks and its two backdrop colors exact in every bounce cel.
        court=color_table([0x221c30,0x563447,0xff922c,0xffcd73])
        pals.append(court)
        cols=w//8
        for f,frame in enumerate(frames):
            pixels=np.asarray(frame)
            for row in range(11,15):
                for col in (13,14):
                    patch=pixels[row*8:row*8+8,col*8:col*8+8]
                    match=(patch[:,:,None,:]==court[None,None,:,:]).all(axis=3)
                    assert match.any(axis=2).all(),(f,col,row,'off-palette ball tile')
                    tiles[(f*16+row)*cols+col]=(tilebytes(match.argmax(axis=2)),6)
    pals.append(color_table([0x222537,0x727d87,0xf0b167,0xfce5ba]))
    registry+=array(name+'_pal',[rgb555(c) for p in pals for c in p],'uint16_t')
    cols=w//8;n=cols*16
    # Native-colour reference generated from the editable cels before packing.
    if name in ('gym','clock','hand','cinema'):
        colors=np.asarray(pals,dtype=np.uint8)&248
        native=np.empty((len(frames),128,w,3),dtype=np.uint8)
        for k,(pattern,palette) in enumerate(tiles):
            frame,cell=divmod(k,n);row,col=divmod(cell,cols)
            planes=np.unpackbits(np.frombuffer(pattern,np.uint8)).reshape(8,2,8)
            native[frame,row*8:row*8+8,col*8:col*8+8]=colors[palette,planes[:,0]+2*planes[:,1]]
        np.savez_compressed(out/(name+'-lcd.npz'),frames=native)
    def data(indices):
        cells=[tiles[i] for i in indices];return b''.join(t for t,p in cells)+bytes(p for t,p in cells)
    if name=='gym':
        assert len(frames)==4
        ball=[tiles[f*n+y*cols+x] for f in range(4) for y in range(11,15) for x in (13,14)]
        registry+=array('ball_tiles',b''.join(tile for tile,pal in ball))
        registry+=array('ball_attr',[pal|((i//16)<<3) for i,(tile,pal) in enumerate(ball)])
    parts=[]
    for start in range(0,cols,40):
        buf=b''.join(data([y*cols+x for y in range(16)]) for x in range(start,min(cols,start+40)))
        key=f'{name}_col{start}';file(bank,key,array(key,buf));registry+=f'extern const uint8_t {key}[];\n'
        parts.append(key);bank+=1
    # Only the art which actually changes needs a map swap. Leave the base
    # column intact underneath and share equal active patterns across fixtures.
    patchbank=bank;patterns={};plist=[];changed=set()
    first_tile=208 if name=='gym' else 192
    for bit,px,py,pw,ph in patches:
        cells=[]
        for col in range(px//8,(px+pw)//8):
            for row in range(py//8,(py+ph)//8):
                k=row*cols+col
                tile,pal=tiles[n+k]
                if tiles[k]==(tile,pal):continue
                assert (col,row) not in changed,(name,col,row,'overlapping fixtures')
                changed.add((col,row))
                index=patterns.setdefault(tile,len(patterns))
                slot=first_tile+index
                attr=pal if slot<256 else pal|8
                tile_id=slot if slot<256 else 192+slot-256
                assert slot<272 and (name!='gym' or slot<256),(name,'fixture tile pool')
                cells.append('{'+f'{col},{row},{tile_id},{attr}'+'}')
        key=f'{name}_cells{bit}'
        registry+=f'const PatchCell {key}[]={{'+','.join(cells)+'};\n'
        plist.append('{'+f'{bit},{len(cells)},{key}'+'}')
    # At most this many tiles may be visible in one swap, including the ball.
    for left in range(cols):
        count=sum(left<=x<left+22 for x,y in changed)+(8 if name=='gym' else 0)
        assert count<=60,(name,count,'VBlank transfer bound')
    key='0'
    if patterns:
        key=name+'_patterns'
        file(bank,key,array(key,b''.join(patterns)))
        bank+=1
        registry+=f'extern const uint8_t {key}[];\n'
        registry+=f'const Fixture {name}_fix[]={{'+','.join(plist)+'};\n'
    entries.append('{'+f'{cols},{patchbank-len(parts)},{patchbank},{len(plist)},'+'{'+','.join(parts)+'},'+name+'_pal,'+(name+'_fix' if plist else '0')+f',{key},{len(patterns)},{first_tile}'+'}')
# Preload all five transparent frames. Every occupied source pixel must be
# representable by the six objects and the two existing Max palettes.
listener=out/'listener.png'
subprocess.run([ase,'-b',str(art/'12 The Listener.aseprite'),'--sheet',str(listener),'--sheet-columns','1','--data',str(out/'listener.json'),'--format','json-array'],check=True)
sheet=np.asarray(Image.open(listener).convert('RGBA'))
assert sheet.shape==(5*24,24,4)
positions=((0,0),(16,0),(4,8),(12,8),(4,16),(12,16))
palettes=(color_table([0x282038,0xd87840,0x984030]),color_table([0x282038,0xd87840,0xe4c345]))
packed=[]
for frame in np.split(sheet,5):
    covered=np.zeros((24,24),dtype=bool)
    for i,(x,y) in enumerate(positions):
        cell=frame[y:y+8,x:x+8]
        colors=palettes[1 if i==3 else 0]
        visible=cell[:,:,3]!=0
        match=(cell[:,:,:3,None]==colors.T[None,None,:,:]).all(axis=2)
        assert match[visible].any(axis=1).all(),(i,'off-palette Listener pixel')
        packed.extend(tilebytes(np.where(visible,match.argmax(axis=2)+1,0)))
        covered[y:y+8,x:x+8]=True
    assert not ((frame[:,:,3]!=0)&~covered).any(),'uncovered Listener pixel'
registry+=array('listener_tiles',packed)
registry+='const Room rooms[]={\n'+',\n'.join(entries)+'};\n'
(GEN/'mind_rooms.c').write_text(registry)
print(f'{len(entries)} room paintings plus Listener, final data bank {bank-1}')

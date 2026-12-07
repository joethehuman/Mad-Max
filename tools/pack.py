from palette import *
shadow=Image.open(BUILD/'shadow.png').convert('RGBA')
shadow_bytes=b''.join(tilebytes(np.asarray(shadow.crop((x,0,x+8,8)))[:,:,3].astype(bool)*2) for x in range(0,32,8))
(GEN/'contact.inc').write_text(','.join(map(str,shadow_bytes))+'\n')
road,pals=classify([Image.open(BUILD/'ride.png')],True)
width=len(road)//17
registry=''
roadnames=[]
for start in range(0,width,48):
    bank=6+start//48
    cols=[road[y*width+x] for x in range(start,min(start+48,width)) for y in range(17)]
    chunks=bytearray()
    for i in range(0,len(cols),17):
        chunks.extend(b''.join(t for t,p in cols[i:i+17]))
        chunks.extend(p for t,p in cols[i:i+17])
    name='road'+str(bank);roadnames.append(name)
    file(bank,name,array(name,chunks));registry+=f'extern const uint8_t {name}[];\n'
registry+='const uint8_t *const road_banks[]={'+','.join(roadnames)+'};\n'
# Dusk comes in slowly near the creek. Preserve the HUD colours.
for n,t in enumerate([0,.14,.30,.45,.60,.73]):
    theme=[]
    for pi,p in enumerate(pals):
        for col in p:
            c=col.astype(float)
            if pi!=7:c=c*(1-t*np.array([.36,.53,.25]))+t*np.array([5,0,13])
            theme.append(rgb555(c.astype(int)))
    registry+=array(f'sunset{n}',theme,'uint16_t')
registry+='const uint16_t *const sunsets[]={'+','.join('sunset'+str(i) for i in range(6))+'};\n'
chars=" ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/-:.'!+>#*"
registry+='const char glyphs[]="'+chars+'";\n'
fonts=[]
icons={"#":"0e11111f1b1b1f", "*":"00000103160c08"}
for c in chars:
    rows=bytes.fromhex(icons[c] if c in icons else GLYPHS[c]);cell=[0]*64
    for y,row in enumerate(rows):
        for x in range(5):
            if row&(16>>x):cell[y*8+x+1]=3
    fonts.extend(tilebytes(cell))
registry+=array('font',fonts)
rise=Image.open(BUILD/'rise.png')
meta=json.loads((BUILD/'rise.json').read_text())['frames']
frames=[rise.crop((p['frame']['x'],p['frame']['y'],p['frame']['x']+160,p['frame']['y']+144)) for p in meta]
# Every change uploads to slots which the *currently displayed* map cannot address.
# The hidden tilemap is patched relative to its own previous contents (two cels ago).
# The last four inks are also used for the live lettering on the J-card.
MENU_SWATCHES = (
    "202838 303848 485868 80b8b0", "202838 985048 e88058 f8b868",
    "202838 407078 80b8b0 f8e0b0", "202838 985048 d8b888 f8e0b0",
    "f8e0b0 d8b888 80b8b0 202838", "f8e0b0 d8b888 407078 786858",
    "202838 303848 485868 f8e0b0", "202838 303848 407078 80b8b0",
)
# Hardware inks for the steel band and blue case, warm foam and wood,
# the paper cassette, and tiles where their edges meet.
DEDICATION_SWATCHES = (
    "202838 305060 487888 a0c8c0", "202838 985048 e88058 d8b888",
    "202838 485868 b08058 f8e0b0", "202838 487888 985048 e88058",
    "202838 305060 985048 a0c8c0", "202838 985048 e88058 f8b878",
    "202838 305060 e88058 a0c8c0", "305060 487888 e88058 a0c8c0",
)

def opening_tiles(image, swatches):
    pals = np.array([color_table([int(c, 16) for c in row.split()]) for row in swatches])
    tiles = []
    for tile in tileviews(image).astype(int):
        error = ((tile[:, None, None, :] - pals) ** 2) @ np.array([2, 3, 2])
        palette = int(error.min(axis=2).sum(axis=0).argmin())
        tiles.append((tilebytes(error[:, palette].argmin(axis=1)), palette))
    return tiles, pals

bank=24
filmlist=[]
def film(name,frames,times):
    global bank,registry
    if name=='rise':
        # While one bank of four BG palettes is visible, the LCD interrupt warms
        # the other four for the next eight scanlines. Keep each band's palette
        # stable across the whole animation so a held pixel never changes colour.
        tiles=[None]*(360*len(frames));bands=[]
        for row in range(18):
            strip=[im.crop((0,row*8,160,row*8+8)) for im in frames]
            encoded,p=classify(strip,palette_count=4);bands.extend(p)
            for i in range(len(frames)):
                begin=i*360+row*20
                tiles[begin:begin+20]=[(tile,pal+(row%2)*4) for tile,pal in encoded[i*20:i*20+20]]
        registry+=array('film_bands',[rgb555(c) for p in bands for c in p],'uint16_t')
        pals=bands[:8]
        expected=[]
        for i in range(len(frames)):
            screen=np.zeros((144,160,3),dtype=np.uint8)
            for k,(tile,pal) in enumerate(tiles[i*360:(i+1)*360]):
                planes=np.unpackbits(np.frombuffer(tile,dtype=np.uint8)).reshape(8,2,8)
                ix=planes[:,0,:]+2*planes[:,1,:];x=k%20*8;y=k//20*8
                screen[y:y+8,x:x+8]=np.array(bands[(y//8)*4+pal%4])[ix]&248
            expected.append(screen)
        np.savez_compressed(BUILD/'film-reference.npz',frames=expected)
    elif name in ("title", "liner", "dedication"):
        swatches = DEDICATION_SWATCHES if name == "dedication" else MENU_SWATCHES
        tiles,pals=opening_tiles(frames[0], swatches)
    else:
        tiles,pals=classify(frames,name=="other")
    registry+=array(name+'_pal',[rgb555(c) for p in pals for c in p],'uint16_t')
    live={};maps=[bytes(1024),bytes(1024)];attrs=[bytes(1024),bytes(1024)]
    records=[]
    for i,im in enumerate(frames):
        batch=tiles[360*i:360*(i+1)];patterns=list(dict.fromkeys(t for t,p in batch))
        free=iter(j for j in range(512) if j not in live.values())
        now={};new=[]
        for tile in patterns:
            if tile in live:now[tile]=live[tile]
            else:
                ix=next(free);now[tile]=ix;new.append((ix,tile))
        data=bytearray()
        def run(addr,buf):
            while buf:
                part=buf[:240];data.extend((addr&255,addr>>8,len(part)));data.extend(part)
                addr+=len(part);buf=buf[len(part):]
        for vb in range(2):
            writes=[]
            for j,t in sorted(new):
                if j//256==vb:writes.append((0x8800+((j%256)^128)*16,t))
            for x,t in sorted(writes):
                if 'prev' in locals() and x==prev+len(group):group.extend(t)
                else:
                    if 'prev' in locals():run(prev,group)
                    prev=x;group=bytearray(t)
            if 'prev' in locals():run(prev,group);del prev
            page=i%2;old=(attrs if vb else maps)[page];dest=bytearray(old)
            base=0x9c00 if page else 0x9800
            for k,(t,p) in enumerate(batch):
                j=now[t];dest[k//20*32+k%20]=(p|((j//256)<<3)) if vb else j%256
            for y in range(18):
                offset=y*32
                changes=[j for j in range(20) if i<2 or old[offset+j]!=dest[offset+j]]
                if changes:
                    lo,hi=min(changes),max(changes)+1;run(base+offset+lo,dest[offset+lo:offset+hi])
            (attrs if vb else maps)[page]=bytes(dest);data.extend((0,0))
        key=name+str(i)
        file(bank,key,array(key,data))
        registry+=f'extern const uint8_t {key}[];\n'
        records.append('{'+f'{bank},{times[i]},{key}'+'}');bank+=1
        live=now
    registry+='const Shot '+name+'_shots[]={'+','.join(records)+'};\n'
film('title',[Image.open(BUILD/'title.png')],[1])
film('rise',frames,[max(5,round(f['duration']*.06)) for f in meta])
film('other',[Image.open(BUILD/'other.png')],[1])
# Banks 56-60 hold gameplay and menus. Room data starts at 64.
bank=61
film('dedication',[Image.open(BUILD/'dedication.png')],[1])
film('liner',[Image.open(BUILD/'liner.png')],[1])
(GEN/'registry.c').write_text('#include "game.h"\n'+registry)
print(f'Packed {width} road columns, {len(frames)} atomic film frames. Last bank {bank-1}.')

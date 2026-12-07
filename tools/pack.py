from palette import *
shadow=Image.open(BUILD/'shadow.png').convert('RGBA')
shadow_bytes=b''.join(tilebytes(np.asarray(shadow.crop((x,0,x+8,8)))[:,:,3].astype(bool)*2) for x in range(0,32,8))
(GEN/'contact.inc').write_text(','.join(map(str,shadow_bytes))+'\n')
# These inks belong to the Hawkins painting. Letting the much larger asphalt
# and sky fields choose all palettes lost letters and cut holes in the clouds.
RIDE_SWATCHES = (
    "f4bd93 ffe3af dc9c93 537b80", "dc9c93 b991a1 937f91 537b80",
    "335665 477d80 80a79a bfd0ac", "884e5a bd7363 e29c72 ffe6ba",
    "335665 bd7363 477d80 80a79a", "39364a 884e5a f4bd93 ffe6ba",
    "39364a b2a893 c9baa0 f2ac56", "222537 727d87 f0b167 fce5ba",
)


def ride_tiles(image):
    palettes = np.array([color_table([int(c, 16) for c in row.split()]) for row in RIDE_SWATCHES])
    rgb, indices = np.unique(rgbrows(tileviews(image)), return_inverse=True)
    indices = indices.reshape(-1, 64)
    distance = ((color_table(rgb)[:, None, None, :] - palettes) ** 2) @ np.array([2, 3, 2])
    # A long flat region has to meet the same ink across a tiled edge.
    # Give the sky, asphalt and three ridgelines extra weight at mixed edges.
    fields = (0xf4bd93, 0xc9baa0, 0xdc9c93, 0xb991a1, 0x937f91)
    importance = np.where(np.isin(rgb, fields), 3, 1)
    scores = distance.min(axis=2) * importance[:, None]
    owners = scores[indices].sum(axis=1).argmin(axis=1)
    nearest = distance.argmin(axis=2)
    return [(tilebytes(nearest[t, p]), int(p)) for t, p in zip(indices, owners)], palettes


road,pals=ride_tiles(Image.open(BUILD/'ride.png'))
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
chars=" ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/-:.'!+>#*?"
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

def fold_film_tile(tile):
    # CGB background attributes can mirror either axis. Share equivalent
    # pixel patterns across the two visible maps without changing the drawing.
    rows = np.frombuffer(tile, dtype=np.uint8).reshape(8, 2)
    mirrored = np.packbits(np.unpackbits(rows[:, :, None], axis=2)[:, :, ::-1], axis=2).reshape(8, 2)
    return min((tile, 0), (mirrored.tobytes(), 0x20),
               (rows[::-1].tobytes(), 0x40), (mirrored[::-1].tobytes(), 0x60))

bank=24
filmlist=[]
def film(name,frames,times):
    global bank,registry
    if name=='rise':
        # A held picture uses the same four palette families per eight scanlines.
        # The close-up and long shot switch both palette and map at their cut.
        cut = 7
        tiles = [None] * (360 * len(frames))
        shot_bands = []
        folded = {}
        for start, end, table in ((0, cut, 'film_bands'), (cut, len(frames), 'film_wide_bands')):
            bands = []
            shot_frames = frames[start:end]
            for row in range(18):
                strips = [im.crop((0, row*8, 160, row*8+8)) for im in shot_frames]
                encoded, palettes = classify(strips, palette_count=4)
                bands.extend(palettes)
                for i in range(len(shot_frames)):
                    begin = (start+i)*360 + row*20
                    for x, (tile, palette) in enumerate(encoded[i*20:(i+1)*20]):
                        if tile not in folded:
                            folded[tile] = fold_film_tile(tile)
                        pattern, flips = folded[tile]
                        tiles[begin+x] = (pattern, palette + (row%2)*4 | flips)
            registry += array(table, [rgb555(c) for p in bands for c in p], 'uint16_t')
            shot_bands.append(bands)
        pals = shot_bands[0][:8]
        expected=[]
        for i in range(len(frames)):
            bands = shot_bands[0 if i < cut else 1]
            screen=np.zeros((144,160,3),dtype=np.uint8)
            for k,(tile,pal) in enumerate(tiles[i*360:(i+1)*360]):
                planes=np.unpackbits(np.frombuffer(tile,dtype=np.uint8)).reshape(8,2,8)
                ix=planes[:,0,:]+2*planes[:,1,:];x=k%20*8;y=k//20*8
                if pal & 0x20: ix = ix[:, ::-1]
                if pal & 0x40: ix = ix[::-1]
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
        # A CGB VRAM bank contains 384 physical patterns. The portrait uses
        # signed addressing (128..383) and the wide shot uses unsigned (0..255).
        # Allocate their exclusive 128 slots first in both banks, leaving the
        # shared region for spill. Never write a slot that the live map can see.
        if name == 'rise':
            private = range(128) if i >= cut else range(256, 384)
            slots = [vb * 384 + tile for region in (private, range(128, 256))
                     for vb in range(2) for tile in region]
        else:
            # Match the original signed tile-ID order in every still plate.
            slots = [vb * 384 + 128 + (tile_id ^ 128)
                     for vb in range(2) for tile_id in range(256)]
        eligible = set(slots)
        occupied = set(live.values())
        reusable = {t: physical for t, physical in live.items() if physical in eligible}
        free = [physical for physical in slots if physical not in occupied]
        needed = sum(t not in reusable for t in patterns)
        if needed > len(free):
            raise ValueError(f'{name} frame {i+1} needs {needed} free slots but has {len(free)}')
        free = iter(free)
        now = {}
        new = []
        for tile in patterns:
            if tile in reusable:
                now[tile] = reusable[tile]
            else:
                physical = next(free)
                now[tile] = physical
                new.append((physical, tile))
        data=bytearray()
        def run(addr,buf):
            while buf:
                part=buf[:240];data.extend((addr&255,addr>>8,len(part)));data.extend(part)
                addr+=len(part);buf=buf[len(part):]
        for vb in range(2):
            writes=[]
            for j,t in sorted(new):
                if j//384==vb:writes.append((0x8000+(j%384)*16,t))
            for x,t in sorted(writes):
                if 'prev' in locals() and x==prev+len(group):group.extend(t)
                else:
                    if 'prev' in locals():run(prev,group)
                    prev=x;group=bytearray(t)
            if 'prev' in locals():run(prev,group);del prev
            page=i%2;old=(attrs if vb else maps)[page];dest=bytearray(old)
            base=0x9c00 if page else 0x9800
            for k,(t,p) in enumerate(batch):
                j=now[t];dest[k//20*32+k%20]=(p|((j//384)<<3)) if vb else (j%384)&255
            for y in range(18):
                offset=y*32
                changes=[j for j in range(20) if i<2 or (name=="rise" and i==cut) or old[offset+j]!=dest[offset+j]]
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

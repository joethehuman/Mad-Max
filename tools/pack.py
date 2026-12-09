from levitation import encode_levitation, write_vram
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
    index=start//48
    bank=6+index if index<17 else 162+index-17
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
# These editable native tape-status tiles occupy the existing two font cells.
status=np.asarray(Image.open(BUILD/'tape-status.png').convert('RGBA'))
assert status.shape==(8,16,4) and np.isin(status[:,:,3],(0,255)).all()
icons={c:tilebytes((status[:,i*8:i*8+8,3]==255)*3) for i,c in enumerate('#*')}
for c in chars:
    if c in icons:
        fonts.extend(icons[c])
        continue
    rows=bytes.fromhex(GLYPHS[c]);cell=[0]*64
    for y,row in enumerate(rows):
        for x in range(5):
            if row&(16>>x):cell[y*8+x+1]=3
    fonts.extend(tilebytes(cell))
registry+=array('font',fonts)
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

def signed_plate(tiles):
    """Serialize VRAM-bank 0 and 1 writes for a single signed-tile BG at $9800."""
    if len(tiles) != 20*18:
        raise ValueError('A static plate must fill exactly 20×18 tiles')
    patterns = list(dict.fromkeys(pattern for pattern, _ in tiles))
    slots = {pattern: slot for slot, pattern in enumerate(patterns)}
    tile_map = bytes(slots[pattern] & 255 for pattern, _ in tiles)
    attributes = bytes(palette | ((slots[pattern] >> 8) << 3) for pattern, palette in tiles)
    data = bytearray()

    for bank, grid in enumerate((tile_map,attributes)):
        # Signed ID 0 starts at $9000, while ID 128 starts at $8800.
        # Each half has contiguous pattern bytes in the master allocation order.
        bank_patterns = patterns[bank*256:(bank+1)*256]
        lower = b''.join(bank_patterns[128:])
        upper = b''.join(bank_patterns[:128])
        if len(bank_patterns) == 256:
            write_vram(data, 0x8800,lower+upper)
        else:
            write_vram(data, 0x8800,lower)
            write_vram(data, 0x9000,upper)
        for y in range(18):
            write_vram(data, 0x9800+y*32,grid[y*20:(y+1)*20])
        data.extend((0,0))
    return data


def plate(name, bank, ticks, tiles, palettes):
    global registry
    key = name+'0'
    file(bank,key,array(key,signed_plate(tiles)))
    registry += array(name+'_pal',[rgb555(color) for row in palettes for color in row],'uint16_t')
    registry += f'extern const uint8_t {key}[];\n'
    registry += 'const Shot '+name+'_shots[]={{'+f'{bank},{ticks},{key}'+'}};\n'


plate('title',24,1,*opening_tiles(Image.open(BUILD/'title.png'),MENU_SWATCHES))
rise, rise_palettes, rise_accents, rise_objects = encode_levitation()
# An incremental build can still have banks from an earlier, longer timeline.
for stale in GEN.glob('rise*.c'):
    suffix = stale.stem.removeprefix('rise')
    if suffix.isdecimal() and int(suffix) >= len(rise):
        stale.unlink()
records = []
# The unlit apex and its three very small lightning / return deltas share
# bank 47. The complete campaign uses the following banks for other scenes.
assert len(rise)==26 and sum(len(data) for _,data in rise[22:]) <= 0x4000, 'cemetery apex bank overflow'
for index, (ticks, data) in enumerate(rise):
    key, bank = f'rise{index}', 25+min(index,22)
    file(bank,key,array(key,data))
    registry += f'extern const uint8_t {key}[];\n'
    records.append(f'{{{bank},{ticks},{key}}}')
registry += 'const Shot rise_shots[]={' + ','.join(records) + '};\n'
registry += f'const uint8_t rise_count={len(rise)};\n'
for name, colors in (('rise_pal',rise_palettes), ('rise_accents',rise_accents), ('rise_objects',rise_objects)):
    registry += array(name,colors,'uint16_t')
plate('other',55,1,*classify([Image.open(BUILD/'other.png')],reserve_ui=True))
# Banks 56–60 hold gameplay and menus. Room data starts at 64.
plate('dedication',61,1,*opening_tiles(Image.open(BUILD/'dedication.png'),DEDICATION_SWATCHES))
plate('liner',62,1,*opening_tiles(Image.open(BUILD/'liner.png'),MENU_SWATCHES))
(GEN/'registry.c').write_text('#include "game.h"\n'+registry)
print(f'Packed {width} road columns and {len(rise)} exact levitation cels.')

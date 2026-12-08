import json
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

def levitation_tiles(image):
    """Recover the authored shade index exactly within each tile's original CGB palette."""
    meta = json.loads((ROOT/'art/levitation-palettes.json').read_text())
    palettes = np.array([[int(ink,16) for ink in row] for row in meta['palettes_rgb555']])
    rows = meta['tile_palette_rows']
    if palettes.shape != (8,4) or (palettes < 0).any() or (palettes > 0x7fff).any():
        raise ValueError('The levitation plate requires eight four-color RGB555 palettes')
    if len(rows) != 18 or any(len(row) != 20 or set(row) - set('01234567') for row in rows):
        raise ValueError('The levitation plate requires one palette per 8×8 tile on the 20×18 map')
    if image.size != (160,144) or image.convert('RGBA').getchannel('A').getextrema() != (255,255):
        raise ValueError('The levitation master must be one opaque 160×144 frame')

    # The donor LCD exposes five-bit channels shifted left three. Art tools can
    # also expand five bits to eight by repeating the high bits in the low three.
    shades = np.stack([(palettes >> shift) & 31 for shift in (0,5,10)], axis=-1)
    lcd = (shades << 3).astype(np.uint8)
    expanded = lcd | (shades >> 2)
    tiles = []
    expected = np.empty((144,160,3), dtype=np.uint8)
    for cell, pixels in enumerate(tileviews(image)):
        y, x = divmod(cell,20)
        palette = int(rows[y][x])
        exact = np.all(pixels[:,None] == lcd[palette], axis=-1)
        exact |= np.all(pixels[:,None] == expanded[palette], axis=-1)
        if not exact.any(axis=1).all():
            dy,dx = divmod(int(np.flatnonzero(~exact.any(axis=1))[0]),8)
            raise ValueError(f'Pixel ({x*8+dx},{y*8+dy}) is outside levitation palette {palette}')
        indices = exact.argmax(axis=1).reshape(8,8)
        tiles.append((tilebytes(indices),palette))
        expected[y*8:y*8+8,x*8:x*8+8] = lcd[palette][indices]
    np.savez_compressed(BUILD/'film-reference.npz',frames=expected[None])
    return tiles, lcd


def signed_plate(tiles):
    """Serialize VRAM-bank 0 and 1 writes for a single signed-tile BG at $9800."""
    if len(tiles) != 20*18:
        raise ValueError('A static plate must fill exactly 20×18 tiles')
    patterns = list(dict.fromkeys(pattern for pattern, _ in tiles))
    slots = {pattern: slot for slot, pattern in enumerate(patterns)}
    tile_map = bytes(slots[pattern] & 255 for pattern, _ in tiles)
    attributes = bytes(palette | ((slots[pattern] >> 8) << 3) for pattern, palette in tiles)
    data = bytearray()

    def write(address, values):
        for offset in range(0,len(values),240):
            chunk = values[offset:offset+240]
            dest = address+offset
            data.extend((dest & 255, dest >> 8, len(chunk)))
            data.extend(chunk)

    for bank, grid in enumerate((tile_map,attributes)):
        # Signed ID 0 starts at $9000, while ID 128 starts at $8800.
        # Each half has contiguous pattern bytes in the master allocation order.
        bank_patterns = patterns[bank*256:(bank+1)*256]
        lower = b''.join(bank_patterns[128:])
        upper = b''.join(bank_patterns[:128])
        if len(bank_patterns) == 256:
            write(0x8800,lower+upper)
        else:
            write(0x8800,lower)
            write(0x9000,upper)
        for y in range(18):
            write(0x9800+y*32,grid[y*20:(y+1)*20])
        data.extend((0,0))
    return data


def plate(name, bank, ticks, tiles, palettes):
    global registry
    key = name+'0'
    file(bank,key,array(key,signed_plate(tiles)))
    registry += array(name+'_pal',[rgb555(color) for row in palettes for color in row],'uint16_t')
    registry += f'extern const uint8_t {key}[];\n'
    registry += 'const Shot '+name+'_shots[]={{'+f'{bank},{ticks},{key}'+'}};\n'


# The linker scans every generated C file. Remove only old multi-frame rise
# cels so an incremental build has exactly the same inputs as a fresh build.
for stale in GEN.glob('rise*.c'):
    suffix = stale.stem.removeprefix('rise')
    if suffix.isdecimal() and int(suffix) != 0:
        stale.unlink()

plate('title',24,1,*opening_tiles(Image.open(BUILD/'title.png'),MENU_SWATCHES))
plate('rise',25,240,*levitation_tiles(Image.open(BUILD/'rise.png')))
plate('other',55,1,*classify([Image.open(BUILD/'other.png')],reserve_ui=True))
# Banks 56–60 hold gameplay and menus. Room data starts at 64.
plate('dedication',61,1,*opening_tiles(Image.open(BUILD/'dedication.png'),DEDICATION_SWATCHES))
plate('liner',62,1,*opening_tiles(Image.open(BUILD/'liner.png'),MENU_SWATCHES))
(GEN/'registry.c').write_text('#include "game.h"\n'+registry)
print(f'Packed {width} road columns and one native levitation frame.')

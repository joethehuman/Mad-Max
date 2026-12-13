from levitation import encode_levitation, write_vram
from palette import *
shadow=Image.open(BUILD/'shadow.png').convert('RGBA')
shadow_bytes=b''.join(tilebytes(np.asarray(shadow.crop((x,0,x+8,8)))[:,:,3].astype(bool)*2) for x in range(0,32,8))
(GEN/'contact.inc').write_text(','.join(map(str,shadow_bytes))+'\n')
# These inks belong to the Hawkins painting. Letting the much larger asphalt
# and sky fields choose all palettes lost letters and cut holes in the clouds.
from gameplay_inks import exact_cells, ride_slots, ride_swatches
# The two accent slots change only while all their previous users are off camera.
# Reuse the regular lighting upload. No extra runtime transfers or sprite cost.
pals = ride_swatches()
road = exact_cells(Image.open(BUILD/'ride.png'),pals,'After School')
width=len(road)//17
registry=''
roadnames=[]
for start in range(0,width,48):
    index=start//48
    bank=6+index if index<17 else 162+index-17
    cols=[road[y*width+x] for x in range(start,min(start+48,width)) for y in range(17)]
    # Neighbouring columns share most of their tile patterns. A column is still
    # uploaded in one VRAM transfer after its 17 cells have been gathered.
    cells = {}
    lookup = []
    for i, (tile, ink) in enumerate(cols):
        x = (start + i // 17) * 8
        slot = {8:7,9:6,10:7}.get(ink, ink)
        if slot >= 6:
            for stage in range(64):
                if x+8 > 128*stage-43 and x < 128*(stage+1)+117:
                    assert ride_slots(stage)[slot-6]==ink, ('ride palette change in view',x,slot,stage)
        cell = tile + bytes([slot])
        lookup.append(17 * cells.setdefault(cell, len(cells)))
    name = 'road' + str(bank)
    roadnames.append('&' + name)
    payload = 'static ' + array('cells', b''.join(cells))
    payload += 'static ' + array('offsets', lookup, 'uint16_t')
    file(bank, name, payload + 'const RoadBlock ' + name + '={cells,offsets};\n')
    registry += 'extern const RoadBlock ' + name + ';\n'
registry += 'const RoadBlock *const road_banks[]={' + ','.join(roadnames) + '};\n'
# Each channel moves by at most one CGB intensity step per lighting update.
# All tiles in the viewport share one instant of the afternoon-to-dusk transition.
# Key both endpoints by source pigment so steel and foliage retain their
# colors across tile boundaries even where the CGB palette number changes.
lighting = json.loads((ROOT/'art/ride/lighting.json').read_text())
dusk_words = []
for stage in range(64):
    for row in [*pals[:6],*(pals[i] for i in ride_slots(stage))]:
        for color in row:
            key = bytes(map(int,color)).hex()
            day, evening = (np.array(list(bytes.fromhex(c))) >> 3 for c in lighting[key])
            channels = ((63-stage)*day + stage*evening + 31)//63
            dusk_words.append(rgb555(channels*8))
(GEN/'ride_dusk.inc').write_text('static '+array('ride_dusk',dusk_words,'uint16_t'))
registry += array('tape_font_colors',[rgb555(bytes.fromhex(c)) for c in ('222537','727d87','f0b167','fce5ba')],'uint16_t')
# Six 8x8 objects per pose, in row order. Use the swallow's ink, slate and ivory.
bird = np.asarray(Image.open(ROOT/'art/ride/Swallow.png').convert('RGBA'))
assert bird.shape == (16,72,4)
indices = np.zeros(bird.shape[:2], dtype=np.uint8)
for index, value in enumerate(('282038','384860','f0e8d8'),1):
    indices[np.all(bird[:,:,:3] == list(bytes.fromhex(value)),axis=2)] = index
assert np.array_equal(indices != 0,bird[:,:,3] == 255)
bits = b''.join(tilebytes(indices[y:y+8,frame*24+x:frame*24+x+8])
                for frame in range(3) for y in (0,8) for x in (0,8,16))
(GEN/'ride_bird.inc').write_text('static '+array('swallow_tiles',bits))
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

# Reversed 3x5 lettering on an eight-pixel tape tab. Four adjacent tile
# slots are shared by all roles since only one card is visible at a time.
small_caps=dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    "25755","65656","34443","65556","74647","74644","34553","55755","72227",
    "11152","55655","44447","57755","57555","25552","65644","25573","65655",
    "34216","72222","55557","55552","55775","55255","55222","71247")))
tab_data=[]
for label in ("ACTION","CLUE","PAUSED","RETRY","MAX","HOLLY","ELEVEN","VECNA","LUCAS","CASE","GOAL","VOICE"):
    pixels=np.zeros((8,32),dtype=np.uint8)
    width=len(label)*4+4
    pixels[:7,:width]=3
    pixels[6,:width]=2
    pixels[[0,6],0]=pixels[[0,6],width-1]=0
    for i,char in enumerate(label):
        for y,row in enumerate(small_caps[char],1):
            for x in range(3):
                if int(row)&(4>>x):pixels[y,3+4*i+x]=0
    tab_data.append(b"".join(tilebytes(pixels[:,x:x+8]) for x in range(0,32,8)))
(GEN/"field_tabs.inc").write_text("static "+array("tabs",b"".join(tab_data)))
# The last four inks are also used for the live lettering on the J-card.
MENU_SWATCHES = (
    "202838 303848 485868 80b8b0", "202838 985048 e88058 f8b868",
    "202838 407078 80b8b0 f8e0b0", "202838 985048 d8b888 f8e0b0",
    "f8e0b0 d8b888 80b8b0 202838", "f8e0b0 d8b888 407078 786858",
    "202838 303848 485868 f8e0b0", "202838 303848 407078 80b8b0",
)
# Dedication inks for the silver player, blue cassette label, orange foam and shared case edges.
DEDICATION_SWATCHES = (
    "202838 484850 b8b8b8 f0f0e8", "202838 101018 484850 f8e0b0",
    "101018 484850 b8b8b8 f0f0e8", "202838 b8b8b8 d05810 f89008",
    "202838 2048b8 484850 b8b8b8", "202838 d05810 f89008 f8b818",
    "202838 484850 d05810 f0f0e8", "202838 484850 b8b8b8 d05810",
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


title=Image.open(BUILD/'title.png').convert('RGB')
plate('title',24,1,*opening_tiles(title,MENU_SWATCHES))
# The bottom edge of the cassette shares tile row 11 with the top pixel
# of the first menu highlight. Keep the seven artwork rows in both states.
strip=title.crop((24,88,136,96))
rows=[]
attrs=[]
for selected in (False,True):
    if selected:strip.paste((248,224,176),(0,7,112,8))
    tiles,_=opening_tiles(strip,MENU_SWATCHES)
    rows.extend(raw for raw,_ in tiles)
    attrs.extend(8|pal for _,pal in tiles)
menu="static "+array("sleeve_edge",b"".join(rows))+"static "+array("sleeve_attr",attrs)
# Six-pixel letter advances leave clear gaps between the three checkboxes.
from PIL import ImageDraw
from lettering import lettering
for mode,name in enumerate(("hard","easy","medium")):
    band=Image.new("L",(144,8));draw=ImageDraw.Draw(band)
    for left,label in ((0,"EASY"),(46,"MEDIUM"),(108,"HARD")):
        draw.rectangle((left,1,left+6,7),outline=3)
        if label.lower()==name:draw.line([(left+1,4),(left+3,6),(left+6,2)],fill=3)
        lettering(draw,label,left+9,1,3)
    tiles=b"".join(tilebytes(np.asarray(band)[:,x:x+8]) for x in range(0,144,8))
    menu+="static "+array("mode_"+name,tiles)
(GEN/"menu_details.inc").write_text(menu)
from track_card import build_card
build_card(GEN,array)
rise, rise_palettes, rise_accents, rise_objects = encode_levitation()
# An incremental build can still have banks from an earlier, longer timeline.
for stale in GEN.glob('rise*.c'):
    suffix = stale.stem.removeprefix('rise')
    if suffix.isdecimal() and int(suffix) >= len(rise):
        stale.unlink()
# Keep the earlier performance available as an editable study. Its shot
# pointers belong with the archived artwork, never in the live fixed-bank
# registry (which would force the linker to retain both entire films).
study = ""
records = []
# The unlit apex and its three very small lightning / return deltas share
# bank 47. The complete campaign uses the following banks for other scenes.
assert len(rise)==26 and sum(len(data) for _,data in rise[22:]) <= 0x4000, 'cemetery apex bank overflow'
for index, (ticks, data) in enumerate(rise):
    key, bank = f'rise{index}', 25+min(index,22)
    file(bank,key,array(key,data))
    study += f'extern const uint8_t {key}[];\n'
    records.append(f'{{{bank},{ticks},{key}}}')
study += 'const Shot rise_shots[]={' + ','.join(records) + '};\n'
study += f'const uint8_t rise_count={len(rise)};\n'
for name, colors in (('rise_pal',rise_palettes), ('rise_accents',rise_accents), ('rise_objects',rise_objects)):
    study += array(name,colors,'uint16_t')
with (GEN/"rise0.c").open("a") as legacy:
    legacy.write(study)
plate('other',55,1,*classify([Image.open(BUILD/'other.png')],reserve_ui=True))
# Banks 56–60 hold gameplay and menus. Room data starts at 64.
plate('dedication',61,1,*opening_tiles(Image.open(BUILD/'dedication.png'),DEDICATION_SWATCHES))
plate('liner',62,1,*opening_tiles(Image.open(BUILD/'liner.png'),MENU_SWATCHES))
(GEN/'registry.c').write_text('#include "game.h"\n'+registry)
print(f'Packed {width} road columns and {len(rise)} exact levitation cels.')

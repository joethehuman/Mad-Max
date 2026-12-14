"""Pack the edited Piggy Back masters into native CGB maps and OBJ cels."""
from pathlib import Path
import json
import sys

from export_ase import frames
import piggy_cameo as cameo
import piggy_motion as motion
import piggy_hud as hud

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'art/piggy'
GEN = ROOT / 'build/gen'
sys.path.insert(0, str(ART))
import school_layout
from paint import ROOMS, SPRITE_INKS, palette
from school_course import ELEVEN_SKIN, ELEVEN_CLOTH, ELEVEN_DENIM


def data(name, values, kind='uint8_t'):
    lines = [','.join(str(v) for v in values[i:i+24]) for i in range(0,len(values),24)]
    return f'const {kind} {name}[]={{\n'+',\n'.join(lines)+'\n};\n'


def tile(pixels):
    result = []
    for start in range(0,64,8):
        row = pixels[start:start+8]
        result.extend(sum(((v>>bit)&1)<<(7-i) for i,v in enumerate(row)) for bit in range(2))
    return tuple(result)


def bgr(ink):
    r,g,b = (n>>3 for n in ink[:3])
    return r | (g<<5) | (b<<10)


def scene(i, kind, name, width, masters, pinned_accents):
    if kind in ('hall','class','west'):
        from gameplay_inks import swatches
        colors = [(*c,255) for row in swatches('combat-'+kind) for c in row]
    else:
        colors = palette(kind)
    groups = [colors[n:n+4] for n in range(0,len(colors),4)]
    # These rooms stream authored tile IDs through shared hardware. Preserve
    # every accepted underlying slot even when a small sign or silhouette
    # changes its first encounter in column order. The shorter First Run HUD
    # can still show an untouched prior room cell underneath it.
    pattern_locks = json.loads((ART/'registered-bg-slots.json').read_text())['patterns']
    old_slots = [tuple(bytes.fromhex(value)) for value in pattern_locks.get(name,())] if kind not in ('hall','class','west','ballroom') else []
    patterns = {}
    maps = []
    for frame,_ in frames(ART/(name+'.aseprite')):
        assert frame.size == (width,144)
        tilemap = []
        for x in range(0,width,8):
            for y in range(0,144,8):
                cell = list(frame.crop((x,y,x+8,y+8)).getdata())
                used = set(cell)
                p = next((j for j,g in enumerate(groups) if used.issubset(g) and (kind!="ballroom" or j!=1)),None)
                if p is None:
                    raise ValueError(f'{name} tile at {x},{y} uses colors outside a single CGB palette')
                # Preserve both shades under the lit whip, including tiles
                # with nothing but the flat wall colour.
                if kind=="ballroom" and used.issubset(groups[2]):
                    p=2
                if kind=="ballroom" and len(maps)<2 and y>=48:
                    assert p<4 or y>=120, ("banner palette below banners",x,y,p)
                    p,values=cameo.bound_base(cell,x,y,p,groups,masters[0],pinned_accents)
                else:
                    values=[groups[p].index(v) for v in cell]
                pixels = tile(values)
                idx = patterns.setdefault(pixels,len(patterns))
                tilemap.append((idx if idx<128 else idx-128,p|(8 if idx>=128 else 0)))
        maps.append(tilemap)
    if old_slots:
        # Keep all still-used parent tile IDs; only untouched-by-the-new-room
        # (therefore drawn exclusively inside changed cells) can be recycled.
        assigned = {value:i for i,value in enumerate(old_slots) if value in patterns}
        vacant = iter(i for i,value in enumerate(old_slots) if value not in assigned)
        packed = old_slots.copy()
        for value in patterns:
            if value not in assigned:
                slot = next(vacant, len(packed))
                if slot == len(packed):
                    packed.append(value)
                else:
                    packed[slot] = value
                assigned[value] = slot
        now = list(patterns)
        def keep_id(pair):
            ident, attr = pair
            dest = assigned[now[ident + (128 if attr & 8 else 0)]]
            return (dest if dest < 128 else dest - 128, (attr & 7) | (8 if dest >=128 else 0))
        maps = [[keep_id(pair) for pair in column] for column in maps]
        patterns = packed
    vine_cells=''
    if kind=='ballroom':
        patterns=list(patterns)
        vine_cells=motion.vines(patterns,maps,masters[0],motion.cels(ART,SPRITE_INKS),tile,data)
    # The first 128 patterns use bank 0. Bank 1 ends with waffle cels
    # and field text, including after the arena swaps its vine cells.
    combat = kind in ('hall','class','west','ballroom')
    limit = 128 + hud.WAFFLE_BASE if combat else 333
    assert len(patterns) <= limit, (name, len(patterns), 'HUD starts at', limit)

    # Palette 7 is exclusive to the window. Install it with the room,
    # after the dark load, so no later reveal can replace the waffle gold.
    colors += ([tuple(bytes.fromhex(c)) for c in hud.GOLD] if combat else
               [(13,12,25),(250,226,210),(102,66,92),(245,213,185)])
    content = f'#pragma bank {136+i}\n#include "game.h"\n'
    content += vine_cells
    content += data(f'pig_colors_{i}',[bgr(v) for v in colors],'uint16_t')
    content += data(f'pig_patterns_{i}',[v for pattern in patterns for v in pattern])
    content += data(f'pig_columns_{i}',[v for cell in maps[0] for v in cell])
    variant = '0'
    if len(maps)>1:
        assert kind=='ballroom' and len(maps)==3
        locations = [j for j,c in enumerate(maps[0]) if any(m[j]!=c for m in maps[1:])]
        variant=f'pig_variants_{i}'
        cells = []
        # The static arena starts on map 0. Pack each later phase directly
        # in MapWrite order for one banked copy on the transition field.
        for phase in maps[1:]:
            for loc in locations:
                addr = 0x9800 + (loc % 18) * 32 + loc // 18
                cells += [addr & 255, addr >> 8, *phase[loc]]
        # A phase change also queues one three-tile health group.
        assert len(locations)+3<=60
        content += data(variant,[len(locations),*cells])
        # The fixed open-door tableau shares the game's exact BG palettes and patterns.
        # Pack its static, final tile/attribute map in row order so a cold chapter launch
        # does not replay scrolling columns or upload/patch the closed-door variant first.
        # Rows 15–17 are covered by the dialogue window; leave the underlying
        # scanout alone so the runner's shorter HUD cannot expose school graphics.
        assert width==160
        open_map=tuple(maps[2][18*x+y] for y in range(15) for x in range(20))
        content += data('pig_release_tiles',[t for t,_ in open_map])
        content += data('pig_release_attrs',[a for _,a in open_map])
    (GEN/f'pig_scene_{i}.c').write_text(content)
    print(f'Piggy Back: {name}: {len(patterns)} BG tiles'+(f', {len(locations)} alternate cells' if variant!='0' else ''))
    return len(patterns), variant


OBJ_BASE = 8


def sprites():
    image,_ = next(frames(ART/'Characters and powers.aseprite'))
    fighters,_ = next(frames(ART/'School fighters.aseprite'))
    patterns = {}
    parts = []
    # Cel order matches Piggy Back's pose enum. Transparent OAM pieces are omitted.
    inks = [0]*8+[1]*9+[2]*5+[3]*6+[4]*2+[7,7,5,5,5,6,5,6,6,6,6,6,4,1]
    for i,ink in enumerate(inks):
        ox,oy = 24*(i%8),32*(i//8)
        pose = []
        if i in (13,14,15,16,30,32,40,41):
            parts.append([0]);continue
        sheet = fighters if i < 28 or i == 31 or i >= 43 else image
        if i<8:
            pixels={(x,y):bytes(rgba[:3]).hex()
                    for y in range(32) for x in range(24)
                    if (rgba:=sheet.getpixel((ox+x,oy+y)))[3]}
            for y in range(0,32,8):
                for x,y,material,indices in cameo.row(pixels,y,(ELEVEN_SKIN,ELEVEN_CLOTH,ELEVEN_DENIM),range(17)):
                    idx=patterns.setdefault(tile(indices),len(patterns))
                    pose += [x|(material<<5),y,OBJ_BASE+idx]
            parts.append([len(pose)//3,*pose])
            continue
        for y in range(0,32,8):
            palette=ink
            colors=[(0,0,0,0)]+[tuple(bytes.fromhex(v[1:]))+(255,) for v in SPRITE_INKS[palette]]
            # Fit each strip. A ripple needs one object per line, the
            # crouched boss two at his feet while casting the low vine.
            starts = range(0,24,8)
            if i==10 or 22<=i<28 or i==34:
                bounds=sheet.crop((ox,oy+y,ox+24,oy+y+8)).getbbox()
                if not bounds:
                    continue
                span=(bounds[2]-bounds[0]+7)//8*8
                start=min(bounds[0],(16 if i==34 else 24)-span)
                starts=range(start,start+span,8)
            for x in starts:
                pixels = [colors.index(v) for v in sheet.crop((ox+x,oy+y,ox+x+8,oy+y+8)).getdata()]
                if not any(pixels):
                    continue
                key = tile(pixels)
                idx = patterns.setdefault(key,len(patterns))
                pose += [x,y,OBJ_BASE+idx]
        parts.append([len(pose)//3, *pose])
    # The hall monsters and ballroom boss are mutually exclusive. Their cels
    # share the same OBJ addresses after the permanent player/effects tiles.
    ids = [set(p[3::3]) for p in parts]
    hall = set.union(*ids[8:22])
    arena = set.union(*ids[22:28])
    shared = set.union(*ids[:8], *ids[28:]) | (hall & arena)
    runs = [sorted(shared), sorted(hall - shared), sorted(arena - shared)]
    keys = list(patterns)
    pools = [[v for old in run for v in keys[old-OBJ_BASE]] for run in runs]
    for i, part in enumerate(parts):
        layout = runs[0] + runs[1 if 8<=i<22 else 2]
        assert len(layout) <= 256 - OBJ_BASE
        for j in range(3,len(part),3):
            part[j] = OBJ_BASE + layout.index(part[j])
    inks=list(SPRITE_INKS)
    inks[:3]=[('#262035','#bd806b','#ffe5c8'),('#231e2a','#ae717f','#ffd4c6'),
              ('#241d30','#a27e87','#f9d6c6')]
    inks[0]=tuple('#'+c for c in ELEVEN_SKIN)
    inks[7]=tuple('#'+c for c in ELEVEN_CLOTH)
    return pools,parts,[bgr(c) for p in inks for c in
              [(0,0,0),*[tuple(bytes.fromhex(v[1:])) for v in p]]]


def waffle():
    image,_=next(frames(ART/'Eggo waffle.aseprite'))
    assert image.size==(16,16)
    transparent=(0,0,0,0)
    colors=[transparent,*sorted(set(image.getdata())-{transparent}, key=lambda c:sum(c[:3]))]
    assert len(colors)==4
    tiles=[]
    for y in (0,8):
        for x in (0,8):
            tiles.extend(tile([colors.index(pixel) for pixel in image.crop((x,y,x+8,y+8)).getdata()]))
    return data('pig_waffle_inks',[bgr(c) for c in colors],'uint16_t')+data('pig_waffle_tiles',tiles)


def main():
    content = '#pragma bank 135\n#include "piggy.h"\n'
    content += waffle()
    (GEN/'pig_hud_ids.h').write_text(hud.indices())
    (GEN/'pig_vitals.h').write_text(hud.pack(ART,data,tile,SPRITE_INKS))

    rooms = []
    widths=[]
    (GEN/'pig_stage.h').write_text('enum {\n'+',\n'.join(
        f'    {name}={x}' for name,x in school_layout.landmarks())+'\n};\n')
    masters=cameo.load(ROOT)
    pinned_accents={}
    for i,(kind,name,width,*_) in enumerate(ROOMS):
        count,variant=scene(i,kind,name,width,masters,pinned_accents)
        widths.append(width)
        for const in ('colors','patterns','columns'):
            content += f'extern const {"uint16_t" if const=="colors" else "uint8_t"} pig_{const}_{i}[];\n'
        if variant!='0':
            content += f'extern const uint8_t {variant}[];\n'
        rooms.append(f'{{{136+i},{width},pig_colors_{i},pig_patterns_{i},pig_columns_{i},{count},{variant}}}')
    content += 'const PigScene pig_scenes[]={\n'+',\n'.join(rooms)+'\n};\n'
    native,poses=cameo.encode([pinned_accents,*masters[1:]],tile)
    content+=data('pig_wall_colors',[bgr(c) for group in cameo.WALL_GROUPS for c in group],'uint16_t')
    content += data('pig_cameo_tiles',native)+f'const uint8_t pig_cameo_count={len(native)//16};\n'
    for i,pose in enumerate(poses):content+=data(f'pig_cameo_{i}',pose)
    content+='const uint8_t *const pig_cameos[]={'+','.join(f'pig_cameo_{i}' for i in range(len(poses)))+'};\n'
    content+=data('pig_cameo_inks',[v for pal in cameo.COLORS for v in [0,*[bgr(bytes.fromhex(c)) for c in pal]]],'uint16_t')
    tiles,parts,colors=sprites()
    assert hud.FX_BASE + len(hud.EFFECTS) <= OBJ_BASE
    for pool in tiles[1:]:
        assert OBJ_BASE+(len(tiles[0])+len(pool))//16 <= hud.LABEL_BASE
    content+=motion.objects(motion.cels(ART,SPRITE_INKS),tile,data,len(native)//16,[tiles[0]+tiles[2],tiles[0]+tiles[1]],OBJ_BASE)
    cameo.check_release(poses,parts[0])
    standing=len(set(parts[0][3::3]))
    content+=f'const uint8_t pig_obj_base={OBJ_BASE};\n'
    content+=f'const uint8_t pig_stand_count={standing};\n'
    content += data('pig_obj_colors',colors,'uint16_t') + data('pig_obj_tiles',tiles[0])
    for name,raw in zip(('hall','boss'),tiles[1:]):
        content+=data('pig_'+name+'_tiles',raw)+f'const uint8_t pig_{name}_count={len(raw)//16};\n'
    for i,p in enumerate(parts):
        content += data(f'pig_pose_{i}',p)
    content += 'const uint8_t *const pig_parts[]={'+','.join(f'pig_pose_{i}' for i in range(len(parts)))+'};\n'
    content += f'const uint8_t pig_obj_count={len(tiles[0])//16};\n'
    (GEN/'pig_data.c').write_text(content)
    (GEN/'pig_widths.c').write_text('#include "game.h"\n'+data('pig_widths',widths,'uint16_t'))

if __name__ == '__main__':
    main()

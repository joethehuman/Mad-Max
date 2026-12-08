"""Encode the editable Snow Ball film and produce an LCD reference for replay."""
from collections import Counter

import numpy as np
from PIL import Image

from export_ase import layered_frames
from palette import BUILD, ROOT, array, file, rgb555, tilebytes
from snowball_palettes import LIGHTING, OBJECTS, OBJECT_PALETTES, TITLE, gym_palette

BG_LAYERS = {'Gym and court', 'Paper snowflakes', 'String lights', 'Bleachers and floor shadows'}
OBJ_RANGES = {
    name: [(i, [OBJECTS[name][c] for c in indices])
           for i, (actor, indices) in enumerate(OBJECT_PALETTES) if actor == name]
    for name in OBJECTS
}


def background(image, stage, patterns):
    bg = np.asarray(image)
    tile_ids, attrs = [], []
    for y in range(0, 144, 8):
        for x in range(0, 160, 8):
            palette = 0 if stage == 4 else gym_palette(x, y)
            colors = TITLE if stage == 4 else LIGHTING[stage][palette]
            pixels = bg[y:y+8, x:x+8, :3]
            matches = (pixels[:, :, None, :] == colors).all(axis=3)
            if not matches.any(axis=2).all():
                return None
            tile = tilebytes(matches.argmax(axis=2))
            index = patterns.setdefault(tile, len(patterns))
            tile_ids.append((index+128) & 255)
            attrs.append(palette | (8 if index>=256 else 0))
    return bytes(tile_ids), bytes(attrs)


def objects(name, x, y, cel, atlas):
    pix = np.asarray(cel)
    if not np.isin(pix[:, :, 3], (0, 255)).all():
        raise ValueError(f'{name} cels must use opaque or transparent pixels')
    # Transparent padding restores the hardware grid if Aseprite trims a cel.
    pad = ((0, (-pix.shape[0]) % 16), (0, 7), (0, 0))
    pix = np.pad(pix, pad)
    entries = []
    for j in range(0, pix.shape[0], 16):
        occupied = np.flatnonzero(pix[j:j+16,:,3].any(axis=0))
        if not occupied.size:
            continue
        for i in range(occupied[0], occupied[-1]+1, 8):
            px, py = x+i, y+j
            if not (-8 < px < 160 and -16 < py < 144):
                continue
            tile = pix[j:j+16, i:i+8]
            mask = tile[:, :, 3]!=0
            while mask.any():
                candidates = []
                for palette, colors in OBJ_RANGES[name]:
                    match = (tile[:, :, None, :3] == colors).all(axis=3)
                    coverage = mask & match.any(axis=2)
                    candidates.append((int(coverage.sum()), palette, match, coverage))
                count, palette, match, coverage = max(candidates, key=lambda option: option[0])
                if not count:
                    raise ValueError(f'{name} has unsupported ink at object tile {(px, py)}')
                ink = np.where(coverage, match.argmax(axis=2)+1, 0)
                # The low half of both object banks stays outside signed BG tiles.
                # A small tail can share the end of bank 1's signed region.
                encoded = tilebytes(ink[:8])+tilebytes(ink[8:])
                flipped = tilebytes(ink[:8, ::-1])+tilebytes(ink[8:, ::-1])
                prop = 0
                if flipped in atlas:
                    index = atlas[flipped]
                    prop = 0x20
                else:
                    index = atlas.setdefault(encoded, len(atlas))
                if index < 64:
                    slot = index*2
                elif index < 128:
                    slot = (index-64)*2
                    prop |= 8
                else:
                    slot = 254-(index-128)*2
                    prop |= 8
                if slot < 0:
                    raise ValueError('Snow Ball object atlas exceeds VRAM')
                entries.append((py+16, px+8, slot, palette | prop))
                mask &= ~coverage
    return entries


def rgb_data(palettes):
    return [rgb555(rgb) for colors in palettes for rgb in colors]


def compile_film():
    patterns, atlas, layouts = {}, {}, {}
    still, card = None, None
    pixels, records = [], []
    for size, duration, cels in layered_frames(ROOT/'art/Snow Ball.aseprite'):
        if size != (160, 144):
            raise ValueError('Snow Ball cels need a 160 × 144 canvas')
        ticks = round(duration*60/1000)
        if not 1<=ticks<=255:
            raise ValueError(f'Unsupported Snow Ball frame duration {duration} ms')
        bg = Image.new('RGBA', size)
        entries = []
        title = False
        for name,x,y,cel in cels:
            if name == 'Chapter title':
                title = True
            if name in BG_LAYERS or title:
                bg.alpha_composite(cel,(x,y))
            elif name in OBJECTS:
                entries.extend(objects(name,x,y,cel,atlas))
            else:
                raise ValueError(f'Unrecognized Snow Ball layer {name}')
        if bg.getextrema()[3] != (255,255):
            raise ValueError('The Snow Ball backdrop must fill the LCD')
        if title:
            if entries:
                raise ValueError('The chapter card must stand alone')
            stage = 4
            card = background(bg,stage,patterns)
            if card is None:
                raise ValueError('Chapter card contains an unsupported color')
        else:
            for stage in range(len(LIGHTING)):
                trial = patterns.copy()
                encoded = background(bg,stage,trial)
                if encoded is not None:
                    patterns = trial
                    break
            else:
                raise ValueError('Gym cels must use the palette for one lighting stage')
            if still is None:
                still = encoded
            if encoded != still:
                raise ValueError('Gym lighting cels must share the same tile geometry')
        rows = Counter(line for y,_,_,_ in entries for line in range(max(0,y-16),min(144,y)))
        if len(entries)>40 or max(rows.values(),default=0)>10:
            raise ValueError(f'Frame {len(records)} uses {len(entries)} objects, {max(rows.values())} on a scanline')
        data = bytes(v for obj in entries for v in obj)
        layout = layouts.setdefault(data,len(layouts))
        records.append(f'{{{ticks},{stage},{len(entries)},snow_pose_{layout}}}')
        # The independent reference uses the composited source art, not the encoded tilemap.
        for name,x,y,cel in cels:
            if name in OBJECTS:
                bg.alpha_composite(cel,(x,y))
        pixels.append(np.asarray(bg)[:,:,:3] & 248)
    if still is None or card is None or not pixels:
        raise ValueError('Snow Ball requires a gym and a chapter card')
    tail = list(atlas)[128:]
    if max(256,len(patterns))+len(tail)*2>384:
        raise ValueError(f'Snow Ball VRAM budget exceeded: {len(patterns)} BG, {len(atlas)} OBJ')
    bg_data, obj_data = b''.join(patterns), b''.join(atlas)
    transfers = (
        (0,0x8800,bg_data[:4096]), (1,0x8800,bg_data[4096:]),
        (0,0x8000,obj_data[:2048]), (1,0x8000,obj_data[2048:4096]),
        (1,0x9000-len(tail)*32,b''.join(reversed(tail))),
    )
    files = [array(f'snow_upload_{i}', data or b'\0') for i,(_,_,data) in enumerate(transfers)]
    files.append('#include "snowball.h"\n')
    files.append('const SnowUpload snow_uploads[]={'+','.join(
        f'{{{bank},{addr},{len(data)},snow_upload_{i}}}'
        for i,(bank,addr,data) in enumerate(transfers))+',{0,0,0,0}};\n')
    for name,data in (('snow_gym_map',still[0]),('snow_gym_attr',still[1]),
                      ('snow_title_map',card[0]),('snow_title_attr',card[1])):
        files.append(array(name,data))
    file(62,'snowball_tiles',''.join(files))
    out = ['#include "snowball.h"\n']
    obj_colors = [[(0,0,0),*(OBJECTS[actor][c] for c in indices)] for actor,indices in OBJECT_PALETTES]
    out.append(array('snow_obj_pal',rgb_data(obj_colors), 'uint16_t'))
    out.append(array('snow_bg_pal',rgb_data([colors for stage in LIGHTING for colors in stage]+[TITLE]),
                     'uint16_t'))
    for data,index in layouts.items():
        out.append(array(f'snow_pose_{index}',data or b'\0'))
    out.append('const SnowFrame snow_frames[]={'+','.join(records)+'};\n')
    out.append(f'const uint8_t snow_frame_count={len(records)};\n')
    file(61,'snowball_art',''.join(out))
    np.savez_compressed(BUILD/'snowball-lcd.npz',frames=np.stack(pixels))
    print(f'Snow Ball: {len(records)} frames, {len(patterns)} BG tiles, {len(atlas)} object tiles')


if __name__=='__main__':
    compile_film()

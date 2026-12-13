"""Pack the editable Chapter 5 walking panoramas into eight independent CGB banks."""
from export_ase import frames
from palette import ROOT, GEN, array, rgb555

ART=ROOT/'art/vecna'
SOURCES=['journey/Shelter','journey/Forked pine','journey/Plank creek','journey/Clock drawer',
         'journey/Sighting shelf','journey/White ledge','journey/Cave rim','journey/Under shaft']

from gameplay_inks import exact_cells, swatches


def check_shelf(scenes, ids, attrs):
    """Match vecna.c:shelf_view and the resident map window in journey_plate.inc."""
    if len(scenes) != 7 or any(im.size != (240, 128) for im in scenes):
        raise ValueError("Sighting shelf needs seven 240×128 views")
    span = 30 * 16
    # At PATCH_LIMIT (mind.h), the queue must flush before the actor is ready.
    for view in range(1, len(scenes)):
        writes = 0
        for pos in range(span):
            i = view * span + pos
            if ids[i] == ids[i-span] and attrs[i] == attrs[i-span]:
                continue
            y, x = divmod(pos, 30)
            if not (4 <= x < 28 and 4 <= y < 13):
                raise ValueError(f"Sighting shelf view {view} changes a fixed tile at {x},{y}")
            writes += 1
        if writes >= 60:
            raise ValueError(f"Sighting shelf view {view} needs {writes} map writes in a step")

def pack():
    for room,name in enumerate(SOURCES):
        scenes=[im.crop((0,0,im.width,128)) for im,_ in frames(ART/(name+'.aseprite'))]
        cols=scenes[0].width//8
        palettes = swatches(f'journey-{room}') + [[(34,37,55),(114,125,135),(240,177,103),(252,229,186)]]
        cells = [cell for im in scenes for cell in exact_cells(im,palettes[:7],name)]
        unique={};patterns=[];ids=bytearray();attrs=bytearray()
        reverse=bytes(int(f'{i:08b}'[::-1],2) for i in range(256))
        for pattern,palette in cells:
            if pattern not in unique:
                slot=len(patterns);patterns.append(pattern)
                upside=b''.join(pattern[y:y+2] for y in range(14,-1,-2))
                for bits,flip in [(pattern,0),(pattern.translate(reverse),32),(upside,64),(upside.translate(reverse),96)]:
                    unique.setdefault(bits,(slot,flip))
            slot,flip=unique[pattern]
            ids.append(slot&255);attrs.append(palette|flip|(8 if slot>=256 else 0))
        if room == 4:
            check_shelf(scenes, ids, attrs)
        count=len(patterns);assert count<=464,(name,count)
        colors = [rgb555(c) for pal in palettes for c in pal]
        # Clear each channel's low bit before halving so red, green and blue stay isolated.
        dimmed = [(rgb & 0x7bde) >> 1 for rgb in colors]
        if count*16+len(ids)*2+2*(len(colors)+len(dimmed))>15500:raise ValueError(f'{name} exceeds bank budget')
        unit=f'journey_room_{room}'
        definitions=(f'#pragma bank {220+room}\n#include "journey_gfx.h"\n'
                     f'#define JOURNEY_LOAD journey_load_{room}\n#define JOURNEY_LIGHT journey_light_{room}\n'
                     f'#define JOURNEY_COLS {cols}\n#define JOURNEY_PATTERNS {count}\n')
        if room==4:definitions+='#define JOURNEY_PARALLAX\n'
        def local(*args):return 'static '+array(*args)
        (GEN/(unit+'.c')).write_text(definitions+local('patterns',b''.join(patterns))+local('terrain',ids)
                +local('inks',attrs)+local('colors',colors,'uint16_t')
                +local('dimmed',dimmed,'uint16_t')
                +'#include "journey_plate.inc"\n')
        print(f'  {name}: {cols} cols, {len(scenes)} views, {count} tile patterns')

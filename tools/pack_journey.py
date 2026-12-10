"""Pack the editable Chapter 5 walking panoramas into eight independent CGB banks."""
from PIL import ImageColor
from export_ase import frames
from palette import ROOT, GEN, array, classify, map_to_palettes, rgb555

ART=ROOT/'art/vecna'
SOURCES=['shelter','journey/Forked pine','journey/Plank creek','journey/Clock drawer',
         'journey/Sighting shelf','journey/White ledge','journey/Cave rim','mine']

# Keep the established woodland colors when a small detail on the house changes.
CREEK_PALETTES = [
    "4e556c 787c88 293b46 646779",
    "625657 3d404a 9c7460 4e556c",
    "3d404a 72544d 202b39 e9d7a4",
    "4e556c dab283 72544d 587377",
    "3d404a dab283 191d35 625657",
    "484d65 191d35 62606a 3d404a",
    "646779 8c929b 484d65 191d35",
    "222537 727d87 f0b167 fce5ba",  # shared UI palette
]

def pack():
    for room,name in enumerate(SOURCES):
        scenes=[im.crop((0,0,im.width,128)) for im,_ in frames(ART/(name+'.aseprite'))]
        cols=scenes[0].width//8
        if name == 'journey/Plank creek':
            palettes = [[ImageColor.getrgb('#' + ink) for ink in row.split()] for row in CREEK_PALETTES]
            cells = map_to_palettes(scenes, palettes)
        else:
            cells,palettes=classify(scenes,reserve_ui=True)
        unique={};ids=bytearray();attrs=bytearray()
        for pattern,palette in cells:
            slot=unique.setdefault(pattern,len(unique))
            ids.append(slot&255);attrs.append(palette|(8 if slot>=256 else 0))
        count=len(unique);assert count<=464,(name,count)
        if count*16+len(ids)*2+64>15500:raise ValueError(f'{name} exceeds bank budget')
        unit=f'journey_room_{room}'
        definitions=(f'#pragma bank {220+room}\n#include "journey_gfx.h"\n'
                     f'#define JOURNEY_LOAD journey_load_{room}\n#define JOURNEY_LIGHT journey_light_{room}\n'
                     f'#define JOURNEY_COLS {cols}\n#define JOURNEY_PATTERNS {count}\n')
        if room==4:definitions+='#define JOURNEY_PARALLAX\n'
        def local(*args):return 'static '+array(*args)
        (GEN/(unit+'.c')).write_text(definitions+local('patterns',b''.join(unique))+local('terrain',ids)
                +local('inks',attrs)+local('colors',(rgb555(c) for pal in palettes for c in pal),'uint16_t')
                +'#include "journey_plate.inc"\n')
        print(f'  {name}: {cols} cols, {len(scenes)} views, {count} tile patterns')

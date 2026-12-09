"""Pack the editable Chapter 5 walking panoramas into eight independent CGB banks."""
from export_ase import frames
from palette import ROOT, GEN, array, classify, rgb555

ART=ROOT/'art/vecna'
SOURCES=['shelter','journey/Forked pine','journey/Plank creek','journey/Clock drawer',
         'journey/Sighting shelf','journey/White ledge','journey/Cave rim','mine']

def pack():
    for room,name in enumerate(SOURCES):
        scenes=[im.crop((0,0,im.width,128)) for im,_ in frames(ART/(name+'.aseprite'))]
        cols=scenes[0].width//8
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

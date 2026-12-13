"""Pack editable Creel House and school cels into CGB room plates.

Run --author only to recreate the initial illustrated master. Normal builds pack
the checked-in art. The floor and door geometry lives in maze_map.py.
"""
import argparse
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from export_ase import frames
from maze_illustrate import paint,write_master
import maze_map as m

MASTER=ROOT/'art/Creel House and school.aseprite'
GEN=ROOT/'build/gen'
BANKS=(*range(212,220),233,234,235,236)
ROOM_IDS=[i for i,r in enumerate(m.rooms) if r and i not in (m.WEST,m.EAST,m.RAFTERS)]
def wayfinding(cells, room):
    """Small, native tile details shared by the fixed elevations and doors."""
    from palette import tilebytes
    def tile(x, y, palette, rows):
        cells[y*(m.rooms[room].width//8)+x]=(tilebytes([int(v) for v in rows]), palette)

    if room == m.FOYER:
        # Break the beam where the two openings are, including its dark edge.
        for x,rows in {
            5: ('11111111','11111111','12111111','12111111','11210000','22300000','11200000','11110000'),
            6: ('01111111','01111111','01111111','01111111','00001211','00000322','00000211','00001111'),
           13: ('22122211','22122212','22122212','22222312','22121212','33333330','11111110','11111110'),
           14: ('12110111','12110111','11110111','11100111','00000000','00000000','00000000','00000000'),
           15: ('21111111','21111111','11121111','12111111','01211111','03222222','02111111','11111111')
        }.items():
            tile(x, 5, 3 if x==13 else 1, ''.join(rows))
    if room == m.LIBRARY:
        # A short return banister against the wall at the foot of the stairs.
        tile(2, 13, 1, '11111111'
                       '11111111'
                       '12211111'
                       '13322111'
                       '12033221'
                       '12000332'
                       '12102003'
                       '12102010')
        tile(3, 13, 1, '11111111'
                       '11111111'
                       '11111111'
                       '11111111'
                       '11111111'
                       '21111111'
                       '32211111'
                       '03322111')
    # The same little gold paper star as the dance decorations, over the
    # jammed gym and the entrances in the music wing. No new interactions.
    stars={m.LOBBY: (18,2), m.YARD:(10,6), m.WALK:(15,6), m.BAND:(3,6), m.STORE:(2,6), m.LOCKER:(27,6)}
    if room in stars:
        x,y=stars[room]
        if room in (m.BAND, m.WALK, m.STORE, m.LOCKER):
            tile(x, y, 6, '11101111'
                          '11131111'
                          '11030111'
                          '23333321'
                          '10333011'
                          '11323111'
                          '12111211'
                          '11111111')
            return
        tile(x, y, 1, '00020000'
                      '00030000'
                      '00232000'
                      '23333320'
                      '02333200'
                      '00323000'
                      '02000200'
                      '00000000')

def pack_room(im,r):
    from gameplay_inks import exact_cells, swatches
    width=m.rooms[r].width
    pal=np.array(swatches(f'maze-{r}'),dtype=np.int32)
    cells=exact_cells(im.crop((0,0,width,128)),pal,m.rooms[r].title)
    wayfinding(cells, r)
    lut={};ids=[];attrs=[]
    for tile,ink in cells:
        n=lut.setdefault(bytes(tile),len(lut))
        ids.append((128+n)&255 if n<256 else n-256)
        attrs.append(int(ink)|(8 if n>=256 else 0))
    if len(lut)>464:raise ValueError((m.rooms[r].title,len(lut),'patterns; maximum 464'))
    pal=pal//8
    words=(pal[:,:,0]+(pal[:,:,1]<<5)+(pal[:,:,2]<<10)).ravel().tolist()
    return b''.join(lut),ids,attrs,words
def make_layout(assign):
    ds=[];rs=[]
    for index,room in enumerate(m.rooms):
        if room is None:rs.append('{0}');continue
        first=len(ds)
        for door in room.doors:
            ds.append('{%d,%d,%d,%d,%d,MZ_%s,"%s"}' %
                      (door.x,door.left,door.right,door.destination,door.arrival,door.style.upper(),door.label))
        g,p=assign[m.FOYER if index in (m.WEST,m.EAST,m.RAFTERS) else index]
        rs.append('{"%s",%d,%d,%d,%d,%d,%d,%d,%d,%d,%d}'%(room.title,room.width,room.left,room.right,room.floor,room.stair_start,room.rise,first,len(room.doors),g,p))
    return 'static const MazeDoor doors[]={\n'+',\n'.join(ds)+'\n};\nstatic const MazeRoom rooms[]={\n'+',\n'.join(rs)+'\n};\n'
def main(author=False):
    if author:
        imgs=[]
        for i in ROOM_IDS:
            im=paint(i)
            if i==m.GYM:
                gym=next(frames(ROOT/'art/Snow Ball.aseprite'))[0]
                sheet=Image.new('RGBA',(256,128));sheet.paste(gym.crop((0,0,160,128)),(0,0));im=sheet
            # This optional legacy recipe starts in its historic ink set.
            # Resolve colors here, at authoring time, before saving the editable master.
            from gameplay_inks import swatches
            inks=np.asarray(swatches(f'maze-{i}'),dtype=np.int32)
            rgba=np.asarray(im.convert('RGBA')).copy()
            for y in range(0,128,8):
                for x in range(0,m.rooms[i].width,8):
                    block=rgba[y:y+8,x:x+8,:3].astype(np.int32).reshape(64,3)
                    delta=((block[:,None,None,:]-inks)**2).sum(3)
                    owner=delta.min(2).sum(0).argmin()
                    rgba[y:y+8,x:x+8,:3]=inks[owner,delta[:,owner].argmin(1)].reshape(8,8,3)
            imgs.append(Image.fromarray(rgba))
        write_master(MASTER,imgs)
    cels=list(frames(MASTER))
    if len(cels)!=len(ROOM_IDS):raise ValueError('Room master is incomplete')
    entries={r:pack_room(cell[0],r) for r,cell in zip(ROOM_IDS,cels)}
    groups=[[] for _ in BANKS];used=[0]*len(BANKS);assign={}
    size=lambda r:len(entries[r][0])+2*len(entries[r][1])+128
    for r in sorted(ROOM_IDS,key=size,reverse=True):
        g=used.index(min(used));assign[r]=(g,len(groups[g]));groups[g].append(r);used[g]+=size(r)
    GEN.mkdir(exist_ok=True,parents=True)
    if max(used)>15600:raise ValueError(('map banks full',used))
    header=''
    for g,group in enumerate(groups):
        source=f'#pragma bank {BANKS[g]}\n#include "mind_plates.h"\n';rows=[]
        for r in group:
            pats,ids,attrs,pal=entries[r]
            for name,typ,data in [('pix','uint8_t',pats),('ids','uint8_t',ids),('attr','uint8_t',attrs),('pal','uint16_t',pal)]:
                source+='static const %s %s%d[]={%s};\n'%(typ,name,r,','.join(map(str,data)))
            rows.append('{pix%d,ids%d,attr%d,pal%d,%d,%d}'%(r,r,r,r,len(pats)//16,m.rooms[r].width//8))
        source+='static const MazePlate plates[]={'+','.join(rows)+'};\n'
        fn=f'void maze_plate_{g}(uint8_t index) BANKED'
        source+=fn+' {load_maze_plate(plates+index);}\n';header+=fn+';\n'
        (GEN/f'mazerooms_{g}.c').write_text(source)
    (GEN/'maze_layout.h').write_text(header+make_layout(assign))
    print('Maze plates: %d illustrated rooms / 12 CGB banks; largest group %d bytes.'%(len(entries),max(used)))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--author',action='store_true')
    main(parser.parse_args().author)

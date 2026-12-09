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
from maze_illustrate import colors,paint,write_master
import maze_map as m

MASTER=ROOT/'art/Creel House and school.aseprite'
GEN=ROOT/'build/gen'
ROOM_IDS=[i for i,r in enumerate(m.rooms) if r and i not in (m.WEST,m.EAST,m.RAFTERS)]
def bank_colors(r):
    if r!=m.GYM:
        return np.array([[list(bytes.fromhex(v)) for v in row] for row in colors(r)],dtype=np.int32)
    from snowball_palettes import LIGHTING
    return np.array(LIGHTING[0][:7],dtype=np.int32)
def pack_room(im,r):
    width=m.rooms[r].width
    pal=bank_colors(r)
    rgb=np.asarray(im.convert('RGB').crop((0,0,width,128))).astype(np.int32)
    tiles=rgb.reshape(16,8,width//8,8,3).transpose(0,2,1,3,4).reshape(-1,64,3)
    # All marks in a tile share one CGB palette. Keep window/door edges sharp
    # by choosing the palette that best fits the complete tile.
    errors=np.square(tiles[:,None,:,None,:]-pal[None,:,None,:,:]).sum(axis=4)
    inks=errors.min(axis=3).sum(axis=2).argmin(axis=1)
    levels=errors[np.arange(len(tiles)),inks].argmin(axis=2).reshape(-1,8,8)
    bits=np.stack((levels&1,levels>>1),axis=2)
    packed=np.packbits(bits,axis=3).reshape(-1,16)
    lut={};ids=[];attrs=[]
    for tile,ink in zip(packed,inks):
        n=lut.setdefault(bytes(tile),len(lut))
        ids.append((128+n)&255 if n<256 else 16+n-256)
        attrs.append(int(ink)|(8 if n>=256 else 0))
    if len(lut)>368:raise ValueError((m.rooms[r].title,len(lut),'patterns; maximum 368'))
    pal=pal//8
    words=(pal[:,:,0]+(pal[:,:,1]<<5)+(pal[:,:,2]<<10)).ravel().tolist()
    return b''.join(lut),ids,attrs,words
def make_layout(assign):
    ds=[];rs=[]
    for index,room in enumerate(m.rooms):
        if room is None:rs.append('{0}');continue
        first=len(ds)
        for x,to,arr,style,label in room.doors:
            ds.append('{%d,%d,%d,MZ_%s,"%s"}'%(x,to,arr,style.upper(),label))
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
            imgs.append(im)
        write_master(MASTER,imgs)
    cels=list(frames(MASTER))
    if len(cels)!=len(ROOM_IDS):raise ValueError('Room master is incomplete')
    entries={r:pack_room(cell[0],r) for r,cell in zip(ROOM_IDS,cels)}
    groups=[[] for _ in range(8)];used=[0]*8;assign={}
    size=lambda r:len(entries[r][0])+2*len(entries[r][1])+128
    for r in sorted(ROOM_IDS,key=size,reverse=True):
        g=used.index(min(used));assign[r]=(g,len(groups[g]));groups[g].append(r);used[g]+=size(r)
    GEN.mkdir(exist_ok=True,parents=True)
    if max(used)>15600:raise ValueError(('map banks full',used))
    header=''
    for g,group in enumerate(groups):
        source=f'#pragma bank {212+g}\n#include "mind_plates.h"\n';rows=[]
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
    print('Maze plates: %d illustrated rooms / 8 CGB banks; largest group %d bytes.'%(len(entries),max(used)))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--author',action='store_true')
    main(parser.parse_args().author)

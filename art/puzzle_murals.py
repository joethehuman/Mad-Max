"""Author and pack sixteen native-size puzzle-room back walls.

--author writes the editable Aseprite master. The ordinary cartridge build reads
its existing cels. All walkable edges and optical parts are painted by the game.
"""
import argparse
import math
import random
import struct
import sys
import zlib
from pathlib import Path
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from export_ase import frames
SIZE=(160,128)
MASTER=ROOT/'art/Puzzle room murals.aseprite'
PALETTES=[
 ('111624','1c2637','293847','394b55'), ('181828','26253a','35364c','4e4a61'),
 ('151b25','202e3a','324352','455d64'), ('1c1c24','302c35','423b40','5a4a4a'),
 ('191c28','262b3c','3b4053','565364'), ('1c1828','2d2438','41324a','59445b'),
 ('1b1824','2c2431','3d303d','574250'), ('141a28','242b3e','373951','4b5065'),
 ('101824','1d2c38','2d414a','425657'), ('111b29','1c2b3b','2e4050','415768'),
 ('181923','282d32','3a4041','515751'), ('141920','202b33','323b42','4a5155'),
 ('20191e','30252a','453238','5c4745'), ('191820','2b2733','403342','574452'),
 ('1b151f','322431','45313c','5e4249'), ('16151e','241e2c','382b3a','4b3949'),
]
ROOMS=('Grave','Foyer','Ticket hall','Trophy gallery','Art studio','Photo booth','Backstage','Snow Ball',
       'Pit mouth','Trestle','Ore','Haul','Tipple','Crossing','Drum','Deep shaft')

def school(i,d):
    def window(x,y,w,h):
        d.rectangle((x-2,y-2,x+w+2,y+h+2),fill=1)
        d.rectangle((x,y,x+w,y+h),fill=2)
        d.polygon([(x+1,y+h-1),(x+1,y+h//2),(x+w//4,y+6),(x+w//2,y+9),(x+w,y+2),(x+w,y+h-1)],fill=1)
        for k in (w//3,2*w//3):
            d.line((x+k,y,x+k,y+h),fill=0)
        d.line((x,y+h//2,x+w,y+h//2),fill=0)
        d.line((x-2,y+h+2,x+w+2,y+h+2),fill=3)
    def frame(x,y,w,h):
        d.rectangle((x-1,y-1,x+w+1,y+h+1),outline=1)
        d.rectangle((x,y,x+w,y+h),outline=2)
    def star(x,y,c=3):
        d.line((x-2,y,x+2,y),fill=c);d.line((x,y-3,x,y+3),fill=c)
    if i==0:
        d.polygon([(0,55),(14,41),(30,50),(51,34),(71,48),(96,32),(122,43),(145,34),(160,37),(160,107),(0,107)],fill=1)
        for x,y,w in ((12,72,9),(35,69,7),(56,78,8),(102,77,9)):
            d.rounded_rectangle((x,y,x+w,99),radius=3,fill=2)
            d.rectangle((x-2,96,x+w+2,99),fill=2)
            d.line((x+2,y+6,x+w-2,y+6),fill=1)
        for x in range(1,158,7):
            d.line((x,86,x,101),fill=1)
        d.line((0,91,159,91),fill=1);d.line((0,95,159,95),fill=1)
        d.ellipse((96,10,115,29),fill=2);d.ellipse((102,8,120,24),fill=0)
        return
    d.rectangle((7,76,152,124),fill=1)
    for x in range(14,150,23):
        d.rectangle((x,84,x+17,101),outline=0);d.line((x+1,85,x+15,85),fill=2)
    if i==1:
        # Curved transom with leaded glass, paper stars on hanging threads.
        for x in (36,96):
            d.pieslice((x,17,x+32,54),180,360,fill=2,outline=3)
            d.rectangle((x,34,x+32,48),fill=1,outline=2)
            d.line((x+16,19,x+16,48),fill=1)
            d.line((x+4,25,x+15,35,x+28,24),fill=1)
        for x,y in ((23,32),(73,22),(140,36)):
            d.line((x,9,x,y-3),fill=1);star(x,y,2)
    elif i==2:
        # Ticket booth with an angled eave, backlit glass and ticket slot.
        d.polygon([(88,22),(131,22),(143,30),(84,30)],fill=2)
        d.rectangle((89,31,137,72),fill=1,outline=2);window(95,34,34,20)
        d.rectangle((87,55,140,59),fill=3)
        d.rectangle((103,63,121,65),fill=0)
        for x in (34,53):
            frame(x,24,12,20);d.polygon([(x+2,40),(x+5,30),(x+10,37)],fill=2)
    elif i==3:
        # Display cases with cups, handles and plaques.
        for x in (32,91):
            frame(x,18,39,34)
            d.line((x+2,49,x+37,49),fill=2)
            for a,y in ((x+6,28),(x+22,25)):
                d.arc((a-4,y+1,a+3,y+9),80,290,fill=2)
                d.arc((a+6,y+1,a+13,y+9),245,95,fill=2)
                d.polygon([(a,y),(a+9,y),(a+7,y+8),(a+5,y+10),(a+3,y+8)],fill=3)
                d.line((a+4,y+9,a+4,y+14),fill=2);d.line((a+1,y+14,a+8,y+14),fill=3)
        d.rectangle((47,54,59,56),fill=2);d.rectangle((103,54,116,56),fill=2)
    elif i==4:
        window(29,19,39,25)
        for x,y,scale in ((100,20,1),(125,28,1)):
            d.line((x+5,y+2,x-4,y+44),fill=2,width=2);d.line((x+8,y+2,x+17,y+44),fill=2,width=2)
            d.polygon([(x+1,y+5),(x+13,y+5),(x+16,y+24),(x-3,y+24)],fill=3)
            d.polygon([(x-1,y+21),(x+4,y+14),(x+8,y+17),(x+12,y+11),(x+14,y+21)],fill=1)
    elif i==5:
        d.rectangle((83,18,137,72),fill=1,outline=2)
        d.rectangle((86,22,132,27),fill=2)
        for x in (89,96,103,110):
            d.polygon([(x,29),(x+5,29),(x+2,54),(x-1,57)],fill=2)
        for x,y in ((34,22),(49,28)):
            d.rectangle((x,y,x+10,y+36),fill=3)
            for t in (1,12,23):
                d.rectangle((x+1,y+t,x+9,y+t+8),fill=1);d.ellipse((x+3,y+t+1,x+7,y+t+5),fill=2)
                d.line((x+2,y+t+7,x+8,y+t+7),fill=2)
    elif i==6:
        for side in (0,1):
            for k in range(4):
                x=22+k*6 if not side else 138-k*6
                s=1 if not side else -1
                d.polygon([(x,11),(x+7*s,11),(x+4*s,35),(x-3*s,57),(x-6*s,73),(x-9*s,74)],fill=1+k%2)
        for x in (68,77,101):
            d.line((x,13,x,42),fill=1)
            d.ellipse((x-3,40,x+3,46),outline=2);d.rectangle((x-4,46,x+4,52),fill=2)
    else:
        d.arc((17,-22,147,50),0,180,fill=2)
        for x in range(23,142,9):
            y=round(24-((x-82)/17)**2);y=max(12,y)
            d.ellipse((x,y,x+2,y+2),fill=3)
        for x,y in ((38,28),(112,29),(124,21),(50,39),(81,17)):
            star(x,y,2)
        for x in (20,119):
            d.polygon([(x,43),(x+17,43),(x+14,64),(x+9,69),(x+3,64)],fill=2)
            d.line((x+3,46,x+13,46),fill=3)
        d.ellipse((70,20,88,38),fill=2,outline=3)
        for x in (75,81,85):d.arc((x-3,21,x+2,37),260,100,fill=1)
        d.line((71,29,87,29),fill=1)

def mine(i,d):
    rng=random.Random(104+i)
    # Two fault planes and a distant opening. Keep all decorative contours
    # dimmer than the rail top and leave clean negative space behind the wheel.
    for y,fill in ((20,1),(49,2)):
        pts=[(x,y+rng.randrange(-9,10)) for x in range(-10,181,17)]
        d.polygon([(-10,0),*pts,(180,0)],fill=fill)
        d.line(pts,fill=1)
    for x in range(8,160,18):
        y=rng.randrange(22,43)
        d.polygon([(x,y),(x+10,y-3),(x+5,y+9),(x+2,y+12)],fill=1)
    for x in (14,116):
        d.line([(x,16),(x+15,25),(x+11,32),(x+22,38)],fill=3)
    if i in (0,1,5):
        x=(91,81,0,0,0,97)[i]
        d.polygon([(x-21,78),(x-20,56),(x-11,42),(x+7,39),(x+22,52),(x+24,81)],fill=2)
        d.polygon([(x-15,79),(x-14,57),(x-6,47),(x+6,46),(x+15,55),(x+17,80)],fill=0)
        if i:
            for j in (34,57,121):
                d.line((j,41,j+12,91),fill=1,width=3)
                d.line((j+2,45,j+16,72),fill=2)
    if i in (2,4):
        for x in (35,85,115):
            d.polygon([(x,34),(x+20,32),(x+18,47),(x+12,55),(x+8,56),(x+2,47)],fill=2)
            d.line((x+2,35,x+19,34),fill=3)
            d.line((x+8,55,x+8,75),fill=1,width=3)
            d.line((x+14,55,x+14,69),fill=1,width=2)
    if i==3:
        d.line([(7,56),(51,62),(116,42),(156,43)],fill=2)
        for x,y in ((44,63),(108,46)):
            d.line((x,y,x,y+6),fill=2);d.polygon([(x-7,y+5),(x+9,y+5),(x+5,y+16),(x-4,y+16)],fill=2)
    if i==6:
        for x,y,r in ((106,40,13),(76,30,9)):
            d.ellipse((x-r,y-r,x+r,y+r),fill=1,outline=3,width=2)
            for a in range(0,360,45):
                b=math.radians(a);d.line((x,y,x+int((r-2)*math.cos(b)),y+int((r-2)*math.sin(b))),fill=2)
        d.line((76,20,106,26),fill=2);d.line((76,39,106,54),fill=1)
    if i>=4:
        for x in (16,121,145):
            k=rng.randrange(-3,4)
            d.line([(x,10),(x-4,23),(x+k,30),(x-5,44),(x-3,57)],fill=1,width=2)
            d.line([(x+k,30),(x+5,33),(x+8,42)],fill=2)
    if i==7:
        for x,y in ((42,68),(99,54),(130,81)):
            d.polygon([(x-9,y+6),(x-8,y),(x-1,y-5),(x+6,y-2),(x+11,y+6)],fill=2)
            d.line((x-6,y,x-1,y-3,x+4,y-2),fill=3)

def palette(room):
    return [bytes.fromhex(v) for v in PALETTES[room]]
def author():
    def chunk(typ,payload):return struct.pack('<IH',len(payload)+6,typ)+payload
    results=[]
    for i in range(len(ROOMS)):
        frame=Image.new('P',SIZE)
        (school if i<8 else mine)(i if i<8 else i-8,ImageDraw.Draw(frame))
        colors=palette(i)
        frame.putpalette(b''.join(colors)+bytes(768-12))
        raw=frame.convert('RGBA').tobytes()
        blocks=[]
        if i==0:
            label=b'Painted rooms in story order'
            blocks.append(chunk(0x2004,struct.pack('<6HB3xH',3,0,0,0,0,0,255,len(label))+label))
        blocks.append(chunk(0x2005,struct.pack('<HhhBH7xHH',0,0,0,255,2,*SIZE)+zlib.compress(raw,9)))
        length=16+sum(map(len,blocks))
        results.append(struct.pack('<I3H6x',length,0xf1fa,len(blocks),125)+b''.join(blocks))
    contents=b''.join(results)
    MASTER.write_bytes(struct.pack('<I5HI',128+len(contents),0xa5e0,len(results),*SIZE,32,1).ljust(128,b'\0')+contents)

def pack():
    gen=ROOT/'build/gen';gen.mkdir(parents=True,exist_ok=True)
    cells=list(frames(MASTER))
    assert len(cells)==len(ROOMS)
    for group in range(4):
        groupdata=[];entries=[]
        for i in range(group*4,group*4+4):
            image=cells[i][0].convert('RGB')
            colors=palette(i)
            lookup={tuple(c):n for n,c in enumerate(colors)}
            lut={};indices=[]
            for y in range(0,128,8):
                for x in range(0,160,8):
                    pix=[lookup[v] for v in image.crop((x,y,x+8,y+8)).get_flattened_data()]
                    tile=bytes(sum(((pix[j*8+k]>>b)&1)<<(7-k) for k in range(8)) for j in range(8) for b in (0,1))
                    if tile not in lut:lut[tile]=len(lut)
                    indices.append(lut[tile])
            assert len(lut)<=208,(ROOMS[i],len(lut))
            inks=[(c[0]>>3)|((c[1]>>3)<<5)|((c[2]>>3)<<10) for c in colors]
            for name,ctype,arr in [('patterns','uint8_t',b''.join(lut)),('map','uint8_t',indices),('colors','uint16_t',inks)]:
                groupdata.append('static const '+ctype+' '+name+str(i)+'[]={'+','.join(map(str,arr))+'};')
            entries.append('{patterns%d,map%d,colors%d,%d}'%(i,i,i,len(lut)))
        source='\n'.join(groupdata)+'\nstatic const Mural murals[]={'+','.join(entries)+'};\n'
        source+=f'void mural_group_{group}(uint8_t index) BANKED {{ mural_upload(murals+index); }}\n'
        (gen/f'mural_{group}.c').write_text(f'#pragma bank {204+group}\n#include "puzzle_murals.h"\n'+source)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--author',action='store_true');args=parser.parse_args()
    if args.author:author()
    pack()

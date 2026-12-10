"""Editable scenery recipe for the chapter-two plates (256 × 128 per cel)."""
from pathlib import Path
import struct
import zlib
from PIL import Image, ImageDraw
import maze_map as m

# Each row is a real hardware palette. Dark silhouettes and bright door jambs
# use the same values throughout each wing, including views through windows.
RAMPS=[
 ('181725','302b40','504254','68596c'), ('1a202d','304553','526c70','8b9a91'),
 ('211d29','41303a','694a43','aa7c5c'), ('211f2c','604139','ac774f','e9b878'),
 ('202833','384b59','607e89','b3c7b7'), ('251e30','4c334b','845369','b38184'),
 ('122c32','304b45','58776a','91a58a')]
SCHOOL=[
 ('17202d','2d3d50','506575','84939b'), ('172731','2e4751','507678','a2b8a5'),
 ('271f2b','563c3d','8c5553','bb8070'), ('26242f','745237','b88950','f4ce89'),
 ('1d2e41','385675','6689a0','b9d6cf'), ('251e31','503a5b','855c80','cea2ae'),
 ('172b30','2f4b48','557c65','9cac82')]
GRAVE=[
 ('181925','342d46','4e475d','737284'),('1d2131','323948','565668','88878d'),
 ('211e2a','41323b','68534d','856e62'),('24202c','71533e','ad885b','e9c38c'),
 ('242236','42374e','75627a','b29d9d'),('211e30','423147','755164','a7787e'),
 ('151f28','2b3837','4d6053','89917a')]
def colors(r):
    return GRAVE if r==m.GRAVE else SCHOOL if r>=m.LOBBY else RAMPS
def packed_palette(r):
    return b''.join(bytes.fromhex(v) for row in colors(r) for v in row)
def clock(d,x,y,k=1):
    def box(a,b,c,e,f):d.rectangle((x+a*k,y+b*k,x+c*k,y+e*k),fill=f)
    box(-7,5,7,46,9);box(-8,4,8,7,14);box(-7,1,7,4,10)
    d.polygon([(x-8*k,y+2*k),(x,y-4*k),(x+8*k,y+2*k)],fill=14)
    box(-6,8,6,20,15);d.ellipse((x-5*k,y+8*k,x+5*k,y+18*k),fill=3,outline=13)
    d.line((x,y+9*k,x,y+13*k,x+3*k,y+15*k),fill=8,width=k)
    box(-4,22,4,40,1);d.line((x,y+23*k,x,y+34*k),fill=14,width=k)
    d.ellipse((x-2*k,y+32*k,x+2*k,y+37*k),fill=15)
    box(-7,41,7,44,10);box(-9,45,9,47,14)
def stars(d,x,y):
    for a,b in ((0,0),(12,5),(25,1),(39,4)):
        d.line((x+a,y-8,x+a,y+b),fill=5)
        d.polygon([(x+a,y+b-3),(x+a+1,y+b-1),(x+a+4,y+b),(x+a+1,y+b+1),(x+a,y+b+4),(x+a-1,y+b+1),(x+a-3,y+b),(x+a-1,y+b-1)],fill=15)
def flag(d,x,y):
    d.line((x,y+65,x,y),fill=18,width=2)
    d.polygon([(x+1,y+1),(x+16,y+3),(x+13,y+8),(x+2,y+7)],fill=22)
    d.line((x+2,y+4,x+12,y+6),fill=23)
def window(d,x,y,w=33,h=25,view='sky'):
    d.rectangle((x-3,y-3,x+w+3,y+h+4),fill=8)
    d.rectangle((x-2,y-2,x+w+2,y+h+2),outline=14)
    d.rectangle((x,y,x+w,y+h),fill=17)
    d.polygon([(x+1,y+h-5),(x+8,y+h-13),(x+w//2,y+h-9),(x+w-6,y+h-15),(x+w,y+h-10),(x+w,y+h),(x,y+h)],fill=18)
    if view in ('yard','fence'):
        pole=x+w//2
        d.line((pole,y+3,pole,y+h),fill=5,width=2)
        d.polygon([(pole+1,y+3),(pole+12,y+5),(pole+10,y+9),(pole+1,y+8)],fill=22)
        d.line((pole+1,y+5,pole+9,y+7),fill=23)
        for i in range(x+1,x+w-7,5):d.line((i,y+h-8,i,y+h),fill=5)
        d.line((x,y+h-6,x+w-8,y+h-6),fill=6)
    elif view=='stairs':
        length=(w-8)//5
        for i in range(length):
            base=y+h-i*2
            d.rectangle((x+3+i*5,base,x+8+i*5,y+h),fill=9)
            d.line((x+3+i*5,base,x+7+i*5,base),fill=15)
            if i%2==0:d.line((x+4+i*5,base-7,x+4+i*5,base-1),fill=10)
        d.line((x+4,y+h-8,x+4+length*5,y+h-length*2-8),fill=14,width=2)
    else:
        for j in (w//3,2*w//3): d.line((x+j,y,x+j,y+h),fill=5)
    d.line((x,y+h//2,x+w,y+h//2),fill=5)
    d.rectangle((x-3,y+h+2,x+w+3,y+h+4),fill=10)
def portrait(d,x,y,coat=22):
    d.rectangle((x,y,x+22,y+28),fill=13,outline=14)
    d.rectangle((x+2,y+2,x+20,y+26),fill=1)
    d.polygon([(x+4,y+25),(x+6,y+18),(x+10,y+15),(x+16,y+16),(x+19,y+25)],fill=coat)
    d.ellipse((x+8,y+6,x+15,y+16),fill=10)
    d.pieslice((x+7,y+4,x+15,y+15),170,360,fill=8)
    d.line((x+7,y+30,x+15,y+30),fill=14)
def shelf(d,x,y,w=49,h=39):
    d.rectangle((x,y,x+w,y+h),fill=8,outline=10)
    for j in range(2):
        base=y+15+j*17
        for i in range(2,w-3,4):
            col=(5,10,14,21,6)[(i//4+j)%5]
            d.rectangle((x+i,base-6-(i+j*2)%7,x+i+2,base),fill=col)
        d.line((x+1,base+2,x+w-1,base+2),fill=14)
def locker(d,x,y,count=5,dent=False):
    for i in range(count):
        xx=x+i*11;d.rectangle((xx,y,xx+10,y+36),fill=5,outline=4)
        d.line((xx+1,y+1,xx+9,y+1),fill=6)
        for k in range(3):d.line((xx+3,y+4+2*k,xx+7,y+4+2*k),fill=4)
        d.line((xx+7,y+15,xx+7,y+18),fill=7)
        if dent and i==0:d.line((xx+2,y+22,xx+6,y+26,xx+3,y+29,xx+8,y+32),fill=18)
def lamp(d,x,y):
    d.line((x,y-15,x,y),fill=10)
    d.polygon([(x-6,y+3),(x-3,y-1),(x+3,y-1),(x+6,y+3)],fill=14)
    d.rectangle((x-3,y+4,x+3,y+5),fill=15)
def trunk(d,x,y):
    d.rounded_rectangle((x,y,x+29,y+15),radius=3,fill=9,outline=8)
    d.line((x,y+5,x+29,y+5),fill=14)
    for dx in [5,22]: d.rectangle((x+dx,y+1,x+dx+2,y+15),fill=13)
    d.rectangle((x+13,y+5,x+16,y+9),fill=15)
def door(d,x,y,style='door',school=False):
    if style=='drop':
        d.polygon([(x-10,y),(x-5,y-7),(x+11,y-7),(x+8,y)],fill=0,outline=14)
        d.line((x-7,y+1,x+8,y+1),fill=15)
        return
    if style=='stairs':
        for i in range(6):
            xx=x-6+i*3;d.rectangle((xx,y-i*2-1,xx+4,y-1),fill=10);d.line((xx,y-i*2-1,xx+3,y-i*2-1),fill=14)
        return
    if style=='curtain':
        d.rectangle((x-13,y-37,x+13,y-1),fill=0,outline=14)
        for side in (-1,1):
            d.polygon([(x+side*12,y-36),(x+side*3,y-36),(x+side*6,y-16),(x+side*10,y-11),(x+side*11,y-1)],fill=22)
            d.line((x+side*11,y-15,x+side*7,y-14),fill=15)
        stars(d,x-15,y-40);return
    if style=='arch':
        d.line((x-10,y-1,x-10,y-31,x-5,y-36,x+6,y-36,x+10,y-31,x+10,y-1),fill=15,width=2)
        return
    metal=school or style=='bar'
    d.rectangle((x-8,y-31,x+8,y-1),fill=4 if metal else 8,outline=14)
    d.line((x-9,y-32,x+9,y-32),fill=15)
    d.rectangle((x-5,y-27,x+5,y-17),fill=18,outline=5)
    d.line((x-4,y-19,x+2,y-25),fill=19)
    if not metal:d.rectangle((x-4,y-12,x+4,y-4),outline=10)
    if style=='bar':d.rectangle((x-6,y-12,x+6,y-10),fill=15)
    elif style!='blocked':d.rectangle((x+4,y-14,x+5,y-12),fill=15)
    d.line((x-9,y-1,x+9,y-1),fill=14)
def trophy(d,x,y):
    d.rectangle((x,y,x+49,y+31),fill=5,outline=14)
    for i in (5,19,34):
        u=x+i;v=y+8+i%3
        d.arc((u-3,v,u+3,v+7),80,310,fill=14);d.arc((u+6,v,u+11,v+7),225,100,fill=14)
        d.polygon([(u,v),(u+8,v),(u+7,v+7),(u+4,v+10),(u+1,v+7)],fill=15)
        d.line((u+4,v+8,u+4,v+12),fill=14);d.line((u+1,v+12,u+7,v+12),fill=15)
    d.line((x+1,y+26,x+48,y+26),fill=14)
def paint(r):
    info=m.rooms[r]
    im=Image.new('P',(256,128),0);d=ImageDraw.Draw(im)
    im.putpalette(packed_palette(r)+bytes(768-84))
    w=info.width; school=r>=m.LOBBY
    if r==m.GRAVE:
        d.rectangle((0,0,w,99),fill=1);d.ellipse((37,14,59,36),fill=19);d.ellipse((44,11,63,29),fill=1)
        # Two banks of cloud let the crescent and the bare trees carry the sky.
        for x,y in ((73,24),(164,18)):
            d.polygon([(x,y+2),(x+5,y),(x+15,y),(x+19,y+1),(x+29,y+2)],fill=2)
        d.polygon([(0,73),(24,54),(41,60),(65,47),(93,62),(144,44),(178,60),(226,46),(248,58),(248,111),(0,111)],fill=5)
        # Bare branches frame the cemetery. Parallel banks of mist leave the path clear.
        d.polygon([(0,66),(22,60),(50,66),(86,62),(116,68),(154,58),(182,67),(220,60),(247,66),(247,79),(0,79)],fill=6)
        for x,y in [(3,26),(69,40),(143,33)]:
            d.polygon([(x-4,98),(x-2,y+16),(x+1,y),(x+3,y+26),(x+5,98)],fill=4)
            d.line((x+1,y+28,x-12,y+17,x-15,y+6),fill=4,width=2)
            d.line((x+2,y+37,x+13,y+22,x+20,y+15),fill=4,width=2)
            d.line((x-11,y+18,x-22,y+15),fill=4);d.line((x+12,y+23,x+14,y+10),fill=4)
        for i in range(8,184,10):
            d.line((i,94,i,70+(i%3)),fill=4);d.polygon([(i-2,73),(i,69),(i+2,73)],fill=4)
        d.line((0,80,184,80),fill=4);d.line((0,86,184,86),fill=4)
        for x,y in [(16,94),(47,83),(78,95),(119,77),(152,94)]:
            d.rounded_rectangle((x,y,x+12,y+18),radius=4,fill=6,outline=4)
            d.line((x+3,y+5,x+9,y+5),fill=7);d.rectangle((x-2,y+15,x+14,y+19),fill=5)
        d.rectangle((186,60,247,113),fill=9);d.polygon([(178,63),(203,33),(230,58),(244,42),(255,60)],fill=4);window(d,193,70,15,17)
        d.rectangle((185,63,247,67),fill=10);d.line((183,61,247,61),fill=14)
        d.rectangle((201,33,206,48),fill=9);d.rectangle((200,33,207,36),fill=10)
        d.polygon([(213,70),(225,59),(244,71)],fill=8);d.line((213,70,225,59,244,71),fill=14)
        for x in (215,240):d.rectangle((x,72,x+2,113),fill=10)
        for x in range(5,182,17):
            d.line((x,109,x-2,104,x+1,107,x+4,103),fill=25)
    elif r in (m.YARD,m.WALK):
        d.rectangle((0,0,w,113),fill=18)
        for xx in (5,84,158):d.line((xx,16,xx+5,13,xx+13,13,xx+18,16,xx+29,16),fill=19)
        d.rectangle((0,49,w,97),fill=9);d.rectangle((0,46,w,50),fill=10)
        for x in range(9,w,28):window(d,x,57,14,16)
        flag(d,124,18);stars(d,170,57)
        # The distant school has a broad transom; only real exits get jambs.
        d.rectangle((183,77,201,84),fill=5,outline=4)
        d.line((192,78,192,83),fill=4)
        for x in range(0,192,8):d.line((x,98,x,82),fill=4)
        d.line((0,85,192,85),fill=4);d.line((0,91,192,91),fill=5)
        if r==m.WALK:
            d.rectangle((0,0,w,8),fill=5);d.line((0,9,w,9),fill=7)
            for x in (8,83,174,247):d.rectangle((x,8,x+3,107),fill=5)
    else:
        d.rectangle((0,0,w,116),fill=2 if school else 1)
        d.rectangle((0,6,w,10),fill=6 if school else 9);d.line((0,11,w,11),fill=7 if school else 10)
        if school:
            # A single paint line runs through the wing above the display boards.
            d.line((0,26,w,26),fill=5)
            d.rectangle((0,74,w,113),fill=5);d.line((0,75,w,75),fill=7);d.line((0,78,w,78),fill=4)
        else:
            for x in range(12,w,32):
                d.line((x,12,x,73),fill=2)
            d.rectangle((0,79,w,115),fill=9);d.line((0,78,w,78),fill=14)
            d.line((0,98,w,98),fill=8)
        if school:
            for x in (38,145,205):
                d.rectangle((x,15,x+21,18),fill=5);d.line((x+2,17,x+19,17),fill=19)
        else:
            lamp(d,48,20);lamp(d,181,20)
        if r in (m.SOUTH,m.BOOKS,m.LOBBY,m.BOOTH,m.BAND):
            for x in (62,185):
                d.rectangle((x,29,x+11,47),fill=17,outline=5);d.line((x+2,32,x+9,32),fill=19)
                for yy in (37,40,42):d.line((x+2,yy,x+7,yy),fill=18)
    for x in range(w):
        y=info.feet(x)
        d.line((x,y,x,127),fill=9 if not school else 5)
        d.point((x,y),fill=14 if not school else 7)
        if x%18==0:d.line((x,y+4,x,y+12),fill=8 if not school else 4)
        if y<124:d.point((x,y+4),fill=10 if not school else 6)
    # A four-pixel baseboard and staggered plank joints give the sprite a plane
    # to walk on. The diagonal risers use the same function as the controller.
    for x in range(w):
        y=info.feet(x)
        if (x//28)&1:d.point((x,y+9),fill=10 if not school else 6)
        if x%32 in (1,2):d.line((x,y+12,x-2,y+17),fill=8 if not school else 4)
    if r in (m.FOYER,m.WEST,m.EAST,m.RAFTERS):
        # Static shared architecture. All four visits show this exact plate.
        return paint_hall(r)
    if r==m.DINING:
        window(d,90,30,55,29)
        for x in (61,87,119,150):
            d.rectangle((x,83,x+9,103),fill=9,outline=8);d.rectangle((x+1,81,x+8,83),fill=14)
        d.rectangle((60,88,168,91),fill=14);d.rectangle((63,92,66,106),fill=10);d.rectangle((160,92,163,106),fill=10)
        for x in (78,117,145):d.ellipse((x,86,x+10,88),fill=7)
    elif r in (m.KITCHEN,m.PORTRAIT,m.ATTIC,m.LIBRARY):
        st=info.stair_start
        for x in range(st,st+info.rise*2,12):
            f=info.feet(x); d.line((x,f-1,x,f-14),fill=10)
        d.line((st,info.floor-15,st+info.rise*2,info.floor-info.rise-15),fill=14,width=2)
        if r==m.KITCHEN:
            d.rectangle((35,81,69,102),fill=6,outline=4); d.rectangle((35,77,70,80),fill=7)
            for x in (39,51,62): d.arc((x,38,x+10,48),0,180,fill=14);d.line((x+5,30,x+5,42),fill=10)
            window(d,156,20,31,18)
        elif r==m.PORTRAIT:
            for x in (43,92,144,181):portrait(d,x,20 if x>70 else 43)
        elif r==m.ATTIC:
            for x in range(0,245,46):d.line((x,6,x+30,34,x+44,7),fill=9,width=4)
            d.ellipse((68,25,87,44),fill=17,outline=14);d.line((77,26,77,43),fill=5)
        else:
            for x in (37,98,157):shelf(d,x,16)
    elif r==m.NURSERY:
        window(d,146,26,39,31);d.polygon([(49,80),(101,80),(94,99),(62,99)],fill=10,outline=8)
        for x in range(55,99,6):d.line((x,75,x,90),fill=14)
        d.arc((48,90,105,105),0,180,fill=14,width=2)
        d.line((61,15,61,32),fill=5);stars(d,47,37)
        d.rectangle((122,54,141,71),fill=0,outline=10)
    elif r==m.PARLOR:
        window(d,78,23,75,49,'stairs');window(d,207,53,24,43,'stairs')
        d.rounded_rectangle((47,84,101,102),radius=5,fill=21,outline=8);d.rectangle((52,77,95,92),fill=22)
    elif r==m.TRUNK:
        for x,y in [(54,88),(85,87),(70,71),(132,89)]:trunk(d,x,y)
        d.rectangle((192,72,211,103),fill=8,outline=14);d.line((192,76,211,76),fill=10)
    elif r==m.LOBBY:
        trophy(d,88,32);stars(d,145,51)
    elif r in (m.SOUTH,m.LOCKER):
        locker(d,46,66,5,r==m.LOCKER);locker(d,154,68,4,True);window(d,110,27,44,24)
    elif r==m.ART:
        window(d,140,27,57,44,'yard')
        for x in (45,79):
            d.line((x+9,54,x-2,100),fill=10,width=2);d.line((x+11,53,x+23,100),fill=10,width=2)
            d.polygon([(x+2,57),(x+18,57),(x+20,78),(x,78)],fill=19,outline=8)
            d.polygon([(x+2,75),(x+9,63),(x+12,70),(x+16,65),(x+19,76)],fill=26)
    elif r==m.BOOKS:
        shelf(d,49,43,52,58);window(d,130,25,57,43,'fence')
    elif r in (m.BAND,m.BOOTH,m.STORE):
        if r==m.STORE:trunk(d,59,90);trunk(d,178,90);locker(d,130,62,1,True)
        if r==m.BOOTH:
            for x in range(46,203,23):d.rectangle((x,31,x+17,83),fill=1,outline=5);d.line((x+3,34,x+15,34),fill=7)
        for x in (63,146,174):
            d.line((x+5,70,x+5,102),fill=0);d.line((x,103,x+5,98,x+11,103),fill=4)
            d.polygon([(x-3,66),(x+10,64),(x+11,74),(x-2,76)],fill=4,outline=7)
        if r==m.BAND:
            d.ellipse((88,83,110,105),fill=22,outline=15);d.ellipse((93,88,105,100),outline=21)
            d.line((114,78,114,104),fill=5);d.ellipse((106,76,122,79),fill=14)
    elif r==m.STAGE:
        for x in (0,33,152,177):d.polygon([(x,0),(x+25,0),(x+18,50),(x+6,96),(x,98)],fill=21,outline=22)
        stars(d,77,35);trunk(d,55,88)
    elif r==m.GYM:
        for x in (15,68,118):stars(d,x,33)
        for x in (0,148):d.polygon([(x,0),(x+13,0),(x+12,74),(x+1,96)],fill=22)
    for entrance in info.doors:
        x,style=entrance.x,entrance.style
        y=info.feet(x);door(d,x,y,style,school)
        if r==m.LOBBY and style=='blocked':
            # A wide glazed double door leaves both the top row of Snow Ball
            # stars and the stepped wooden seating visible around Max.
            d.rectangle((x-22,y-43,x+21,y-1),fill=4,outline=14)
            for dx in (-19,1):
                d.rectangle((x+dx,y-39,x+dx+16,y-8),fill=17,outline=6)
                for j in range(3):
                    xx=x+dx+j*4;yy=y-10-j*4
                    d.rectangle((xx,yy,xx+5,y-8),fill=9);d.line((xx,yy,xx+5,yy),fill=14)
                for j in (3,12):
                    xx=x+dx+j
                    d.line((xx,y-37,xx,y-32),fill=15);d.line((xx-2,y-34,xx+2,y-34),fill=15)
            d.rectangle((x-20,y-7,x+19,y-5),fill=5)
            d.line((x-22,y-43,x+21,y-43),fill=15)
            d.line((x,y-42,x,y-2),fill=6,width=2)
    return im

def paint_hall(r):
    im=Image.new('P',(256,128),1);im.putpalette(packed_palette(r)+bytes(768-84))
    d=ImageDraw.Draw(im)
    # The open center is a sightline from both galleries to the clock.
    d.rectangle((0,0,159,7),fill=8)
    for x in (3,52,104,153):
        d.polygon([(x,6),(x+5,6),(x+5,19),(x+2,23),(x,23)],fill=9)
    for y in (28,90):
        d.line((0,y,159,y),fill=9)
    for left,right in ((0,68),(100,159)):
        d.rectangle((left,75,right,79),fill=9)
        d.line((left,75,right,75),fill=14)
        d.line((left,80,right,80),fill=8)
    d.rectangle((0,45,159,48),fill=9)
    d.line((0,45,159,45),fill=14)
    door(d,17,45)
    for x in (48,116):
        door(d,x,45,'drop')
    # Low turned balusters end cleanly on either side of the missing rail.
    for left,right in ((2,67),(101,157)):
        d.line((left,67,right,67),fill=10,width=2)
        for x in range(left+2,right,8):
            d.rectangle((x,68,x+1,74),fill=9)
        x=right if left==2 else left
        d.rectangle((x-1,64,x+1,74),fill=14)
        d.rectangle((x-2,63,x+2,64),fill=10)
    d.rectangle((0,113,159,127),fill=9)
    d.line((0,113,159,113),fill=14)
    d.line((0,119,159,119),fill=10)
    for scene in (m.FOYER,m.WEST,m.EAST):
        for entrance in m.rooms[scene].doors:
            door(d,entrance.x,m.rooms[scene].floor,entrance.style,scene==m.EAST)
    # Three distinct silhouettes identify the west-side routes at a glance.
    # The back stair is recessed, the library has paired wooden panels,
    # and the nursery keeps a warm half-moon window.
    d.rectangle((5,46,19,72),fill=8)
    for j in range(3):
        d.line((7+j*2,69-j*3,16,69-j*3),fill=10)
    d.rectangle((30,46,42,69),fill=9)
    d.rectangle((31,49,35,64),outline=10)
    d.rectangle((37,49,41,64),outline=10)
    d.rectangle((53,46,68,68),fill=9)
    d.pieslice((55,47,66,58),180,360,fill=14)
    d.line((55,53,66,53),fill=8)
    d.rectangle((64,60,66,61),fill=15)
    # A tall walnut case with a moon dial, glazed pendulum, and stepped foot.
    d.rectangle((78,65,90,110),fill=8)
    d.polygon([(74,65),(76,61),(80,60),(84,55),(88,60),(92,61),(94,65)],fill=10)
    d.line((75,65,93,65),fill=14)
    d.rectangle((76,66,92,81),fill=9,outline=10)
    d.ellipse((78,67,90,79),fill=15,outline=14)
    d.line((84,69,84,73,88,75),fill=8)
    d.rectangle((78,81,90,108),fill=10)
    d.rectangle((80,83,88,104),fill=8)
    d.line((84,84,84,98),fill=14)
    d.ellipse((81,97,87,103),fill=14)
    d.line((82,98,85,98),fill=15)
    d.rectangle((76,106,92,109),fill=9)
    d.rectangle((74,110,94,112),fill=10)
    # Wired glass distinguishes the east door at every level.
    d.rectangle((136,48,147,60),fill=18,outline=15)
    d.line((138,54,141,51,144,54,141,57,138,54),fill=19)
    d.rectangle((136,66,148,67),fill=15)
    return im
def write_master(path, images):
    def chunk(t,b):return struct.pack('<IH',len(b)+6,t)+b
    result=[]
    for i,im in enumerate(images):
        raw=im.convert('RGBA').tobytes()
        blocks=[]
        if i==0:
            name=b'Creel House and Hawkins School'
            blocks.append(chunk(0x2004,struct.pack('<6HB3xH',3,0,0,0,0,0,255,len(name))+name))
        blocks.append(chunk(0x2005,struct.pack('<HhhBH7xHH',0,0,0,255,2,*im.size)+zlib.compress(raw,9)))
        result.append(struct.pack('<I3H6x',16+sum(map(len,blocks)),0xf1fa,len(blocks),125)+b''.join(blocks))
    contents=b''.join(result)
    path.write_bytes(struct.pack('<I5HI',128+len(contents),0xa5e0,len(result),256,128,32,1).ljust(128,b'\0')+contents)

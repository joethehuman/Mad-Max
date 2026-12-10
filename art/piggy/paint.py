"""Regenerate the editable Piggy Back paintings and animation sheet."""
from pathlib import Path
import random
import struct
import sys
import zlib

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'tools'))
from lettering import lettering

INK = '101221'
PALETTES = {
    'hall': ['#101221 #252b40 #41465c #636474', '#101221 #303a45 #526467 #86918b',
             '#101221 #252b40 #41465c #a39279', '#101221 #252b40 #36475a #637683',
             '#101221 #302644 #763b62 #be596e', '#101221 #343747 #696874 #b9a58b',
             '#101221 #252b40 #687482 #b0b8b4'],
    'class': ['#101221 #252238 #453349 #76516d', '#101221 #252238 #453349 #b79978',
              '#101221 #252238 #364a45 #9ca89a', '#101221 #252238 #354858 #637988',
              '#101221 #392443 #763b62 #be596e', '#101221 #392d42 #69566e #a47c84',
              '#101221 #252238 #697381 #b0b8b4'],
    'west': ['#101221 #302434 #4d334a #744356', '#101221 #423138 #6a4c4e #9c7263',
             '#101221 #302434 #796554 #c2a474', '#101221 #302434 #384756 #697b83',
             '#101221 #3e2641 #873c61 #d46676', '#101221 #302a36 #5f4a57 #9e7780',
             '#101221 #302434 #666b79 #b2b6ae'],
    'lockers': ['#101221 #242a3c #353d53 #656779', '#101221 #293c4b #496475 #849b9d',
                '#101221 #3f3248 #615068 #987f8b', '#101221 #2a3e47 #5c8d8b #b7d4ba',
                '#101221 #392844 #7d435f #c76875', '#101221 #302f41 #5b546c #a08a8f',
                '#101221 #2d423c #588b72 #c7e2a6'],
    'catwalk': ['#101221 #24233e #3d355a #5f527e', '#101221 #31364b #585874 #8a81a4',
                '#101221 #352751 #604478 #9e679f', '#101221 #30294c #82538e #e6a8c6',
                '#101221 #392844 #7d435f #c76875', '#101221 #282941 #494763 #9c8fad',
                '#101221 #293c40 #4f8781 #a5cab5'],
    'lobby': ['#101221 #292440 #494264 #72668d', '#101221 #38404f #586576 #8998a8',
              '#101221 #36274e #715086 #b27ca9', '#101221 #36284d #ab5f95 #ffd09c',
              '#101221 #362343 #762e53 #c15d72', '#101221 #3e3547 #6d5774 #c18e9f',
              '#101221 #263e42 #4f8781 #a7d5bd'],
    'ballroom': ['#101221 #252740 #3a3d59 #596583', '#101221 #352545 #725178 #c287ad',
                 '#101221 #252940 #4e526d #9aaacf', '#101221 #252740 #725543 #e0bc91',
                 '#101221 #3d223c #8e4169 #df728b', '#101221 #3c2a4b #78536d #806958',
                 '#101221 #3e3154 #806c9a #d6acd4'],
    'storm': ['#101221 #361c34 #652842 #994451', '#101221 #461a35 #8a364a #c9515b',
              '#101221 #392539 #634051 #8a6472', '#101221 #51243b #ac4252 #ffb589',
              '#101221 #43233b #87374f #db6568', '#101221 #331f2f #6c3546 #a8606c',
              '#101221 #50283c #a65659 #f2c195']
}
ROOMS = [
    ('hall','Main Hall',984,((209,'STAIRS',1),(955,'CLASS',6)),(280,522,748)),
    ('class','Classrooms',1336,((27,'HALL',6),(1719,'WEST',4),(1803,'LOCKERS',6)),(275,493,719,927,1193,1451)),
    ('west','West Wing',1536,((27,'CLASS',6),(1411,'GYM',3)),(266,478,732,947,1183)),
    ('lockers','Locker Room',1016,((27,'CLASS',6),(987,'CATWALK',3)),(276,516,754)),
    ('catwalk','Gym Catwalk',1632,((27,'LOCKERS',6),(765,'STAIRS',1),(1603,'GYM',3)),(305,565,827,996,1239,1481)),
    ('lobby','Gym Doors',192,((27,'WEST',4),(99,'SNOW BALL',3),(169,'CATWALK',6)),()),
    ('ballroom','Snow Ball',160,((147,'EXIT',6),),()),
    ('storm','First Run',592,(),()),
]

def palette(which):
    colors = [tuple(bytes.fromhex(ink[1:]))+(255,) for entry in PALETTES[which] for ink in entry.split()]
    # Tile-local ink changes at signs, wood and windows share the plaster
    # color visible around their contours; a blank wall stays continuous.
    if which in ('hall','class','west'):
        for i in range(5,len(colors),4):
            colors[i]=colors[1]
    return colors

def chunk(kind, data):
    return struct.pack('<IH', len(data)+6, kind)+data

def save(path, images, box):
    """Write RGBA layers and cels readable by Aseprite and the headless exporter."""
    num_frames = len(images[0][1])
    frames = []
    for frame in range(num_frames):
        chunks = []
        for i,(name,cels) in enumerate(images):
            if frame == 0:
                encoded = name.encode()
                chunks.append(chunk(0x2004, struct.pack('<6HB3xH',3,0,0,0,0,0,255,len(encoded))+encoded))
            im = cels[frame]
            crop = im.getbbox()
            if crop:
                im = im.crop(crop)
                chunks.append(chunk(0x2005, struct.pack('<HhhBHh5xHH',i,*crop[:2],255,2,0,*im.size)
                                    +zlib.compress(im.tobytes(),9)))
        data = b''.join(chunks)
        frames.append(struct.pack('<IHHH6x',len(data)+16,0xf1fa,len(chunks),100)+data)
    length = 128+sum(map(len,frames))
    header = struct.pack('<I5HIHII',length,0xa5e0,num_frames,*box,32,1,100,0,0)
    path.write_bytes(header.ljust(128,b'\0')+b''.join(frames))

class Scene:
    def __init__(self, which, width):
        self.width = width
        self.tones = palette(which)
        self.layers = []
        self.layer('Architecture')

    def layer(self,name):
        # The two-dimensional tiles carry individual CGB palettes. Drawing
        # within a zone uses pixel values 0..3 from that tile's assigned inks.
        self.image = Image.new('L',(self.width,144),255)
        self.draw = ImageDraw.Draw(self.image)
        self.colors = Image.new('L',(self.width//8,18),255)
        self.assign = ImageDraw.Draw(self.colors)
        self.layers.append((name,self.image,self.colors))

    def zone(self,x,y,w,h,n):
        self.assign.rectangle((x//8,y//8,(x+w-1)//8,(y+h-1)//8),fill=n)

    def rect(self,box,n):
        self.draw.rectangle(box,fill=n)

    def line(self,points,n):
        self.draw.line(points,fill=n)

    def poly(self,points,n):
        self.draw.polygon(points,fill=n)

    def sign(self,label,center,y,n=3):
        width=lettering(ImageDraw.Draw(Image.new('L',(1,1))),label,0,0,1)-1
        x=center-width//2
        self.rect((x-2,y-1,x+width+1,y+8),0)
        lettering(self.draw,label,x,y,n)

    def write(self,name, variants=None):
        merged_colors = Image.new('L',(self.width//8,18),0)
        for _,_,colors in self.layers:
            merged_colors.paste(colors,mask=colors.point(lambda n: 0 if n==255 else 255))
        def paint(layer):
            expanded=merged_colors.resize((self.width,144),Image.Resampling.NEAREST)
            result=Image.new('RGBA',(self.width,144))
            result.putdata([self.tones[col*4+v] if v!=255 else (0,0,0,0)
                            for col,v in zip(expanded.getdata(),layer.getdata())])
            return result
        if variants:
            save(HERE/(name+'.aseprite'),[(label,[paint(im) for im in states]) for label,states in variants],
                 (self.width,144))
        else:
            save(HERE/(name+'.aseprite'),[(label,[paint(im)]) for label,im,_ in self.layers],(self.width,144))

def corridor(s,kind):
    w=s.width
    s.zone(0,0,w,144,0)
    s.rect((0,0,w-1,143),1)
    s.rect((0,0,w-1,16),0)
    for x in range(0,w,40):
        s.line([(x,15),(x+12,1)],1)
        s.line([(x,16),(x+38,16)],2)
    # Broad plaster fields frame the oncoming figures in the combat wings.
    # Keep the tiled construction of the older rooms used outside this course.
    combat = kind in ('hall','class','gym')
    if combat:
        s.line([(0,23),(w-1,23)],0)
        s.rect((0,87,w-1,88),2)
        s.line([(0,89),(w-1,89)],0)
    for y in (() if combat else (22,39,55,71,87,103)):
        s.line([(0,y),(w-1,y)],0)
        for x in range(0 if y&8 else 12,w,24):
            s.line([(x,y+1),(x,y+15)],0)
    s.rect((0,104,w-1,109),2)
    s.line([(0,109),(w-1,109)],3)
    s.zone(0,112,w,32,5)
    s.rect((0,112,w-1,143),1)
    s.line([(0,114),(w-1,114)],0)
    s.line([(0,119),(w-1,119)],3)
    s.line([(0,122),(w-1,122)],0)
    s.line([(0,129),(w-1,129)],0)
    for x in range(0,w,32):
        s.line([(x+14,122),(x+7,127)],2)
        s.line([(x+6,130),(x-1,135)],2)
        s.line([(x+27,130),(x+22,135)],0)
    s.layer('School fittings')
    for x in range(8,w-32,96):
        if combat:
            s.rect((x,14,x+31,18),0)
            s.line([(x+1,15),(x+30,15)],2)
            s.rect((x+3,16,x+28,17),3)
        else:
            s.zone(x,16,32,8,1)
            s.rect((x,16,x+31,18),2)
            s.line([(x+3,17),(x+28,17)],3)
    if kind in ('hall','lockers','west','gym'):
        # Leave the chalkboards, trophy cabinets and exit signs a clear bay.
        bays = {'hall': (184,290,566,700,830),
                'gym': (48,360,578,696,967,1208,1380)}
        for x in bays.get(kind,range(48,w-49,72)):
            if combat:
                left=x//8*8
                s.zone(left,48,32,64,1)
                s.rect((left,48,left+31,111),0)
                for off in (1,11,21):
                    edge=left+off
                    s.rect((edge,49,edge+8,106),2)
                    s.line([(edge+7,50),(edge+7,105)],1)
                    for y in (54,57):
                        s.line([(edge+2,y),(edge+5,y)],1)
                    s.rect((edge+2,75,edge+3,78),0)
                    s.line([(edge+2,75),(edge+3,75)],3)
                s.rect((left+1,108,left+30,110),1)
            else:
                s.zone(x,48,32,64,1)
                s.rect((x,48,x+30,111),0)
                for off in (1,11,21):
                    left=x+off
                    s.rect((left,49,left+8,106),2 if kind=='lockers' else 1)
                    s.line([(left,50),(left+7,50),(left+7,104)],2)
                    for y in (54,58,93):
                        s.line([(left+2,y),(left+6,y)],0)
                    s.line([(left+2,76),(left+4,76)],3)
                s.line([(x,108),(x+29,108)],1)
    if kind=='class':
        for x in (48,248,448,856,984):
            s.zone(x,40,64,32,2)
            s.rect((x,40,x+63,71),0)
            s.rect((x+2,42,x+61,67),2)
            s.line([(x+7,58),(x+13,50),(x+20,58),(x+7,58)],3)
            s.line([(x+30,51),(x+42,51)],3)
            s.line([(x+30,56),(x+51,56)],3)
            s.line([(x+30,61),(x+45,61)],1)
            s.line([(x+1,68),(x+62,68)],1)
            s.line([(x+44,67),(x+49,67)],3)
        for x in range(1184,w-85,112):
            school_window(s,x,32,72)
            s.zone(x+8,72,48,16,2)
            s.sign('SCIENCE',x+32,76)
        for x in (88,232,376,520,664,808,952,1240):
            # Only the tabletop borrows the timber ink. Its palette shares
            # both plaster and chair-rail colors with the rest of the wall.
            s.zone(x,88,32,16,1)
            s.rect((x,93,x+31,96),0)
            s.rect((x+1,93,x+30,94),3)
            s.rect((x+3,96,x+28,101),0)
            s.rect((x+4,96,x+27,99),2)
            s.line([(x+13,97),(x+17,97)],0)
            for left in (x+3,x+26):
                s.rect((left,101,left+2,111),0)
                s.line([(left+1,101),(left+1,109)],3)
    if kind=='catwalk':
        for x in range(0,w,64):
            s.zone(x,32,64,48,2)
            s.rect((x+2,32,x+61,78),0)
            s.rect((x+4,34,x+59,76),1)
            s.line([(x+4,67),(x+38,34)],2)
            s.line([(x+15,76),(x+58,34)],2)
            s.line([(x+32,33),(x+32,77)],0)
            for y in (47,62):
                s.line([(x+5,y),(x+59,y)],0)
            s.zone(x,80,64,40,1)
            s.line([(x,90),(x+63,90)],3)
            s.line([(x,104),(x+63,104)],2)
            for off in (0,16,32,48):
                s.line([(x+off,91),(x+off,118)],0)
                s.line([(x+off+1,92),(x+off+1,116)],2)
    if kind=='hall':
        for x in (64,456):
            school_window(s,x,40,88,roof=x==64)
        s.zone(336,32,96,16,5)
        s.sign('HAWKINS MIDDLE',384,37)
    if kind=='lobby':
        gym_window(s,56,27,80)
        s.zone(56,52,88,12,3)
        s.sign('SNOW BALL',99,54)
    if kind=='west':
        # The dark kickplates belong to the collision/foot plane. Preserve
        # their exact pixels and carry them up into low, closed radiator boxes
        # below the new bays. The hall between them is deliberately quiet.
        for x in (336,408,480,552,624,696,768,840):
            s.rect((x,48,x+31,103),255)  # reveal the original masonry
            s.zone(x,48,32,40,0)
            s.rect((x,90,x+30,103),0)
            s.rect((x+1,91,x+29,103),1)
            s.line([(x+1,91),(x+29,91)],2)
            s.line([(x+4,95),(x+26,95)],0)
            s.line([(x+4,98),(x+26,98)],0)

        # Recessed steel school sash. Two large panes with a shallow
        # transom, the distant pitched roof running BEHIND all three bars.
        # No isolated glass glints: the broad sky is the negative shape.
        x=328
        s.zone(x,48,104,40,0)
        s.rect((x,48,x+103,83),0)
        s.rect((x+2,50,x+101,81),1)
        s.rect((x+5,52,x+98,78),2)
        s.poly([(x+5,73),(x+18,73),(x+31,65),(x+43,65),
                (x+56,73),(x+78,73),(x+83,70),(x+98,70),
                (x+98,78),(x+5,78)],1)
        # A squat chimney breaks the distant silhouette; no pointed tree
        # or bright reflection that could be mistaken for an active threat.
        s.rect((x+34,61,x+37,66),1)
        for dx in (33,65):
            s.rect((x+dx,51,x+dx+1,79),0)
            s.line([(x+dx+2,51),(x+dx+2,79)],1)
        s.line([(x+4,59),(x+99,59)],0)
        s.line([(x+4,60),(x+99,60)],1)
        s.line([(x+3,81),(x+99,81)],2)
        s.rect((x-2,83,x+105,85),0)
        s.line([(x-1,83),(x+104,83)],2)

        # Wood-and-glass athletics case: one broad cup on a square plinth
        # and a smaller pennant hung from a rail. One-pixel clusters give
        # the handles holes and keep the cup readable without signage.
        x=768
        s.zone(x,48,104,40,1)
        s.rect((x+1,48,x+102,84),0)
        s.rect((x+2,49,x+101,82),2)
        s.rect((x+4,51,x+99,79),0)
        s.rect((x+6,53,x+97,78),1)
        s.line([(x+7,53),(x+96,53)],0)
        cup=(
            '....2222222222222....',
            '.2222333333222222222.',
            '.2..2222222222222..2.',
            '.2..2222222222222..2.',
            '.2...23222222222...2.',
            '..2..23222222222..2..',
            '...222322222222222...',
            '......232222222......',
            '.......2322222.......',
            '........22222........',
            '.........222.........',
            '.........222.........',
            '.........232.........',
            '........22222........',
            '......222222222......',
            '......111111111......',
            '.....22222222222.....',
        )
        for row,inks in enumerate(cup):
            for col,ink in enumerate(inks):
                if ink!='.': s.draw.point((x+22+col,58+row),int(ink))
        s.rect((x+25,75,x+40,77),0)
        s.line([(x+27,75),(x+38,75)],2)
        s.line([(x+59,56),(x+59,73)],2)
        s.poly([(x+61,57),(x+84,57),(x+61,69)],2)
        # An inset stripe echoes the pennant's taper, not an extra glyph.
        s.line([(x+65,59),(x+74,59),(x+65,63)],1)
        s.line([(x+4,80),(x+99,80)],2)
        s.line([(x+2,83),(x+101,83)],1)
        for x in (156,396,636,900):
            s.zone(x,26,88,20,3)
            s.sign('WEST WING',x+40,31,2)
    if kind=='lockers':
        s.zone(416,56,48,48,6)
        s.rect((418,56,461,98),0)
        s.rect((422,59,456,93),1)
        s.line([(422,60),(456,60),(456,92)],2)
        s.rect((433,66,445,86),3)
        s.rect((428,72,450,80),3)
    if kind=='catwalk':
        for x in (99,530,860,1116,1530):
            s.sign('GYM BELOW',x,68)
    s.layer('Creeping roots')
    if kind in ('hall','class','west','lockers','catwalk','gym'):
        for x in range(112,w-62,464 if combat else 144):
            s.zone(x-8,0,48,16 if combat else 40,4)
            s.poly([(x-6,0),(x+26,0),(x+17,8),(x+14,14),
                    (x+10,15),(x+15,10),(x+9,7),(x+5,10),(x+1,31),(x-2,18),(x,11)],0)
            s.line([(x,0),(x+7,5),(x+12,4),(x+15,1)],2)
            s.line([(x+4,8),(x+1,20),(x-4,26)],2)
            s.line([(x+20,0),(x+25,3),(x+35,4)],2)
            s.line([(x+34,4),(x+36,10)],1)

def school_window(s,x,y,width,roof=False):
    # The complete sash fits its hardware palette area. A low roof seen
    # through the glass carries across the mullions, with room for a transom.
    s.zone(x,y,width,40,3)
    right=x+width-1
    s.rect((x,y,right,y+39),0)
    s.rect((x+2,y+2,right-2,y+35),2)
    if roof:
        s.poly([(x+2,y+28),(x+12,y+28),(x+23,y+23),(x+34,y+23),
                (x+46,y+29),(right-2,y+29),(right-2,y+35),(x+2,y+35)],1)
        s.rect((x+26,y+20,x+29,y+23),1)
    else:
        s.rect((x+2,y+31,right-2,y+35),1)
    s.line([(x+2,y+11),(right-2,y+11)],0)
    for dx in (width//3,2*width//3):
        s.rect((x+dx,y+2,x+dx+1,y+35),0)
    s.line([(x+2,y+2),(right-2,y+2)],1)
    s.line([(x+1,y+37),(right-1,y+37)],3)


def gym_window(s, x, y, width):
    s.zone(x,y,width,40,3)
    s.rect((x,y,x+width-1,y+38),0)
    s.rect((x+3,y+2,x+width-4,y+35),1)
    for i in range(9,width-8,8):
        off=(i//8)%3
        s.poly([(x+i-5,y+10),(x+i+1,y+9+off),(x+i+2,y+16),
                (x+i-2,y+20),(x+i-6,y+16)],2 if off else 3)
        s.line([(x+i-2,y+20),(x+i-3,y+26)],2)
        s.draw.point((x+i,y+30-off),3)
    mid=x+width//2
    s.rect((mid-1,y,mid+1,y+37),0)
    s.line([(x,y+37),(x+width-1,y+37)],2)

def door(s,x,label,pal):
    s.zone(x-17,72,35,48,pal)
    s.rect((x-15,78,x+15,119),0)
    s.rect((x-12,81,x+12,119),2)
    s.rect((x-9,84,x+9,113),1)
    s.line([(x-10,116),(x+9,116)],2)
    s.line([(x+13,81),(x+13,117)],3)
    s.line([(x+4,104),(x+8,104)],3)
    s.sign(label,x,72)

def root(s,x):
    s.zone(x-6,104,32,24,4)
    s.poly([(x-4,120),(x+1,115),(x+3,106),(x+7,113),(x+11,109),
            (x+13,116),(x+18,108),(x+19,118),(x+25,120)],0)
    s.line([(x-3,119),(x+4,117),(x+5,112)],2)
    s.line([(x+7,119),(x+11,114),(x+13,118),(x+17,118),(x+19,112)],3)

def ballroom(s):
    s.zone(0,0,160,144,0)
    s.rect((0,0,159,143),1)
    s.rect((0,0,159,15),0)
    # Quiet converging roof beams instead of the repeated bright chevrons.
    for verts in (((0,4),(33,17)), ((32,1),(57,17)), ((67,0),(75,17)),
                  ((107,0),(99,17)), ((151,2),(121,17)), ((159,7),(139,17))):
        s.line(verts,2)
    s.line([(0,17),(159,17)],0)
    s.line([(0,19),(159,19)],2)
    s.line([(0,24),(159,24)],0)
    s.line([(0,80),(159,80)],0)
    # A low wall seam, pushed out from behind the characters' faces.
    for x in (14,45,98,148):
        s.line([(x,81),(x,89)],0)
    s.zone(0,64,128,48,2)
    for x in range(0,128,16):
        s.rect((x,91,x+15,103),1)
        s.line([(x,91),(x+15,91)],2)
        s.line([(x+2,103),(x+1,110)],2)

    s.zone(0,104,160,40,5)
    s.rect((0,109,159,143),1)
    s.line([(0,109),(159,109)],2)
    for x in range(-16,176,16):
        if x%32==0:
            s.poly([(x,110),(x+10,110),(x+17,118),(x+3,118)],2)
            s.poly([(x+16,119),(x+31,119),(x+38,127),(x+18,127)],2)
        s.line([(x,110),(x+3,118),(x+6,128)],0)
    s.line([(0,118),(159,118)],0)
    # The same gym's half-court circle, seen flatter at the side-on camera.
    # It is paint, not a platform: no mark at the collision/foot line.
    s.line([(44,112),(46,110),(52,108),(61,107),(86,107),(96,108),
            (103,110),(107,112),(103,114),(97,115),(85,116),(61,116),
            (52,115),(46,114),(44,112)],3)

    s.layer('Dance decorations')
    s.zone(0,24,160,16,3)
    s.line([(2,25),(20,28),(41,29),(57,30),(75,31),(101,30),(131,27),(159,24)],2)
    # A handful of string lights, not a second bright horizontal border.
    for x,y in ((17,28),(39,29),(54,31),(103,30),(122,29),(141,26)):
        s.draw.point((x,y+1),3)
    s.sign('SNOW BALL',80,33,3)
    s.zone(64,8,32,16,2)
    s.line([(79,6),(79,8)],2)
    # A tiny round, faceted ball of mirror glass, not a new spotlight.
    for y,row in enumerate((
        '....000000....',
        '..0033322200..',
        '.032232222210.',
        '03233323212110',
        '03222222222110',
        '02323232221110',
        '02222222221110',
        '02232212212110',
        '02221212211110',
        '01221212111110',
        '.011111111110.',
        '..0011111100..',
        '....000000....',
    ),9):
        for x,v in enumerate(row,73):
            if v!='.':s.draw.point((x,y),int(v))

    # The Snow Ball film's three cool paper stars. The gap on the right keeps
    # the hanging Max pose and Vecna's tells clear, with no competing pink bulbs.
    for x,y,r in ((28,47,7),(57,53,5),(105,47,6)):
        s.zone(x-r,40,r*2+1,24,2)
        s.line([(x,38),(x,y-r)],2)
        s.line([(x-r,y),(x+r,y)],3)
        s.line([(x,y-r),(x,y+r)],3)
        s.line([(x-r+2,y-1),(x-r+4,y),(x-r+2,y+1)],2)
        s.line([(x+r-2,y-1),(x+r-4,y),(x+r-2,y+1)],2)
        s.line([(x-1,y-r+2),(x,y-r+4),(x+1,y-r+2)],2)
        s.line([(x-1,y+r-2),(x,y+r-4),(x+1,y+r-2)],2)
        for j in (-1,1):
            for k in (-1,1):
                s.line([(x+j*2,y+k*2),(x+j*(r-2),y+k*(r-2))],2)
                s.draw.point((x+j*(r-2),y+k*(r-2)),3)
        s.draw.point((x,y),2)

    # Dim backboard reappears on axis from the establishing shot. The lines
    # share a wall ink, not the brighter action/foreground palette.
    s.rect((73,60,88,67),2)
    s.rect((74,61,87,66),1)
    s.line([(78,65),(78,63),(83,63),(83,65)],2)
    s.line([(76,67),(85,67)],2)
    s.line([(77,68),(79,72),(82,72),(84,68)],2)

    s.zone(0,80,32,32,1)
    s.rect((5,87,22,107),0)
    s.rect((7,88,20,104),2)
    s.draw.ellipse((9,91,18,100),fill=1,outline=3)
    s.draw.point((12,94),3)

def storm(s):
    w=s.width
    s.zone(0,0,w,144,1)
    s.rect((0,0,w-1,143),1)
    s.zone(0,8,w,64,0)
    for x in range(0,w,80):
        s.poly([(x,27),(x+49,8),(x+78,12),(x+39,23),(x+70,26),(x+34,33),(x,31)],2)
        s.poly([(x,60),(x+48,38),(x+79,41),(x+60,48),(x+19,53),(x+33,60),(x,67)],2)
        s.line([(x+6,45),(x+26,20),(x+20,40),(x+28,38),(x+9,59)],3)
    s.zone(0,72,w,48,2)
    for x in range(0,w,40):
        s.poly([(x,112),(x+10,94),(x+8,80),(x+23,84),(x+28,77),
                 (x+24,96),(x+38,106),(x+39,120),(x,120)],0)
        s.line([(x,111),(x+9,97),(x+10,84),(x+19,86)],2)
    s.zone(0,120,w,24,5)
    s.rect((0,120,w-1,143),1)
    s.line([(0,120),(w-1,120)],2)
    for x in range(0,w,32):
        s.line([(x,123),(x+6,127),(x+11,126),(x+20,131)],2)
    s.layer('The opening')
    s.zone(w-88,32,56,88,3)
    s.draw.ellipse((w-85,37,w-35,116),fill=0)
    s.draw.ellipse((w-81,40,w-39,114),fill=2)
    s.draw.ellipse((w-77,45,w-43,111),fill=3)
    s.draw.ellipse((w-74,49,w-46,108),fill=2)
    s.draw.ellipse((w-70,55,w-50,105),fill=1)

def room_art():
    for kind,name,w,doors,roots in ROOMS:
        if kind in ('hall','class','west'):continue # authored by school_course.rooms()
        s=Scene(kind,w)
        if kind=='ballroom': ballroom(s)
        elif kind=='storm': storm(s)
        else: corridor(s,kind)
        s.layer('Doorways and hazards')
        for x, label, pal in doors: door(s,x,label,pal)
        for x in roots:
            if kind!='catwalk':
                root(s,x)
                continue
            gap={305:18,565:20,827:21,996:24,1239:26,1481:28}[x]
            s.zone(x-4,96,gap+10,32,4)
            s.rect((x,95,x+gap-1,127),0)
            s.line([(x-3,111),(x-1,116),(x-1,121)],3)
            s.line([(x+gap,119),(x+gap,116),(x+gap+3,113)],3)
            s.line([(x+3,123),(x+7,122),(x+9,126)],2)
        if kind!='ballroom':
            s.write(name)
            continue
        s.rect((137,83,153,119),0)
        s.line([(138,84),(152,84),(152,116)],3)
        s.rect((140,87,151,119),1)
        s.line([(145,94),(144,115),(140,118)],2)
        # Frame 1 has an exit bound in vines. Frame 2 adds the encroaching
        # left wall. Frame 3 clears the door and pulls the roots off the floor.
        variants=[(label,[im,im,im]) for label,im,_ in s.layers]
        s.layer('Vecna’s vines')
        s.zone(136,80,24,40,4)
        s.zone(0,96,24,24,4)
        for x in (136,143,150):
            s.poly([(x,118),(x+7,101),(x+2,93),(x+7,82),(x+11,95),(x+7,105),(x+5,119)],0)
            s.line([(x+1,117),(x+6,106),(x+7,99),(x+5,94),(x+7,86)],2)
            s.draw.point((x+6,104),3)
        bars=s.image.copy()
        for x in (0,7,14,21):
            s.poly([(x-5,119),(x,109),(x-2,98),(x+3,102),(x+4,110),(x+9,119)],0)
            s.line([(x,118),(x+2,111),(x+1,104)],2)
        variants.append(('Vecna’s vines',[bars,s.image,Image.new('L',(160,144),255)]))
        s.write(name,variants)

SPRITE_INKS=[
    ('#211722','#e88c94','#ffe6bc'),('#27192b','#aa5b68','#ffd09b'),
    ('#281829','#9e587f','#ffd09b'),('#241926','#a64f63','#ffac9e'),
    ('#2b1930','#c67144','#ffd9b0'),('#335574','#66b5dc','#e4f8ff'),
    ('#581e43','#ff516a','#ffcf9a'),('#332836','#67a9a3','#f8e4b0'),
]

def sprite_art():
    art=Image.new('RGBA',(8*24,6*32))
    def cel(i,ink,paint):
        tile=Image.new('L',(24,32))
        paint(ImageDraw.Draw(tile))
        colors= [(0,0,0,0)] + [tuple(bytes.fromhex(v[1:]))+(255,) for v in SPRITE_INKS[ink]]
        rgba=Image.new('RGBA',tile.size)
        rgba.putdata([colors[v] for v in tile.getdata()])
        art.paste(rgba,((i%8)*24,(i//8)*32))

    # Same hand-authored grid as the editable Aseprite source. Pixel indexes
    # are transparent, dark outline, rose jacket and cream skin/shoe accents.
    lines=[r for r in (HERE/'Eleven cels.txt').read_text().splitlines()
           if r and not r.startswith('#')]
    assert len(lines)==8*32 and all(len(r)==24 for r in lines)

    def eleven(d,i):
        for y,row in enumerate(lines[i*32:(i+1)*32]):
            for x,c in enumerate(row):
                if c!='.':d.point((x,y),fill='.dps'.index(c))

    for i in range(8):
        cel(i,0,lambda d,i=i:eleven(d,i))

    def demo(d,pose,guard):
        coil=pose==2
        lunge=pose==3
        rest=pose==4
        hy=17 if coil else 15 if rest else 13 if lunge else 8 if guard else 11
        hx=15 if guard else 14
        torso=[(7,hy+3),(12,hy+1),(16,hy+6),(17,25),(14,28),(9,26),(6,22)]
        d.polygon(torso,fill=1)
        d.line([(8,hy+5),(12,hy+6),(13,24)],fill=2,width=3)
        d.line([(9,24),(7 if pose==1 else 5,30),(9,30)],fill=1,width=3)
        d.line([(14,24),(17 if pose==1 else 13,29),(20 if pose==1 else 16,30)],fill=2,width=2)
        arm=(23,hy+6) if lunge else (19,hy+15) if not coil else (22,hy+3)
        d.line([(13,hy+7),(17,hy+8),arm],fill=1,width=4)
        d.line([(15,hy+7),(18,hy+7),arm],fill=2,width=2)
        d.point(arm,3)
        # Five lobes around a hollow face, plus plated shoulders on the guard.
        petals=[(hx-8,hy-1),(hx-5,hy-4),(hx-2,hy-3),(hx-1,hy-8),
                (hx+2,hy-7),(hx+4,hy-4),(hx+8,hy-5),(hx+8,hy-1),
                (hx+5,hy+1),(hx+8,hy+4),(hx+5,hy+7),(hx+1,hy+5),
                (hx-3,hy+8),(hx-6,hy+5),(hx-4,hy+2)]
        if coil or rest:
            petals=[(x-1,hy+(y-hy)//2) for x,y in petals]
        d.polygon(petals,fill=2,outline=1)
        d.ellipse((hx-2,hy-2,hx+4,hy+4),fill=1)
        for pt in ((hx-1,hy),(hx+2,hy-1),(hx+3,hy+2),(hx,hy+3)):d.point(pt,3)
        if guard:
            d.polygon([(4,hy+4),(9,hy+3),(13,hy+7),(11,hy+12),(5,hy+12),(3,hy+9)],fill=2,outline=1)
            d.line([(5,hy+6),(9,hy+5),(11,hy+8)],fill=3)
            d.line([(8,hy+9),(10,hy+11)],fill=1)
    for i in range(5):
        cel(8+i,1,lambda d,i=i:demo(d,i,False))
        cel(17+i,2,lambda d,i=i:demo(d,i,True))

    def caster(d,i):
        # Hung on the wall with recurved forelimbs. Its pale jaw points down.
        y=9+(i==3)*5
        d.polygon([(1,5),(5,6),(7,14),(11,9),(15,9),(18,15),(21,9),(23,9),
                   (22,20),(19,24),(16,20),(10,24),(6,22),(1,15)],fill=1)
        d.line([(2,7),(5,11),(6,18),(10,20),(11,13),(14,11),(17,16)],fill=2,width=2)
        d.polygon([(9,y+5),(13,y+3),(18,y+4),(20,y+7),(16,y+9),(11,y+9)],fill=2)
        d.line([(13,y+7),(16,y+7),(18,y+6)],fill=3)
        if i==1:d.line([(17,14),(19,10),(23,9)],3)
        if i==2:d.line([(19,15),(22,17),(23,20)],3)
        d.line([(11,22),(9,28),(7,26)],fill=2,width=2)
        d.line([(16,23),(18,28),(20,26)],fill=2,width=2)
    for i in range(4):
        cel(13+i,1,lambda d,i=i:caster(d,i))

    def vecna(d,i):
        bend=i in (1,4,5)
        y=6 if bend else 1
        left=(1,27) if i==1 else (0,5) if i==2 else (0,15) if i==3 else (2,21)
        d.polygon([(7,y+8),(8,y+1),(12,y),(16,y+2),(18,y+6),(16,y+12),
                   (19,20),(17,29),(21,30),(21,31),(12,31),(11,25),
                   (8,30),(4,31),(4,28),(7,20),(4,16)],fill=1)
        d.ellipse((8,y,16,y+8),fill=2)
        d.line([(8,y+4),(11,y+3),(14,y+4),(16,y+3)],fill=1)
        d.point((10,y+4),3); d.point((14,y+4),3)
        d.line([(11,y+7),(12,y+6),(14,y+7)],fill=3)
        d.line([(11,y+10),(10,y+14),(14,24),(13,28)],fill=2,width=2)
        d.line([(15,y+11),(14,y+14),(16,21),(15,25)],fill=2)
        d.line([(8,y+11),(4,y+14),left],fill=1,width=5)
        d.line([(7,y+11),(4,y+13),left],fill=2,width=3)
        d.line([(left[0],left[1]),(left[0]+3,left[1]-2)],fill=3)
        d.line([(16,y+11),(20,20),(20,23)],fill=2,width=2)
        d.line([(8,25),(7,29)],fill=2,width=2)
    for i in range(6):
        cel(22+i,3,lambda d,i=i:vecna(d,i))
    def maxfigure(d,free,step=False):
        d.polygon([(6,22),(6,13),(9,8),(14,8),(17,11),(18,21),(16,25),(15,30),
                   (12,30),(11,26),(9,31),(5,31),(5,28)],fill=1)
        d.polygon([(8,11),(11,9),(15,10),(16,14),(15,17),(10,19),(7,17)],fill=2)
        d.rectangle((11,12,15,16),fill=3);d.point((14,13),1)
        d.polygon([(9,19),(15,18),(16,23),(14,26),(9,25)],fill=3)
        d.line([(9,20),(5 if free else 3,19),(3,15)],fill=2,width=2)
        d.line([(15,20),(19,19),(20,15 if not free else 21)],fill=2,width=2)
        if step:
            d.rectangle((4,26,20,31),fill=0)
            d.line([(10,25),(6,30),(3,30)],fill=1,width=2)
            d.line([(13,24),(16,27),(19,29)],fill=1,width=2)
            d.point((19,29),3)
    cel(28,4,lambda d:maxfigure(d,False))
    cel(29,4,lambda d:maxfigure(d,True))

    def chair(d):
        d.polygon([(0,1),(5,1),(5,4),(7,4),(7,7),(5,7),(5,5),(3,5),(2,7),(1,7),(1,4)],fill=1)
        d.line([(1,1),(4,1),(4,4),(6,4),(6,6)],fill=3)
        d.line([(2,2),(2,4),(4,4)],fill=2)
    cel(30,7,chair)
    cel(31,7,lambda d:d.polygon([(1,3),(3,1),(6,1),(7,3),(5,6),(2,7)],fill=3,outline=1))
    cel(32,5,lambda d:d.line([(1,1),(4,4),(7,1)],fill=3,width=2))
    cel(33,5,lambda d:d.arc((0,0,7,7),45,314,fill=2))
    cel(34,5,lambda d:(d.arc((0,0,15,15),285,76,fill=3,width=2),
                        d.arc((2,3,11,12),290,66,fill=2)))
    cel(35,6,lambda d:d.polygon([(0,1),(4,2),(7,0),(6,4),(7,7),(3,5),(1,7),(2,4)],fill=3))
    cel(36,5,lambda d:(d.line([(0,4),(7,4)],fill=3),d.line([(4,0),(4,7)],fill=3),
                        d.point((3,3),2),d.point((5,5),2)))
    cel(37,6,lambda d:d.line([(0,6),(3,3),(6,4),(7,1)],fill=2,width=2))
    cel(38,6,lambda d:d.line([(0,5),(3,3),(6,3),(7,2)],fill=2,width=2))
    cel(39,6,lambda d:d.polygon([(0,7),(1,4),(3,2),(4,5),(6,0),(7,7)],fill=3,outline=2))
    cel(40,6,lambda d:(d.line([(1,1),(6,6)],fill=2),d.line([(6,1),(1,6)],fill=2),d.point((3,3),3)))
    cel(41,6,lambda d:d.polygon([(0,7),(2,3),(1,1),(4,3),(5,0),(6,4),(7,7)],fill=2,outline=1))
    cel(42,4,lambda d:maxfigure(d,True,True))
    save(HERE/'Characters and powers.aseprite',[('Native animation cels',[art])],art.size)

if __name__ == '__main__':
    room_art()
    sprite_art()
    from school_course import rooms, sheet
    rooms()
    sheet()

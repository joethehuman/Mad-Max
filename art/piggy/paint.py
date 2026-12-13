"""Aseprite writer, atlas layout and ink sets.

The three live school wings are authored in school.py. Use dance.py for the
arena and fight_motion.py for Vecna. The legacy corridor recipes below only
apply to the original, unused rooms and the old running backdrop.
"""
from pathlib import Path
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
    'ballroom': ['#17182e #252940 #69314a #984030', '#101221 #352545 #725178 #c287ad',
                 '#17182e #252940 #4e526d #9aaacf', '#252940 #282038 #384860 #f0e8d8',
                 '#17182e #252940 #672d4b #a94969', '#17182e #252940 #a57685 #ffcd9b',
                 '#17182e #252940 #8c7eaa #efd9ef'],
    'storm': ['#101221 #361c34 #652842 #994451', '#101221 #461a35 #8a364a #c9515b',
              '#101221 #392539 #634051 #8a6472', '#101221 #51243b #ac4252 #ffb589',
              '#101221 #43233b #87374f #db6568', '#101221 #331f2f #6c3546 #a8606c',
              '#101221 #50283c #a65659 #f2c195']
}
ROOMS = [
    ('hall','Main Hall',696,(),()),
    ('class','Classrooms',856,(),()),
    ('west','West Wing',1056,(),()),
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
        if kind in ('hall','class','west','ballroom'):continue # school_course.rooms() and dance.py
        s=Scene(kind,w)
        if kind=='storm': storm(s)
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
        s.write(name)

SPRITE_INKS=[
    ('#211722','#e88c94','#ffe6bc'),('#27192b','#aa5b68','#ffd09b'),
    ('#281829','#9e587f','#ffd09b'),('#21142c','#b34950','#ffae81'),
    ('#2b1930','#c67144','#ffd9b0'),('#335574','#66b5dc','#e4f8ff'),
    ('#581e43','#ff516a','#ffcf9a'),('#332836','#67a9a3','#f8e4b0'),
]

if __name__ == '__main__':
    # Hand-inked effects and the unused prototype rooms stay in their masters.
    from school_course import rooms, sheet
    rooms()
    sheet()

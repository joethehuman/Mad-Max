"""Re-author the editable extended Hawkins master at native resolution.

Keep the original skyline, buildings and deck in separate layers. Collision
silhouettes are stamped from the same hand-placed course used by the cartridge.
"""
import random
import struct
import sys
import zlib
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from export_ase import layered_frames
from prepare import FINISH, ROUTE, rise_at

SIZE = (8384, 136)
INK = '#39364a'
DEEP = '#335665'
MOSS = '#477d80'
SAGE = '#80a79a'
PALE = '#bfd0ac'
BRICK = '#884e5a'
ROSE = '#bd7363'
GOLD = '#f2ac56'
CREAM = '#ffe6ba'
ROAD = '#c9baa0'

def scenery():
    _, _, original = next(layered_frames(ROOT/'art/Hawkins.aseprite'))
    layers = []
    # The cemetery sequence has its own skyline, walls, trees and gate.
    for name, x, y, image in original[:3]:
        layer = Image.new('RGBA', SIZE)
        layer.paste(image.crop((0,0,5960,136)), (0,0))
        pos = 5960
        while pos < SIZE[0]:
            if name.startswith('Sky'):
                piece = image.crop((4480,0,5120,136))
            elif name.startswith('Lawns'):
                piece = image.crop((5972,0,6070,136))
            else:
                piece = image.crop((5996,0,6092,136))
            layer.paste(piece, (pos,0))
            pos += piece.width
        layers.append((name,layer))
    layer = Image.new('RGBA', SIZE)
    d = ImageDraw.Draw(layer)
    rng = random.Random(1986)
    # Low retaining wall, pier caps, iron rail and varied stepped gravestones.
    d.rectangle((5958,94,8383,101), fill=DEEP)
    d.line((5958,94,8383,94), fill=SAGE)
    for x in range(5964,8380,21):
        y = 96 + (x//21%2)*2
        d.line((x,y,x+7,y),fill=MOSS)
    for x in range(5978,8340,36):
        h = rng.randrange(9,21); w = rng.randrange(4,7)
        y = 92-h
        d.polygon([(x-w,92),(x-w,y+4),(x-w+2,y+1),(x,y),(x+w-1,y+2),(x+w,y+4),(x+w,92)],fill=MOSS)
        d.line((x-w+1,y+5,x-w+1,90),fill=SAGE)
        d.line((x-2,y+7,x+2,y+7),fill=DEEP)
        d.rectangle((x-w-2,91,x+w+2,93),fill=MOSS)
    for x in range(5960,8110,104):
        for i in range(0,94,9):
            d.line((x+i,88,x+i,96), fill=DEEP)
            d.point((x+i,87),fill=SAGE)
        d.line((x,91,x+94,91),fill=DEEP)
        d.rectangle((x+95,85,x+101,98),fill=MOSS)
        d.line((x+94,85,x+102,85),fill=PALE)
    for x in (6024,6288,6488,6776,6980,7280,7488,7824,8030):
        trunk = rng.randrange(36,68); y=94-trunk
        d.polygon([(x-4,95),(x-2,y+4),(x,y),(x+2,y+4),(x+3,95)],fill=DEEP)
        for k in range(4):
            tip=y+k*6
            depth=13+k*3
            w=4+k*3
            d.polygon([(x,tip),(x+w,tip+depth),(x+3,tip+depth-3),(x-2,tip+depth),(x-w-1,tip+depth+1)], fill=DEEP)
            d.line((x-1,tip+5,x-w+1,tip+depth-2),fill=MOSS)
    # Preserve the hand-pixelled doorway and clock, once, at the finish.
    layer.alpha_composite(original[1][3].crop((6102,36,6200,101)),(FINISH-42,36))
    layers.append(('Cemetery / ironwork and cypresses',layer))
    return layers

def fixtures():
    layer = Image.new('RGBA',SIZE)
    d = ImageDraw.Draw(layer)
    for x,kind,w in ROUTE:
        # Stamp in local space and bend each column by the deck rise, just
        # as the original painter bent the timber and as the board follows it.
        tile=Image.new('RGBA',(w+12,66)); p=ImageDraw.Draw(tile)
        left,right=5,5+w-1
        if kind=='gap':
            p.polygon([(left,40),(right,40),(right,63),(left,63)],fill=INK)
            p.polygon([(left+1,42),(right-2,42),(right-2,49),(left+5,56)],fill=DEEP)
            p.line((left-2,39,left-2,60),fill=CREAM,width=2)
            p.line((right+1,39,right+1,62),fill=CREAM,width=2)
            # A chipped back edge, lit cross-section and dark throat give the
            # hole depth. Bridge gaps expose the ends of two broken planks.
            for j in range(left+2,right-3,8):
                p.line((j,39,j+4,40),fill=BRICK)
                p.line((j+2,41,j+4,43),fill=MOSS)
            if 4050<x<5960:
                for side,sign in ((left,1),(right,-1)):
                    p.polygon([(side,50),(side+sign*4,51),(side+sign*2,53),(side,57)],fill=ROSE)
            p.line((left+2,43,left+4,50),fill=MOSS)
            p.line((right-1,42,right-1,53),fill=MOSS)
            for j in range(left+4,right-4,11):
                p.line((j,56,j+3,54),fill=DEEP)
        elif kind=='rough':
            # A few irregular stone faces make a continuous patch in the
            # road. Use the asphalt palette's own inks so it survives packing.
            p.polygon([(left,50),(left+5,46),(right-5,46),(right,49),
                       (right-1,52),(right-6,55),(left+5,55),(left,53)],fill='#b2a893')
            for dx,y,size in ((2,51,4),(8,48,5),(11,54,4),(16,51,6),
                              (21,47,3),(24,53,5),(30,49,5),(34,52,3)):
                j=left+dx
                if j+size>right-1:continue
                p.polygon([(j,y),(j+1,y-2),(j+size-2,y-2),
                           (j+size,y),(j+size-1,y+1),(j,y+1)],fill=INK)
                if size>=5:p.line((j+1,y-1,j+size-2,y-1),fill=GOLD)
        elif kind=='lip':
            # Torn asphalt rises as a wedge with one warm exposed face; the
            # flat shadow at its foot keeps it visually attached to the road.
            p.polygon([(left-1,51),(left+1,49),(right-4,44),(right-1,44),
                       (right+1,50),(right,52),(left,53)],fill=INK)
            p.polygon([(left+2,50),(right-4,46),(right-2,46),(right-2,48),
                       (left+4,51)],fill=GOLD)
        elif x<4050:
            # Broad scallops, a light weighted hem and a rear support.
            # The same dark suspension line sits at head height in each sector.
            p.rectangle((right-3,10,right,36),fill=INK)
            p.rectangle((right-2,14,right-1,32),fill=ROSE)
            p.polygon([(left,11),(left+4,7),(right,7),(right,18),(right-4,20),
                       (left+3,20),(left,18)],fill=INK)
            p.polygon([(left+2,12),(left+5,9),(right-2,9),(right-2,16),
                       (left+2,16)],fill=ROSE)
            for j in range(left+5,right-5,12):
                p.polygon([(j+2,9),(j+6,9),(j+4,16),(j,16)],fill=CREAM)
            p.rectangle((left+2,17,right-2,18),fill=CREAM)
        else:
            # A low crossing limb. The hooked tip carries two strips of
            # trail tape around the wood, above a dark unbroken lower edge.
            p.polygon([(left,15),(left+4,12),(left+12,13),(right-11,8),
                       (right-6,6),(right-3,0),(right,0),(right,34),(right-6,34),
                       (right-7,16),(left+14,21),(left+4,21),(left,18)],fill=INK)
            p.polygon([(left+1,15),(left+6,14),(left+12,15),(right-10,10),
                       (right-6,9),(right-8,12),(left+14,18),(left+3,18)],fill=ROSE)
            for j in (left+5,left+12):
                p.polygon([(j,14),(j+3,14),(j+4,19),(j+1,19)],fill=CREAM)
            p.polygon([(right-12,11),(right-17,8),(right-23,5),(right-18,5),
                       (right-10,8)],fill=INK)
        for col in range(tile.width):
            at=x+col-left
            layer.alpha_composite(tile.crop((col,0,col+1,66)),(at,70-rise_at(at)))
    return layer

def save(layers):
    def chunk(kind,data):
        return struct.pack('<IH',len(data)+6,kind)+data
    chunks=[]
    for name,_ in layers:
        label=name.encode()
        chunks.append(chunk(0x2004,struct.pack('<6HB3xH',3,0,0,0,0,0,255,len(label))+label))
    for i,(_,image) in enumerate(layers):
        x,y,r,b=image.getbbox()
        cel=struct.pack('<HhhBH7xHH',i,x,y,255,2,r-x,b-y)
        chunks.append(chunk(0x2005,cel+zlib.compress(image.crop((x,y,r,b)).tobytes(),9)))
    frame=struct.pack('<I3H6x',16+sum(map(len,chunks)),0xf1fa,len(chunks),100)+b''.join(chunks)
    head=struct.pack('<I5HI',128+len(frame),0xa5e0,1,*SIZE,32,1)
    (ROOT/'art/After School.aseprite').write_bytes(head.ljust(128,b'\0')+frame)

if __name__=='__main__':
    save(scenery()+[('Skate line / gaps, gravel, seams and overheads',fixtures())])

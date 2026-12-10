"""Paint the school impact poses, Vecna's moving cels and the two vine weaves."""
import sys
from PIL import Image, ImageDraw

from paint import HERE, SPRITE_INKS, save
sys.path.insert(0,str(HERE.parents[1]/'tools'))
from export_ase import frames


def stamp(im, x, y, rows):
    for dy,row in enumerate(rows):
        for dx,ink in enumerate(row):
            if ink!='.':
                im.putpixel((x+dx,y+dy),int(ink))


def limb(draw, joints, near=True, width=4):
    draw.line(joints,1,width=width,joint='curve')
    draw.line(joints,2,width=2 if near else 1,joint='curve')


def color(im,pal):
    inks=[(0,0,0,0),*[tuple(bytes.fromhex(c[1:]))+(255,) for c in SPRITE_INKS[pal]]]
    result=Image.new('RGBA',im.size)
    result.putdata([inks[p] for p in im.getdata()])
    return result


# Torsion lives in the changing hips, elbows and legs. The same skull landmarks
# and the branching collarbone register the actor through every silhouette.
SKULL=('...1111..','..122221.','.12233221','.12222221','122112221',
       '131123211','12221121.','.1211221.','..13221..','...111...')
CHEST=('...11111...','..12222211.','.1233222211','12221123221',
       '121.1221121','.1..1221221','....121121.','...1221121.',
       '...1221221.','...1211221.','..12111221.')
CLAW=('..12.','..22.','.1221','12221','321.2','2.2.3','..3..')


def vecna(index):
    im=Image.new('L',(32,32))
    d=ImageDraw.Draw(im)
    # Front arm, back arm, far foot and near foot landmarks, facing left.
    poses=(
        # jump coil, thighs folded into a low squat
        (11,10,[(18,19),(23,22),(26,18)],[(16,19),(10,22),(8,26)],
         [(19,25),(23,26),(21,30),(25,30)],[(17,24),(11,25),(14,30),(9,30)]),
        # in flight, knees raised and heels trailing
        (9,4,[(16,14),(23,15),(26,10)],[(13,14),(7,13),(5,9)],
         [(17,21),(21,24),(25,19),(28,18)],[(16,21),(10,20),(13,26),(17,27)]),
        # arm coiled behind shoulder and opposite hand measuring the target
        (13,2,[(19,12),(24,15),(25,9)],[(15,13),(12,17),(8,16)],
         [(20,21),(25,24),(24,30),(27,30)],[(18,20),(14,24),(11,30),(8,30)]),
        # fist forward at y=12..16 (world 98..102); low shoulders and long back leg
        (9,4,[(15,14),(21,18),(24,16)],[(12,15),(7,11),(3,8)],
         [(17,22),(23,25),(26,30),(29,30)],[(15,22),(9,23),(8,30),(5,30)]),
        # winded, wrists below bent knees; hands and chest face the player
        (7,9,[(14,19),(21,20),(23,24)],[(11,19),(8,24),(5,27)],
         [(15,24),(19,30),(25,30),(27,29)],[(12,25),(10,24),(7,30),(4,30)]),
    )
    x,y,back,front,far,near=poses[index]
    limb(d,far,False);limb(d,near)
    limb(d,back,False)
    ex,ey=back[-1]
    if index==2:
        stamp(im,ex-2,ey-3,('1221','23321','22221','.111.'))
    else:
        d.line([(ex,ey),(ex+1,ey-2)],2)
        d.point((ex+1,ey-2),3)
    stamp(im,x+1,y+7,CHEST)
    limb(d,front,True,4)
    ex,ey=front[-1]
    if index==3:
        stamp(im,0,6,('.1111.','122221','233221','222211','.1111.'))
    elif index==1:
        stamp(im,ex-2,ey-3,('2..3.','22.2.','.2221','..221','...11'))
    elif index==2:
        stamp(im,ex-3,ey-1,('..111','32221','.221.','2..2.'))
    else:
        stamp(im,ex-2,ey-2,CLAW)
    stamp(im,x,y,SKULL)
    return im


def enemy(source,guard,landed):
    im=Image.new('L',(32,32))
    d=ImageDraw.Draw(im)
    pal=2 if guard else 1
    inks=[(0,0,0,0),*[tuple(bytes.fromhex(c[1:]))+(255,) for c in SPRITE_INKS[pal]]]
    pose=17 if guard else 8
    ox,oy=(pose%8)*24,(pose//8)*32
    src=source.crop((ox,oy,ox+24,oy+32))
    body=Image.new('L',src.size);body.putdata([inks.index(c) for c in src.getdata()])
    if guard:
        # A bent hip and elbows leave an open gap under the airborne forearm.
        x,y=(12,16) if landed else (8,4)
        hips=(x+3,y+12)
        legs=([(14,27),(9,28),(5,30)],[(15,28),(21,29),(25,30)]) if landed else (
            [hips,(16,22),(22,20),(24,20)],[hips,(10,24),(14,28),(17,28)])
        arms=([(18,25),(22,29),(29,30)],[(16,25),(10,27),(7,27)]) if landed else (
            [(15,15),(21,16),(23,12)],[(12,14),(7,12),(5,8)])
        for line in (*legs,*arms):limb(d,line,True,3)
        stamp(im,x,y+7,('..111111','..122211','.1222321','12211221',
                        '1212211.','122111..','12111...','1111....'))
        # Copy the complete flower, including the dark throat. Only the petal
        # mask is used here, so the original shoulder does not cross the face.
        head=body.crop((7,0,20,12))
        im.paste(head,(x,y),head.point(lambda a:255 if a else 0))
    else:
        y=24 if landed else 13
        rear,front=(7,y),(17,y-2)
        legs=([rear,(5,29),(2,30)],[(10,y),(11,29),(8,30)],
              [front,(22,29),(27,30)],[(14,y),(16,30),(21,30)]) if landed else (
                [rear,(6,19),(3,20)],[(10,y),(9,20),(13,21)],
                [front,(22,14),(25,10)],[(16,y),(20,18),(24,17)])
        for line in legs:limb(d,line,True,3)
        torso=body.crop((1,13,19,23))
        im.paste(torso,(4,y-5),torso.point(lambda a:255 if a else 0))
        head=body.crop((14,10,24,19))
        im.paste(head,(18,y-8),head.point(lambda a:255 if a else 0))
    return im


def effects():
    ground=Image.new('L',(32,32))
    stamp(ground,6,21,('.........2..........','........22.......2..','......1232.....122..',
                        '....1223221...1221..','..123322122112221...','23322221122322221122',
                        '.122111..1222111122.','..11......111.......'))
    tip=Image.new('L',(32,32))
    stamp(tip,12,20,('..1121..','..1231..','..12221.','.122212.','..12321.',
                     '.12221..','112221..','.1221...','..121...','..121...',
                     '...21...','...3....'))
    shaft=Image.new('L',(32,32))
    stamp(shaft,12,24,('..1221..','..1231..','..123211','.1222221',
                       '112321..','122221..','..1221..','..1221..'))
    across=Image.new('L',(32,32))
    stamp(across,12,24,('........','......1.','.....12.','.1122211',
                        '22332222','32111223','11.....1','........'))
    return ground,tip,shaft,across


if __name__=='__main__':
    original,_=next(frames(HERE/'School fighters.aseprite'))
    poses=[(vecna(i),3) for i in range(5)]
    poses += [(im,3) for im in effects()]
    poses += [(enemy(original,g,l),2 if g else 1) for g in (False,True) for l in (False,True)]
    whip=Image.new('L',(32,32))
    stamp(whip,12,24,('........','........','.1111...','12232111',
                      '23223222','32221223','12212111','.111....'))
    poses.append((whip,3))
    across2=Image.new('L',(32,32))
    stamp(across2,12,24,('........','........','.111....','22221111',
                        '33122222','21111233','...12111','....1...'))
    shaft2=Image.new('L',(32,32))
    stamp(shaft2,12,24,('..1221..','..12321.','...1221.','...12321',
                         '...12221','..1221..','..1231..','..1221..'))
    poses.extend(((across2,3),(shaft2,3)))
    sheet=Image.new('RGBA',(32*len(poses),32))
    for i,(im,pal) in enumerate(poses):sheet.paste(color(im,pal),(32*i,0))
    save(HERE/'Vines and recoil.aseprite',[('Vecna, thorn vines and school enemy impacts',[sheet])],sheet.size)

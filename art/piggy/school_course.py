"""Repaint the three playable wings and their original editable fighter sheet."""
from PIL import Image, ImageDraw
from paint import HERE, Scene, corridor, school_window, save, SPRITE_INKS


def bench(s, x):
    # The seat meets the base of the hallway waffle at y=94.
    s.zone(x,88,56,8,2)
    s.rect((x+3,82,x+51,86),0)
    s.line([(x+4,83),(x+50,83)],2)
    for left in (x+6,x+46):
        s.rect((left,87,left+2,111),0)
        s.line([(left+1,99),(left+1,109)],2)
    s.rect((x,94,x+53,97),0)
    s.line([(x+1,94),(x+52,94)],3)
    s.line([(x+1,95),(x+52,95)],2)


def entrance(s,x,label,open_door=True):
    s.layer('Entrance '+label+' '+str(x))
    axis=(x+2)//4*4
    width=40 if axis%8 else 48
    left=axis-width//2
    right=left+width-1
    # All colored tiles belong to the frame, door or threshold. The sign
    # remains on the plaster, and the chair rail runs right up to the jamb.
    s.zone(left,64,width,56,6)
    s.rect((left,64,right,119),0)
    s.rect((left+1,65,right-1,117),2)
    s.rect((left+4,68,right-4,117),0)
    if open_door:
        s.poly([(left+4,68),(left+12,72),(left+12,110),(left+4,116)],1)
        s.line([(left+12,73),(left+12,110)],2)
        s.line([(left+6,92),(left+10,91)],3)
        s.poly([(right-4,68),(right-12,72),(right-12,110),(right-4,116)],1)
        s.line([(right-12,73),(right-12,110)],2)
        s.line([(right-10,91),(right-6,92)],3)
    else:
        s.rect((left+5,69,right-5,115),1)
        s.rect((left+9,73,right-12,86),0)
        s.line([(left+10,74),(right-13,74)],2)
        s.line([(right-12,94),(right-7,94)],3)
        s.line([(left+7,110),(right-6,110)],2)
    s.line([(left+2,65),(right-2,65)],3)
    s.line([(left+2,118),(right-2,118)],2)
    s.zone(x-24,48,48,16,6)
    s.sign(label,x,52)


def trophy(s,x):
    # One athletics display has the cup, its plinth and a team pennant.
    s.zone(x,48,80,40,2)
    s.rect((x,48,x+79,87),0)
    s.rect((x+2,50,x+77,85),2)
    s.rect((x+4,52,x+75,81),1)
    s.line([(x+5,79),(x+74,79)],2)
    left=x+19
    s.poly([(left,56),(left+15,56),(left+13,65),(left+9,69),
            (left+6,69),(left+2,65)],2)
    s.line([(left,56),(left+15,56)],3)
    s.line([(left,58),(left-4,58),(left-4,61),(left-2,64),(left+3,65)],3)
    s.line([(left+15,58),(left+19,58),(left+19,61),(left+17,64),(left+12,65)],3)
    s.rect((left+7,68,left+8,73),2)
    s.rect((left+3,73,left+12,75),2)
    s.rect((left+1,76,left+14,78),0)
    s.line([(left+3,76),(left+12,76)],3)
    s.line([(x+48,56),(x+48,76)],0)
    s.poly([(x+50,56),(x+69,56),(x+50,67)],2)
    s.line([(x+52,58),(x+60,58)],3)
    s.zone(x+8,32,64,16,2)
    s.sign('ATHLETICS',x+40,35)


def pennants(s,x):
    s.zone(x,24,72,24,4)
    for i in range(5):
        a=x+i*12
        s.poly([(a,27+i%2),(a+9,28),(a+4,39+i%2)],2)
        s.line([(a+2,29),(a+5,29)],3)


def rooms():
    for kind,name,w in [('hall','Main Hall',984),('class','Classrooms',1336),('west','West Wing',1536)]:
        s=Scene(kind,w)
        corridor(s,'gym' if kind=='west' else kind)
        s.layer('Meetings along the route')
        if kind=='hall':
            entrance(s,352,'AV')
            bench(s,432)
            entrance(s,947,'FIRE EXIT')
        elif kind=='class':
            for x in (576,720): school_window(s,x,32,72,roof=x==576)
            entrance(s,1096,'ART')
            entrance(s,1304,'GYM')
        else:
            for x in (184,256,480,1072): school_window(s,x,48,64,roof=x==184)
            trophy(s,760)
            entrance(s,124,'CLUB')
            entrance(s,910,'EQUIP',open_door=False)
            for x in (604,1172,1336):pennants(s,x)
            entrance(s,1496,'SNOW BALL')
        s.write(name)


# Semantic colors are shared with the native tile packer. Face and fabric
# share their outline, and jeans reuse the existing cool effect palette.
ELEVEN_SKIN = ('332836','986956','ffcca8')
ELEVEN_CLOTH = ('332836','bdad97','f5ead8')
ELEVEN_DENIM = tuple(c[1:] for c in SPRITE_INKS[5])
MAX_CELS = (0,4,8,22,33,34,29,40)  # Idle, Walk, Apex, Reach, Use, Hold, Recoil.


def eleven_from_max():
    import json
    from export_ase import frames
    root=HERE.parents[1]
    atlas=next(frames(root/'art/Max-FINAL-All-Poses.ase'))[0]
    index=json.loads((root/'art/animation-map.json').read_text())['frames']
    ink,shadow,skin=ELEVEN_SKIN
    _,fold,cream=ELEVEN_CLOTH
    deep,denim,sole=ELEVEN_DENIM
    color={
        '282038':ink,'984030':ink,'d87840':shadow,'d88868':shadow,'f8c098':skin,
        '278eb5':cream,'a0d0e8':cream,'e4c345':cream,'304878':fold,
        '384860':denim,'f0e8d8':cream,
    }
    # Relative to the front eye. The crown and temple replace the ponytail and
    # its black outline, leaving the original nose, jaw, shoulders and hands.
    crown=(
        '....xxxxx.....', '..xxbbbbbxx...', '.xbbbbbbbbbx..',
        '.xbbbbbbbbbbx.', 'xxbbxxxbbbbbx.', 'xxxxbbbbxkbbbx',
        'xxxbbxxkkkkkbx',
    )
    for pose,source in enumerate(MAX_CELS):
        x,y,w,h=index[source]['rect']
        master=atlas.crop((x,y,x+w,y+h))
        el=Image.new('RGBA',master.size)
        eye_x,eye_y=next((x,y) for y in range(26) for x in range(w)
                         if master.getpixel((x,y))==(240,232,216,255))
        for y in range(h):
            for x in range(w):
                pixel=master.getpixel((x,y))
                if not pixel[3]:continue
                dx,dy=x-eye_x,y-eye_y
                src=bytes(pixel[:3]).hex()
                if dy < -1:continue
                if dy<=2 and dx < (-7 if dy<=0 else -6):continue
                if pose in (0,1,2) and 3<=dy<=6 and dx < -5:continue
                if pose in (4,5,6,7) and dy==3 and dx < -9:continue
                if dy>=3 and src in ('984030','d87840') and dx<-5:continue
                shade=color[src]
                # Remove the ribbed jacket's stripes and seam. Keep its sleeve
                # and hand boundary, and a short fold beside the lowered elbow.
                if src=='384860':
                    if dy<7:shade=fold
                    elif master.getpixel((x-1,y))[:3] in ((40,32,56),(56,72,96)) and master.getpixel((x+1,y))[:3]==(40,32,56):shade=deep
                if src=='f0e8d8' and dy>6:shade=sole
                if src=='304878' and x>0 and master.getpixel((x-1,y))[:3] in ((248,192,152),(216,136,104)):shade=ink
                if dy==-1 and dx<-3 and src=='984030':shade=shadow
                el.putpixel((x,y),tuple(bytes.fromhex(shade))+(255,))
        for row,marks in enumerate(crown):
            for xx,mark in enumerate(marks):
                if mark!='.':
                    c={'x':ink,'b':shadow,'k':skin}[mark]
                    el.putpixel((eye_x-7+xx,eye_y-8+row),tuple(bytes.fromhex(c))+(255,))
        # Each cropped frame keeps Max's register and all of the body geometry.
        # Apex is raised by the master; the pose retains its own tucked legs.
        yield el.crop((7,4,31,36))

def sheet():
    # The atlas contains only Eleven, her opponents, and the fire-door bar.
    # The original mixed sheet stays the source for every Max cel and effect.
    image=Image.new('RGBA',(192,192))
    def put(i,pal,paint):
        cel=Image.new('L',(24,32))
        paint(ImageDraw.Draw(cel))
        colors=[(0,0,0,0)]+[tuple(bytes.fromhex(c[1:]))+(255,) for c in SPRITE_INKS[pal]]
        rgba=Image.new('RGBA',cel.size);rgba.putdata([colors[v] for v in cel.getdata()])
        image.paste(rgba,(24*(i%8),32*(i//8)))
    for pose,cel in enumerate(eleven_from_max()):
        image.paste(cel,(pose*24,0))
    def petals(d,x,y,adult=False):
        # Five fleshy lobes seen three-quarter on, around a single dark throat.
        rows=("....22....", "...2332...", "22.2332.22", "2322222232",
              ".32211223.", "..211112..", ".23211232.", ".232..232.", ".22....22.")
        if adult:
            rows=(".....22......","....2332.....","....2322...22","22..2222..233",
                  "232222222222.","23223113223..",".2231111322..","..221111122..",
                  "..2321132222.","..232222.232.","..32..22..32.","..2........2.")
        for row,line in enumerate(rows):
            for col,v in enumerate(line):
                if v!='.':d.point((x+col,y+row),int(v))
    def demodog(d,p):
        # Shoulders taller than rump; the four feet alternate in a low gait.
        lift=(0,0,2,-2,3)[p]
        for hip,knee,foot in (
            (5,(4,24),(2,29)), (8,(9,24),((10,6,8,3,8)[p],28)),
            (15,(14,24),((13,16,13,20,14)[p],30)),
            (17,(18,23),((20,18,17,23,18)[p],28))):
            d.line([(hip,19+lift),knee,foot],fill=1,width=3)
            d.line([knee,foot],fill=2)
            d.line([foot,(min(foot[0]+2,23),foot[1])],fill=2)
        d.polygon([(1,18+lift),(5,16+lift),(11,15+lift),(14,13+lift),
                   (18,15+lift),(19,19+lift),(15,22+lift),(8,22+lift),
                   (4,21+lift)],fill=1)
        d.polygon([(3,18+lift),(7,17+lift),(12,16+lift),(15,14+lift),
                   (17,16+lift),(14,19+lift),(9,20+lift)],fill=2)
        d.line([(5,17+lift),(8,16+lift),(10,16+lift)],fill=3)
        petals(d,14,10+lift)
    def demogorgon(d,p):
        # Narrow waist, long forearms and hooked three-quarter profile.
        lean=(0,0,-1,1,-1)[p]; drop=(0,0,2,2,3)[p]
        for hip,knee,foot in ((9,(7,24),((5,8,4,3,6)[p],30)),
                              (12,(14,23),((16,13,16,18,14)[p],30))):
            d.line([(hip,19+drop),knee,foot],1,width=4)
            d.line([knee,foot],2,width=2)
            d.line([foot,(foot[0]+2,30)],2)
        shoulder=(8+lean,10+drop)
        d.line([shoulder,(4,16+drop),(2,23+drop)],1,width=3)
        d.line([(4,17+drop),(2,23+drop),(3,24+drop)],2)
        d.polygon([(6+lean,10+drop),(12+lean,8+drop),(16+lean,11+drop),
                   (13,16+drop),(12,21+drop),(8,21+drop),(9,15+drop)],1)
        d.line([(8+lean,11+drop),(12+lean,10+drop),(14+lean,11+drop)],2,width=2)
        d.line([(9,13+drop),(12,12+drop)],2)
        d.line([(10,15+drop),(13,14+drop)],2)
        d.point((12,13+drop),3)
        d.line([(9,17+drop),(10,19+drop)],2)
        hand=((19,23),(18,22),(19,17),(23,12),(19,26))[p]
        elbow=(17,16+drop)
        d.line([(14+lean,11+drop),elbow,hand],1,width=3)
        d.line([elbow,hand],2)
        d.point((hand[0],hand[1]+1),3)
        petals(d,7+lean,drop,True)
    for p in range(5):
        put(8+p,1,lambda d,p=p:demodog(d,p))
        put(17+p,2,lambda d,p=p:demogorgon(d,p))
    def vecna(d,pose):
        # Reuse the skull, branching ribs and gripping hand in both gyms.
        # The other arm sweeps toward Eleven. Keep its tell below the face.
        def stamp(x,y,rows):
            for row,line in enumerate(rows):
                for col,c in enumerate(line):
                    if c!=".":
                        d.point((x+col,y+row), ".dvh".index(c))
        low=pose in (1,4,5)
        y=3 if low else 0
        # Far leg carries the weight; the near knee angles toward the floor.
        stamp(4,20,(
            "....dddddddddd", "...dvvddvvvddd", "...dvvddvvvddd",
            "...dvvdddvvddd", "..dvvdd.ddvvdd", "..dvvdd..dvvdd",
            ".dvvdd...dvvdd", ".dvvdd...ddvdd", ".dvdd.....dvvdd",
            ".dvdd.....dvvvd", "dvvdd.....ddvvvdd", "ddddd.....ddddddd"))
        # The hand pinning Max: a bent wrist and three separated finger tips.
        stamp(14,2,(
            "......h...", "...v..h..v", "...v..v..v", "....v.v.v.",
            "....dvvvv.", "....dvhv..", "....dvvv..", "...dvvd...",
            "..dvvd....", ".dvvdd....", "dvvdd.....", "dvdd......",
            "ddd......."))
        stamp(6,9+y,(
            "....ddd.....", "...dvvvddd..", "..dvhhvvvdd.", ".dvvvddvvvdd",
            "dvvdd.vhvvvd", "dvdd.dvvddvd", ".dd..dvvddvd", "....ddvdvdd.",
            "....dvvddvd.", "...ddvvddvd.", "...dvvdvvdd.", "..ddvdddvvdd",
            "..dvdd.dvvdd"))
        stamp(7,1+y,(
            "...dddd..", "..dvvvvd.", ".dvvhhvvd",
            ".dvvvvvvd", "dvvddvvvd", "dhddvhvdd", "dvvvddvd.",
            ".dvddvvd.", "..dhvvd..", "...ddd..."))
        if pose==2:
            # Lift the free arm above his brow before pulling the ceiling loose.
            stamp(0,1,("h..h.....",".v.v..h..",".vvv.v...",".dvvv....",
                       "..dvv....","...dvd...","...dvd...","....dvd..",
                       "....dvvd.",".....dvvd","......dvd",".......dd"))
        elif pose==3:
            # Open heel of palm and extended forefinger, clearly aimed left.
            stamp(0,10,("..h.......","..vh......","h..vv...dd",
                        "vhvvvddvvd",".dvhvvvvd.","hvvvddddd.",
                        ".ddd......"))
        elif pose==1 or pose==4:
            stamp(1,17,("......dvvd",".....dvvdd","....dvvdd.",
                        "...dvvdd..","..dvvdd...",".dvvdd....",
                        "hvvvd.....","v.vv......","..h......."))
        elif pose==5:
            stamp(2,15,("...h.....","h..vh....","vhvvvdd..",
                        ".dvvhvvvd","..ddvvvvd","....dddd."))
        else:
            stamp(2,12,(".....dvvd","....dvvdd","...dvvdd.",
                        "..dvvdd..","..dvdd...",".dvvdd...",
                        "hvvvd....","v.vv.....","..h......"))
    for i in range(6):
        put(22+i,3,lambda d,i=i:vecna(d,i))
    def ceiling_chunk(d):
        d.polygon([(1,6),(5,2),(12,1),(15,4),(12,9),(6,12),(2,10)],1)
        d.polygon([(2,6),(6,3),(12,2),(13,4),(9,7),(5,8)],2)
        d.line([(3,6),(6,3),(11,2)],3)
        d.line([(5,9),(9,8),(12,6)],2)
        d.line([(8,10),(10,12),(13,13)],1)
    put(31,7,ceiling_chunk)
    def bar(d):
        d.rectangle((0,3,15,8),1)
        d.line([(1,3),(14,3)],3)
        d.line([(2,4),(13,4)],2)
        d.rectangle((1,7,3,10),1);d.rectangle((12,7,14,10),1)
    put(43,7,bar)
    put(44,1,lambda d:(d.line([(1,3),(2,4)],3),d.line([(5,4),(6,3)],3)))
    save(HERE/'School fighters.aseprite',[('Eleven, Demodogs, Demogorgons and Vecna',[image])],image.size)

if __name__=='__main__':
    rooms()
    sheet()

"""Repaint the three playable wings and their original editable fighter sheet."""
from PIL import Image, ImageDraw
from paint import HERE, Scene, corridor, door, gym_window, save, SPRITE_INKS


def bench(s, x):
    s.zone(x, 88, 56, 24, 5)
    s.rect((x+2,92,x+50,96),0)
    s.line([(x+3,92),(x+49,92)],3)
    s.rect((x,99,x+53,101),2)
    for left in (x+5,x+45):
        s.rect((left,102,left+3,110),0)
        s.line([(left+1,102),(left+1,108)],2)


def entrance(s, x, label, color=6, open_door=True):
    s.layer('Entrance '+label+' '+str(x))
    s.zone(x-24,48,48,72,color)
    s.rect((x-21,62,x+21,116),0)
    s.rect((x-19,65,x+19,113),2)
    s.rect((x-17,67,x+17,114),0)
    # Wide, dark walk-through; angled door leaves expose a brass kick plate.
    s.poly([(x-16,68),(x-8,74),(x-8,109),(x-16,114)],1)
    s.line([(x-9,75),(x-9,108)],2)
    s.line([(x-15,95),(x-10,93)],3)
    if not open_door:
        s.rect((x-7,67,x+15,113),1)
        s.rect((x-4,70,x+9,83),0)
        s.line([(x-2,71),(x+7,71)],2)
    s.line([(x+19,65),(x+19,113)],3)
    s.sign(label,x,52)


def trophy(s,x):
    s.zone(x,48,72,40,1)
    s.rect((x,49,x+69,84),0)
    s.rect((x+2,51,x+67,81),2)
    s.rect((x+4,53,x+65,79),1)
    s.line([(x+5,78),(x+64,78)],3)
    for dx in (10,39):
        left=x+dx
        s.poly([(left,57),(left+13,57),(left+11,65),(left+7,70),(left+3,65)],2)
        s.line([(left+1,57),(left+12,57)],3)
        s.line([(left,59),(left-4,59),(left-3,63),(left+3,66)],2)
        s.line([(left+13,59),(left+16,59),(left+15,63),(left+10,66)],2)
        s.rect((left+6,68,left+7,74),2)
        s.rect((left+3,74,left+10,75),3)
    s.line([(x+34,51),(x+34,80)],0)


def pennants(s,x):
    s.zone(x,24,72,24,3)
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
            bench(s,432)
            entrance(s,947,'FIRE EXIT')
        elif kind=='class':
            for x in (576,720): gym_window(s,x,32,72)
            entrance(s,1096,'ART')
            entrance(s,1304,'GYM')
        else:
            for x in (184,256,480,760,1072): trophy(s,x)
            entrance(s,124,'CLUB')
            entrance(s,910,'EQUIP',open_door=False)
            for x in (604,1172,1336):pennants(s,x)
            entrance(s,1496,'SNOW BALL',3)
        s.write(name)


def sheet():
    # The atlas contains only Eleven, her opponents, and the fire-door bar.
    # The original mixed sheet stays the source for every Max cel and effect.
    from export_ase import frames
    old=next(frames(HERE/'Characters and powers.aseprite'))[0]
    image=Image.new('RGBA',(192,192))
    def put(i,pal,paint):
        cel=Image.new('L',(24,32))
        paint(ImageDraw.Draw(cel))
        colors=[(0,0,0,0)]+[tuple(bytes.fromhex(c[1:]))+(255,) for c in SPRITE_INKS[pal]]
        rgba=Image.new('RGBA',cel.size);rgba.putdata([colors[v] for v in cel.getdata()])
        image.paste(rgba,(24*(i%8),32*(i//8)))
    for i in (0,1,2,3,4,5,7):
        x=24*i
        cel=old.crop((x,0,x+24,32))
        draw=ImageDraw.Draw(cel)
        # Rolled cuff, light t-shirt collar, a jacket seam and a forward
        # (bottom) palm. The face and jacket remain recognizable in motion.
        dark,rose,cream=SPRITE_INKS[0]
        draw.line([(10,16),(12,18),(13,17)],fill=cream)
        draw.line([(11,19),(11,23)],fill=dark)
        if i==5:
            draw.line([(12,22),(17,22),(20,21)],fill=dark,width=2)
            draw.line([(14,21),(18,21),(20,20)],fill=rose,width=2)
            draw.line([(19,21),(22,20),(22,19)],fill=cream)
        if i==3:
            # Closed jacket hem above the tucked near knee.
            draw.line((9,24,15,24),fill=dark)
        if i==5:
            # Two joined palms in profile, with open space between the wrists.
            draw.rectangle((15,16,23,23),fill=(0,0,0,0))
            draw.line([(14,18),(17,19),(20,19)],dark,width=3)
            draw.line([(14,18),(18,19),(20,19)],rose)
            draw.line([(20,19),(21,18),(21,17)],cream)
            draw.line([(14,22),(17,22),(20,21)],dark,width=2)
            draw.line([(14,21),(17,21),(19,20)],rose)
            draw.line([(20,21),(22,20)],cream)
        image.paste(cel,(x,0))
    def lunger(d,p):
        # Low, four-footed coursing hound. Rest is flat; charge pulls the
        # haunches together before the jaw and leading leg stretch forward.
        hx=[15,15,14,16,15][p]; y=[15,14,18,15,20][p]
        d.polygon([(1,y+5),(4,y+3),(6,y+1),(11,y),(15,y+3),(17,y+8),
                   (14,y+10),(7,y+10),(3,y+8)],1)
        d.polygon([(3,y+5),(6,y+2),(11,y+1),(14,y+4),(10,y+5),(7,y+7)],2)
        legs=[(2,4,15,19),(7,4,13,21),(4,7,12,14),(0,1,17,23),(1,3,18,21)][p]
        for i,(k,to) in enumerate(((6,legs[0]),(8,legs[1]),(13,legs[2]),(15,legs[3]))):
            d.line([(k,y+6),(k+1,y+10),(to,30 if i&1 else 28)],fill=1,width=3)
            d.line([(k,y+7),(to,29 if i&1 else 27)],fill=2,width=1)
            # A small flat paw gathers the diagonal shin into a planted foot.
            toe=min(to+2,23)
            d.line([(to,30 if i&1 else 28),(toe,30 if i&1 else 28)],1)
            d.point((toe-1,29 if i&1 else 27),2)
        d.polygon([(hx-4,y+2),(hx-5,y-4),(hx-1,y-3),(hx+1,y-7),
                   (hx+4,y-5),(hx+4,y-2),(hx+7,y-3),(hx+6,y+1),
                   (hx+7,y+4),(hx+3,y+7),(hx,y+4),(hx-3,y+6)],2,outline=1)
        d.line([(hx-1,y),(hx+2,y-2),(hx+5,y-1),(hx+4,y+2),(hx+1,y+2)],fill=1,width=2)
        d.line([(hx,y),(hx+1,y-1)],3);d.point((hx+4,y),3)
        d.line([(hx-3,y-3),(hx-1,y-1)],fill=3)
        d.line([(1,y+2),(2,y+5),(4,y+6)],fill=2)
    def guard(d,p):
        # Oversized layered shoulder plate, dot eye under the brow, boots.
        crouch=[0,1,3,4,8][p];x=[0,0,-1,2,-2][p];y=crouch
        for left,foot in ((7,[2,6,4,1,4][p]),(14,[15,19,18,20,17][p])):
            d.line([(left+x,21+y//2),(left+x-1,26),(foot,30)],1,width=5)
            d.line([(left+x,22+y//2),(left+x,25),(foot,29)],2,width=2)
            d.line([(foot-1,30),(foot+3,30)],1,width=2)
        d.polygon([(3+x,10+y),(8+x,6+y),(14+x,6+y),(19+x,11+y),
                   (17+x,20+y),(13+x,24+y//2),(5+x,22+y//2),(2+x,18+y)],1)
        d.polygon([(4+x,10+y),(8+x,8+y),(14+x,8+y),(16+x,13+y),
                   (11+x,17+y),(5+x,16+y)],2)
        d.line([(5+x,12+y),(8+x,9+y),(12+x,9+y)],3)
        d.polygon([(9+x,4+y),(13+x,1+y),(18+x,2+y),(20+x,6+y),(17+x,10+y),
                   (11+x,9+y)],1)
        d.line([(11+x,4+y),(14+x,3+y),(18+x,4+y)],2,width=2)
        d.line([(16+x,6+y),(17+x,6+y)],3)
        hand=[(19,21),(21,20),(17,12),(21,15),(20,29)][p]
        d.line([(9+x,15+y),(12+x,18+y),hand],1,width=5)
        d.line([(10+x,14+y),(13+x,17+y),hand],2,width=3)
        d.line([(hand[0]-2,hand[1]),hand],3)
        if p==2:d.line([(17,13),(9,17),(6,16)],3,width=2)
    for p in range(5):
        put(8+p,1,lambda d,p=p:lunger(d,p))
        put(17+p,2,lambda d,p=p:guard(d,p))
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
        if pose==3 or pose==2:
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
    def bar(d):
        d.rectangle((0,3,15,8),1)
        d.line([(1,3),(14,3)],3)
        d.line([(2,4),(13,4)],2)
        d.rectangle((1,7,3,10),1);d.rectangle((12,7,14,10),1)
    put(43,7,bar)
    put(44,1,lambda d:(d.line([(1,3),(2,4)],3),d.line([(5,4),(6,3)],3)))
    save(HERE/'School fighters.aseprite',[('Eleven, lungers, guards and Vecna',[image])],image.size)

if __name__=='__main__':
    rooms()
    sheet()

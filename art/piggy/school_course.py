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
    image=Image.new('RGBA',(192,192))
    def put(i,pal,paint):
        cel=Image.new('L',(24,32))
        paint(ImageDraw.Draw(cel))
        colors=[(0,0,0,0)]+[tuple(bytes.fromhex(c[1:]))+(255,) for c in SPRITE_INKS[pal]]
        rgba=Image.new('RGBA',cel.size);rgba.putdata([colors[v] for v in cel.getdata()])
        image.paste(rgba,(24*(i%8),32*(i//8)))
    # The short hair, brow and profile are drawn once at their native size.
    # The buried side of the face stays in shadow even against a pale wall.
    head=(
        "....ddddd...", "..dddddddd..", ".ddmmmddddd.", ".ddmmdddddd.",
        "ddddddmhhhd.", "dddmhmhhhhd.", "ddmhmhhhmhhd",
        "ddmhmhhhhdhh", ".dddmhhhhhhh", "..dddmhhmhd.",
        "...dddmhhhd.", ".....ddmhd..",
    )
    def stamp(d,x,y,rows):
        for yy,row in enumerate(rows):
            for xx,c in enumerate(row):
                if c!=".":d.point((x+xx,y+yy),".dmh".index(c))

    for pose in range(8):
        cel=Image.new('L',(24,32))
        d=ImageDraw.Draw(cel)
        crouch=pose==6
        if crouch:
            # Bent front knee and trailing shin leave space for the torso.
            stamp(d,2,22,(
                ".....dddddd........", "....dmmmmmmdd......",
                "....dmmmddmmmdd....", "...dmmmdddmmmmmd...",
                "..dmmmd...dmmmd....", ".dmmmdd...dmmdd....",
                ".dmmddd...dmmmdddd.", "dmmd......dddmmmmhd",
                "dhhdd........dddddd","ddddd.............."))
            stamp(d,6,19,(
                "...ddhhhddd.", "..dhhhmhhhd.", ".dhhhmhhhhh.",
                ".dhhddhhdd..", "dhhdddhmhd..", "dddddddddd.."))
            stamp(d,10,20,("..ddhhdd...", ".dhhhhmmdd.",
                           "dmmmddhhmhd", "dddd..dddd."))
        else:
            # Far leg first. Its flexed knee can pass behind the planted leg.
            legs=(
                ((14,24,16,30),(8,25,6,30)),
                ((15,24,18,29),(7,25,4,30)),
                ((10,23,6,26),(12,25,14,30)),
                ((17,18,20,22),(6,21,9,25)),
                ((14,24,16,30),(8,25,6,30)),
                ((15,24,18,30),(6,24,3,30)),
                (),
                ((15,23,19,29),(9,25,7,30)),
            )
            for hip,(kx,ky,ax,ay) in zip((13,9),legs[pose]):
                d.line([(hip,20),(kx,ky),(ax,ay-1)],1,width=5)
                d.line([(hip,20),(kx,ky),(ax,ay-1)],2,width=2)
                d.line([(ax-1,ay),(ax+2,ay),(ax+3,ay+1)],1,width=2)
                d.line([(ax,ay),(ax+2,ay)],3)
            # Light thermal, warm neckline, short hem, then dark waistband.
            stamp(d,5,10,(
                "...ddddddd...", "..ddhmmhhdd..", ".dhhhhmhhhdd.",
                ".dhhhhhmhhhd.", "dhhhmhhhhhhd.", "dhhhhdhhhhhd.",
                ".dhhhdhhhhhd.", "..dhhhhhhhd..", "..dhhhhhhhd..",
                "...dhhhhhhd..", "...dddddddd..", "...dmmmddmd..",
                "....dddddd..."))
            # Each limb ends in a small closed shape, including the thumb
            # lifted in advance of the push. Keep the two hands distinct.
            arms=(
                (4,13,("..ddhdd.",".dhhhhd.",".dhhhd..","dhhhd...",
                       "dhhdd...",".dmhd...",".dhhd...","..dd....")),
                (2,12,("....ddd","...dhhd","..dhhhd",".dhhhd.",
                       "dhhdd..","dmmhd..",".dhhd..","..dd...")),
                (8,13,("ddhhdd.....","dhhhhdd....",".ddhhhd..md",
                       "...dhhhddhd","....dhhhhmd",".....ddddd.")),
                (2,9,("dm.......","dhm......",".dhhd....",".dhhddd..",
                      "..dhhhhd.","...ddhhhd",".....ddd.")),
                (8,10,("..........m.",".........dhm",".........mhd",
                       "ddhdd...dhhd","dhhhdd.dhhdd",".dhhhhddhdd.",
                       "..ddhhhhhd..","....ddddd...")),
                (8,10,("............m..","...........mhm.",
                       "...........dhhd","ddhdd.....dmhh.",
                       "dhhhhdddddhhhdd",".ddhhhhhhhmmm..",
                       "...dddddddd....")),
                (),
                (2,9,("dhm......","dhhd.....",".dhhd....","..dhhddd.",
                      "...dhhhhd","....ddhdd","......dd.")),
            )
            ax,ay,arm=arms[pose];stamp(d,ax,ay,arm)
            if pose==3:
                stamp(d,14,11,(".....mh","dd..dhd","dhddhhd",".dhhdd.","..ddd.."))
        hx=(5,5,5,5,5,6,7,3)[pose];hy=(0,0,1,0,0,1,11,1)[pose]
        stamp(d,hx,hy,head)
        if pose==7:
            # Squeezed eye, drawn against the brow of the same tilted head.
            d.line([(hx+8,hy+7),(hx+10,hy+7)],fill=1)
        upper=[(0,0,0,0)]+[tuple(bytes.fromhex(c[1:]))+(255,) for c in SPRITE_INKS[0]]
        denim=[(0,0,0,0)]+[tuple(bytes.fromhex(c[1:]))+(255,) for c in SPRITE_INKS[5]]
        rgba=Image.new('RGBA',cel.size)
        split=24 if crouch else 16
        rgba.putdata([(denim if i//24>=split else upper)[v] for i,v in enumerate(cel.getdata())])
        image.paste(rgba,(pose*24,0))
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

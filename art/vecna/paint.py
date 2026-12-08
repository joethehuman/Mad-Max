"""Paint the editable Chapter 5 masters at cartridge resolution."""
from pathlib import Path
from random import Random
from struct import pack
from zlib import compress

from PIL import Image, ImageDraw

DEST = Path(__file__).parent
W, H = 160, 144
INK = "#111523"
WARM = "#ffca82"
PALE = "#fff0ba"
GLASS = "#81ebbe"
DUST = "#bd7779"
CAVE = ("#222137", "#3e314b", "#65455d", "#927079")
CLIFF = ("#2a263c", "#573c54", "#8d5561", "#c57f77")
PINE = ("#10262e", "#204047", "#365a54", "#6c8470")
SOIL = ("#242835", "#424044", "#685341", "#9c8053")
UI = "#222537"

# The short roof, tall tooth and fractured shoulder recur in all spyglass shots.
PROFILE = ((-32, 16), (-25, 1), (-17, -7), (-11, -7), (-5, -23),
           (4, -19), (10, -7), (19, -7), (24, 1), (32, 16))
KEYSTONE = ((-24, 14), (-24, -6), (-13, -6), (-13, -17),
           (10, -17), (10, -11), (24, -11), (24, 14))
GATE = ((-27, 15), (-27, -4), (-15, -4), (-15, -13), (-4, -13),
        (-4, -17), (6, -17), (6, -13), (17, -13), (17, -4), (27, -4), (27, 15))
ALPHABET = {
    "A": (14,17,17,31,17,17,17), "C": (14,17,16,16,16,17,14),
    "E": (31,16,16,30,16,16,31), "F": (31,16,16,30,16,16,16),
    "G": (14,17,16,23,17,17,15), "H": (17,17,17,31,17,17,17),
    "I": (31,4,4,4,4,4,31), "K": (17,18,20,24,20,18,17),
    "L": (16,16,16,16,16,16,31), "M": (17,27,21,21,17,17,17),
    "N": (17,25,21,19,17,17,17), "O": (14,17,17,17,17,17,14),
    "P": (30,17,17,30,16,16,16), "R": (30,17,17,30,20,18,17),
    "S": (15,16,16,14,1,1,30), "W": (17,17,17,21,21,27,17),
    "Y": (17,17,10,4,4,4,4), "1": (4,12,4,4,4,4,14),
    "5": (31,16,16,30,1,1,30), "9": (14,17,17,15,1,2,12),
    " ": (0,)*7,
}


def label(d, x, y, text, ink):
    for letter in text:
        for row, bits in enumerate(ALPHABET[letter]):
            for col in range(5):
                if bits & (16 >> col):
                    d.point((x + col, y + row), ink)
        x += 6


def layers(base):
    return [Image.new("RGBA", (W, H), color) for color in (base, (0,0,0,0), (0,0,0,0))]


def poly(d, points, color):
    d.polygon(points, fill=color)


def line(d, points, color, width=1):
    d.line(points, fill=color, width=width)


def rect(d, box, color, rim=None):
    d.rectangle(box, fill=color, outline=rim)


def clusters(d, seed, box, colors, count=45):
    r = Random(seed)
    x0, y0, x1, y1 = box
    for _ in range(count):
        x = r.randrange(x0, x1)
        y = r.randrange(y0, y1)
        width = r.choice((0, 1, 1, 2, 3))
        line(d, (x, y, x+width, y), r.choice(colors))
        if width > 1 and r.randrange(3) == 0:
            d.point((x+width, y-1), r.choice(colors))


def shape(profile, x, y, scale=1):
    return [(x+round(px*scale), y+round(py*scale)) for px, py in profile]


def arch(d, x, y, width, height, color):
    points = [(x, y), (x, y-height+8), (x+6, y-height+3), (x+width//2, y-height),
              (x+width-6, y-height+3), (x+width, y-height+8), (x+width, y)]
    poly(d, points, color)


def facet(d, p, colors):
    a,b,c,e = p
    dark, shade, mid, light = colors
    poly(d, (a,b,c,e), shade)
    line(d, (a,b,c), mid)
    line(d, (a,b), light)
    poly(d, ((a[0]+2,a[1]+2),(b[0]-3,b[1]+2),e), mid)
    line(d, (e,c), dark)


def slab(d, x, y, width, depth, colors):
    facet(d, ((x,y+3), (x+width//3,y), (x+width,y+2), (x+width-5,y+depth)), colors)


def floor(d, y=120, inks=CAVE, seed=71):
    rect(d, (0,y,159,143), inks[0])
    clusters(d, seed, (1,y+4,157,128), inks[1:3], 47)
    line(d, (0,y,159,y), inks[2])
    for x in (7, 28, 47, 97, 123, 153):
        line(d, (x,y+1,x+6,y+1), inks[3])


def shelter(opened):
    ls = layers("#251a31")
    d = ImageDraw.Draw(ls[0])
    poly(d, ((0,30),(44,54),(77,42),(105,27),(159,36),(159,122),(0,122)), "#574057")
    poly(d, ((73,120),(73,55),(104,33),(140,36),(159,45),(159,120)), "#6e4a62")
    poly(d, ((71,120),(97,75),(110,57),(117,58),(128,37),(140,35),(148,57),(159,62),(159,120)), "#925e70")
    clusters(d, 42, (69,56,156,116), ("#754d64","#8e5c70","#b47a80"), 50)
    d = ImageDraw.Draw(ls[1])
    poly(d, ((0,0),(159,0),(159,16),(140,21),(126,18),(111,29),(92,31),
             (68,45),(53,39),(38,43),(21,66),(20,95),(33,120),(0,126)), CAVE[0])
    for p in (((0,12),(48,3),(76,12),(45,37)), ((34,21),(87,8),(111,10),(70,34)),
              ((80,20),(127,10),(146,13),(111,22)), ((0,49),(26,37),(18,57),(0,80)),
              ((0,76),(14,63),(11,99),(2,112))):
        facet(d,p,CAVE)
    floor(d)
    slab(d, 2,113,22,8,CAVE)
    slab(d, 88,115,22,6,CAVE)
    d = ImageDraw.Draw(ls[2])
    profile = shape(PROFILE, 106, 72, .68)
    poly(d, profile + [(128,108),(84,108)], "#50354e")
    line(d, profile, "#e5aa88")
    arch(d, 111,119,35,55,CAVE[0])
    arch(d, 115,119,28,50, "#17353c" if opened else "#594257")
    if opened:
        arch(d, 120,119,18,42,"#4b9a84")
        line(d, ((115,111),(115,76),(126,70),(138,76),(141,112)),GLASS)
        for x,y in ((119,95),(136,83),(128,105),(135,112),(116,75)):
            d.point((x,y),PALE)
    else:
        line(d, ((117,85),(134,82),(132,94),(140,97),(137,110)), "#8f6981")
    rect(d, (69,109,79,112), "#4e3048")
    line(d, ((67,110),(68,106),(75,102),(82,102),(82,105),(71,111)), WARM)
    line(d, (73,105,80,103),PALE)
    return ls


def school(phase):
    opened = phase == 2
    ls = layers("#53464b")
    d = ImageDraw.Draw(ls[0])
    rect(d, (0,24,159,91), "#b78865")
    rect(d, (0,88,159,119), "#486367")
    rect(d, (0,90,159,93), "#284449")
    rect(d, (0,114,159,119), "#20373e")
    for y in (28,38,48,58,68,78,87):
        line(d, (0,y,159,y), "#916956")
        for x in range(0 if y%4==0 else 9,160,18):
            line(d, (x,y-8,x,y), "#916956")
    for x in (9,77,142):
        poly(d, ((x,0),(x+12,0),(x+9,20),(x+1,20)), "#77635a")
        line(d, (x+2,12,x+9,12), PALE,2)
    for x,w in ((52,18),(74,16),(93,18)):
        rect(d, (x,65,x+w,113), "#467d78", "#263e47")
        line(d, (x+1,67,x+1,109), "#76a38c")
        for y in (72,75,78,97):
            line(d, (x+4,y,x+9,y), "#30585b")
        d.point((x+w-3,92), PALE)
    rect(d, (46,29,141,53), "#263a40", "#e5ad79")
    label(d, 58,34,"HAWKINS HIGH",PALE)
    label(d, 82,44,"1959",WARM)
    floor(d, inks=("#514650","#655454","#b2997c","#ebc390"), seed=60)
    for x in range(-20,190,17):
        line(d, (x,120,x+(x-75)//5,128), "#68535c")
    d = ImageDraw.Draw(ls[1])
    # Cutaway classroom, with a desk and a transom opening onto this same hall.
    rect(d, (0,55,41,116), "#724c43", "#563b3b")
    rect(d, (0,61,30,87), "#35584f", "#be936d")
    line(d, (3,84,27,84), "#9caa8a")
    line(d, (9,72,21,72), "#94a88f")
    line(d, (6,77,18,77), "#94a88f")
    rect(d, (7,103,25,105), "#d69561")
    rect(d, (9,106,24,113), "#9c604b")
    line(d, ((10,110),(9,118),(22,118),(23,108)), "#3a3440")
    rect(d, (35,51,48,118), "#4c363e", "#d99460")
    rect(d, (38,58,46,116), "#182c35")
    if phase:
        poly(d, ((36,59),(39,58),(39,115),(33,117)), "#c58c61")
        line(d, (34,61,33,117), "#e3b47f")
    else:
        rect(d, (39,58,46,116), "#996347")
        line(d, (45,60,45,115), "#b47754", 2)
        d.point((42,90),PALE)
    # A period student, kept at corridor scale behind the foreground walk.
    poly(d, ((84,91),(88,87),(92,90),(94,103),(84,103)), "#f2cc91")
    poly(d, ((85,102),(93,102),(96,111),(84,111)), "#80515d")
    rect(d, (85,83,90,89), "#d7a479")
    line(d, ((84,88),(84,83),(88,81),(91,83)), "#543b43",2)
    line(d, ((86,111),(86,115),(84,116)), "#554454")
    line(d, ((92,111),(91,116),(94,116)), "#554454")
    line(d, ((15,118),(21,118),(25,119)), "#dcc293")
    line(d, ((94,119),(101,118),(104,118)), "#dcc293")
    d = ImageDraw.Draw(ls[2])
    poly(d, ((116,118),(116,69),(123,64),(123,58),(139,58),(139,63),(149,63),(149,118)), "#7d5854")
    line(d, ((116,116),(116,69),(123,64),(123,58),(139,58),(139,63),(149,63),(149,116)), "#f0b67e", 2)
    rect(d, (120,75,145,117), "#4e444b" if not opened else "#19343d")
    if opened:
        rect(d, (124,79,141,117), "#2b6565")
        line(d, ((136,116),(136,88),(141,87)), GLASS)
        line(d, (125,117,141,116),WARM)
        d.point((132,92),PALE)
    else:
        for y in (82,93,105):
            line(d,(121,y,145,y),"#735552")
            d.point((130+(y&3),y+1),"#735552")
    return ls


def playground(stop):
    ls = layers("#b78c7b")
    d = ImageDraw.Draw(ls[0])
    for y, color in ((31,"#cf9b80"),(49,"#e6ac87"),(62,"#efc699")):
        rect(d,(0,y,159,y+22),color)
    d.ellipse((99,26,120,47), fill="#f6d09f")
    poly(d, ((0,63),(8,46),(24,54),(30,49),(51,58),(66,41),(79,50),(102,54),
             (140,47),(159,59),(159,99),(0,99)), "#747782")
    poly(d, ((0,72),(25,63),(39,71),(63,62),(91,66),(112,56),(132,70),
             (159,62),(159,102),(0,102)), "#546c6c")
    for x,h in ((8,42),(14,59),(25,48),(45,54),(114,55),(126,49),(151,38)):
        poly(d, ((x-6,84),(x,h),(x+6,84)), PINE[1])
        line(d, (x,75,x,94), PINE[0])
    rect(d, (0,91,159,143), SOIL[1])
    poly(d, ((0,118),(38,105),(77,103),(121,105),(159,114),(159,143),(0,143)), SOIL[2])
    clusters(d, 9, (0,94,156,128), (SOIL[0],SOIL[2],SOIL[3]), 100)
    d = ImageDraw.Draw(ls[1])
    # The gate is fixed behind the wheel. Its stepped crown is repeated in the scope.
    p = shape(GATE, 84, 69, .77)
    poly(d, p+[(105,94),(63,94)], "#493c4a")
    line(d, p, "#f0bb83",2)
    for x in (69,79,89,99):
        rect(d, (x,71,x+2,93), "#a47c6d")
        d.point((x,74),WARM)
    for x in (2,16,29,39,52,110,126,140,155):
        line(d, (x,88,x,96),"#3e4547",2)
        line(d, (x,89,x+10,91),"#746765")
    line(d, ((122,94),(133,65),(145,65),(155,94)), "#3e4956",2)
    line(d, (136,65,136,88),"#735c63")
    line(d, (142,65,142,88),"#735c63")
    line(d, (135,88,143,88), PALE,2)
    d.ellipse((40,99,116,119),fill=SOIL[0])
    rect(d,(39,99,114,108),"#542d42")
    d.ellipse((39,91,114,112),fill="#b36652",outline="#f6bb77")
    d.arc((41,92,112,110), 1, 178, fill="#e58d62",width=2)
    d = ImageDraw.Draw(ls[2])
    for i in range(4):
        d.point((51+3*i,110),PALE if i == stop else "#5e4049")
    rail = "#efae77"
    offsets = (-14,-7,0,8,0)
    off = offsets[stop]
    for x, top in ((50,85),(103,84)):
        line(d,((x,106),(x,top),(x+5,top-3),(x+12,top)), "#5a3948",3)
        line(d,((x,103),(x,top),(x+5,top-3),(x+12,top)),rail)
    if stop == 4:
        d.ellipse((57,92,99,109),fill="#19373c",outline=GLASS,width=2)
        d.ellipse((64,96,93,105),fill="#27575b")
        line(d,(69,104,86,104),GLASS)
    else:
        p = shape(GATE, 84+off, 90, .50)
        line(d,p,"#64394b",3)
        line(d,p,WARM)
        for x in (80+off,88+off):
            line(d,(x,83,x,98),rail)
    line(d, ((27,117),(33,116),(38,116)), "#e7c083",2)
    return ls


def outlook(phase):
    ls = layers("#583549")
    d = ImageDraw.Draw(ls[0])
    for y,c in ((20,"#875165"),(39,"#b77877"),(57,"#d9a07f"),(69,"#ebb789")):
        rect(d,(0,y,159,y+25),c)
    d.ellipse((126,25,145,44),fill="#f2bc8a")
    poly(d, ((0,78),(16,42),(36,59),(61,37),(75,54),(103,47),(120,58),(146,49),
             (159,53),(159,120),(0,120)),"#986276")
    for x,y in ((10,54),(34,68),(119,64),(142,62)):
        line(d,(x,y,x+15,y-2),"#bf8283")
    d = ImageDraw.Draw(ls[1])
    p = shape(PROFILE,73,73,1.37)
    poly(d,p+[(122,106),(21,109)],CLIFF[1])
    line(d,p, "#e5ac8a",2)
    for faces in (((29,76),(48,63),(56,52),(49,96)), ((47,64),(64,41),(77,49),(68,104)),
                  ((72,57),(85,67),(99,65),(95,94)), ((98,75),(108,76),(121,91),(107,99))):
        facet(d,faces,CLIFF)
    arch(d, 55,105,41,35,CLIFF[2])
    arch(d, 58,105,34,31,INK)
    arch(d, 65,105,23,26,CAVE[0])
    poly(d, ((0,111),(15,105),(33,112),(50,103),(76,106),(95,100),(122,95),
             (143,88),(159,90),(159,128),(0,128)),CAVE[0])
    clusters(d, 11, (0,113,155,128), CAVE[1:]+("#68495a",),125)
    line(d, ((0,120),(42,120),(49,113),(105,113),(116,97),(159,97)), WARM,1)
    for x,y in ((17,119),(43,119),(95,112),(118,96),(142,96)):
        slab(d,x,y+1,14,7 if y<119 else 4,CAVE)
    for x,y in ((29,118),(77,111),(130,95)):
        slab(d,x-5,y-2,11,3,CLIFF)
    d = ImageDraw.Draw(ls[2])
    if phase:
        x = 85 if phase == 1 else 83
        line(d, ((x,108),(x+8,110),(x+6,116),(x+20,119),(x+16,125)), "#140f23",phase+1)
        for xy in ((89,111),(99,107),(109,114),(103,123),(87,120)):
            d.point(xy,WARM)
    if phase >= 3:
        poly(d, ((82,112),(93,108),(107,113),(112,124),(99,128),(86,126),(80,121)), INK)
        line(d, ((80,121),(82,112),(93,108),(107,113),(112,124)), "#f0ac79",2)
        line(d, ((94,109),(94,124),(101,124),(101,113)), "#a97160",2)
        for y in (115,119,123):
            line(d,(94,y,101,y),WARM)
    return ls


def mine(ladder):
    ls = layers("#221b30")
    d = ImageDraw.Draw(ls[0])
    for x in range(0,160,24):
        poly(d, ((x,0),(x+13,0),(x+19,35),(x+15,62),(x+20,93),(x+14,119),
                 (x+3,119),(x+6,86),(x,51)), CAVE[1])
    for x,y in ((9,14),(122,22),(23,51),(93,6),(42,85),(107,65),(132,108),(5,96)):
        slab(d,x,y,24,11,CAVE)
    clusters(d, 331, (1,8,156,119), ("#52354e","#65455d","#382b42"), 105)
    d = ImageDraw.Draw(ls[1])
    if ladder:
        poly(d, ((45,0),(112,0),(117,22),(108,34),(122,58),(111,81),(117,101),(111,120),
                 (47,120),(45,99),(54,72),(46,52),(56,25)), INK)
        line(d, ((45,0),(56,25),(46,52),(54,72),(45,99),(47,120)), CAVE[2],2)
        line(d, ((112,0),(117,22),(108,34),(122,58),(111,81),(117,101),(111,120)),CAVE[2],2)
        for x in (66,86):
            line(d, (x,7,x,120), "#b77a61",3)
            line(d, (x,7,x,120), "#e2a879")
        for y in range(11,120,10):
            line(d, (66,y,86,y), "#d08b64",2)
        for x,y in ((48,39),(100,68),(58,100)):
            slab(d,x,y,16,8,CAVE)
    else:
        poly(d, ((0,0),(159,0),(159,30),(133,26),(108,17),(84,25),(60,30),
                 (38,44),(13,64),(0,91)), "#151625")
        line(d, ((0,89),(13,64),(38,44),(60,30),(84,25),(108,17),(133,26),(159,30)), CAVE[2])
        for x, y in ((30,69),(54,67)):
            rect(d,(x,y,x+3,119),"#865f59")
            line(d, (x,y,x,119), "#d19671")
        rect(d,(28,65,60,70),"#654357")
        line(d, (28,65,60,65), "#ba886a")
        for y in (76,86,96,106,116):
            line(d,(31,y,55,y),"#93685f",2)
        poly(d,((133,120),(124,93),(134,75),(130,60),(143,38),(159,29),(159,121)), "#352840")
        for p in (((140,37),(158,31),(165,52),(140,67)), ((128,59),(145,54),(158,72),(146,92)),
                  ((145,82),(158,77),(162,103),(151,117)), ((123,95),(140,84),(147,102),(137,119)),
                  ((139,113),(154,102),(160,119),(149,126))):
            facet(d,p,("#33273b","#684657","#a77572","#c79580"))
        # A loose pebble on the approach, with the mine rail stopping at rubble.
        slab(d,111,115,12,4,CAVE)
    floor(d, inks=("#21182c","#46334a","#926c70","#c4987d"))
    if not ladder:
        line(d, ((54,126),(79,123),(125,121)), "#a28673")
        line(d, ((79,127),(99,125),(131,123)), "#686072")
        for x in (62,83,101,117):
            line(d,(x,125,x+5,127),"#bf8a70")
    return ls


def scope(kind, frame):
    # The landmark remains the same shape in world and scope. Each wrong view
    # changes the projected offset or scale, leaving both edges legible.
    ls = layers("#141927")
    d = ImageDraw.Draw(ls[0])
    lens = (11,8,148,124)
    d.ellipse(lens, fill="#503b53",outline="#ab806b",width=3)
    d.arc((15,12,144,120), 110, 266, fill=WARM,width=1)
    d.arc((15,12,144,120), 270, 102, fill="#794e5c",width=1)
    mask = Image.new("L",(W,H))
    ImageDraw.Draw(mask).ellipse((17,15,142,118),fill=255)
    scenery = Image.new("RGBA",(W,H), "#7e5266")
    s = ImageDraw.Draw(scenery)
    for y,c in ((28,"#985f72"),(45,"#ad7178"),(61,"#ca8b82")):
        rect(s,(0,y,159,117),c)
    p = PROFILE
    frame_y = target_y = 66
    frame_x = target_x = 80
    factor = 1
    if kind == "spyglass":
        frame_x += (frame-4)*7
    if kind == "rim_view":
        target_x += (-18,0,10,0)[frame]
        target_y += (12,0,-11,0)[frame]
        factor = (.91,1,1.26,1)[frame]
    if kind == "school_view":
        p = KEYSTONE
        rect(s,(0,0,159,117),"#aa765f")
        for y in range(15,120,9):
            line(s,(0,y,159,y),"#8a635a")
        rect(s,(0,82,159,120),"#47656a")
        target_x += (-25,0,0)[frame]
        target_y += (9,0,0)[frame]
    if kind == "wheel_view":
        p = GATE
        rect(s,(0,91,159,117),PINE[1])
        frame_x += (-17,-8,0,12,0)[frame]
        frame_y += (5,1,0,-4,0)[frame]
        for x in (30,41,116,128):
            poly(s,((x-12,97),(x,35+(x%5)),(x+9,97)),PINE[2])
    target = shape(p, target_x,target_y,factor)
    poly(s,target+[(target[-1][0],117),(target[0][0],117)],"#463648")
    line(s,target,PALE,2)
    if kind == "spyglass":
        poly(s, ((target_x-20,target_y+24),(target_x-7,target_y-4),
                 (target_x+1,target_y-15),(target_x+8,target_y+2),
                 (target_x+3,target_y+38)), "#5b4154")
        line(s, ((target_x-15,target_y+20),(target_x-9,target_y+7),
                 (target_x+8,target_y+10)), "#925f6d")
    elif p == PROFILE:
        arch(s,target_x-13,target_y+31,27,27,INK)
        poly(s, ((target_x-36,103),(target_x-15,79),(target_x+7,95),(target_x+39,91),
                 (target_x+50,115),(target_x-40,118)), "#563a50")
    else:
        for x in range(target_x-13,target_x+18,9):
            line(s,(x,target_y+2,x,target_y+48),"#85646a",2)
    ls[1].paste(scenery,(0,0),mask)
    d = ImageDraw.Draw(ls[2])
    match = (kind,frame) in (("spyglass",4),("school_view",2),("wheel_view",4),("rim_view",3))
    optic = shape(p, frame_x,frame_y)
    if match:
        line(d, optic, "#264f53",5)
        line(d, optic, GLASS,3)
        for x,y in (optic[0],optic[len(optic)//2],optic[-1]):
            d.point((x,y),PALE)
    else:
        line(d,optic,"#533748",3)
        for a,b in zip(optic, optic[1:]):
            x1,y1 = a
            x2,y2 = b
            length = max(abs(x2-x1),abs(y2-y1))
            for n in range(length+1):
                if n%6 < 4:
                    d.point((x1+round((x2-x1)*n/length), y1+round((y2-y1)*n/length)),WARM)
    line(d,(23,65,28,65),WARM)
    line(d,(132,65,137,65),WARM)
    line(d,(78,22,82,22),WARM)
    line(d,(78,111,82,111),WARM)
    return ls


HOLLY = (
    (
        "................","......HHHH......",".....HFFFFH.....","....HHFFFFH.....",
        "....HHFSFSH.....","....HHFFFFH.....",".....HFFHH......",".....HTTFH......",
        "....TTTTTTT.....","....TPTTTFT.....","....TPTTTTF.....","....FTTTTTF.....",
        ".....TTTTT......",".....TTTTT......",".....TPTPT......",".....TP.TP......",
        ".....TP.TP......",".....FP.FP......",".....FF.FF......","....PPP.PPP.....",
    ),
    (
        "................","......HHHH......",".....HFFFFH.....","....HHFFFFH.....",
        "....HHFSFSH.....","....HHFFFFH.....",".....HFFHH......",".....HTTFH......",
        "....FTTTTTTTFF..","....TPTTTTTFF...","....TPTTTT......","....FTTTTT......",
        ".....TTTTT......",".....TTTT.......",".....TPTPT......",".....TP.TP......",
        ".....TP.TP......","....FP...FP.....","....FF...FF.....","...PPP...PPP....",
    ),
    (
        "................",".......HHHH.....","......HFFFFH....",".....HHFFFFH....",
        ".....HHFSFSH....",".....HHFFFFH....","......HFFHH.....","......HTTFH.....",
        ".....TTTTTTFF...",".....TPTTTFF....",".....TPTTTF.....",".....FTTTTT.....",
        "......TTTT......",".....TTTTT......",".....TPTPT......","....TP.TP.......",
        "....TP.TP.......",".....FP.FP......",".....FF.FF......","....PPP.PPP.....",
    ),
    (
        "................","......HHHH......",".....HFFFFH.....",".....HFFFFH.....",
        ".....HFFFFH.....",".....HHHHHH.....","...FFHTTTFH.....","...FFTTTTTFF....",
        "....TTTTTTFFF...","....TPTTTTT.....",".....TTTTT......",".....TTTTT......",
        ".....TTTTT......",".....TTTTT......",".....TPTPT......","....TP.TP.......",
        "....TP.TP.......","....FP...FP.....","....FF...FF.....","...PPP...PPP....",
    ),
)


def holly():
    colors={"H":"#e4c345","F":"#a0d0e8","S":"#278eb5","T":"#a0d0e8","P":"#278eb5"}
    images = []
    for frame in HOLLY:
        im = Image.new("RGBA",(16,24))
        d = ImageDraw.Draw(im)
        for y,row in enumerate(frame,4):
            for x,val in enumerate(row):
                if val != ".":
                    d.point((x,y),colors[val])
        images.append([im])
    return images


def chunk(code, data):
    return pack("<IH", len(data)+6, code)+data


def aseprite(name, frames, labels):
    w,h = frames[0][0].size
    compiled = []
    for i,layers in enumerate(frames):
        body = []
        if i == 0:
            for label in labels:
                tag = label.encode()
                body.append(chunk(0x2004, pack("<6HB3xH", 3,0,0,0,0,0,255,len(tag))+tag))
        for j,im in enumerate(layers):
            box = im.getbbox()
            if box:
                x,y,_,_ = box
                cel = im.crop(box)
                body.append(chunk(0x2005, pack("<HhhBH7xHH",j,x,y,255,2,*cel.size)+compress(cel.tobytes())))
        raw = b"".join(body)
        compiled.append(pack("<IHHH6x",len(raw)+16,0xf1fa,len(body),100)+raw)
    payload=b"".join(compiled)
    header=pack("<I5HIH8xB3xHBB",len(payload)+128,0xa5e0,len(frames),w,h,32,1,100,0,0,1,1)
    (DEST/(name+".aseprite")).write_bytes(header.ljust(128,b"\0")+payload)


if __name__ == "__main__":
    scenes = {
        "shelter": [shelter(i) for i in range(2)],
        "school": [school(i) for i in range(3)],
        "playground": [playground(i) for i in range(5)],
        "outlook": [outlook(i) for i in range(4)],
        "ladder": [mine(True)],
        "mine": [mine(False)],
        "spyglass": [scope("spyglass",i) for i in range(8)],
        "school_view": [scope("school_view",i) for i in range(3)],
        "wheel_view": [scope("wheel_view",i) for i in range(5)],
        "rim_view": [scope("rim_view",i) for i in range(4)],
    }
    for name,frames in scenes.items():
        aseprite(name,frames,("Distance","Landmark","Mechanism"))
    aseprite("holly",holly(),("Holly",))

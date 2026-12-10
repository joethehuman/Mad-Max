"""Paint the walk from Holly's shelter. The resulting layered .aseprite files are the masters."""
from pathlib import Path
import random
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'piggy'))
from paint import save
sys.path.insert(0, str(HERE.parents[1]))
from creel_rose import rose

NIGHT='#191d35'; SKY='#4e556c'; MIST='#8c929b'; DAWN='#d0b698'
FAR='#646779'; RIDGE='#484d65'; PINE='#354455'; BARK='#293b46'; LEAF='#56676a'
SHADE='#202b39'; SOIL='#3d404a'; STONE='#62606a'; LIGHT='#a79386'
WOOD='#72544d'; OAK='#9c7460'; HONEY='#dab283'; CREAM='#e9d7a4'
CAVE='#201d32'; BLUE='#403c55'; SILT='#655064'; ROSE='#ac7875'

class Panel:
    def __init__(self, width):
        self.size=(width,128)
        self.layers=[]
    def layer(self,name):
        image=Image.new('RGBA',self.size)
        self.layers.append((name,image))
        return ImageDraw.Draw(image)

def horizon(d,w):
    d.rectangle((0,0,w,127),fill=SKY)
    d.rectangle((0,30,w,86),fill='#787c88')
    d.rectangle((0,53,w,86),fill=MIST)
    for x,y,length in [(5,20,38),(34,28,23),(76,17,56),(109,19,18),(179,14,33),(216,34,16),(144,46,25)]:
        d.line((x,y,x+length,y),fill=FAR)
    for x,y,h in [(-48,75,26),(18,81,34),(72,83,21),(123,79,30),(190,77,36),(232,79,14)]:
        d.polygon([(x,y),(x+12,y-h//2),(x+22,y-h//3),(x+31,y-h),(x+55,y-4),(x+72,93),(x,93)],fill=FAR)

def fir(d,x,y,h,ink):
    d.line((x,y-h,x,y),fill=ink,width=max(1,h//15))
    for k in (3,5,7,9):
        base=y-h+h*k//10
        half=max(2,h*k//36)
        tip=base-h*3//10
        d.polygon([(x,tip),(x-half//2,base-3),(x-half,base),(x-2,base-1),(x,base+1),
                   (x+half+1,base-2),(x+half//2,base-4)],fill=ink)

def ground(d,w,y=117,ground=SOIL,edge=LIGHT):
    d.rectangle((0,y,w,127),fill=ground)
    d.line((0,y,w,y),fill=edge)
    r=random.Random(w+y)
    for _ in range(w//5):
        x=r.randrange(w); a=r.randrange(y+2,127)
        d.line((x,a,x+r.randrange(1,5),a),fill=STONE if ground==SOIL else SILT)

def fork(d,x,foot,top):
    # A named landmark appears from both the footpath and the viewing shelf.
    h=foot-top
    d.polygon([(x-7,foot),(x-3,foot-22),(x-4,top+20),(x-14,top+8),(x-19,top+2),(x-17,top),
               (x-9,top+7),(x-1,top+12),(x+9,top+4),(x+15,top-1),(x+18,top),
               (x+13,top+8),(x+4,top+20),(x+4,foot-19),(x+9,foot),(x+5,foot-1)],fill=SHADE)
    d.line([(x-6,foot-1),(x,foot-20),(x-1,top+20),(x-11,top+9)],fill=LEAF,width=2)
    d.line([(x+1,top+17),(x+9,top+9),(x+14,top+2)],fill=LEAF)
    d.line([(x+1,foot-9),(x+1,top+h//2)],fill=BARK)
    d.line([(x-4,top+29),(x-12,top+22),(x-17,top+22)],fill=SHADE,width=2)

def woods():
    w=240; p=Panel(w); d=p.layer('Evening sky and distant pines');horizon(d,w)
    for x in range(-4,w+14,11):fir(d,x,94+(x*3)%7,27+(x*5)%19,RIDGE)
    d=p.layer('Near woods and climbing path')
    for x in [3,30,53,139,161,190,226,244]:fir(d,x,112,48+x%21,BARK)
    for x in [9,15,47,69,128,172,201,223]:fir(d,x,117,27+x%16,PINE)
    d.polygon([(64,118),(94,104),(106,88),(110,74),(122,73),(117,88),(110,106),(98,120)],fill=STONE)
    for i in range(7):d.line((81+i*5,114-i*5,98+i*3,113-i*5),fill=LIGHT)
    fork(d,101,115,54);ground(d,w)
    d.line([(78,116),(99,104),(106,95)],fill=LIGHT)
    return p

def housefront(d,x):
    d.rectangle((x-55,58,x+35,111),fill='#625657')
    d.polygon([(x-62,61),(x-37,28),(x-10,37),(x+12,13),(x+46,51),(x+40,57)],fill=NIGHT)
    d.polygon([(x-58,58),(x-37,32),(x-13,41),(x-24,56)],fill=BLUE)
    d.polygon([(x-19,54),(x+12,19),(x+38,51),(x+36,55)],fill=STONE)
    d.rectangle((x-44,23,x-36,45),fill=SHADE)
    for y in range(61,113,5):d.line((x-54,y,x+35,y),fill=SOIL)
    for wx,wy in [(x-38,65),(x+19,64),(x+7,38)]:
        d.rectangle((wx-1,wy-2,wx+10,wy+16),fill=NIGHT)
        d.rectangle((wx+1,wy,wx+8,wy+13),fill=HONEY)
        d.line((wx+5,wy,wx+5,wy+14),fill=WOOD);d.line((wx,wy+6,wx+9,wy+6),fill=WOOD)
        d.line((wx-2,wy+16,wx+11,wy+16),fill=LIGHT)
    d.rectangle((x-9,77,x+9,111),fill=NIGHT);d.rectangle((x-6,81,x+6,111),fill=WOOD)
    d.rectangle((x-6,81,x+6,97),fill=NIGHT)
    d.rectangle((x-5,82,x+5,96),fill=HONEY)
    rose(d,x-5,82,NIGHT,NIGHT)
    d.point((x+4,101),fill=CREAM)
    for dx in (-21,16):d.rectangle((x+dx,77,x+dx+2,112),fill=OAK)
    d.polygon([(x-27,79),(x-20,70),(x+13,70),(x+23,78)],fill=NIGHT)
    for y in [112,114,116]:d.line((x-15-(y-112),y,x+14+(y-112),y),fill=OAK)

def creek():
    w=240;p=Panel(w);d=p.layer('Woodland horizon');horizon(d,w)
    for x in range(-8,w+20,14):fir(d,x,94,36+x%21,RIDGE)
    d=p.layer('Creel house and crossing');housefront(d,187)
    for x in [3,21,108,127]:fir(d,x,111,46+x%11,BARK)
    d.polygon([(0,96),(60,95),(90,87),(103,88),(85,103),(95,125),(47,125),(63,107)],fill='#587377')
    for x,y in [(68,102),(73,110),(56,122),(80,118),(83,94)]:d.line((x,y,x+11,y),fill=MIST)
    ground(d,46,117);d.rectangle((93,117,239,127),fill=SOIL);d.line((93,117,239,117),fill=LIGHT)
    d.rectangle((39,114,100,117),fill=WOOD);d.line((39,114,100,114),fill=HONEY)
    for x in [43,55,69,82,96]:d.line((x,115,x,117),fill=SHADE)
    for x in [46,94]:
        d.rectangle((x,101,x+2,122),fill=WOOD);d.line((x,101,x,116),fill=OAK)
    d.line([(46,102),(59,106),(70,107),(83,106),(95,102)],fill=OAK)
    return p

def sitting(opened):
    w=208;p=Panel(w);d=p.layer('Wallpaper and windows')
    d.rectangle((0,0,w,127),fill='#514450')
    for x in range(0,w,12):
        d.rectangle((x,6,x+3,82),fill='#61515d')
        for y in range(15,77,17):d.line([(x+6,y),(x+8,y-2),(x+9,y),(x+8,y+2),(x+6,y)],fill='#705968')
    d.rectangle((0,0,w,6),fill=WOOD);d.line((0,6,w,6),fill=OAK)
    d.rectangle((0,82,w,115),fill='#4c383d')
    for x in range(0,w,16):d.rectangle((x+1,88,x+13,109),outline=WOOD)
    d.rectangle((0,80,w,84),fill=WOOD);d.line((0,80,w,80),fill=OAK)
    for wx in (31,76):
        d.rectangle((wx-4,18,wx+23,70),fill=SHADE);d.rectangle((wx,21,wx+19,67),fill=FAR)
        d.polygon([(wx,54),(wx+8,45),(wx+16,54),(wx+19,48),(wx+19,66),(wx,66)],fill=PINE)
        d.line((wx+10,21,wx+10,67),fill=SHADE,width=2);d.line((wx,42,wx+19,42),fill=SHADE,width=2)
        d.polygon([(wx-4,18),(wx+4,18),(wx+1,45),(wx-4,57)],fill='#8b626d')
        d.line((wx-6,70,wx+24,70),fill=OAK)
    d=p.layer('Chair, carpet and grandfather clock')
    d.rectangle((11,85,34,103),fill='#745768');d.rectangle((6,98,41,105),fill='#976e76')
    for x in (8,36):d.line((x,105,x,114),fill=OAK,width=2)
    d.rectangle((0,114,w,127),fill=WOOD)
    for y in (117,123):d.line((0,y,w,y),fill=SOIL)
    d.polygon([(48,116),(117,116),(127,124),(38,124)],fill='#935b60')
    d.line((45,122,121,122),fill=OAK)
    x=154;d.rectangle((x-13,35,x+13,115),fill=NIGHT)
    d.polygon([(x-17,40),(x-15,28),(x-7,25),(x,17),(x+7,25),(x+16,28),(x+17,41)],fill=OAK)
    d.ellipse((x-8,26,x+8,42),fill=CREAM,outline=WOOD);d.line((x,28,x,34,x+4,36),fill=SHADE)
    d.rectangle((x-10,44,x+10,92),fill=WOOD);d.rectangle((x-7,48,x+7,88),fill=SHADE)
    d.line((x,47,x+1,75),fill=HONEY);d.ellipse((x-4,75,x+5,84),fill=HONEY)
    d.rectangle((x-13,93,x+13,112),fill=OAK);d.rectangle((x-10,96,x+10,108),fill=WOOD,outline=HONEY)
    if opened:
        d.rectangle((x-9,96,x+9,103),fill=SHADE);d.rectangle((x-11,104,x+12,112),fill=OAK)
    d.line((x-3,105 if opened else 101,x+4,105 if opened else 101),fill=CREAM,width=2)
    return p

def shelf(stage):
    w=240;p=Panel(w);d=p.layer('Distant peak and ravine');horizon(d,w)
    px=123+(stage-3)*9
    d.polygon([(44,95),(px-34,67),(px-18,64),(px,40),(px+6,51),(px+14,47),(px+33,72),(210,97)],fill=RIDGE)
    d.line([(px-19,65),(px,40),(px+5,51)],fill=CREAM,width=2)
    d.polygon([(0,107),(33,86),(58,95),(80,82),(107,100),(136,86),(176,74),(204,85),(240,69),(240,113)],fill=PINE)
    # The pale overhang is recognizable again from the barren path.
    d.line([(180,74),(188,73),(198,76)],fill=CREAM,width=2)
    d=p.layer('Forked pine and viewing ledge')
    fork(d,123,116,37)
    d.polygon([(0,119),(17,112),(37,116),(68,112),(99,117),(133,112),(168,115),(190,113),(216,114),(239,111),(239,127),(0,127)],fill=STONE)
    ground(d,w,118)
    return p

def barrens():
    w=240;p=Panel(w);d=p.layer('Dry basin and distant mesas')
    d.rectangle((0,0,w,127),fill='#896d7c')
    d.rectangle((0,37,w,85),fill='#ac8386');d.ellipse((34,24,50,40),fill='#dcb499')
    for x,y,z in [(3,20,22),(68,24,43),(149,16,32),(184,39,23)]:d.line((x,y,x+z,y),fill='#a8828a')
    d.polygon([(0,70),(20,56),(41,54),(54,66),(80,62),(105,47),(140,69),(178,54),(220,57),(240,42),(240,112),(0,112)],fill='#755c70')
    d=p.layer('White ledge and cave mouth')
    d.polygon([(0,99),(28,84),(82,77),(101,85),(140,89),(162,71),(168,69),(183,42),(205,32),(230,37),(239,47),(239,121),(0,121)],fill=BLUE)
    d.polygon([(151,108),(175,88),(181,61),(197,47),(220,44),(234,51),(239,75),(239,117)],fill=SILT)
    d.polygon([(187,115),(189,87),(194,75),(214,69),(222,83),(224,116)],fill=NIGHT)
    d.polygon([(178,69),(187,61),(213,56),(228,61),(225,66),(202,65),(192,71)],fill=CREAM)
    d.line([(103,90),(131,87),(151,93)],fill=LIGHT)
    ground(d,w,117,'#594450',LIGHT)
    for x in (18,56,92,112,171):
        y=113+(x%3);d.polygon([(x-5,y),(x-2,y-4),(x+3,y-5),(x+6,y)],fill=STONE)
    return p

def cave(opened):
    w=208;p=Panel(w);d=p.layer('Vault and receding arches')
    d.rectangle((0,0,w,127),fill=CAVE)
    d.polygon([(0,28),(23,19),(48,29),(62,43),(94,31),(122,41),(143,32),(173,47),(207,35),(207,110),(0,110)],fill=BLUE)
    d.polygon([(0,78),(32,51),(51,56),(63,76),(103,56),(123,62),(155,54),(174,67),(207,52),(207,111),(0,111)],fill='#323044')
    d=p.layer('Rock ribs and stone rim')
    for x,wd,y in [(0,31,5),(49,18,12),(87,18,8),(145,16,16),(194,25,3)]:
        d.polygon([(x-wd//3,0),(x+wd,0),(x+wd-7,y+20),(x+4,y+32),(x-2,y+58),(x-7,y+85),(x-17,y+112),(x-20,0)],fill=SILT)
        d.line([(x+wd-2,0),(x+wd-9,y+17),(x+2,y+29),(x-3,y+44)],fill=LIGHT)
    d.polygon([(0,109),(22,102),(31,107),(62,101),(88,105),(113,102),(150,106),(177,99),(207,102),(207,127),(0,127)],fill=STONE)
    ground(d,w,116,'#4a4253',LIGHT)
    x=153
    d.ellipse((x-20,108,x+20,119),fill=LIGHT,outline=CAVE)
    d.ellipse((x-16,110,x+16,117),fill=NIGHT)
    bx=x+20 if opened else x
    by=98 if opened else 105
    d.polygon([(bx-20,by+6),(bx-15,by),(bx+6,by-3),(bx+18,by+1),(bx+17,by+8),(bx-15,by+10)],fill=BLUE,outline=CAVE)
    d.line([(bx-18,by+5),(bx-14,by+1),(bx+5,by-2),(bx+14,by)],fill=LIGHT)
    return p

def master(name,panels):
    save(HERE/(name+'.aseprite'), [(key,[p.layers[i][1] for p in panels]) for i,(key,_) in enumerate(panels[0].layers)],panels[0].size)

if __name__=='__main__':
    master('Forked pine',[woods()]);master('Plank creek',[creek()])
    master('Clock drawer',[sitting(False),sitting(True)])
    master('Sighting shelf',[shelf(i) for i in range(7)])
    master('White ledge',[barrens()]);master('Cave rim',[cave(False),cave(True)])

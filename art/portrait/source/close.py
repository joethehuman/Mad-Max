"""Color the original four-ink GB Studio pose on its native 65 x 104 grid."""
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "YoungWoman_NB.png"
W, H = 65, 104
LAYERS = ("body", "hair-back", "face", "features", "eyes", "hair-front")
PALETTES = {
    "hair": ("593645", "a25149", "cf7352", "eca064"),
    "skin": ("7d474c", "b86f64", "e8a582", "ffcea4"),
    "eye": ("352b3d", "76484e", "d59277", "ffdab3"),
    "mouth": ("824851", "bc6f6d", "ebad8b", "f6c5a4"),
    "jacket": ("292641", "3c4068", "505983", "8690af"),
    "tape": ("394164", "a45a50", "d58a66", "f5ce9e"),
}
INK = {7: 0, 48: 1, 134: 2, 224: 3}


def ink(name, shade):
    return tuple(bytes.fromhex(PALETTES[name][shade])) + (255,)


def shape(points):
    image = Image.new("1", (W, H))
    ImageDraw.Draw(image).polygon(points, fill=1)
    return image


source = Image.open(SOURCE).convert("RGBA")
# The light-green sticker border is connected to the outside. White clusters
# inside the actual face and clothing stay in the original linework.
outside = set()
todo = deque([(-1,-1)])
while todo:
    x, y = todo.popleft()
    if (x,y) in outside or not (-1 <= x <= W and -1 <= y <= H):
        continue
    if 0 <= x < W and 0 <= y < H:
        r, _, _, a = source.getpixel((x,y))
        if a and r != 224:
            continue
    outside.add((x,y))
    todo.extend(((x-1,y),(x+1,y),(x,y-1),(x,y+1)))

# Row spans follow the artist's original tilted brow, cheek, chin and
# cast neck shadow, so a dark cheek pixel can differ from adjacent dark hair.
face_rows = {
    15:(35,41),16:(32,41),17:(31,41),18:(27,41),19:(25,41),20:(24,40),
    21:(23,39),22:(23,39),23:(23,39),24:(24,39),25:(24,39),26:(25,38),
    27:(26,38),28:(26,38),29:(27,38),30:(28,38),31:(31,39),32:(33,40),
    33:(32,41),34:(32,42),35:(32,43),36:(32,44),37:(32,46),38:(32,46),
    39:(32,45),40:(32,44),41:(33,42),42:(34,40),
}
hand = shape([(1,32),(2,25),(3,24),(7,24),(8,22),(11,21),(13,25),(13,30),
              (16,29),(19,28),(19,37),(17,40),(16,41),(15,44),(9,46),(9,41),
              (6,38),(3,36)])
hair = shape([(12,19),(14,10),(23,1),(31,1),(39,6),(43,11),(46,21),
              (49,30),(51,34),(56,37),(55,39),(49,38),(44,35),(37,32),
              (33,33),(32,47),(30,51),(24,57),(22,65),(21,70),(19,75),
              (18,67),(19,58),(20,51),(22,43),(19,41),(17,46),
              (18,37),(14,36),(13,32),(12,30)])
# The near sleeve is bent upward with the original arm. The tape follows the
# bend of the cuff, runs down the forearm and over the far shoulder.
near_cuff = shape([(8,41),(16,40),(16,43),(8,45)])
near_stripe = shape([(8,44),(10,44),(9,54),(7,63),(7,72),(5,71),(6,61)])
far_stripe = shape([(50,35),(54,36),(58,37),(60,40),(61,45),(62,57),
                    (61,58),(59,45),(57,40),(54,39),(50,38)])
collar = shape([(30,37),(33,39),(35,40),(39,40),(43,38),(46,36),
                (49,37),(47,40),(42,42),(39,44),(33,44),(30,42)])
eye_left = shape([(24,20),(27,19),(29,20),(29,22),(28,23),(25,24),(24,23)])
eye_right = shape([(31,17),(34,16),(36,16),(37,17),(36,19),(34,20),
                   (32,20),(31,19)])
nose = shape([(29,20),(30,20),(31,23),(34,24),(33,26),(31,26),(29,24)])
mouth = shape([(31,27),(34,26),(36,25),(37,25),(38,26),(36,29),(32,29),(31,28)])
layers = {name:Image.new("RGBA",(W,H)) for name in LAYERS}
eye_under = layers["eyes"].copy()
for y in range(H):
    for x in range(W):
        p=(x,y)
        c=source.getpixel(p)
        if not c[3] or p in outside:
            continue
        k=INK[c[0]]
        if hand.getpixel(p) and y<=41:
            target, family="body","skin"
        elif y in face_rows and face_rows[y][0] <= x <= face_rows[y][1]:
            target,family="face","skin"
            if nose.getpixel(p):
                target,family="features","skin"
            if mouth.getpixel(p):
                target,family="features","mouth"
            if eye_left.getpixel(p) or eye_right.getpixel(p):
                target,family="eyes","eye"
                eye_under.putpixel(p,ink("skin",2 if x>=30 else 1))
        elif hair.getpixel(p):
            target,family = ("hair-front" if y<19 else "hair-back"),"hair"
        else:
            target,family="body","jacket"
            if near_cuff.getpixel(p):
                target,family="body","jacket"
                k=1 if y<42 else 3
            elif near_stripe.getpixel(p) or far_stripe.getpixel(p):
                family="tape"
                k=3 if ((x<=10 and x%3) or x>=51 and (x+y)%6>1) else 2
            elif collar.getpixel(p):
                family="jacket"
                k=min(3,k+1)
        layers[target].putpixel(p,ink(family,k))

# Bring the front edge of the warm-up jacket up over the original dress
# neckline. A zip and shallow seam follow the direction of the torso.
body=ImageDraw.Draw(layers["body"])
body.line([(39,43),(38,47),(37,51),(37,56),(36,63),(36,69)], fill=ink('jacket',0))
body.line([(40,43),(39,47),(38,51),(38,56),(37,63),(37,68)], fill=ink('jacket',3))
body.line([(40,44),(40,45),(39,46)],fill=ink('tape',3))

def screen(image):
    # Integer magnification preserves every source pixel. The right arm
    # continues beyond the edge, leaving the raised hand and face in view.
    result=Image.new("RGBA",(160,144))
    result.paste(image.resize((W*3,H*3),Image.Resampling.NEAREST),(-2,-3))
    return result

def strip(images):
    frames=[screen(image) for image in images]
    result=Image.new("RGBA",(160*len(frames),144))
    for i,frame in enumerate(frames):
        result.paste(frame,(160*i,0))
    return result


# The artist's first drawing holds while she hears the chime. Most of this
# expression is carried by moving one iris pixel and relaxing the same mouth
# corners. The lower lip stays on its original line.
open_eyes=layers["eyes"]
settled_eyes=open_eyes.copy()
for x,y in ((26,21),(33,17)):
    settled_eyes.putpixel((x,y),ink('eye',1))
for x,y in ((27,21),(34,17)):
    settled_eyes.putpixel((x,y),ink('eye',0))
closed=eye_under.copy()
lids=ImageDraw.Draw(closed)
lids.line([(24,22),(25,22),(27,21),(28,21)], fill=ink('eye',0))
lids.line([(32,19),(33,19),(35,18),(36,17)], fill=ink('eye',0))
half=open_eyes.copy()
for x,y in ((25,23),(26,23),(27,23),(32,19),(33,19),(34,19)):
    half.putpixel((x,y), ink('skin',2))

original=layers["features"]
soft=original.copy()
still=original.copy()
for y in range(25,31):
    for x in range(30,39):
        if mouth.getpixel((x,y)):
            soft.putpixel((x,y),ink('skin',2))
            still.putpixel((x,y),ink('skin',2))
sm=ImageDraw.Draw(soft)
sm.line([(31,28),(33,28),(35,27),(37,26)],fill=ink('mouth',0))
sm.line([(33,29),(35,28)],fill=ink('mouth',1))
st=ImageDraw.Draw(still)
st.line([(31,28),(32,27),(34,27),(35,26),(36,26),(37,27)],fill=ink('mouth',0))
st.line([(32,29),(34,29),(36,28)],fill=ink('mouth',1))
# The far side of the jaw retains the per-pixel light falling over her mouth.
st.point((35,28),fill=ink('mouth',3))

keys={
    "eyes":(open_eyes,open_eyes,half,closed,half,settled_eyes,settled_eyes),
    "features":(original,original,soft,soft,still,still,still),
}
for name in LAYERS:
    result=strip(keys[name]) if name in keys else screen(layers[name])
    result.save(HERE.parent/(name+".png"))

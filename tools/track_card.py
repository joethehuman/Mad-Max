"""Pack the tape index as native tile rows. Cursor moves only replace changed rows."""
from PIL import Image, ImageDraw
import numpy as np
from lettering import lettering
from palette import tilebytes

TITLES = ("MAD MAX", "MAX'S MIND", "PIGGY BACK", "FIRST RUN", "VECNA'S MIND", "FINAL RUN")

def build_card(gen, array):
    tiles, rows = {}, {}
    def strip(height):
        image = Image.new("L", (160, height), 0)
        draw = ImageDraw.Draw(image)
        draw.rectangle((0,0,3,height-1), fill=3)
        draw.rectangle((156,0,159,height-1), fill=3)
        return image, draw

    def encode(image):
        pixels = np.asarray(image)
        ids = []
        for y in range(0, image.height, 8):
            row = []
            for x in range(0, 160, 8):
                cell = pixels[y:y+8,x:x+8]
                pattern = tilebytes(cell)
                palette = 4
                if ((cell==0)|(cell==3)).all():
                    inverse = tilebytes(3-cell)
                    if inverse < pattern:
                        pattern, palette = inverse, 6
                bits = np.frombuffer(pattern,dtype=np.uint8).reshape(8,2)
                horizontal = np.packbits(np.unpackbits(bits[:,:,None],axis=2)[:,:,::-1],axis=2).reshape(8,2)
                pattern,flip=min((pattern,0),(bits[::-1].tobytes(),64),(horizontal.tobytes(),32),(horizontal[::-1].tobytes(),96))
                row.append((tiles.setdefault(pattern,len(tiles)),palette|flip))
            ids.append(rows.setdefault(tuple(row),len(rows)))
        return ids

    headers, pairs, modes = [], [], []
    for count in range(7):
        for slot in ("", "S1", "S2"):
            im, d = strip(24)
            lettering(d,f"{count:02d}/06 COMPLETE",12,8,3)
            lettering(d,slot,135,8,3)
            d.line((12,20,147,20),fill=1)
            headers.extend(encode(im))

    # Each two-track strip has 24 pixels. Status encodes how many tracks in
    # this pair are completed and whether its first unfinished track is open.
    for pair in range(3):
        for states in ("LL", "OL", "CO", "CC", "OO"):
            for focus in (-1,0,1):
                im,d = strip(24)
                for k,state in enumerate(states):
                    track=2*pair+k
                    y=12*k
                    ink=3 if state!="L" else 2
                    if k==focus:
                        d.rounded_rectangle((9,y,150,y+10),radius=2,fill=3)
                        ink=0
                    lettering(d,f"{track+1:02d}",15,y+2,ink)
                    lettering(d,TITLES[track],36,y+2,ink)
                    if state=="C":
                        d.line([(138,y+5),(140,y+7),(145,y+2)],fill=ink,width=2)
                    elif state=="L":
                        d.rectangle((139,y+4,145,y+8),fill=ink)
                        d.arc((140,y+1,144,y+6),180,360,fill=ink)
                pairs.extend(encode(im))

    for focus in (False,True):
        for mode in ("HARD","EASY","MEDIUM"):
            im,d=strip(40)
            d.line((12,5,147,5),fill=1)
            lettering(d,"DIFFICULTY",13,11,3)
            if focus:d.rounded_rectangle((9,22,150,34),radius=2,fill=3)
            ink=0 if focus else 3
            for x,name in ((13,"EASY"),(54,"MEDIUM"),(111,"HARD")):
                d.rectangle((x,25,x+6,31),outline=ink)
                if name==mode:d.line([(x+1,28),(x+3,30),(x+6,26)],fill=ink)
                lettering(d,name,x+9,25,ink)
            d.rectangle((0,36,159,39),fill=3)
            modes.extend(encode(im))
    assert 384<len(tiles)<=456 and len(rows)<256, (len(tiles),len(rows))
    out = "static "+array("card_tiles",b"".join(tiles))
    out += f"#define CARD_TILES {len(tiles)}\n"
    out += "static "+array("card_rows",[n&255 for row in rows for n,p in row])
    out += "static "+array("card_attrs",[p|(8 if n>=256 else 0) for row in rows for n,p in row])
    for name,data in (("headers",headers),("pairs",pairs),("modes",modes)):
        out+="static "+array("card_"+name,data)
    (gen/"track_card.inc").write_text(out)

from PIL import Image, ImageDraw

GLYPHS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [
 "0e11111f111111","1e11111e11111e","0e11101010110e","1e11111111111e",
 "1f10101e10101f","1f10101e101010","0e11101711110f","1111111f111111",
 "0e04040404040e","0702020212120c","11121418141211","1010101010101f",
 "111b1515111111","11191915131311","0e11111111110e","1e11111e101010",
 "0e11111115120d","1e11111e141211","0f10100e01011e","1f040404040404",
 "1111111111110e","11111111110a04","1111111515150a","11110a040a1111",
 "11110a04040404","1f01020408101f"]))
GLYPHS.update(dict(zip("0123456789", [
 "0e11131519110e","040c040404040e","0e11010204081f","1e01010e01011e",
 "02060a121f0202","1f10101e01011e","0e10101e11110e","1f010204080808",
 "0e11110e11110e","0e11110f01010e"])))
GLYPHS.update({" ":"00000000000000",".":"00000000000c0c",",":"00000000000408",
 "'":"04040800000000","!":"04040404040004","?":"0e110102040004",
 "-":"0000000e000000","/":"01020204080810",":":"00000400000400",
 ">":"00080402040800","<":"00020408040200","+":"0004041f040400"})

def lettering(draw, text, x, y, color, sx=1, sy=1, proportional=True):
    for ch in text.upper():
        rows = bytes.fromhex(GLYPHS[ch])
        # Trim unused outside columns for proportional ink.
        cols = [c for c in range(5) if any(row & (16>>c) for row in rows)]
        start,end = (min(cols),max(cols)) if cols and proportional else (0,4)
        if ch == " ": end = 2 if proportional else 4
        for i,row in enumerate(rows):
            for c in range(start,end+1):
                if row & (16>>c):
                    px,py = x+(c-start)*sx,y+i*sy
                    draw.rectangle((px,py,px+sx-1,py+sy-1),fill=color)
        x += (end-start+2)*sx
    return x

def centered(draw,text,y,color,sx=1,sy=1):
    w=lettering(ImageDraw.Draw(Image.new("L",(1,1))),text,0,0,1,sx,sy)-sx
    lettering(draw,text,(160-w)//2,y,color,sx,sy)


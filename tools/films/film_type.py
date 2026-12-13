"""Screen-space marks for the illustrated film player, before RGB555 fitting."""
from PIL import Image, ImageDraw
from lettering import lettering

INK = (26, 24, 34)
PAPER = (252, 229, 186)
AMBER = (245, 154, 90)


def width(text):
    return lettering(ImageDraw.Draw(Image.new("L", (1, 1))), text, 0, 0, 1) - 1


def letter_picture(image, text, style, at=None):
    d = ImageDraw.Draw(image)
    if style == "prompt":
        who, message = text.splitlines()
        w = max(76, width(message) + 32, width(who) + 36)
        if w > 152:
            raise ValueError(text)
        x, y = (160-w)//2, 116
        d.rounded_rectangle((x, y, x+w-1, y+24), 3, fill=INK)
        end = lettering(d, who, x+6, y+3, AMBER)
        d.line((end+3, y+6, x+w-8, y+6), fill=(101, 73, 66))
        lettering(d, message, x+6, y+14, PAPER)
        d.rounded_rectangle((x+w-16, y+12, x+w-6, y+22), 4, fill=PAPER)
        lettering(d, "A", x+w-13, y+14, INK)
    elif style == "voice":
        who, message = text.splitlines()
        x, y = at
        if x + width(message) > 158 or y+19 > 143:
            raise ValueError(text)
        for label, top, color in ((who, y, AMBER), (message, y+10, PAPER)):
            for dx, dy in ((-1,0), (1,0), (0,1), (0,-1), (1,1)):
                lettering(d, label, x+dx, top+dy, INK)
            lettering(d, label, x, top, color)
    elif style == "track":
        track, title = text.splitlines()
        x, y = at
        w = width(title) + 32
        if x + w > 160 or y+16 > 144:
            raise ValueError(text)
        d.rectangle((x, y, x+w-1, y+15), fill=INK)
        d.line((x, y, x+w-1, y), fill=AMBER)
        lettering(d, track, x+5, y+5, AMBER)
        lettering(d, title, x+25, y+5, PAPER)
    else:
        raise ValueError(style)

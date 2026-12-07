"""Reframe the colored Pixel Nook native cells for the levitation long shot."""
from pathlib import Path
from PIL import Image

ART = Path(__file__).resolve().parent.parent
PLANES = ("hair-back", "face", "features", "eyes", "hair-front")
# Preserve original 1:1 coordinates across the complete face: both original
# eye silhouettes, nose, lips and cast chin shadow survive the change in camera.
# Fold only outer hair columns and a handful of crown rows into the smaller pose.
COLUMNS = (15,18,21,*range(22,41),42,44,46,48)
ROWS = (2,4,6,8,11,14,*range(15,35),35,37,39,42,45)
SIZE = 32
# CEL 7 of the close-up leads into the long shot. One half-lid beat occurs as
# her feet leave the pavement; the other keys retain the artist's open eyes.
CLOSE_KEYS = (6,6,4,5,6)

def source_pixel(strip, frame, x, y):
    origin = 160 * frame if strip.width == 1120 else 0
    # Sample the middle pixel of the exact 3x nearest-neighbor source cell.
    return strip.getpixel((origin + 3*x - 1, 3*y - 2))

def head_cell(strip, plane, key):
    cel = Image.new("RGBA", (SIZE,SIZE))
    for row, y in enumerate(ROWS):
        for column, x in enumerate(COLUMNS):
            color = source_pixel(strip, CLOSE_KEYS[key] if plane == "eyes" else 6, x, y)
            if color[3] == 0:
                continue
            dx = 3 + column
            if plane.startswith("hair"):
                # Leave two tapering locks instead of cutting off the artist's
                # long hair in a flat rectangle where it crosses the shoulder.
                side = {24:15,25:15,26:16,27:16,28:17,29:17,30:18,31:19,
                        32:20,33:20,34:21,35:22,37:23,39:23,42:24,45:24}
                if x < side.get(y, 0):
                    continue
                if y >= 32:
                    near_end={32:30,33:29,34:29,35:28,37:27,39:26,42:25,45:24}
                    if x < 32 and x > near_end.get(y, 24):
                        continue
                if y >= 27 and x >= 43 and x > max(42, 47-(y-27)//2):
                    continue
            if y > 39 and not plane.startswith("hair"):
                continue
            if y >= 32 and plane == "face":
                # Expose the jacket's collar around the narrower base of the neck.
                dx -= min(3, (y-31)//2)
                if x > 41 - max(0, (y-34)//2):
                    continue
            if y >= 32 and plane.startswith("hair"):
                if x > 40 and y > 35:
                    continue
                # Keep roots planted. The low ends lift out in the air.
                if x < 30:
                    dx -= min(key//2, (y-32)//3)
            if 0 <= dx < SIZE:
                cel.putpixel((dx,row),color)
    return cel

for plane in PLANES:
    source = Image.open(ART / (plane+".png")).convert("RGBA")
    keys = [head_cell(source, plane, k) for k in range(5)]
    if all(key.tobytes() == keys[0].tobytes() for key in keys[1:]):
        keys[0].save(ART / ("wide-"+plane+".png"))
    else:
        strip = Image.new("RGBA", (SIZE*len(keys),SIZE))
        for k,cel in enumerate(keys):
            strip.paste(cel,(SIZE*k,0))
        strip.save(ART / ("wide-"+plane+".png"))

"""Author the three playable wings and the editable fighter sheet."""

from PIL import Image
from paint import HERE, ROOMS, SPRITE_INKS


def rooms():
    import sys

    sys.path.insert(0, str(HERE.parent))
    from school import wing
    from illustration import save_layers

    for kind, name, width, *_ in ROOMS[:3]:
        save_layers(HERE / (name + '.aseprite'), [wing(kind, width)])


# Semantic colors are shared with the native tile packer. Face and fabric
# share their outline, and jeans reuse the existing cool effect palette.
ELEVEN_SKIN = ('332836', '986956', 'ffcca8')
ELEVEN_CLOTH = ('332836', 'bdad97', 'f5ead8')
ELEVEN_DENIM = tuple(c[1:] for c in SPRITE_INKS[5])
MAX_CELS = (0, 4, 8, 22, 33, 34, 29, 40)  # Idle, Walk, Apex, Reach, Use, Hold, Recoil.


def eleven_from_max():
    import json
    from export_ase import frames

    root = HERE.parents[1]
    atlas = next(frames(root / 'art/Max-FINAL-All-Poses.ase'))[0]
    index = json.loads((root / 'art/animation-map.json').read_text())['frames']
    ink, shadow, skin = ELEVEN_SKIN
    _, fold, cream = ELEVEN_CLOTH
    deep, denim, sole = ELEVEN_DENIM
    color = {
        '282038': ink,
        '984030': ink,
        'd87840': shadow,
        'd88868': shadow,
        'f8c098': skin,
        '278eb5': cream,
        'a0d0e8': cream,
        'e4c345': cream,
        '304878': fold,
        '384860': denim,
        'f0e8d8': cream,
    }
    # Relative to the front eye. The crown and temple replace the ponytail and
    # its black outline, leaving the original nose, jaw, shoulders and hands.
    crown = (
        '....xxxxx.....',
        '..xxbbbbbxx...',
        '.xbbbbbbbbbx..',
        '.xbbbbbbbbbbx.',
        'xxbbxxxbbbbbx.',
        'xxxxbbbbxkbbbx',
        'xxxbbxxkkkkkbx',
    )
    for pose, source in enumerate(MAX_CELS):
        x, y, w, h = index[source]['rect']
        master = atlas.crop((x, y, x + w, y + h))
        el = Image.new('RGBA', master.size)
        eye_x, eye_y = next(
            (x, y) for y in range(26) for x in range(w) if master.getpixel((x, y)) == (240, 232, 216, 255)
        )
        for y in range(h):
            for x in range(w):
                pixel = master.getpixel((x, y))
                if not pixel[3]:
                    continue
                dx, dy = x - eye_x, y - eye_y
                src = bytes(pixel[:3]).hex()
                if dy < -1:
                    continue
                if dy <= 2 and dx < (-7 if dy <= 0 else -6):
                    continue
                if pose in (0, 1, 2) and 3 <= dy <= 6 and dx < -5:
                    continue
                if pose in (4, 5, 6, 7) and dy == 3 and dx < -9:
                    continue
                if dy >= 3 and src in ('984030', 'd87840') and dx < -5:
                    continue
                shade = color[src]
                # Remove the ribbed jacket's stripes and seam. Keep its sleeve
                # and hand boundary, and a short fold beside the lowered elbow.
                if src == '384860':
                    if dy < 7:
                        shade = fold
                    elif master.getpixel((x - 1, y))[:3] in (
                        (40, 32, 56),
                        (56, 72, 96),
                    ) and master.getpixel((x + 1, y))[:3] == (40, 32, 56):
                        shade = deep
                if src == 'f0e8d8' and dy > 6:
                    shade = sole
                if (
                    src == '304878'
                    and x > 0
                    and master.getpixel((x - 1, y))[:3] in ((248, 192, 152), (216, 136, 104))
                ):
                    shade = ink
                if dy == -1 and dx < -3 and src == '984030':
                    shade = shadow
                el.putpixel((x, y), tuple(bytes.fromhex(shade)) + (255,))
        for row, marks in enumerate(crown):
            for xx, mark in enumerate(marks):
                if mark != '.':
                    c = {'x': ink, 'b': shadow, 'k': skin}[mark]
                    el.putpixel((eye_x - 7 + xx, eye_y - 8 + row), tuple(bytes.fromhex(c)) + (255,))
        # Keep the register of Max's body and feet.
        # Apex is raised by the master; the pose retains its own tucked legs.
        cel = el.crop((7, 4, 31, 36))

        # Keep the leaping and recoiling arms within four pieces per line.
        # A tucked wrist lets the hand share an ink strip with the cheek.
        # Use the cool hem shadow by the trainers for the same reason.
        def dab(x, y, hex_color):
            cel.putpixel((x, y), (*bytes.fromhex(hex_color), 255))

        if pose in (3, 7):
            w, t, b = (4, 12, 15) if pose == 3 else (6, 16, 22)
            fist = cel.crop((0, t, w, b))
            cel.paste((0, 0, 0, 0), (0, t, 2, b))
            cel.paste(fist, (2, t))
        if pose in (4, 5):
            dab(4, 30, deep)
            dab(4, 31, deep)
            dab(13, 24, sole)
        if pose == 6:
            dab(10, 26, cream)
            dab(11, 25, cream)
            dab(11, 26, cream)
            dab(12, 26, fold)
            # Fold both hands across the knee and use denim for the
            # back leg contour. Leave two slots for the snack on the floor.
            for x in (4, 5):
                for y in range(24, 32):
                    if cel.getpixel((x, y)) == (*bytes.fromhex(ink), 255):
                        dab(x, y, deep)
            for y, row in enumerate(('###h##..', 'hhhmhhh#', 'mhh#hhm#', '....##..')):
                for x, mark in enumerate(row):
                    if mark != '.':
                        dab(14 + x, 24 + y, {'#': ink, 'm': shadow, 'h': skin}[mark])
        if pose == 7:
            dab(7, 16, ink)
            dab(7, 17, cream)
            dab(4, 21, ink)
            dab(3, 21, ink)
            for x in range(8, 11):
                dab(x, 24, sole)
                dab(x, x + 19, deep)
            dab(17, 30, cream)
        yield cel


def sheet():
    # The enemy cels in this master are hand-edited. Re-author only the
    # player row and the six Vecna poses, leaving those cels intact.
    from export_ase import frames
    from fight_motion import fighters

    image = next(frames(HERE / 'School fighters.aseprite'))[0]
    for pose, cel in enumerate(eleven_from_max()):
        image.paste(cel, (pose * 24, 0))
    fighters(image)


if __name__ == '__main__':
    rooms()
    sheet()

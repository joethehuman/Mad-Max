"""Pack the combat window, using the same 5x7 type and key caps as Holly."""
from PIL import Image, ImageDraw

from export_ase import frames
from field_cards import cards, long_key
from lettering import lettering

# The cartridge has room for four 16x16 waffle states below the shared
# field lettering in bank 1. Bank 0's signed BG tiles are shared with OBJ.
WAFFLE_BASE = 192
LABEL_BASE = 196
FX_BASE = 0  # Eight OBJ-only slots below the first player tile.
EFFECTS = ('GUARD_ARC', 'GUARD_STOP', 'DEFLECT', 'SPARKS', 'TARGET', 'LOCK_ON', 'BURST', 'SHARDS')
GOLD = ('101828', '984820', 'ffb830', 'fff0b8')
RED = ('202840', '485068', 'b04060', 'f89088')  # active_vine_inks


def indices():
    meter, keys = LABEL_BASE + 28, LABEL_BASE + 28 + 12
    assert keys + 20 <= 256 and WAFFLE_BASE + 16 <= 208
    return (f'enum {{ LABEL={LABEL_BASE}, METER={meter}, KEYS={keys}, WAFFLES={WAFFLE_BASE} }};\n'
            f'enum {{ {EFFECTS[0]}={FX_BASE}, {", ".join(EFFECTS[1:])}, FX_COUNT={len(EFFECTS)} }};\n')


def heading(name):
    image = Image.new('L', (112, 16))
    d = ImageDraw.Draw(image)
    lettering(d, 'ELEVEN', 74, 5, 3)
    if name == 'VECNA':
        lettering(d, name, 4, 1, 3)
        d.line((37, 4, 66, 4), fill=1)
        x, y = 61, 2
    else:
        assert lettering(d, name, 4, 5, 3) <= 60
        x, y = 61, 5
    for start in (x, x+4):
        d.line((start, y+5, start+2, y), fill=2, width=2)
    return image


def transport(paused):
    # One extra row while stopped. Both meters stay in their normal positions.
    image = Image.new('L', (160, 8))
    d = ImageDraw.Draw(image)
    if paused:
        for x in (3, 7):
            d.rectangle((x, 1, x+1, 7), fill=2)
        lettering(d, 'PAUSED', 13, 1, 3)
        long_key(d, 53, 1, 'START')
        lettering(d, 'RESUME', 80, 1, 3)
    else:
        lettering(d, 'ELEVEN FELL', 4, 1, 2)
        long_key(d, 75, 1, 'A')
        lettering(d, 'RETRY', 86, 1, 3)
    long_key(d, 121, 1, 'B')
    lettering(d, 'TITLE', 132, 1, 3)
    return image


def pack(art, data, tile, inks):
    # The tutorial uses the shared three-row card. Shift its right controls
    # two cells left, leaving a full 48 pixels for the three waffles.
    for name, guide in cards():
        if name == 'SCHOOL':
            assert not guide.crop((56, 0, 72, 24)).getbbox()
            assert not guide.crop((120, 0, 160, 24)).getbbox()
            break

    def master(name, count, size, colors):
        cels = [im for im, _ in frames(art / (name + '.aseprite'))]
        assert len(cels) == count and all(im.size == size for im in cels), name
        for index, cel in enumerate(cels):
            palette = [(*bytes.fromhex(c), 255) if c else (0, 0, 0, 0)
                       for c in colors(index)]
            image = Image.new('L', size)
            image.putdata([palette.index(cel.getpixel((x, y)))
                           for y in range(size[1]) for x in range(size[0])])
            yield image

    def patterns(name, images):
        raw = []
        for im in images:
            for y in range(0, im.height, 8):
                for x in range(0, im.width, 8):
                    raw.extend(tile(list(im.crop((x, y, x+8, y+8)).getdata())))
        return 'static ' + data(name, raw)

    return (
        patterns('waffles', master('Health and bindings', 4, (16, 16), lambda _: GOLD))
        + patterns('bindings', master('Vecna meter', 4, (24, 8), lambda _: RED))
        + patterns('guard_fx', master('Guard and impact', len(EFFECTS), (8, 8),
                   lambda i: [None, *(v[1:] for v in inks[6 if i == 0 else 5])]))
        + patterns('headings', map(heading, ('MAIN HALL', 'CLASSROOM', 'WEST WING', 'VECNA')))
        + patterns('prompts', map(transport, (True, False)))
    )

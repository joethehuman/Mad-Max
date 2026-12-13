"""Typeset fixed in-game captions on the same 160 x 24 strip as the live HUD.

The window has a 48-tile reservation. Keep the space and prompt at the
same IDs as the dynamic type, and leave the combat heart cells alone.
"""
from PIL import Image, ImageDraw
import numpy as np

from lettering import lettering
from palette import GEN, array, tilebytes, file
from track_card import TITLES


def ink(draw, text, x, y, color=3):
    end = lettering(draw, text, x, y, color) - 1
    if end > 156:
        raise ValueError(f"Long card at {end}: {text}")
    return end


def button(draw, x, y, name):
    draw.rounded_rectangle((x+1, y-1, x+9, y+7), 3, fill=3)
    ink(draw, name, x+3, y, 0)


def pill(draw, x, y, text, color=3):
    draw.rounded_rectangle((x, y-1, x+5+6*len(text), y+7), 2, fill=color)
    ink(draw, text, x+3, y, 0)


def arrow(draw, x, y, direction):
    draw.line((x, y+3, x+7, y+3), fill=3)
    draw.line((x, y+4, x+7, y+4), fill=3)
    right = direction == "right"
    for i in range(3):
        xx = x+(4+i if right else 3-i)
        draw.line((xx, y+i+1, xx, y+6-i), fill=3)


def lines():
    image = Image.new("L", (160, 24))
    return image, ImageDraw.Draw(image)


def transport(draw, resume):
    if resume:
        pill(draw, 6, 15, "START")
        ink(draw, "RESUME", 48, 16)
    else:
        button(draw, 6, 14, "A")
        ink(draw, "RETRY", 22, 14)
    button(draw, 105, 15 if resume else 14, "B")
    ink(draw, "TITLE", 121, 16 if resume else 14)


def pause(track):
    image, d = lines()
    accent = 3 if track in (3, 4, 6) else 2
    d.rectangle((6, 1, 7, 7), fill=accent)
    d.rectangle((10, 1, 11, 7), fill=accent)
    ink(d, "PAUSED", 17, 1)
    if track in (4, 6):
        arrow(d, 65, 1, "right")
        ink(d, "RUN", 77, 1)
        button(d, 106, 2, "A")
        ink(d, "JUMP", 121, 1)
    else:
        ink(d, "0" + str(track), 60, 1, accent)
        ink(d, TITLES[track-1], 77, 1)
    if track == 1:
        pill(d, 6, 11, "START")
        ink(d, "RESUME", 44, 11)
        button(d, 105, 11, "B")
        ink(d, "TITLE", 121, 11)
    else:
        d.line((6, 11, 151, 11), fill=1)
        transport(d, True)
    return image


def retry(reason):
    image, d = lines()
    for x in (5, 10):
        for i in range(4):
            d.line((x+i, 5-i, x+i, 5+i), fill=2 if reason in TROUBLE[:4] else 3)
    if reason == "HOLD A LONGER":
        ink(d, "HOLD", 19, 2)
        button(d, 47, 3, "A")
        ink(d, "LONGER", 63, 2)
    else:
        ink(d, reason, 19, 1)
    if reason in TROUBLE[:4]:
        button(d, 6, 12, "A")
        ink(d, "RETRY", 22, 12)
        button(d, 105, 12, "B")
        ink(d, "TITLE", 121, 12)
    else:
        transport(d, False)
    return image


def tutorial(ride):
    image, d = lines()
    if ride:
        arrow(d, 6, 1, "right")
        ink(d, "PUSH", 22, 1)
        arrow(d, 80, 1, "left")
        ink(d, "BRAKE", 96, 1)
        button(d, 5, 12, "A")
        ink(d, "JUMP", 22, 12)
        button(d, 79, 12, "B")
        ink(d, "OR", 94, 12)
        for i in range(4):
            d.line((110+i, 15+i, 116-i, 15+i), fill=3)
        d.rectangle((112, 12, 114, 15), fill=3)
        ink(d, "DUCK", 122, 12)
    else:
        arrow(d, 5, 2, "left")
        arrow(d, 15, 2, "right")
        ink(d, "MOVE", 29, 3)
        button(d, 5, 14, "B")
        ink(d, "PUSH", 29, 14)
        button(d, 78, 3, "A")
        ink(d, "JUMP", 96, 3)
        d.rectangle((82, 14, 84, 17), fill=3)
        for i in range(4):
            d.line((80+i, 17+i, 86-i, 17+i), fill=3)
        ink(d, "DUCK", 96, 14)
    return image


def dialogue(speaker, text):
    image, d = lines()
    d.rounded_rectangle((4, 2, 37, 10), 2, fill=3)
    ink(d, speaker, 7 if len(speaker) == 5 else 13, 3, 0)
    # The upper tile of A stays at the same address as other prompts.
    button(d, 40, 3, "A")
    d.line((55, 6, 144, 6), fill=1)
    for x in (146, 150):
        d.line((x, 8, x+2, 4), fill=2, width=2)
    ink(d, text, 8, 14)
    return image


def cemetery(mode):
    # First 12 x 2 tiles go in the open sky. The transport legend is a
    # separate 20 x 2 window below Max's soles at y=128.
    image = Image.new("L", (160, 32))
    d = ImageDraw.Draw(image)
    d.line((0, 0, 95, 0), fill=2)
    ink(d, "01" if mode else "02", 5, 5, 2)
    ink(d, "COMPLETE" if mode else "MAX'S MIND", 25, 5)
    if mode:
        button(d, 42, 20, "A")
        ink(d, "TRACK LIST" if mode == 1 else "TO TITLE", 58, 20)
    else:
        button(d, 6, 20, "A")
        ink(d, "NEXT", 22, 20)
        button(d, 78, 20, "B")
        ink(d, "TRACK LIST", 94, 20)
    return image


TROUBLE = ("JUMP EARLIER", "HOLD A LONGER", "DUCK UNDER THE BIRD",
           "JUMP OVER IT", "ELEVEN FELL", "CAUGHT BY THE STORM",
           "THE LEDGE CRUMBLED", "MISSED THE LEDGE")


def cards():
    for track in range(1, 7):
        yield "PAUSE_" + str(track), pause(track)
    for name, reason in zip(("LIP", "SHORT", "BIRD", "ROCK", "ELEVEN", "STORM", "CRUMBLE", "FALL"), TROUBLE):
        yield "RETRY_" + name, retry(reason)
    yield "WHEELS", tutorial(True)
    yield "SCHOOL", tutorial(False)
    for name, speaker, text in (
            ("CALL", "VOICE", "MAX?"), ("CURSE", "VECNA", "MAXINE."),
            ("GRAVE", "MAX", "I HAVE TO GET OUT OF HERE."),
            ("DANCE", "MAX", "LUCAS AND I DANCED HERE."),
            ("LIGHT", "MAX", "THERE! THE WAY OUT!"), ("FIRST", "MAX", "I MADE IT."),
            ("LUCAS", "LUCAS", "MAX?"), ("FINAL", "MAX", "LUCAS?"),
            ("CREEK", "HOLLY", "CROSS THE CREEK TO HENRY'S."),
            ("BOX", "HOLLY", "THERE'S A BOX IN HIS CLOCK.")):
        yield "SAY_" + name, dialogue(speaker, text)
    for mode in range(3):
        yield "WAKE_" + str(mode), cemetery(mode)


def pack(name, image):
    pixels = np.asarray(image)
    keys = [tilebytes(pixels[y:y+8, x:x+8]) for y in range(0, image.height, 8) for x in range(0, 96 if image.height == 32 and y < 16 else 160, 8)]
    slots = {bytes(16): 208}
    if name.startswith("SAY_"):
        slots[keys[5]] = 239
    for key in keys:
        if key not in slots:
            available = next((i for i in range(209, 256) if i not in slots.values()), None)
            if available is None:
                raise ValueError(f"{name} exceeds 48 tiles ({len(set(keys) | {bytes(16)})})")
            slots[key] = available
    patterns = bytearray((max(slots.values()) - 208) * 16)
    for key, idx in slots.items():
        if idx != 208:
            patterns[(idx-209)*16:(idx-208)*16] = key
    return bytes(patterns), bytes(slots[key] for key in keys)


def build_cards():
    # A contiguous dictionary serves the 48-tile font window even in rooms
    # with both pattern banks full. The DMA source must stay 16-byte aligned.
    atlas, names, deck, records = {}, [], [], []
    for name, image in cards():
        tiles, ids = pack(name, image)
        names.append("STRIP_" + name)
        records.append(len(deck))
        deck.append(len(tiles)//16)
        deck.extend(ids)
        for i in range(0, len(tiles), 16):
            offset = 16 * atlas.setdefault(tiles[i:i+16], len(atlas))
            deck.extend((offset & 255, offset >> 8))
    (GEN/"field_card_ids.h").write_text("#pragma once\nenum { " + ", ".join(names) + " };\n")
    (GEN/"field_cards.inc").write_text("static " + array("strips", records, "uint16_t"))
    file(27, "field_plates", array("field_patterns", b"".join(atlas)) + array("field_plates", deck))
    size = len(atlas)*16 + len(deck)
    assert size <= 16384
    print(f"{len(names)} native field cards, {len(atlas)} patterns, {size} bytes")


if __name__ == "__main__":
    build_cards()

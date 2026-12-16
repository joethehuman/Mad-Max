"""Typeset fixed in-game captions on the same 160 x 24 strip as the live HUD.

The window has a 48-tile reservation. Keep the space and prompt at the
same IDs as the dynamic type, and leave the combat waffle tiles alone.
"""
from PIL import Image, ImageDraw
import numpy as np

from lettering import centered, lettering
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
    ink(d, "TRACK 01", 1, 5, 2)
    ink(d, "COMPLETE", 48, 5)
    button(d, 42, 20, "A")
    ink(d, "TRACK LIST" if mode == 1 else "TO TITLE", 58, 20)
    return image


TROUBLE = ("JUMP EARLIER", "HOLD A LONGER", "DUCK UNDER THE BIRD",
           "JUMP OVER IT", "ELEVEN FELL", "CAUGHT BY THE STORM",
           "THE LEDGE CRUMBLED", "MISSED THE LEDGE")


def cards():
    for track in range(1, 7):
        yield "PAUSE_" + str(track), pause(track)
    for name, reason in zip(("LIP", "SHORT", "BIRD", "ROCK", "ELEVEN", "STORM", "CRUMBLE", "FALL"), TROUBLE):
        yield "RETRY_" + name, retry(reason)
    for name, speaker, text in (
            ("CALL", "VOICE", "MAX?"), ("CURSE", "VECNA", "MAXINE."),
            ("GRAVE", "MAX", "I HAVE TO GET OUT OF HERE."),
            ("DANCE", "MAX", "LUCAS AND I DANCED HERE."),
            ("LIGHT", "MAX", "THERE! THE WAY OUT!"), ("FIRST", "MAX", "I MADE IT."),
            ("LUCAS", "LUCAS", "MAX?"), ("FINAL", "MAX", "LUCAS?"),
            ("CREEK", "HOLLY", "CROSS THE CREEK TO HENRY'S."),
            ("BOX", "HOLLY", "THERE'S A BOX IN HIS CLOCK.")):
        yield "SAY_" + name, dialogue(speaker, text)
    for mode in (1, 2):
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


def directions(direction, label):
    """Door legends clear the floor. Only the control changes on the drops."""
    image = Image.new("L", (160, 16))
    d = ImageDraw.Draw(image)
    d.line((0, 0, 159, 0), fill=1)
    d.rounded_rectangle((5, 3, 17, 13), radius=3, fill=3)
    if direction == "LOCK":
        d.arc((9, 5, 13, 9), 180, 360, fill=0)
        d.rectangle((8, 8, 14, 11), fill=0)
        d.point((11, 9), 3)
    else:
        d.rectangle((10, 6, 12, 11), fill=0)
        for i in range(4):
            y = 5+i if direction == "UP" else 11-i
            d.line((11-i, y, 11+i, y), fill=0)
    ink(d, label, 24, 5)
    for x in (141, 146, 151):
        d.line((x-3, 11, x, 5), fill=1 if x == 141 else 2, width=2)
    return image


def hint_cards():
    import sys
    from prepare import ROOT
    sys.path.insert(0, str(ROOT / "art"))
    try:
        from maze_map import rooms
    finally:
        sys.path.pop(0)
    captions = {d.card: (d.direction, d.label) for r in rooms if r for d in r.doors}
    for label in ("TALK TO HOLLY", "WOODLAND PATH", "RIDGE PATH", "ENTER HOUSE", "OPEN DRAWER",
                  "USE TELESCOPE", "ENTER CAVE", "INSPECT STONES", "CLIMB DOWN"):
        direction = "DOWN" if label == "CLIMB DOWN" else "UP"
        captions[direction + "_" + label.replace(" ", "_")] = direction, label
    for key, text in sorted(captions.items()):
        yield key, directions(*text)


# Compact legends for the console's longer button names. Use 5x7 for all prose.
SMALL = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    "25755","65656","34443","65556","74647","74644","34553","55755","72227",
    "11152","55655","44447","57755","57555","25552","65644","25573","65655",
    "34216","72222","55557","55552","55775","55255","55222","71247")))


def long_key(d, x, y, label):
    d.rounded_rectangle((x, y, x+4*len(label)+2, y+6), radius=2, fill=3)
    for i, c in enumerate(label):
        for row, mask in enumerate(SMALL[c]):
            for col in range(3):
                if int(mask) & (4 >> col):
                    d.point((x+2+i*4+col, y+1+row), 0)


def pad(d, x, y, axis):
    if axis == "all":
        d.rectangle((x, y+2, x+8, y+4), fill=3)
        d.rectangle((x+3, y-1, x+5, y+7), fill=3)
        d.point((x+4, y+3), 0)
        return
    for i in range(9):
        r = min(i, 8-i)
        h = r if r < 3 else 0
        if axis == "x":
            d.line((x+i, y+3-h, x+i, y+3+h), fill=3)
        else:
            d.line((x+4-h, y+i-1, x+4+h, y+i-1), fill=3)


def board_rule(d):
    d.line((5, 11, 154, 11), fill=1)


def dials():
    image, d = lines()
    board_rule(d)
    ink(d, "3 UNIQUE SIGNS", 5, 1)
    long_key(d, 98, 1, "SELECT")
    ink(d, "HELP", 131, 1)
    pad(d, 5, 16, "x")
    ink(d, "PICK", 17, 16)
    pad(d, 42, 15, "y")
    ink(d, "TURN", 54, 16)
    for x, key, label in ((80, "A", "TEST"), (119, "B", "BACK")):
        button(d, x, 15, key)
        ink(d, label, x+13, 16)
    return image


def guess(exact, misplaced):
    image, d = lines()
    pill(d, 5, 3, "LAST TRY")
    ink(d, str(exact), 67, 3)
    ink(d, "IN PLACE", 80, 3)
    ink(d, str(misplaced), 67, 14)
    ink(d, "OUT OF PLACE", 80, 14)
    return image


def sights(zoom, focus):
    image, d = lines()
    board_rule(d)
    if focus:
        pill(d, 5, 2, "IN FOCUS")
    else:
        ink(d, "LINE UP SIGHTS", 5, 1)
    pad(d, 94, 2, "y")
    ink(d, "ZOOM", 106, 1)
    pill(d, 137, 2, str(zoom)+"X")
    pad(d, 5, 16, "x")
    ink(d, "AIM", 17, 16)
    button(d, 44, 15, "A")
    ink(d, "TURN CAP", 58, 16)
    button(d, 111, 15, "B")
    ink(d, "LOWER", 125, 16)
    return image


def stones(message):
    image, d = lines()
    board_rule(d)
    if message == "HOLD SELECT TO RESET":
        ink(d, "HOLD", 5, 1)
        long_key(d, 32, 1, "SELECT")
        ink(d, "TO RESET", 63, 1)
    else:
        ink(d, message, 5, 1)
    button(d, 113, 2, "B")
    ink(d, "UNDO", 130, 1)
    pad(d, 5, 15, "all")
    ink(d, "PUSH", 17, 16)
    long_key(d, 44, 16, "START")
    ink(d, "BACK", 69, 16)
    long_key(d, 97, 16, "SELECT")
    ink(d, "RESET", 126, 16)
    return image


def reply(speaker, first, second):
    image, d = lines()
    d.rounded_rectangle((4, 2, 37, 10), 2, fill=3)
    ink(d, speaker, 7 if len(speaker) == 5 else 10 if len(speaker) == 4 else 13, 3, 0)
    button(d, 40, 3, "A")
    d.line((6, 17, 46, 17), fill=1)
    ink(d, first, 54, 1)
    ink(d, second, 54, 16)
    return image


def notice(text):
    image, d = lines()
    centered(d, text, 8, 3)
    d.line((6, 11, 18, 11), fill=2)
    d.line((141, 11, 153, 11), fill=2)
    return image


def replay_bar():
    image = Image.new("L", (160, 16))
    d = ImageDraw.Draw(image)
    d.line((0, 0, 159, 0), fill=1)
    ink(d, "TRACK 02", 4, 5, 2)
    ink(d, "COMPLETE", 53, 5)
    button(d, 103, 5, "A")
    ink(d, "RETURN", 118, 5)
    return image


def board_cards():
    yield "SAY_BLUR", reply("MAX", "TOO BLURRY.", "I NEED A TELESCOPE.")
    yield "SAY_DIALS", reply("HELP", "IN: RIGHT SPOT.", "OUT: MOVE IT.")
    yield "SAY_TEST", reply("HINT", "CHANGE ONE SIGN.", "COMPARE TOTALS.")
    yield "SAY_GLASS", dialogue("FOUND", "A BRASS TELESCOPE!")
    yield "SAY_RIDGE", reply("HOLLY", "TRY THE RIDGE BY", "THE OLD PINE.")
    yield "SAY_FOCUS", dialogue("READY", "ALL THREE IN FOCUS!")
    yield "SAY_CAVE", reply("HOLLY", "A CAVE BELOW", "THE WHITE LEDGE!")
    yield "DIALS", dials()
    for exact in range(3):
        for misplaced in range(4):
            yield f"TRY_{exact}_{misplaced}", guess(exact, misplaced)
    for zoom in range(1, 4):
        yield f"ZOOM_{zoom}", sights(zoom, False)
    yield "FOCUS", sights(2, True)
    yield "BRANCHES", notice("BRANCHES BLOCK IT.")
    for tag, text in (("STONES", "UNCOVER THE SHAFT"), ("NOTHING", "NOTHING TO UNDO"),
                      ("UNDONE", "PUSH UNDONE"), ("BLOCKED", "ROCK IN THE WAY"),
                      ("WALL", "AGAINST THE WALL"), ("HOLD", "HOLD SELECT TO RESET"),
                      ("RESET", "STARTING OVER")):
        yield tag, stones(text)
    yield "SHAFT", notice("SHAFT OPEN")


def chapter_card(track):
    """Title on the room map, controls on the window. Share one tile budget."""
    image = Image.new("L", (160, 48))
    d = ImageDraw.Draw(image)
    accent, rule = 2, 1
    ink(d, f"TRACK 0{track}", 5, 8, accent)
    for x in (54, 58):
        d.line((x, 14, x+3, 8), fill=accent, width=2)
    ink(d, TITLES[track-1], 66, 8)
    # Keep each line in one tile row and hold the right column for transport.
    run = (("> RUN", "< SLOW"), ("A TAP/HOLD JUMP",))
    controls = (
            (("> PUSH", "< BRAKE"), ("A JUMP", "B DUCK")),
            (("<> WALK",), ("^ ENTER", "v DROP")),
            (("<> MOVE", "v DUCK"), ("A JUMP", "B FIRE")),
            run,
            (("<> WALK",), ("^ TALK OR USE",)),
            run)
    for y, action in zip((25, 40), controls[track-1], strict=True):
        for x, part in zip((3, 53), action):
            key, label = part.split(" ", 1)
            if key in ("A", "B"):
                long_key(d, x, y, key)
            elif key in ("^", "v"):
                d.rectangle((x+3, y+1, x+5, y+5), fill=3)
                for j in range(4):
                    yy = y+j if key == "^" else y+6-j
                    d.line((x+4-j, yy, x+4+j, yy), fill=3)
            elif key == "<>":
                pad(d, x, y, "x")
            else:
                arrow(d, x, y, "left" if key == "<" else "right")
            if ink(d, label, x+12, y) >= 105:
                raise ValueError(f"Control overlaps transport on track {track}")
    d.line((105, 25, 105, 46), fill=rule)
    long_key(d, 110, 25, "A")
    ink(d, "PLAY", 121, 25, accent)
    long_key(d, 110, 40, "B")
    ink(d, "BACK", 121, 40)
    return image


def build_intros():
    code = []
    for track in range(1, 7):
        image = chapter_card(track)
        patterns, ids = pack("Intro " + str(track), image)
        width = (image.crop((0, 0, 160, 24)).getbbox()[2] + 13) // 8
        assert width <= 17  # TITLE_W in field_text.c, up to 51 of 60 map writes.
        title = b"".join(ids[i:i+width] for i in (0, 20, 40))
        code.append("static " + array("intro_" + str(track),
                                      bytes([len(patterns)//16, width]) + title + ids[60:] + patterns))
    code.append("static const uint8_t * const intros[]={intro_1,intro_2,intro_3,intro_4,intro_5,intro_6};\n")
    (GEN/"chapter_cards.inc").write_text("".join(code))


def build_cards():
    build_intros()
    # Each region has a separate 16-byte aligned pattern atlas. IDs stay
    # global across decks so room geometry only carries one byte per door.
    names, records, bounds = [], [], []
    for bank, group, panels in ((27, "field", cards()), (95, "hint", hint_cards()),
                                (127, "board", board_cards())):
        atlas, deck = {}, []
        bounds.append(f"FIRST_{group.upper()}={len(names)}")
        for name, image in panels:
            tiles, ids = pack(name, image)
            names.append("STRIP_" + name)
            records.append(len(deck))
            deck.append(len(tiles)//16)
            deck.extend(ids)
            for i in range(0, len(tiles), 16):
                offset = 16 * atlas.setdefault(tiles[i:i+16], len(atlas))
                deck.extend((offset & 255, offset >> 8))
        size = len(atlas)*16 + len(deck)
        print(f"{group}: {len(atlas)} patterns, {size} bytes")
        assert size <= 16384
        file(bank, group+"_plates", array(group+"_patterns", b"".join(atlas)) + array(group+"_plates", deck))
    assert len(names) == len(set(names)) <= 256
    (GEN/"field_card_ids.h").write_text("#pragma once\nenum { " + ", ".join(names+bounds) + " };\n")
    (GEN/"field_cards.inc").write_text("static " + array("strips", records, "uint16_t"))


if __name__ == "__main__":
    build_cards()

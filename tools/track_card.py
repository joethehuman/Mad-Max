"""Typeset the Aseprite sleeve and J-card at 1:1. No palette approximation.

A page family fits in two 256-tile CGB pattern banks. Each variation of a
line is a pair of DMA-aligned map rows, reused for all matching states.
"""
from functools import lru_cache

from PIL import Image, ImageDraw
import numpy as np

from lettering import lettering, centered
from palette import BUILD, GEN, file, array, rgb555, tilebytes

TITLES = ("MAD MAX", "MAX'S MIND", "PIGGY BACK", "FIRST RUN", "VECNA'S MIND", "FINAL RUN")
SIDES = ("SIDE A", "SIDE B")
INK, NIGHT, SLATE, TEAL, AQUA, PAPER, SAND, RUST, ORANGE, GOLD, GREY = range(11)
COLORS = [tuple(bytes.fromhex(c)) for c in
          "202838 303848 485868 407078 80b8b0 f8e0b0 d8b888 985048 e88058 f8b868 706860".split()]
SHELL = [(INK, RUST, SAND, PAPER), (INK, SLATE, TEAL, AQUA),
         (INK, SLATE, TEAL, PAPER), (INK, NIGHT, SLATE, TEAL),
         (INK, SAND, TEAL, PAPER), (INK, NIGHT, SAND, PAPER),
         (TEAL, RUST, ORANGE, GOLD), (INK, NIGHT, TEAL, AQUA)]
STOCK = [(INK, RUST, SAND, PAPER), (PAPER, SAND, RUST, INK),
         (GREY, RUST, SAND, PAPER), (INK, TEAL, AQUA, PAPER),
         (TEAL, RUST, SAND, PAPER), (INK, ORANGE, GOLD, PAPER),
         (INK, TEAL, SAND, PAPER), (INK, GREY, AQUA, PAPER)]


def master(name):
    rgb = Image.open(BUILD / (name + ".png")).convert("RGB")
    im = Image.new("L", rgb.size)
    pixels = rgb.get_flattened_data() if hasattr(rgb, "get_flattened_data") else rgb.getdata()
    im.putdata([COLORS.index(pixel) for pixel in pixels])
    return im


class Atlas:
    def __init__(self, unit, bank, swatches):
        self.unit, self.bank, self.swatches = unit, bank, swatches
        self.tiles, self.lines, self.strips = {}, {}, {}
        self.lookups = []
        for palette in swatches:
            self.lookups.append(bytes(palette.index(i) if i in palette else 255 for i in range(256)))

    @lru_cache(None)
    def pattern(self, pixels):
        # Palette reassignment permits the same glyphs to serve in dark ink,
        # reversed out, and on still-locked tracks. Prefer a resident pattern.
        best = None
        for slot, lookup in enumerate(self.lookups):
            shades = pixels.translate(lookup)
            if 255 in shades:
                continue
            cell = np.frombuffer(shades, np.uint8).reshape(8, 8)
            for flags, display in ((0, cell), (32, cell[:, ::-1]), (64, cell[::-1]), (96, cell[::-1, ::-1])):
                key = tilebytes(display)
                if key in self.tiles:
                    return self.tiles[key], slot | flags
                if best is None:
                    best = key, slot
        if best is None:
            raise ValueError(f"no four-ink palette for {sorted(set(pixels))}")
        key, slot = best
        return self.tiles.setdefault(key, len(self.tiles)), slot

    def add(self, name, im):
        assert im.width == 160 and im.height % 8 == 0
        out = self.strips.setdefault(name, [])
        pixels = np.asarray(im)
        for y in range(0, im.height, 8):
            row = []
            for x in range(0, 160, 8):
                try:
                    tile, attr = self.pattern(pixels[y:y+8, x:x+8].tobytes())
                except ValueError as error:
                    raise ValueError(f"{name} at {x},{y}: {error}") from error
                row.append(((tile & 255) ^ 128, attr | (8 if tile >= 256 else 0)))
            for half in zip(*row):
                out.append(self.lines.setdefault(half, len(self.lines)))

    def save(self):
        data = bytearray(b"".join(self.tiles))
        for line in self.lines:
            data.extend(bytes(line).ljust(32, b"\0"))
        size = len(self.tiles), len(self.lines), len(data)
        print(f"{self.unit} patterns, rows, bytes: {size}")
        assert size[0] <= 512 and size[1] < 255 and size[2] <= 0x4000, size
        file(self.bank, self.unit, array(self.unit, data))
        text = f"extern const uint8_t {self.unit}[];\n"
        text += "static " + array(self.unit + "_inks", [rgb555(COLORS[i]) for p in self.swatches for i in p], "uint16_t")
        text += f"static const Sleeve {self.unit}_art={{{self.bank},{len(self.tiles)},{self.unit},{self.unit}_inks}};\n"
        for name, rows in self.strips.items():
            text += "static " + array(name, rows)
        return text


def play(d, x, y, color):
    for i, r in enumerate([3, 3, 2, 2, 1, 0]):
        d.line((x+i, y-r, x+i, y+r), fill=color)


def lock(d, x, y, color, bg):
    d.arc((x+1, y, x+5, y+5), 180, 360, fill=color)
    d.rectangle((x, y+3, x+6, y+7), fill=color)
    d.line((x+3, y+4, x+3, y+5), fill=bg)


def key(d, x, y, letter, color, bg):
    d.rounded_rectangle((x, y, x+10, y+10), 4, fill=color)
    lettering(d, letter, x+3, y+2, bg)


def cassette(d, x, y, body, window, stripe):
    d.rounded_rectangle((x, y, x+19, y+11), 1, fill=body)
    d.rectangle((x+2, y+2, x+17, y+7), fill=window)
    d.line((x+2, y+7, x+17, y+7), fill=stripe)
    for center in (x+5, x+14):
        d.rounded_rectangle((center-1, y+3, center+1, y+5), 1, fill=body)
    d.line((x+8, y+4, x+11, y+4), fill=body)
    d.line((x+5, y+10, x+14, y+10), fill=window)


def title():
    atlas = Atlas("title0", 24, SHELL)
    base, reel = master("title"), master("reels")
    atlas.add("shell_top", base.crop((0, 0, 160, 40)))
    for phase in range(6):
        glass = base.crop((0, 40, 160, 64))
        for x in (40, 104):
            glass.paste(reel.crop((phase*16, 0, phase*16+16, 16)), (x, 5))
        atlas.add("transport", glass)
    atlas.add("shell_base", base.crop((0, 64, 160, 96)))
    for i, label in enumerate(("NEW GAME", "CONTINUE", "TRACK LIST", "CONTINUE")):
        for focus in (False, True):
            im = Image.new("L", (160, 16), INK)
            d = ImageDraw.Draw(im)
            enabled = i != 3
            bg = (PAPER if enabled else TEAL) if focus else INK
            ink = (INK if focus else PAPER) if enabled else (PAPER if focus else AQUA)
            if focus:
                d.rounded_rectangle((26, 1, 133, 13), 3, fill=bg)
                if enabled:
                    play(d, 34, 7, RUST)
                    key(d, 117, 2, "A", INK, PAPER)
            if not enabled:
                lock(d, 33, 3, ink, bg)
            centered(d, label, 4, ink)
            atlas.add("main_items", im)
    return atlas.save()


@lru_cache(None)
def stock():
    return master("liner")


def strip(y, h):
    im = stock().crop((0, y, 160, y+h))
    return im, ImageDraw.Draw(im)


def heading(atlas, group, text, count=None, right=None):
    im, d = strip(0, 24)
    cassette(d, 12, 6, INK, PAPER, RUST)
    lettering(d, text, 40, 8, INK)
    if count is not None:
        lettering(d, f"{count:02d}/06", 115, 8, INK)
        for n in range(6):
            d.rectangle((114+n*5, 16, 117+n*5, 17), fill=TEAL if count > n else SAND)
    elif right:
        lettering(d, right, 101, 8, RUST)
    else:
        for x, color in ((125, SAND), (132, RUST), (139, INK)):
            d.polygon(((x, 15), (x+3, 9), (x+7, 9), (x+4, 15)), fill=color)
    atlas.add(group, im)


def modes(atlas, prefix):
    im, d = strip(96, 16)
    centered(d, "DIFFICULTY", 6, INK)
    for x in (17, 116):
        d.line((x, 9, x+26, 9), fill=SAND)
    atlas.add(prefix+"_label", im)
    for count in ("0", "4", "1"):
        im, d = strip(96, 16)
        lettering(d, "RUN CHECKPOINTS", 32, 6, INK)
        lettering(d, count, 122, 6, RUST)
        atlas.add(prefix+"_label", im)
    for focus in (False, True):
        for mode in ("HARD", "EASY", "MEDIUM"):
            im, d = strip(112, 16)
            if focus:
                d.rounded_rectangle((10, 0, 149, 12), 2, fill=INK)
            ink, bg = (PAPER, INK) if focus else (INK, PAPER)
            for x, name in ((15, "EASY"), (57, "MEDIUM"), (112, "HARD")):
                d.rectangle((x, 3, x+6, 9), outline=ink)
                if mode == name:
                    d.rectangle((x, 3, x+6, 9), fill=ink)
                    for dx, dy in enumerate((3, 4, 3, 2, 1), 1):
                        d.line((x+dx, 3+dy, x+dx, 4+dy), fill=bg)
                lettering(d, name, x+9, 3, ink)
            atlas.add(prefix+"_modes", im)


def actions(atlas, group, labels):
    for label in labels:
        im, d = strip(128, 16)
        key(d, 113, 2, "B", AQUA, INK)
        lettering(d, "BACK", 128, 4, PAPER)
        if label == "CHANGE":
            for x, facing in ((11, -1), (20, 1)):
                for i in range(4):
                    middle = x + (i if facing == 1 else 3-i)
                    d.line((middle, 4+i, middle, 10-i), fill=AQUA)
            lettering(d, label, 28, 4, PAPER)
        elif label in ("EMPTY", "LOCKED"):
            lock(d, 13, 3, AQUA, INK)
            lettering(d, label, 26, 4, AQUA)
        else:
            key(d, 11, 2, "A", AQUA, INK)
            lettering(d, label, 26, 4, PAPER)
        atlas.add(group, im)


def tapes():
    atlas = Atlas("liner0", 25, STOCK)
    for text in ("NEW GAME", "CHOOSE A SIDE", "ERASE SIDE"):
        heading(atlas, "tape_header", text)
    for slot, side in enumerate(SIDES):
        for focus in (False, True):
            for count in range(-1, 7):
                im, d = strip(24+32*slot, 32)
                ink, bg = (PAPER, INK) if focus else (INK, PAPER)
                if focus:
                    d.rounded_rectangle((10, 1, 149, 29), 3, fill=bg)
                    play(d, 13, 15, AQUA)
                cassette(d, 22, 10, ink, bg, AQUA if focus else TEAL)
                lettering(d, side, 49, 6, ink)
                if count < 0:
                    lettering(d, "EMPTY", 49, 17, AQUA if focus else GREY)
                else:
                    for n in range(6):
                        color = (AQUA if focus else TEAL) if n < count else (TEAL if focus else SAND)
                        d.rectangle((105+6*n, 8, 108+6*n, 10), fill=color)
                    summary = "06   COMPLETE" if count == 6 else f"{count+1:02d}  {TITLES[count]}"
                    lettering(d, summary, 49, 17, ink)
                atlas.add("tape_slot", im)
    atlas.add("tape_gap", strip(88, 8)[0])
    modes(atlas, "tape")
    im, d = strip(96, 32)
    centered(d, "SELECT A SIDE TO SEE", 5, INK)
    centered(d, "ITS TRACK LIST.", 16, INK)
    atlas.add("tape_list", im)
    for side in SIDES:
        im, d = strip(24, 40)
        centered(d, f"ERASE {side}?", 7, RUST)
        centered(d, "PROGRESS WILL BE LOST.", 21, INK)
        atlas.add("erase_message", im)
    for selected in range(2):
        im, d = strip(64, 64)
        d.rectangle((10, 30, 149, 38), fill=PAPER)
        for i, label in enumerate(("KEEP SAVE", "ERASE SIDE")):
            y = 4 + 23*i
            if selected == i:
                d.rounded_rectangle((24, y, 135, y+16), 3, fill=RUST if i else INK)
                play(d, 31, y+8, PAPER)
            centered(d, label, y+5, PAPER if selected == i else INK)
        atlas.add("erase_choices", im)
    actions(atlas, "tape_actions", ("START", "MANAGE", "OPEN", "EMPTY", "CONFIRM", "CHANGE"))
    return atlas.save()


def tracks():
    atlas = Atlas("tracks0", 26, STOCK)
    heading(atlas, "index_header", "TRACK LIST", 0)
    heading(atlas, "index_header", "TEST MODE", right="NO SAVES")
    for side in SIDES:
        for count in range(7):
            heading(atlas, "index_header", side, count)
    # Two 12-pixel rows share one tile row. Only five combinations of
    # lock/available/completed can occur under sequential unlocking.
    for pair in range(3):
        for states in ("LL", "OL", "CO", "CC", "OO"):
            for focus in (-1, 0, 1):
                im, d = strip(24+24*pair, 24)
                for k, state in enumerate(states):
                    index, y = pair*2+k, k*12
                    fg = GREY if state == "L" else INK
                    bg = PAPER
                    if focus == k:
                        d.rounded_rectangle((10, y, 149, y+10), 2, fill=INK)
                        fg, bg = PAPER, INK
                    lettering(d, f"{index+1:02d}", 17, y+2, fg)
                    lettering(d, TITLES[index], 40, y+2, fg)
                    if state == "L":
                        lock(d, 137, y+1, fg, bg)
                    elif state == "C":
                        for dx, dy in enumerate((4, 5, 6, 5, 4, 3, 2, 1)):
                            d.line((136+dx, y+1+dy, 136+dx, y+2+dy), fill=fg)
                    elif focus == k:
                        play(d, 137, y+5, AQUA)
                atlas.add("index_pairs", im)
    modes(atlas, "index")
    actions(atlas, "index_actions", ("NEW GAME", "PLAY", "REPLAY", "LOCKED", "TEST", "CHANGE"))
    return atlas.save()


def build_card():
    (GEN / "track_card.inc").write_text(title() + tapes() + tracks())


if __name__ == "__main__":
    build_card()

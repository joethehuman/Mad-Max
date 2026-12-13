"""Native pixel tools for authoring the house and school masters.

The pens are shared across tile palettes. A palette break must coincide with
a material edge. No cell is reduced, blurred or colour-matched at build time.
"""

from pathlib import Path
import sys

from PIL import Image, ImageDraw

ART = Path(__file__).resolve().parent
sys.path.insert(0, str(ART.parent / 'tools'))
from gameplay_inks import swatches


class Plate:
    def __init__(self, size, colors):
        self.size = size
        self.colors = colors
        self.layers = {}
        self.layer('Architecture')

    def layer(self, name):
        if name not in self.layers:
            self.layers[name] = Image.new('L', self.size, 255)
        self.im = self.layers[name]
        self.draw = ImageDraw.Draw(self.im)

    def box(self, x, y, r, b, c, edge=None):
        self.draw.rectangle((x, y, r, b), c, edge)

    def frame(self, x, y, r, b, c):
        self.draw.rectangle((x, y, r, b), outline=c)

    def oval(self, x, y, r, b, c, edge=None):
        self.draw.ellipse((x, y, r, b), c, edge)

    def line(self, c, *xy, width=1):
        self.draw.line(xy, c, width, joint='curve')

    def poly(self, c, *xy, edge=None):
        self.draw.polygon(xy, c, edge)

    def dot(self, x, y, c):
        self.draw.point((x, y), c)

    def stamp(self, x, y, pens, rows):
        for v, row in enumerate(rows):
            for u, p in enumerate(row):
                if p != '.':
                    self.dot(x + u, y + v, pens[int(p)])

    def shade(self, rect, *pairs):
        """Hand-place the shadow/light change along a material boundary."""
        ramp = list(range(256))
        for src, dst in pairs:
            ramp[src] = dst
        x, y, r, b = rect
        self.im.paste(self.im.crop((x, y, r + 1, b + 1)).point(ramp), (x, y))

    def render(self, layer):
        im = layer.convert('P')
        im.putpalette(b''.join(bytes(c) for c in self.colors).ljust(768, b'\0'))
        im.info['transparency'] = 255
        return im.convert('RGBA')

    def composite(self):
        im = Image.new('RGBA', self.size)
        for layer in self.layers.values():
            im.alpha_composite(self.render(layer))
        return im


def pens(key):
    return list(dict.fromkeys(c for row in swatches(key) for c in row))


def save_layers(path, scenes):
    """Write matching layers across frames, including empty cels."""
    from piggy.paint import save

    names = list(dict.fromkeys(k for scene in scenes for k in scene.layers))
    names.sort(key=lambda name: name == "Thresholds")
    size = scenes[0].size
    empty = Image.new('RGBA', size)
    save(
        path,
        [
            (name, [s.render(s.layers[name]) if name in s.layers else empty for s in scenes])
            for name in names
        ],
        size,
    )

#!/usr/bin/env python3
"""Batch export the project's normal-blend RGBA Aseprite masters without a window server."""
import argparse
import json
import struct
import zlib
from pathlib import Path

from PIL import Image


def layered_frames(path, *, data=None):
    if data is None:
        data = path.read_bytes()
    size, magic, count, width, height, depth = struct.unpack_from('<I5H', data)
    if magic != 0xa5e0 or depth != 32 or size != len(data):
        raise ValueError(f'{path} requires the Aseprite application')
    layers = []
    offset = 128
    for _ in range(count):
        size, magic, chunks, duration = struct.unpack_from('<I3H', data, offset)
        if magic != 0xf1fa:
            raise ValueError(f'Invalid frame in {path}')
        pos, offset = offset+16, offset+size
        cels = []
        for _ in range(chunks):
            length, kind = struct.unpack_from('<IH', data, pos)
            payload = data[pos+6:pos+length]
            pos += length
            if kind == 0x2004:
                flags, layer_type = struct.unpack_from('<HH', payload)
                blend, opacity = struct.unpack_from('<HB', payload, 10)
                if layer_type or blend:
                    raise ValueError(f'Use Aseprite to export groups or blend modes in {path}')
                name_length = struct.unpack_from('<H', payload, 16)[0]
                name = payload[18:18+name_length].decode('utf-8')
                layers.append((flags & 1, opacity, name))
            elif kind == 0x2005:
                layer, x, y, opacity, cel_type, z = struct.unpack_from('<HhhBHh', payload)
                visible, layer_opacity, name = layers[layer]
                if not visible:
                    continue
                if cel_type != 2 or z or min(layer_opacity, opacity) != 255:
                    raise ValueError(f'Use Aseprite to export linked, reordered or translucent cels in {path}')
                dims = struct.unpack_from('<HH', payload, 16)
                cel = Image.frombytes('RGBA', dims, zlib.decompress(payload[20:]))
                cels.append((layer, name, x, y, cel))
        yield (width, height), duration, [(name, x, y, cel)
                                            for _, name, x, y, cel in sorted(cels)]


def frames(path, *, data=None, exclude=None):
    excluded = (exclude,) if isinstance(exclude, str) else (exclude or ())
    for size, duration, cels in layered_frames(path, data=data):
        canvas = Image.new('RGBA', size)
        for name, x, y, cel in cels:
            if name not in excluded:
                canvas.alpha_composite(cel, (x, y))
        yield canvas, duration


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-b', action='store_true')
    parser.add_argument('source', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--save-as', type=Path)
    mode.add_argument('--sheet', type=Path)
    parser.add_argument('--sheet-columns', type=int, default=1)
    parser.add_argument('--data', type=Path)
    parser.add_argument('--format', choices=['json-array'])
    args = parser.parse_args()
    cels = list(frames(args.source))
    if args.save_as:
        if len(cels) != 1:
            parser.error('animated masters require --sheet')
        cels[0][0].save(args.save_as)
        return
    cols = args.sheet_columns
    if cols < 1 or not args.data:
        parser.error('sheet exports need positive --sheet-columns and --data')
    w, h = cels[0][0].size
    sheet = Image.new('RGBA', (w * cols, h * ((len(cels)+cols-1)//cols)))
    entries = []
    for i, (cel, duration) in enumerate(cels):
        x, y = i % cols * w, i // cols * h
        sheet.paste(cel, (x, y))
        entries.append(dict(frame=dict(x=x,y=y,w=w,h=h), duration=duration))
    sheet.save(args.sheet)
    args.data.write_text(json.dumps(dict(frames=entries)))


if __name__ == '__main__':
    main()

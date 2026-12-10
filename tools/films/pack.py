"""Embed 160×144 illustrated films in unused MBC5 banks after the GBDK link."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageSequence

from encode import PALETTES_OFFSET, PALETTES_SIZE, pack_frame

BANK_SIZE = 16384
NAMES = [f"chapter-{i:02d}" for i in range(1, 7)] + ["school-arrival"]
ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build/films"
SDK = Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin"


def caption_cels(name):
    directory = ROOT / "art/films"
    if name in ("chapter-02", "chapter-05"):
        folder = "02-dance-floor" if name == "chapter-02" else "05-tape"
        rows = json.loads((directory / folder / "timings.json").read_text())["frames"]
        return {i: row["caption"] for i, row in enumerate(rows) if row["caption"]}
    if name in ("chapter-03", "school-arrival"):
        folder = "release" if name == "chapter-03" else "arrival"
        timeline = json.loads((directory / "03-school" / folder / "timeline.json").read_text())
        return {i: text for a, b, text in timeline["captions_inclusive"] for i in range(a, b+1)}
    return {}


def mark_dialogue(image, name):
    # Place the native button in the free bottom-right margin of the caption.
    color=image.getpixel((80,140))
    if name=="chapter-02":
        left,top=143,127
    else:
        # The source caption has a flat lower border at y=140.
        left=80
        while left<150 and image.getpixel((left,140))==color:left+=1
        top=131
        image.paste(color,(left,129,min(160,left+10),141))
    rows = (0x3c,0x7e,0xe7,0xdb,0xc3,0xdb,0x5a,0x3c)
    for y, row in enumerate(rows):
        for x in range(8):
            image.putpixel((left+x,top+y), (252,229,186) if row & (128>>x) else color)


def compile_film(name):
    source = ROOT / "art/films" / f"{name}.gif"
    if not source.is_file():
        raise FileNotFoundError(f"Required story film is missing: {source}")
    converter = SDK / "png2hicolorgb"
    source_bytes = source.read_bytes()
    digest = sha256(source_bytes + b"native-hicolor-type3-L2-R2-nodedupe-v1"
                    + Path(__file__).with_name("encode.py").read_bytes() + converter.read_bytes()).hexdigest()
    captions=caption_cels(name)
    if captions:
        digest=sha256((digest+repr(captions)+"button-v2").encode()).hexdigest()
    target = BUILD / f"{name}-{digest[:16]}.npz"
    if not target.exists():
        with TemporaryDirectory(dir=BUILD) as tmp:
            work = Path(tmp)
            times = []
            prefixes = []
            with Image.open(BytesIO(source_bytes)) as image:
                for index, cel in enumerate(ImageSequence.Iterator(image)):
                    if cel.size != (160, 144) or cel.info.get("duration", 0) <= 0:
                        raise ValueError(f"Invalid cel {index} in {source}")
                    prefix = work / str(index)
                    picture=cel.convert("RGB")
                    if index in captions: mark_dialogue(picture,name)
                    picture.save(prefix.with_suffix(".png"))
                    times.append(cel.info["duration"])
                    prefixes.append(prefix)
            period = 70224 * 1000
            endpoints = (np.cumsum(times, dtype=np.int64) * 4194304 + period // 2) // period
            ticks = np.diff(endpoints, prepend=0)
            if min(ticks) < 4 or max(ticks) > 255:
                raise ValueError(f"{name}: every exposure must last 4..255 LCD refreshes")

            def convert(prefix):
                subprocess.run([converter, prefix.name + ".png", "--type=3", "-L=2", "-R=2",
                                "--nodedupe", "-vE"], check=True, cwd=work, stdout=subprocess.DEVNULL)
                payload, pixels = pack_frame(prefix)
                if len(payload) != 11040:
                    raise ValueError(f"{name}: unexpected native cel length {len(payload)}")
                return np.frombuffer(payload, np.uint8), pixels

            with ThreadPoolExecutor(max_workers=min(4, len(prefixes))) as pool:
                payloads, frames = zip(*pool.map(convert, prefixes))
            staging = work / "film.npz"
            np.savez_compressed(staging, payloads=payloads, frames=frames, ticks=ticks.astype(np.uint8))
            staging.replace(target)
    with np.load(target) as data:
        frames = list(data["frames"])
        ticks = list(map(int, data["ticks"]))
        payloads = list(map(bytes, data["payloads"]))
    fades = [0] * len(ticks)
    if name == "chapter-06":
        # The original reunion fades its final drawing and its native score through
        # 22 levels. Fade all raster palettes in linear RGB555 component space.
        source = payloads[-1]
        words = np.frombuffer(source, "<u2", PALETTES_SIZE // 2, PALETTES_OFFSET)
        final_pixels = frames[-1].astype(np.uint16) >> 3
        for step in range(1, 23):
            level = 22 - step
            dim = np.zeros_like(words)
            for shift in (0, 5, 10):
                dim |= (((words >> shift & 31) * level // 22) << shift).astype(dim.dtype)
            payloads.append(source[:PALETTES_OFFSET] + dim.tobytes())
            pixels = final_pixels * level // 22
            frames.append(((pixels << 3) | (pixels >> 2)).astype(np.uint8))
            ticks.append(6)
            fades.append(step)
    reference = BUILD / f"{name}-reference.npz"
    np.savez_compressed(reference, ticks=np.array(ticks, np.uint8), frames=frames)
    return payloads, ticks, fades


def main():
    rom_path = Path(sys.argv[1])
    rom = bytearray(rom_path.read_bytes())
    symbols = {name: int(value, 16) for name, value in re.findall(
        r"^DEF (\S+) 0x([\da-fA-F]+)$", rom_path.with_suffix(".noi").read_text(), re.M)}
    catalog = symbols["_story_catalog"]
    lengths = symbols["_story_lengths"]
    if max(catalog, lengths) + len(NAMES) * 2 > BANK_SIZE:
        raise ValueError("Film index must be in the fixed ROM bank")
    used = {int(name[8:]) for name, size in symbols.items() if re.fullmatch(r"l__CODE_\d+", name) and size}
    available = iter(n for n in range(1, 512) if n not in used)
    BUILD.mkdir(exist_ok=True)
    assigned = []
    for index, name in enumerate(NAMES):
        payloads, ticks, fades = compile_film(name)
        banks = []
        for _ in payloads:
            bank = next(available, None)
            if bank is None:
                raise ValueError("Films exceed MBC5's 8 MiB address space")
            banks.append(bank)
        if banks[-1] >= len(rom) // BANK_SIZE:
            rom.extend(b"\xff" * (512 * BANK_SIZE - len(rom)))
        captions=caption_cels(name)
        for i, (bank, payload) in enumerate(zip(banks, payloads)):
            base = bank * BANK_SIZE
            if len(set(rom[base:base + BANK_SIZE])) != 1:
                raise ValueError(f"Refusing to overwrite nonblank ROM bank {bank}")
            successor = banks[i + 1] if i + 1 < len(banks) else 0
            caption_state=0
            if i in captions:
                caption_state=1 if captions.get(i+1)==captions[i] else 2
            block = payload + bytes([ticks[i]]) + successor.to_bytes(2, "little") + bytes([fades[i],caption_state])
            rom[base:base + len(block)] = block
        rom[catalog + index * 2:catalog + index * 2 + 2] = banks[0].to_bytes(2, "little")
        rom[lengths + index * 2:lengths + index * 2 + 2] = sum(ticks).to_bytes(2, "little")
        assigned.append(f"{name}: {len(banks)} cels/{sum(ticks)} refreshes")
    rom[0x148] = (len(rom) // BANK_SIZE).bit_length() - 2
    rom[0x14d] = (-sum(rom[0x134:0x14d]) - 25) & 255
    rom[0x14e:0x150] = ((sum(rom[:0x14e]) + sum(rom[0x150:])) & 65535).to_bytes(2, "big")
    rom_path.write_bytes(rom)
    print("Native films — " + ", ".join(assigned))


if __name__ == "__main__":
    main()

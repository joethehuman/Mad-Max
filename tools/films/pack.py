"""Embed 160×144 illustrated films in unused MBC5 banks after the GBDK link."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import inspect
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageSequence

from layout import embed
from portrait import fit_portrait
from encode import PALETTES_OFFSET, PALETTES_SIZE, pack_frame

BANK_SIZE = 16384
NAMES = [f"chapter-{i:02d}" for i in range(1, 7)] + ["school-arrival"]
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from lettering import lettering

BUILD = ROOT / "build/films"
SDK = Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin"


def native_plan(name, folder):
    plan = json.loads((folder / "native.json").read_text())
    indices, ticks = plan["frames"], plan["ticks"]
    if (not indices or len(indices) != len(ticks) or indices != sorted(set(indices))
            or any(type(i) is not int or i < 0 for i in indices)
            or any(type(t) is not int or not 4 <= t <= 255 for t in ticks)):
        raise ValueError(f"{name}: expected increasing cel indices with matching 4..255-field exposures")
    ranges, words = plan.get("captions", []), plan.get("caption_text", [])
    expected = {"school-arrival": 2, "chapter-02": 1, "chapter-03": 1, "chapter-05": 2}.get(name, 0)
    if len(ranges) != expected or len(words) != expected:
        raise ValueError(f"{name}: expected {expected} authored dialogue ranges with text")
    captions = {}
    states = [0] * len(indices)
    for (start, stop), text in zip(ranges, words):
        if not 0 <= start <= stop < len(indices) or not isinstance(text, str) or not text.strip():
            raise ValueError(f"{name}: invalid caption {start}..{stop}")
        for index in range(start, stop + 1):
            if index in captions:
                raise ValueError(f"{name}: overlapping caption ranges")
            captions[index] = text
            states[index] = 1 if index < stop else 2
    return indices, ticks, captions, states


def draw_dialogue(image, text):
    ink, paper = (252, 229, 186), (26, 24, 34)
    draw = ImageDraw.Draw(image)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    lines = text.upper().splitlines()
    widths = [lettering(probe, line, 0, 0, 1) - 1 for line in lines]
    if len(lines) > 2 or max(widths) > 137:
        raise ValueError(f"Native dialogue exceeds screen width: {text}")
    width = max(widths) + 18
    left, bottom = (160 - width) // 2, 141
    top = bottom - 11 - (len(lines) - 1) * 9
    draw.rectangle((left, top, left + width - 1, bottom), fill=paper)
    for i, line in enumerate(lines):
        lettering(draw, line, left + 3, top + 2 + i * 9, ink)
    button = (0x3c, 0x7e, 0xe7, 0xdb, 0xc3, 0xdb, 0x5a, 0x3c)
    for y, row in enumerate(button):
        for x in range(8):
            if row & (0x80 >> x):
                draw.point((left + width - 10 + x, bottom - 9 + y), fill=ink)


def selected_images(source, atlas, indices, captions):
    grid = Image.open(BytesIO(atlas)).convert("RGB") if atlas else None
    selected = {source_index: index for index, source_index in enumerate(indices)}
    with Image.open(BytesIO(source)) as master:
        if master.size != (160, 144) or indices[-1] >= master.n_frames:
            raise ValueError("Native masters must be 160x144 and include all selected frames")
        if grid and grid.size != (8 * 160, ((master.n_frames + 7) // 8) * 144):
            raise ValueError("Expected an eight-column full-color atlas for the complete master")
        for source_index, cel in enumerate(ImageSequence.Iterator(master)):
            if source_index not in selected:
                continue
            index = selected[source_index]
            if grid:
                x, y = (source_index % 8) * 160, (source_index // 8) * 144
                picture = grid.crop((x, y, x + 160, y + 144))
            else:
                picture = cel.convert("RGB")
            if index in captions:
                draw_dialogue(picture, captions[index])
            yield picture


def compile_film(name):
    folder = ROOT / "art/films/v3" / name
    source = folder / "motion.gif"
    indices, ticks, captions, states = native_plan(name, folder)
    converter = SDK / "png2hicolorgb"
    source_bytes = source.read_bytes()
    atlas = folder / "rgb.png"
    atlas_bytes = atlas.read_bytes() if atlas.is_file() else b""
    eyes = json.loads((folder / "native.json").read_text()).get("eyes_xy")
    if eyes is not None and len(eyes) != len(indices):
        raise ValueError(f"{name}: expected eye landmarks for every selected exposure")
    portrait_dependency = b""
    if eyes is not None:
        portrait_dependency = (Path(__file__).with_name("portrait.py").read_bytes()
                               + Path(__file__).with_name("stable.py").read_bytes())
    digest = sha256(source_bytes + atlas_bytes + portrait_dependency + (folder / "native.json").read_bytes()
                    + b"v3-fullcolor-atlas-v1" + inspect.getsource(draw_dialogue).encode()
                    + Path(__file__).with_name("encode.py").read_bytes()
                    + (ROOT / "tools/lettering.py").read_bytes() + converter.read_bytes()).hexdigest()
    target = BUILD / f"{name}-{digest[:16]}.npz"
    if not target.exists():
        with TemporaryDirectory(dir=BUILD) as tmp:
            work = Path(tmp)
            prefixes = []
            for index, picture in enumerate(selected_images(source_bytes, atlas_bytes, indices, captions)):
                prefix = work / str(index)
                picture.save(prefix.with_suffix(".png"))
                prefixes.append(prefix)

            def convert(prefix):
                subprocess.run([converter, prefix.name + ".png", "--type=3", "-L=2", "-R=2",
                                "--nodedupe", "-vE"], check=True, cwd=work, stdout=subprocess.DEVNULL)
                payload, pixels = pack_frame(prefix)
                if eyes is not None and eyes[int(prefix.name)] is not None:
                    with Image.open(prefix.with_suffix(".png")) as source_image:
                        payload, pixels = fit_portrait(payload, np.asarray(source_image.convert("RGB")),
                                                       eyes[int(prefix.name)])
                if len(payload) != 11040:
                    raise ValueError(f"{name}: unexpected native cel length {len(payload)}")
                return np.frombuffer(payload, np.uint8), pixels

            with ThreadPoolExecutor(max_workers=min(4, len(prefixes))) as pool:
                payloads, frames = zip(*pool.map(convert, prefixes))
            staging = work / "film.npz"
            np.savez_compressed(staging, payloads=payloads, frames=frames, ticks=np.asarray(ticks, np.uint8))
            staging.replace(target)
    with np.load(target) as data:
        frames = list(data["frames"])
        ticks = list(map(int, data["ticks"]))
        payloads = list(map(bytes, data["payloads"]))
    policy_file = folder / "palette.json"
    if policy_file.exists():
        from stable import fit_shots
        policy = policy_file.read_bytes()
        version = sha256(digest.encode() + policy + Path(__file__).with_name("stable.py").read_bytes()).hexdigest()
        stable = BUILD / f"{name}-stable-{version[:16]}.npz"
        if not stable.exists():
            images = [np.asarray(im) for im in selected_images(source_bytes, atlas_bytes, indices, captions)]
            fitted, pixels = fit_shots(payloads, frames, images, indices, json.loads(policy))
            with TemporaryDirectory(dir=BUILD) as tmp:
                output = Path(tmp) / "stable.npz"
                np.savez_compressed(output, payloads=[np.frombuffer(cel, np.uint8) for cel in fitted], frames=pixels)
                output.replace(stable)
        with np.load(stable) as data:
            payloads, frames = list(map(bytes, data["payloads"])), list(data["frames"])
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
    states += [0] * (len(fades) - len(states))
    with TemporaryDirectory(dir=BUILD) as tmp:
        staging = Path(tmp) / reference.name
        np.savez_compressed(staging, ticks=np.array(ticks, np.uint8), frames=frames,
                            captions=np.asarray(states, np.uint8))
        staging.replace(reference)
    return payloads, ticks, fades, states


def main():
    rom_path = Path(sys.argv[1])
    rom = bytearray(rom_path.read_bytes())
    symbols = {name: int(value, 16) for name, value in re.findall(
        r"^DEF (\S+) 0x([\da-fA-F]+)$", rom_path.with_suffix(".noi").read_text(), re.M)}
    BUILD.mkdir(parents=True, exist_ok=True)
    films = [(name, *compile_film(name)) for name in NAMES]
    embed(rom, symbols, films)
    tape = json.loads((ROOT / "art/films/v3/chapter-05/native.json").read_text())
    marks = [tape[key] for key in ("bedside_tick", "play_tick", "shaft_tick", "flare_tick")]
    if (any(type(mark) is not int for mark in marks) or marks != sorted(set(marks))
            or marks[0] <= 0 or marks[-1] >= sum(tape["ticks"])):
        raise ValueError("Tape transport marks must be increasing fields within Chapter 5")
    cue_table = symbols["_story_tape_marks"]
    rom[cue_table:cue_table + 8] = b"".join(mark.to_bytes(2, "little") for mark in marks)
    assigned = [f"{name}: {len(ticks)} cels/{sum(ticks)} refreshes" for name, _, ticks, _, _ in films]
    rom[0x148] = (len(rom) // BANK_SIZE).bit_length() - 2
    rom[0x14d] = (-sum(rom[0x134:0x14d]) - 25) & 255
    rom[0x14e:0x150] = ((sum(rom[:0x14e]) + sum(rom[0x150:])) & 65535).to_bytes(2, "big")
    rom_path.write_bytes(rom)
    print("Native films — " + ", ".join(assigned))


if __name__ == "__main__":
    main()

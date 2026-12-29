"""Embed 160×144 illustrated films in unused MBC5 banks after the GBDK link."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os
import json
import inspect
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageSequence

from layout import embed
from portrait import fit_portrait
from encode import PALETTES_OFFSET, PALETTES_SIZE, pack_frame

CONVERT = ("--type=3", "-L=2", "-R=2", "--nodedupe", "-vE")
BANK_SIZE = 16384
NAMES = [f"chapter-{i:02d}" for i in range(1, 7)] + ["school-arrival"]
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from export_ase import frames as ase_frames, layered_frames
from film_type import letter_picture

BUILD = ROOT / "build/films"
DEFAULT_SDK = Path.home() / "Library/Application Support/modretro-chromatic/toolchain/.local"
SDK = Path(os.environ.get("MODRETRO_TOOLCHAIN") or DEFAULT_SDK) / "gbdk/bin"


def native_plan(name, plan):
    indices, ticks = plan["frames"], plan["ticks"]
    if (not indices or len(indices) != len(ticks) or indices != sorted(set(indices))
            or any(type(i) is not int or i < 0 for i in indices)
            or any(type(t) is not int or not 4 <= t <= 255 for t in ticks)):
        raise ValueError(f"{name}: expected increasing cel indices with matching 4..255-field exposures")
    ranges, words = plan.get("captions", []), plan.get("caption_text", [])
    expected = {"chapter-02": 1, "chapter-05": 2}.get(name, 0)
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


def selected_images(source, atlas, indices, captions, finish, art, notes, ink_layers=None):
    # One Aseprite frame per original source cel. A change in cartridge
    # exposure timings cannot slide a retouch onto the wrong drawing.
    paint = ase_frames(finish, data=art, exclude=ink_layers)
    grid = Image.open(BytesIO(atlas)).convert("RGB") if atlas else None
    selected = {source_index: index for index, source_index in enumerate(indices)}
    with Image.open(BytesIO(source)) as master:
        if master.size != (160, 144) or indices[-1] >= master.n_frames:
            raise ValueError("Native masters must be 160x144 and include all selected frames")
        if grid and grid.size != (8 * 160, ((master.n_frames + 7) // 8) * 144):
            raise ValueError("Expected an eight-column full-color atlas for the complete master")
        for source_index, cel in enumerate(ImageSequence.Iterator(master)):
            overlay = next(paint, None)
            if overlay is None or overlay[0].size != master.size:
                raise ValueError(f"{finish}: wrong size or missing frame {source_index+1}")
            if source_index not in selected:
                continue
            index = selected[source_index]
            if grid:
                x, y = (source_index % 8) * 160, (source_index // 8) * 144
                picture = grid.crop((x, y, x + 160, y + 144))
            else:
                picture = cel.convert("RGB")
            picture.paste(overlay[0], (0, 0), overlay[0])
            if index in captions:
                letter_picture(picture, captions[index], "prompt")
            for note in notes:
                if note["start"] <= source_index < note["end"]:
                    letter_picture(picture, note["text"], note["style"], note.get("at"))
            yield picture
        if next(paint, None) is not None:
            raise ValueError(f"{finish}: more frames than source")


def cel_key(picture, algorithm, landmarks):
    return sha256(algorithm + picture.tobytes() + str(landmarks).encode()).hexdigest()


def protect_hospital_skin(payload, picture):
    """Keep the jacket's greens off Lucas's jaw where they share an 8px cell.

    Only reconsider scanline groups with an actual warm-to-green mismatch.
    Try keeping all four inks first, then try a local skin tone in each slot.
    Charge each replacement for the error it introduces anywhere in that
    group, including on the coat. Do this before generating the final fade.
    """
    from encode import LUT, decode, write_palettes, write_tiles
    groups, pens, colors = decode(payload)
    source = np.asarray(picture, dtype=np.int32)
    red, green, blue = source.transpose(2, 0, 1)
    warm = (red > green+10) & (red > blue+10)
    region = np.zeros_like(warm)
    region[20:76, 16:86] = True
    r, g, b = colors[groups, pens].transpose(2, 0, 1)
    spill = region & warm & (g > r) & (g >= b)
    for group in np.unique(groups[spill]):
        mask = groups == group
        pixels = source[mask]
        protected = (region & warm)[mask]
        tone = source[mask & spill].mean(axis=0)
        skin = LUT[np.abs(LUT - tone[:, None]).argmin(axis=1)]
        options = np.tile(colors[group], (5, 1, 1))
        options[1+np.arange(4), np.arange(4)] = skin
        delta = options[:, None] - pixels[None, :, None]
        cost = (delta**2).sum(axis=-1)
        # A cool shadow must not replace the warm contour of the face.
        allowed = options[:, :, 0] > options[:, :, 1]
        cost[:, protected] += (~allowed[:, None, :]) * 1000000
        best = cost.min(axis=-1).sum(axis=-1).argmin()
        colors[group] = options[best]
        pens[mask] = cost[best].argmin(axis=-1)
    result = colors[groups, pens].astype(np.uint8)
    r, g, b = result.transpose(2, 0, 1)
    if np.any(region & warm & (g > r) & (g >= b)):
        raise ValueError("Green jacket ink on the hospital skin contour")
    bank = bytearray(payload)
    write_tiles(bank, pens)
    write_palettes(bank, colors)
    return bytes(bank), result


def fit_native_overlay(payload, rgba, painted):
    """Refit the overlay while locking every uncovered pixel to its original RGB555 value."""
    from encode import ATTRS_SIZE, TILES_SIZE, decode, write_palettes, write_tiles
    from stable import fit_cel

    bank = bytearray(payload)
    groups, pens, colors = decode(bank)
    original = colors[groups, pens].astype(np.uint8)
    target = original.copy()
    target[painted] = rgba[painted, :3]

    # Reuse the shot fitter with the original drawing as the stationary plate.
    attrs = np.frombuffer(bank, np.uint8, ATTRS_SIZE, TILES_SIZE).reshape(18, 32)[:, :20]
    initial = (attrs & 7).ravel()
    fitted, palette, indices = fit_cel(target, (~painted).ravel(), pens.ravel(),
                                       initial, colors, initial)
    attrs[:] = (attrs & 8) | fitted.reshape(18, 20)
    write_palettes(bank, palette)
    write_tiles(bank, indices)

    groups, pens, colors = decode(bank)
    pixels = colors[groups, pens].astype(np.uint8)
    if not np.array_equal(pixels[~painted], original[~painted]):
        raise ValueError("Native overlay changed an uncovered pixel")
    return bytes(bank), pixels


def apply_native_ink(finish, art, ink_layers, indices, payloads, frames, *, refit=False):
    """Fit each ink layer over the last, preserving all pixels outside that layer."""
    from encode import decode, write_tiles
    from stable import nearest

    selected = {cel: i for i, cel in enumerate(indices)}
    if isinstance(ink_layers, str):
        ink_layers = [ink_layers]
    missing = set(ink_layers)
    for cel, (size, _, layers) in enumerate(layered_frames(finish, data=art)):
        if cel not in selected:
            continue
        names = [name for name, *_ in layers]
        first = next((i for i, name in enumerate(names) if name in ink_layers), len(names))
        if names[first:] != [name for name in ink_layers if name in names]:
            raise ValueError(f"{finish}: keep native ink layers on top in palette.json order")
        for name, x, y, image in layers[first:]:
            missing.discard(name)
            overlay = Image.new("RGBA", size)
            overlay.alpha_composite(image, (x, y))
            rgba = np.asarray(overlay)
            if np.any((rgba[..., 3] != 0) & (rgba[..., 3] != 255)):
                raise ValueError(f"{finish}: use opaque pixels on {name}")
            painted = rgba[..., 3] == 255
            i = selected[cel]
            if refit:
                payloads[i], frames[i] = fit_native_overlay(payloads[i], rgba, painted)
                continue
            bank = bytearray(payloads[i])
            groups, pens, colors = decode(bank)
            pens[painted], _ = nearest(groups[painted], rgba[painted, :3].astype(np.int32), colors)
            write_tiles(bank, pens)
            payloads[i] = bytes(bank)
            frames[i] = colors[groups, pens].astype(np.uint8)
    if missing:
        raise ValueError(f"{finish}: missing visible ink layers {sorted(missing)}")


def compile_film(name):
    folder = ROOT / "art/films/v3" / name
    source = folder / "motion.gif"
    plan_bytes = (folder / "native.json").read_bytes()
    plan = json.loads(plan_bytes)
    indices, ticks, captions, states = native_plan(name, plan)
    converter = SDK / "png2hicolorgb"
    source_bytes = source.read_bytes()
    atlas = folder / "rgb.png"
    atlas_bytes = atlas.read_bytes() if atlas.is_file() else b""
    eyes, notes = plan.get("eyes_xy"), plan.get("intertitles", [])
    covered = set(captions)
    for note in notes:
        start, end = note["start"], note["end"]
        visible = [i for i, cel in enumerate(indices) if start <= cel < end]
        if not visible or covered.intersection(visible):
            raise ValueError(f"{name}: missing or overlapping intertitle")
        covered.update(visible)
    finish = folder / "finish.aseprite"
    # The per-cel converter and the later shot-wide palette fit have to
    # see exactly the layers that were hashed, even if the artist saves
    # the file again while the converter runs.
    art = finish.read_bytes()
    policy_file = folder / "palette.json"
    policy = policy_file.read_bytes() if policy_file.exists() else None
    shots = json.loads(policy) if policy is not None else {}
    ink_layers = shots.get("native_ink")

    def pictures():
        return selected_images(source_bytes, atlas_bytes, indices, captions, finish, art, notes, ink_layers)

    if eyes is not None and len(eyes) != len(indices):
        raise ValueError(f"{name}: expected eye landmarks for every selected exposure")
    portrait_dependency = b""
    if eyes is not None:
        portrait_dependency = (Path(__file__).with_name("portrait.py").read_bytes()
                               + Path(__file__).with_name("stable.py").read_bytes())
    # Native conversion is the expensive part. Reuse a cel only for
    # byte-identical composed pixels, converter, fitter and landmarks.
    algorithm = sha256(portrait_dependency + Path(__file__).with_name("encode.py").read_bytes()
                       + repr(CONVERT).encode() + converter.read_bytes()).digest()
    typesetting = Path(__file__).with_name("film_type.py").read_bytes() if notes or captions else b""
    digest = sha256(source_bytes + atlas_bytes + art + plan_bytes + json.dumps(ink_layers).encode()
                    + inspect.getsource(native_plan).encode() + inspect.getsource(selected_images).encode()
                    + typesetting + algorithm
                    + (ROOT / "tools/lettering.py").read_bytes() + (ROOT / "tools/export_ase.py").read_bytes()).hexdigest()
    target = BUILD / f"{name}-{digest[:16]}.npz"
    if not target.exists():
        with TemporaryDirectory(dir=BUILD) as tmp:
            work = Path(tmp)
            cache = BUILD / "cels"
            cache.mkdir(exist_ok=True)

            def convert(item):
                index, picture = item
                landmarks = eyes[index] if eyes is not None else None
                key = cel_key(picture, algorithm, landmarks)
                cached = cache / (key + ".npz")
                if cached.exists():
                    with np.load(cached) as hit:
                        return hit["payload"], hit["pixels"]
                prefix = work / str(index)
                if landmarks is not None:
                    payload, pixels = fit_portrait(picture, landmarks)
                else:
                    picture.save(prefix.with_suffix(".png"))
                    subprocess.run([converter, prefix.name + ".png", *CONVERT], check=True,
                                   cwd=work, stdout=subprocess.DEVNULL)
                    payload, pixels = pack_frame(prefix)
                if len(payload) != 11040:
                    raise ValueError(f"{name}: unexpected native cel length {len(payload)}")
                packed = np.frombuffer(payload, np.uint8)
                staging = prefix.with_suffix(".npz")
                np.savez_compressed(staging, payload=packed, pixels=pixels)
                staging.replace(cached)
                return packed, pixels

            with ThreadPoolExecutor(max_workers=min(4, len(indices))) as pool:
                payloads, frames = zip(*pool.map(convert, enumerate(pictures())))
            staging = work / "film.npz"
            np.savez_compressed(staging, payloads=payloads, frames=frames, ticks=np.asarray(ticks, np.uint8))
            staging.replace(target)
    with np.load(target) as data:
        frames = list(data["frames"])
        ticks = list(map(int, data["ticks"]))
        payloads = list(map(bytes, data["payloads"]))
    if policy is not None:
        from stable import fit_shots
        version = sha256(digest.encode() + policy + Path(__file__).with_name("stable.py").read_bytes()).hexdigest()
        stable = BUILD / f"{name}-stable-{version[:16]}.npz"
        if not stable.exists():
            images = [np.asarray(im) for im in pictures()]
            fitted, pixels = fit_shots(payloads, frames, images, indices, shots)
            with TemporaryDirectory(dir=BUILD) as tmp:
                output = Path(tmp) / "stable.npz"
                np.savez_compressed(output, payloads=[np.frombuffer(cel, np.uint8) for cel in fitted], frames=pixels)
                output.replace(stable)
        with np.load(stable) as data:
            payloads, frames = list(map(bytes, data["payloads"])), list(data["frames"])
    # Apply on both cache hits and misses, after all scene-wide palette fitting.
    if ink_layers:
        apply_native_ink(finish, art, ink_layers, indices, payloads, frames,
                         refit=shots.get("refit_ink", False))
    fades = [0] * len(ticks)
    if name in ("chapter-05", "chapter-06"):
        # Only the bedside shot in the tape film uses this framing. Source
        # cel 109 cuts to the cassette. The reunion stays at the bedside.
        for i, picture in enumerate(pictures()):
            if name == "chapter-06" or 87 <= indices[i] < 109:
                payloads[i], frames[i] = protect_hospital_skin(payloads[i], picture)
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


def add_replay_prompt(payloads, ticks, fades, states):
    """Preload a replay-only transport bar under the existing Snow Ball close.

    Palette register four is replaced immediately before y=128 and on
    alternate lines thereafter. Leave every earlier pixel and pen alone.
    """
    from encode import decode, TILES_SIZE, write_tiles, write_palettes
    from field_cards import replay_bar

    assert not states[-1]
    bank = bytearray(payloads[-1])
    for y in (16, 17):
        offset = TILES_SIZE + y*32
        bank[offset:offset+20] = bytes([8 | 4])*20
    groups, indices, palettes = decode(bank)
    slots = np.unique(groups[128:])
    assert not np.intersect1d(slots, groups[:128]).size
    indices[128:] = np.asarray(replay_bar())
    palettes[slots] = ((24, 24, 32), (104, 72, 64), (248, 160, 88), (248, 224, 184))
    write_tiles(bank, indices)
    write_palettes(bank, palettes)
    states[-1] = 3
    states.append(2)
    ticks.append(1)
    fades.append(0)
    payloads.append(bytes(bank))


def main():
    rom_path = Path(sys.argv[1])
    rom = bytearray(rom_path.read_bytes())
    symbols = {name: int(value, 16) for name, value in re.findall(
        r"^DEF (\S+) 0x([\da-fA-F]+)$", rom_path.with_suffix(".noi").read_text(), re.M)}
    BUILD.mkdir(parents=True, exist_ok=True)
    films = [(name, *compile_film(name)) for name in NAMES]
    # The normal campaign reference stops before this optional A hold.
    add_replay_prompt(*films[NAMES.index("chapter-02")][1:])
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

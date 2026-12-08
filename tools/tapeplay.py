"""Replay the actual mine descent, film, chase entry and battery Continue."""
import argparse
from binascii import crc_hqx
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import wave

import numpy as np
from PIL import Image
from pyboy import PyBoy
from pyboy_pcm import pcm as current_pcm

from prepare import ROOT
from late_fixture import seed_ladder

FPS = 262144 / 4389
REVIEW_MARKS = {
    "wall": (1, 38), "listen": (1, 138), "bedside": (2, 33),
    "play": (2, 86), "reels": (2, 125), "return": (3, 18),
    "seam": (3, 66), "parting": (3, 182), "open": (3, 241),
}
LADDER, MINE = 4, 5
CHASE, PAUSE, LEAD_IN = 2, 4, 7


class Replay:
    def __init__(self, rom, symbols, audio=True):
        self.cart = rom
        self.game = PyBoy(str(self.cart), window="null", cgb=True, sound_emulated=audio)
        self.game.set_emulation_speed(0)
        self.symbols = symbols
        self.held = set()
        self.frames = 0

    def value(self, name):
        return self.game.memory[self.symbols[name]]

    def word(self, name):
        low = self.symbols[name]
        return self.game.memory[low] | self.game.memory[low + 1] << 8

    def step(self, count=1, *keys, render=True, audio=True):
        keys = set(keys)
        for key in self.held - keys:
            self.game.button_release(key)
        for key in keys - self.held:
            self.game.button_press(key)
        self.held = keys
        self.game.tick(count, render, audio)
        self.frames += count

    def press(self, key):
        self.step()
        self.step(5, key)
        self.step(2)

    def title(self):
        self.step(5, "start")
        self.step(270)
        assert self.value("opening_page") == 1

    def expect(self, predicate, limit, *keys):
        for frame in range(limit):
            if predicate():
                return frame
            self.step(1, *keys)
        raise AssertionError((keys, limit, self.value("chapter_state"),
                              self.value("vecna_room"), self.value("tape_shot"),
                              self.value("run_state"), self.word("run_x")))

    def shot(self):
        return self.game.screen.image.convert("RGB").copy()

    def save(self):
        self.game.stop(save=True)


def newest_record(battery):
    records = [battery[i:i+32] for i in (0x40, 0x60)]
    valid = []
    for r in records:
        end = 26 if r[2] == 8 else 19
        if (r[:2] == b"MX" and r[2] in (6,7,8) and
            crc_hqx(r[1:end], 0xffff) == int.from_bytes(r[end:end+2], "little")):
            valid.append(r)
    return max(valid, key=lambda r: int.from_bytes(r[3:5], "little"))


def save_movie(ffmpeg, raw, wav, output):
    subprocess.run([
        str(ffmpeg), "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", "160x144", "-framerate", "262144/4389", "-i", str(raw),
        "-i", str(wav), "-vf", "scale=480:432:flags=neighbor", "-c:v", "libx264",
        "-crf", "15", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", "-shortest", str(output),
    ], check=True)


def play(rom, out, ffmpeg):
    symbols = {m[1]: int(m[2], 16) for m in
               re.finditer(r"DEF _(\w+) 0x(\w+)", rom.with_suffix(".noi").read_text())}
    out.mkdir(parents=True, exist_ok=True)
    captures = {}
    with TemporaryDirectory() as temporary:
        cart = Path(temporary) / "review.gbc"
        shutil.copyfile(rom, cart)
        seed_ladder(cart)
        raw = cart.with_suffix(".rgb")
        wav = cart.with_suffix(".wav")
        p = Replay(cart, symbols)
        p.title()
        p.press("a")
        p.expect(lambda: p.value("opening_page")==3, 120)
        p.press("a")
        p.expect(lambda: p.value("opening_page")==4, 120)
        p.press("a")
        p.expect(lambda: p.value("vecna_room") == LADDER, 140)
        captures["ladder"] = p.shot()
        assert p.value("vecna_y") == 28
        descent = p.expect(lambda: p.value("vecna_room") == MINE, 122, "down")
        p.step(1)
        p.expect(lambda: p.value("vecna_x") == 110, 100, "right")
        p.step(6)
        assert p.value("tape_shot") == 0
        p.expect(lambda: p.value("tape_shot") == 1, 40, "right")

        start = p.frames
        note_trace = []
        audio_blocks = []
        reef = []
        seam = []
        lead_frames = 0
        dark_frames = dark_peak = 0
        energy = {label: [] for label in ("quiet", "click", "room", "rock", "storm")}
        with raw.open("wb") as movie:
            while p.value("run_state") != CHASE or p.word("run_elapsed") == 0:
                p.step()
                image = p.shot()
                movie.write(image.tobytes())
                samples = current_pcm(p.game).copy()
                audio_blocks.append(samples)
                brightest = max(high for _, high in image.getextrema())
                assert min(low for low, _ in image.getextrema()) < 245, ("blank white LCD", p.value("tape_shot"),p.word("tape_elapsed"),p.value("run_state"),p.word("run_elapsed"),hex(p.game.memory[0xff40]))
                dark_frames = dark_frames + 1 if brightest == 0 else 0
                dark_peak = max(dark_peak, dark_frames)
                shot = p.value("tape_shot")
                beat = p.word("tape_elapsed")
                score = p.word("tape_score_frame")
                note_trace.append((shot, beat, score))
                if shot == 2 and 200 <= beat < 240:
                    energy["quiet"].append(samples)
                if shot == 2 and 259 <= beat <= 262:
                    energy["click"].append(samples)
                if shot == 2 and 281 <= beat < 387:
                    energy["room"].append(samples)
                if shot == 3 and 409 <= beat < 518:
                    energy["rock"].append(samples)
                if p.value("run_state") == LEAD_IN:
                    if lead_frames == 15:
                        captures["storm"] = image
                    if lead_frames >= 15:
                        energy["storm"].append(samples)
                    lead_frames += 1
                    captures["lead_last"] = image
                for label, (scene, at) in REVIEW_MARKS.items():
                    offsets = {1: 0, 2: 174, 3: 392}
                    if scene == shot and beat == offsets[scene] + at:
                        captures[label] = image
                if shot == 2 and 277 <= beat < 365:
                    reef.append(sha256(image.crop((49, 96, 78, 108)).tobytes()).hexdigest())
                if shot:
                    assert p.value("mind_vblank_overrun") == 0
                if shot == 3 and 417 <= beat < 510:
                    seam.append(sha256(image.crop((124, 47, 136, 112)).tobytes()).hexdigest())
                assert p.frames - start < 970
            captures["first_control"] = p.shot()
            control = p.frames - start - 1
            x_at_control = p.word("run_x")
            assert x_at_control in (72, 73)
            assert p.value("mind_face") == 0 and 12 <= p.value("shown_pose") <= 18
            assert p.value("mind_vblank_overrun") == 0
            assert 12 <= control / FPS <= 16
            assert lead_frames >= 45
            assert dark_peak <= 8
            rms = {label: round(float(np.sqrt(np.mean(np.concatenate(blocks).astype(float)**2))), 2)
                   for label, blocks in energy.items()}
            assert rms["click"] > rms["quiet"] + 1
            assert 0 < rms["rock"] < min(rms["room"], rms["storm"]) * 0.7
            assert len(set(reef)) >= 4, "four reel cels must reach the LCD"
            assert len(set(seam)) >= 2, "the seam must pulse on the LCD"
            assert captures["open"].crop((112, 42, 153, 118)).tobytes() != captures["seam"].crop(
                (112, 42, 153, 118)).tobytes()
            jumps = [(a, b) for a, b in zip(note_trace, note_trace[1:]) if a[2] and b[2] - a[2] not in (0, 1)]
            assert all(b[2] - a[2] == 2 and a[1] in (391, 720) for a, b in jumps), jumps
            assert note_trace[-1][2] > 480
            first_score = note_trace[-1][2]
            first_elapsed = p.word("run_elapsed")
            for _ in range(35):
                p.step()
                movie.write(p.shot().tobytes())
                audio_blocks.append(current_pcm(p.game).copy())
            # Reads at a host VBlank can land either side of the game tick.
            # The refined course can take a second VBlank when a new column
            # streams; the score must advance *every completed gameplay tick*.
            updates=p.word("run_elapsed")-first_elapsed
            score_ticks=p.word("tape_score_frame")-first_score
            assert 30 <= updates <= 35 and abs(updates-score_ticks)<=1, (updates,score_ticks)

        hazard = p.expect(lambda: p.value("run_stumble") > 0, 350) + 36
        assert hazard >= 120
        assert 298 <= p.word("run_x") <= 305
        captures["first_hazard"] = p.shot()
        p.press("start")
        assert p.value("run_state") == PAUSE
        p.press("b")
        p.expect(lambda: p.value("opening_page") == 1, 60)
        p.save()
        battery = cart.with_suffix(".gbc.ram").read_bytes()
        record = newest_record(battery)
        assert record[12] == 5 and record[15] == MINE

        q = Replay(cart, symbols)
        q.title()
        assert q.value("opening_cursor") == 1
        for expected in (3, 4):
            q.press("a")
            assert q.value("opening_page") == expected
        q.press("a")
        q.expect(lambda: q.value("run_state") == CHASE and q.word("run_elapsed") > 0, 70)
        assert q.value("tape_shot") == 0
        assert 72 <= q.word("run_x") <= 76, (q.word("run_x"), q.value("shown_x"))
        assert q.value("shown_x") == 70
        resume_x = q.word("run_x")
        q.step(2)
        captures["continue"] = q.shot()
        q.expect(lambda: q.word("run_x") >= 279, 260)
        checked = []
        for _ in range(45):
            q.step(1, "a")
            checked.append((q.value("run_stumble"), q.value("shown_y")))
        assert q.value("run_state") == CHASE and q.value("run_hazard") >= 1
        assert not any(stumble for stumble, _ in checked)
        assert min(y for _, y in checked) < 86
        q.save()
        assert newest_record(cart.with_suffix(".gbc.ram").read_bytes()) == record

        audio = np.concatenate(audio_blocks)
        with wave.open(str(wav), "wb") as sound:
            sound.setnchannels(2)
            sound.setsampwidth(1)
            sound.setframerate(p.game.sound.sample_rate)
            sound.writeframes((audio.astype(np.int16) + 128).astype(np.uint8).tobytes())
        if ffmpeg:
            save_movie(ffmpeg, raw, wav, out / "The tape reaches Max.mp4")
        shutil.copyfile(wav, out / "The tape reaches Max.wav")

    for name, image in captures.items():
        image.save(out / (name + ".png"))
    sheet = Image.new("RGB", (160 * 4, 144 * 3))
    for i, name in enumerate(("wall", "bedside", "play", "reels", "return", "seam",
                              "parting", "open", "storm", "lead_last", "first_control",
                              "first_hazard")):
        sheet.paste(captures[name], ((i % 4) * 160, (i // 4) * 144))
    sheet.save(out / "frames.png")
    result = {
        "sha256": sha256(rom.read_bytes()).hexdigest(), "descent_frames": descent,
        "cutscene_frames": control, "cutscene_seconds": round(control / FPS, 2),
        "storm_lead_frames": lead_frames, "first_control_x": x_at_control,
        "first_hazard_frames": hazard, "cold_continue_x": resume_x,
        "cleared_track": record[12], "reel_frames": len(set(reef)),
        "seam_frames": len(set(seam)), "score_frame_at_handoff": first_score,
        "first_hazard_cleared_with_jump": True,
        "scene_boundary_samples": jumps, "longest_cut_to_black_frames": dark_peak,
        "apu_rms": rms,
    }
    (out / "replay.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rom", default=ROOT / "build/Mad Max.gbc", type=Path)
    cli.add_argument("--out", default=ROOT / "build/replays/tape", type=Path)
    cli.add_argument("--ffmpeg", default=shutil.which("ffmpeg"), type=Path)
    args = cli.parse_args()
    play(args.rom, args.out, args.ffmpeg)

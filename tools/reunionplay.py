"""Replay the final ladder to credits in V1. A private battery fixture skips solved rooms."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import binascii
import json
import re
import shutil
import sys
from late_fixture import seed_ladder

import numpy as np
from pyboy import PyBoy
from pyboy_pcm import pcm as current_pcm

root = Path(__file__).resolve().parents[1]
build = root / "build"
evidence = build / "replays" / "reunion"
evidence.mkdir(parents=True, exist_ok=True)
rom = build / "Mad Max.gbc"
if len(sys.argv) > 1:
    rom = Path(sys.argv[1]).resolve()
    assert rom.read_bytes() == (build / "Mad Max.gbc").read_bytes()
symbols = {k: int(v, 16) & 65535 for k, v in re.findall(
    r"DEF _(\w+) 0x(\w+)", (build / "Mad Max.noi").read_text())}
native = np.load(build / "reunion-lcd.npz")["frames"]
keys_by_cel = [f.tobytes() for f in native]
last_room = 24
fps = 262144 / 4389

def replay(cart, power_off_at_crossing=False, track_replay=False):
    if not track_replay:
        seed_ladder(cart)
    game = PyBoy(str(cart), window="null", cgb=True, sound_emulated=True)
    game.set_emulation_speed(0)
    held = set()
    def tick(buttons=(), frames=1):
        nonlocal held
        buttons = set(buttons)
        for button in held - buttons:
            game.button_release(button)
        for button in buttons - held:
            game.button_press(button)
        held = buttons
        game.tick(frames, True, True)

    def byte(symbol, offset=0):
        return game.memory[symbols[symbol] + offset]
    def word(symbol):
        return byte(symbol) | byte(symbol, 1) << 8
    def until(condition, buttons=(), timeout=480):
        for _ in range(timeout):
            if condition():
                return
            tick(buttons)
        raise AssertionError(('timed out', byte('opening_page'), byte('chapter_state'),
                              byte('vecna_room'), byte('vecna_x'), byte('run_state')))
    def tap(button):
        tick([button], 3)
        tick(frames=3)

    until(lambda: byte("opening_page") == 1)
    tick(frames=8)
    if track_replay:
        assert byte("opening_cursor") == 1 and byte("saves", 1) == 6
        tap("a")
        until(lambda: byte("opening_page") == 3)
        tick(frames=8)
        tap("a")
        until(lambda: byte("opening_page") == 4)
        tick(frames=8)
        tap("down")
        tap("a")
        until(lambda: byte("opening_page") == 5)
        tick(frames=8)
        assert byte("opening_cursor") == 5
        tap("a")
        battery_before = cart.with_suffix(".gbc.ram").read_bytes()
    else:
        tap("a")
        until(lambda: byte("opening_page") == 3); tick(frames=8); tap("a")
        until(lambda: byte("opening_page") == 4); tick(frames=8); tap("a")
        until(lambda: byte("chapter_state") == 12 and byte("vecna_room") == 4)
        until(lambda: byte("vecna_room") == 5, ["down"])
        until(lambda: byte("vecna_x") >= 122, ["right"])
        tick()
        tap("a")
        until(lambda: byte("tape_shot") == 2)
        bedside_frame = game.screen.image.copy()
    until(lambda: byte("chapter_state") == 13 and byte("run_state") == 2, timeout=1100)
    assert byte("saves", 1) == (6 if track_replay else 5)

    jumps = ((281, 318), (657, 703), (1309, 1372), (1998, 2062), (2613, 2664))
    tucks = ((477, 530), (717, 768), (2061, 2110))
    last_state = 2
    retries = []
    for _ in range(5000):
        x, state = word("run_x"), byte("run_state")
        if state != last_state:
            print("state", state, "x", x, "failure", byte("run_fail"), flush=True)
            if state == 3: retries.append(x)
            last_state = state
        if state == 5:
            assert x >= 2696
            # RAM can lag the first observation of the state edge by a handful
            # of CPU instructions, so inspect it while Max stands at the opening.
            tick()
            assert byte("saves", 1) == 6
            crossing = game.screen.image.copy()
            saved_apu_frame = word("tape_score_frame")
            if power_off_at_crossing:
                game.stop(save=True)
                game = PyBoy(str(cart), window="null", cgb=True, sound_emulated=True)
                game.set_emulation_speed(0)
                until(lambda: byte("opening_page") == 1)
                assert byte("saves", 1) == 6, "clear missing after power-off at the opening"
                game.stop(save=False)
                return
            break
        buttons = set()
        if state == 2:
            if 1036 <= x < 1088 or 1812 <= x < 1864:
                buttons.add("up")
            if any(lo <= x < hi for lo, hi in jumps):
                buttons.add("a")
            if any(lo <= x < hi for lo, hi in tucks):
                buttons.add("down")
        tick(buttons)
    else:
        raise AssertionError("Max never crossed the opening")
    until(lambda: game.screen.ndarray[:, :, :3].tobytes() == keys_by_cel[0])
    # The checker samples at host VBlank; the score tick can land one
    # sample to either side of the state edge. Reset or lost audio takes
    # far more than a tick and the audible hold below is checked separately.
    assert (word("tape_score_frame") - saved_apu_frame) >= 137, ("continuous score",word("tape_score_frame"),saved_apu_frame)
    if track_replay:
        game.stop(save=True)
        assert cart.with_suffix(".gbc.ram").read_bytes() == battery_before
        print("Track 06 replay reached the hospital and preserved its completed save.")
        return
    crossing.save(evidence / "crossing.png")
    bedside_frame.save(evidence / "chapter5.png")
    phase = 0
    phase_start = 0
    changes = []
    black = 0
    fade_at = credits_at = None
    last_sum = None
    volume = []
    # Validate every LCD frame, allowing duplicate cels if quantization
    # made two source poses display identically.
    schedule = []
    for index,key in enumerate(keys_by_cel[:last_room+1]):
        if not schedule or key != schedule[-1][1]:
            schedule.append((index,key))
    with (evidence / "integrated.rgb").open("wb") as rgb, (evidence / "integrated.pcm").open("wb") as pcm:
        for frame in range(1540):
            image = game.screen.ndarray[:, :, :3]
            key = image.tobytes()
            level = int(np.abs(current_pcm(game).astype(int)).max(initial=0))
            if phase + 1 < len(schedule) and key == schedule[phase+1][1]:
                changes.append((schedule[phase][0], phase_start, frame - phase_start))
                phase += 1
                phase_start = frame
                game.screen.image.save(evidence / f"verified-{schedule[phase][0]:02d}.png")
            elif key == keys_by_cel[25]:
                assert fade_at is not None and black == 48
                if credits_at is None:
                    credits_at = frame
                assert level == 0
            elif key == keys_by_cel[26]:
                assert credits_at is not None and level == 0
            elif key != schedule[phase][1]:
                if credits_at is not None:
                    break
                assert phase == len(schedule) - 1, ("mixed or out-of-order cel", frame, phase)
                if fade_at is None:
                    fade_at = frame
                    changes.append((last_room, phase_start, frame - phase_start))
                light = int(image.sum())
                assert last_sum is None or light <= last_sum, ("fade grew brighter", frame)
                last_sum = light
                if light == 0:
                    black += 1
            rgb.write(key)
            pcm.write(current_pcm(game).tobytes())
            volume.append(level)
            # Press A and Start during the held embrace. Neither may skip the cutscene.
            tick(["a", "start"] if frame in (540, 620) else [])
    assert credits_at is not None and 15 * fps <= credits_at <= 20 * fps
    hug = next(start for index, start, _ in changes if index == 19)
    assert 4.8 * fps < fade_at - hug < 5.3 * fps
    assert 120 <= credits_at - fade_at - black <= 135
    assert max(volume[hug:fade_at]) > 0 and sum(volume[hug:fade_at]) > 500
    assert max(volume[credits_at-40:credits_at]) == 0
    assert all(level == 0 for level in volume[credits_at:])
    assert byte("mind_vblank_overrun") == 0
    game.stop(save=True)
    battery = cart.with_suffix(".gbc.ram").read_bytes()
    records = []
    for off in (0x40, 0x60):
        r = battery[off:off+32]
        if r[:2] == b"MX" and r[2] in (5, 6, 7, 8):
            end = 26 if r[2] == 8 else 19 if r[2] >= 6 else 18
            if binascii.crc_hqx(r[1:end], 0xffff) == int.from_bytes(r[end:end+2], "little"):
                records.append((int.from_bytes(r[3:5], "little"), r[12]))
    assert records and max(records)[1] == 6, records
    game = PyBoy(str(cart), window="null", cgb=True, sound_emulated=True)
    game.set_emulation_speed(0)
    until(lambda: byte("opening_page") == 1)
    tick(frames=8)
    assert byte("saves", 1) == 6 and byte("opening_cursor") == 1
    game.stop(save=False)
    report = dict(power_off_at_opening=True, hash=sha256(rom.read_bytes()).hexdigest(), retries=retries,
                  crossing_x=x, sram_records=records, fade_frame=fade_at,
                  hold_frames=fade_at-hug, black_frames=black, credits_frame=credits_at,
                  rate=fps, hug_median_peak=int(np.median(volume[hug:fade_at])),
                  frames=changes)
    (evidence / "report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))

with TemporaryDirectory() as directory:
    power_off_cart = Path(directory) / "power-off.gbc"
    shutil.copyfile(rom, power_off_cart)
    replay(power_off_cart, power_off_at_crossing=True)
    cart = Path(directory) / "review.gbc"
    shutil.copyfile(rom, cart)
    replay(cart)
    replay(cart, track_replay=True)

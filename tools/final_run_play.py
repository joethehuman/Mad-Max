"""Play the exact Final Run review cartridge from Chapter 5's ladder."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile

import numpy as np
from PIL import Image, ImageDraw
from pyboy import PyBoy

import openingplay
from openingplay import MAIN, NEW, LIST, Run

CHASING, RETRY, CLEAR, REUNION, LEAD_IN = 2, 3, 5, 6, 7
HANDOFF_CARD, LADDER, MINE = 8, 4, 5
FALL, OVERTAKEN = 1, 2
UPPER, LOWER = 1, 2


class Replay(Run):
    capture_audio = True

    def boot(self):
        self.g = PyBoy(str(self.cart), window='null', cgb=True, sound_emulated=True)
        self.g.set_emulation_speed(0)
        self.held = set()


def wait_until(run, condition, frames, *buttons):
    for _ in range(frames):
        if condition():
            return
        run.step(1, *buttons)
    raise AssertionError(f'condition not reached after {frames} frames of {buttons}')


def capture(run):
    return run.g.screen.image.convert('RGB').copy()


def tape_handoff(run, shots):
    run.title()
    run.press('a')
    run.page(NEW, 0)
    run.press('a')
    assert run.byte('vecna_room') == LADDER
    assert run.byte('saves') == 1
    wait_until(run, lambda: run.byte('vecna_room') == MINE, 140, 'down')
    wait_until(run, lambda: run.byte('vecna_x') >= 121, 110, 'right')
    run.step(1)
    shots['Chapter 5 wall'] = capture(run)
    run.step(1, 'a')
    seen = []
    tape_position = 0
    for _ in range(1200):
        shot = run.byte('tape_shot')
        score = run.word('tape_score_frame')
        if shot and shot not in seen:
            seen.append(shot)
        if shot == 2 and score >= 30 and 'Lucas starts the tape' not in shots:
            shots['Lucas starts the tape'] = capture(run)
        if shot == 3 and run.word('tape_elapsed') >= 602 and 'Max hears the tape' not in shots:
            shots['Max hears the tape'] = capture(run)
        if run.byte('run_state') == LEAD_IN and 31 <= run.word('run_x') < 46:
            shots.setdefault('Out of the mine', capture(run))
        if run.byte('run_state') == CHASING and run.word('run_x') >= 72:
            assert seen == [1, 2, 3], seen
            assert 'Out of the mine' in shots and score >= tape_position >= 450
            assert run.g.memory[run.symbols['saves'] + 1] == 5
            return score
        assert score >= tape_position, ('cassette restarted', tape_position, score)
        tape_position = score
        run.step(1)
    raise AssertionError('the Chapter 5 transition did not enter gameplay')


def controls(x, route, faults, tested):
    if 1036 <= x < 1088:
        return ['up' if route == UPPER else 'down']
    if 1812 <= x < 1864:
        return ['down' if faults and 'collapse' not in tested else 'up']
    if faults and 'storm' not in tested and 926 <= x < 968:
        return ['left']
    jumps = [(281, 318), (657, 703), (1998, 2062)]
    if not faults or 'leap' in tested:
        jumps.append((2611 if route == UPPER else 2616, 2664))
    if route == UPPER:
        jumps.append((1309, 1372))
    if faults:
        jumps.remove((281, 318))
        jumps.append((249, 255))  # Short jump, landing in time to get clipped by debris.
        if 'chain' not in tested:
            jumps.remove((1998, 2062))
    if any(lo <= x < hi for lo, hi in jumps):
        return ['a']
    tucks = [(477, 530), (717, 768), (2061, 2110)]
    if route == LOWER:
        tucks.extend([(1205, 1254), (1444, 1498), (1629, 1678)])
    return ['down'] if any(lo <= x < hi for lo, hi in tucks) else []


def rms(blocks):
    return round(float(np.sqrt(np.mean(np.concatenate(blocks).astype(float)**2))), 2)


def play(run, route, faults, shots):
    start_score = tape_handoff(run, shots)
    events, tested, gaps = [], set(), {}
    audio = {'Storm': [], 'Opening': []}
    last_stumble = 0
    pending_retry = None
    peak = 0
    symbols = run.symbols
    for _ in range(6300):
        x, gap = run.word('run_x'), run.word('run_gap') / 32
        state, lane, stumble = (run.byte(key) for key in ('run_state', 'run_path', 'run_stumble'))
        peak = max(peak, run.byte('mind_map_peak'))
        assert not run.byte('mind_vblank_overrun'), ('VBlank overrun', x)
        if state == CLEAR:
            assert 2696 <= x <= 2697
            assert run.g.memory[symbols['saves'] + 1] == 6, 'clear must precede the reunion handoff'
            assert run.word('tape_score_frame') > start_score
            shots['Lucas reached'] = capture(run)
            break
        if state == RETRY:
            if pending_retry is None:
                reason = run.byte('run_fail')
                event, checkpoint = ('storm', 554) if reason == OVERTAKEN else (
                    ('leap', 2496) if x >= 2624 else ('collapse' if lane == LOWER else 'chain', 1784)
                )
                assert faults and event not in tested, (event, x, lane)
                tested.add(event)
                pending_retry = event, checkpoint, run.g.frame_count
                events.append([event, x, reason])
                shots[f'Missed {event}'] = capture(run)
            press_retry = pending_retry[0] == 'leap' and run.g.frame_count - pending_retry[2] == 14
            run.step(1, *(['a'] if press_retry else []))
            continue
        assert state == CHASING
        if pending_retry:
            event, checkpoint, started = pending_retry
            assert checkpoint <= x <= checkpoint + 1, (event, x, checkpoint)
            delay = run.g.frame_count - started
            assert delay <= (27 if event == 'leap' else 42), (event, delay)
            events.append(['retry', x, event, delay])
            pending_retry = None
        if stumble > last_stumble + 1:
            assert faults and 298 <= x < 316, ('unexpected stumble', x)
            tested.add('stumble')
            gaps['clipped'] = gap
            shots['Clipped landing'] = capture(run)
        if not stumble and last_stumble:
            events.append(['recovered', x, gap])
        last_stumble = stumble
        if 900 <= x < 922 and 'stumble' in tested:
            gaps['recovered'] = gap
        if 1153 <= x < 1696:
            assert lane == route
        if 1696 <= x < 1720:
            gaps['fork_exit'] = gap
        poses = run.byte('shown_pose')
        if 2065 <= x < 2090 and poses == 29 and lane == UPPER:
            tested.add('landing tuck')
            shots.setdefault('Landed into tuck', capture(run))
        for at, label in (
            (245, 'Falling debris'), (323, 'Broken clock'), (449, 'Low sweep'), (1050, 'First split'),
            (1220, 'High ridge' if route == UPPER else 'Covered route'),
            (1840, 'Collapse warning'), (2028, 'Last ridge jump'), (2608, 'Lucas before takeoff'),
            (2646, 'Final leap'),
        ):
            if at <= x <= at + 4 and label not in shots:
                if label == 'Final leap':
                    if poses not in (20, 21, 22, 23):
                        continue
                shots[label] = capture(run)
        if 2320 <= x < 2440:
            audio['Storm'].append(run.g.sound.ndarray.copy())
        if 2552 <= x < 2612:
            audio['Opening'].append(run.g.sound.ndarray.copy())
        run.step(1, *controls(x, route, faults, tested))
    else:
        raise AssertionError('Max did not get through the opening')
    assert 'landing tuck' in tested
    if faults:
        assert tested >= {'stumble', 'storm', 'collapse', 'chain', 'leap'}, tested
        assert gaps['recovered'] > gaps['clipped'] + 6, gaps
    else:
        assert not events, events
    assert 'Lucas before takeoff' in shots and 'Final leap' in shots
    # The player jumps from outside the opening's pale tiles.
    before = np.asarray(shots['Lucas before takeoff'])
    bright = np.count_nonzero(np.all(before[25:98, 105:160] > [140, 140, 140], axis=2))
    assert bright > 50, (bright, np.max(before[25:98, 105:160], axis=(0,1)))
    sound = {label: rms(blocks) for label, blocks in audio.items()}
    assert sound['Opening'] > sound['Storm'] > 0, sound

    wait_until(run, lambda: run.byte('opening_page') == HANDOFF_CARD, 200)
    run.step(12)
    run.page(HANDOFF_CARD)
    assert run.byte('run_state') == REUNION
    shots['Reunion handoff'] = capture(run)
    run.restart()
    run.track_list(0)
    run.page(LIST, 5)
    assert run.g.memory[symbols['saves'] + 1] == 6
    return {
        'events': events, 'storm_gap_pixels': gaps, 'peak_vblank_cells': peak,
        'score_frame_at_control': start_score, 'emulator_audio_rms': sound,
    }


def first_run_samples(run, shots):
    # Use the same completed tape and start Track 04 through its normal menu.
    run.press('up')
    run.press('up')
    run.page(LIST, 3)
    run.press('a')
    wait_until(run, lambda: run.byte('run_state') == CHASING and run.word('run_x') >= 72, 180)
    wait_until(run, lambda: run.word('run_x') >= 256, 220)
    run.step(46, 'a')
    wait_until(run, lambda: run.word('run_x') >= 474, 180)
    shots['First Run sweep'] = capture(run)
    wait_until(run, lambda: run.word('run_x') >= 555, 130, 'down')
    wait_until(run, lambda: run.word('run_x') >= 761, 300)
    shots['First Run debris'] = capture(run)
    # The shared obstacle sprites occupy tiles 72–87 in bank 0.
    return bytes(run.g.memory[0x8480:0x8580])


def sheet(shots, path):
    cols = 4
    rows = (len(shots) + cols - 1) // cols
    im = Image.new('RGB', (160 * cols, 160 * rows), '#181425')
    draw = ImageDraw.Draw(im)
    for i, (label, screenshot) in enumerate(shots.items()):
        x, y = i % cols * 160, i // cols * 160
        im.paste(screenshot, (x, y))
        draw.text((x + 3, y + 145), label, fill='#f8ead2')
    im.save(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('rom', type=Path)
    cli.add_argument('--symbols', type=Path)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    digest = sha256(args.rom.read_bytes()).hexdigest()
    symbols = {m[1]: int(m[2], 16) for m in re.finditer(
        r'DEF _(\w+) 0x(\w+)', (args.symbols or args.rom.with_suffix('.noi')).read_text())}
    args.out.mkdir(parents=True, exist_ok=True)
    results = {'sha256': digest}
    for route, faults in ((UPPER, False), (LOWER, True)):
        name = 'high' if route == UPPER else 'covered'
        with tempfile.TemporaryDirectory() as directory:
            run = Replay(directory, symbols, rom=args.rom.resolve())
            assert run.cart.read_bytes()==args.rom.read_bytes()
            shots = {}
            try:
                results[name] = play(run, route, faults, shots)
            except Exception:
                if shots:
                    sheet(shots, args.out / f'{name}-failure.png')
                run.g.stop(save=False)
                raise
            if route == UPPER:
                first_art = first_run_samples(run, shots)
                run.g.stop(save=False)
                # Replay Track 06 directly to verify its shared debris and sweep OBJ patterns.
                run.boot()
                run.title()
                run.track_list(0)
                run.page(LIST, 5)
                run.press('a')
                wait_until(run, lambda: run.byte('run_state') == CHASING and run.word('run_x') >= 75, 60)
                final_art = bytes(run.g.memory[0x8480:0x8580])
                assert any(first_art) and first_art == final_art
                results['shared_obstacle_tiles_sha256'] = sha256(first_art).hexdigest()
            sheet(shots, args.out / f'{name}.png')
            run.g.stop(save=False)
    assert results['high']['storm_gap_pixels']['fork_exit'] > results['covered']['storm_gap_pixels']['fork_exit']
    (args.out / 'report.json').write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()

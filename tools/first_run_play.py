"""Replay the standalone Chapter 4 review cartridge using only joypad input."""
import argparse
from binascii import crc_hqx
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import tempfile

import numpy as np
from PIL import Image, ImageDraw
from openingplay import FPS, ROOT, ROM, Run, LIST, legacy_record

spec = importlib.util.spec_from_file_location('first_run_art', ROOT / 'art/first_run.py')
art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)

SNOW_BALL, CHASING, RETRY, PAUSE, CLEAR, STORY = range(1, 7)
UPPER, LOWER = 1, 2
FALL, OVERTAKEN = 1, 2
FIRST_RUN_CURSOR = 3


def completed_tape():
    # A real legacy Chapter 2 clear exercises the supported import path.
    battery = bytearray(b'\xff' * 8192)
    record = legacy_record(7, 9, 199, 1024, 116)
    battery[:len(record)] = record
    # Fill a different slot with independent, in-progress data.
    other = bytearray(b'MX\x04\x02\x00\x00')
    other += bytes([39, 0, 0, 0, 116, 1, 0, 1, 1])
    other += crc_hqx(other[1:], 0xffff).to_bytes(2, 'little')
    battery[0x80:0x80+len(other)] = other
    return bytes(battery)


def boot_track(run, shots):
    run.title()
    run.track_list(0)
    run.page(LIST, FIRST_RUN_CURSOR)
    run.press('a')
    assert run.byte('run_state') == SNOW_BALL
    run.step(22)
    shots.setdefault('Snow Ball', run.g.screen.image.convert('RGB').copy())
    run.step(112)
    assert run.byte('run_state') == CHASING


def controls(x, index, path, clip=None):
    if art.FORK_START - 50 <= x < art.FORK_START:
        return ['up' if path == UPPER else 'down']
    if index >= len(art.HAZARDS):
        return []
    at, width, kind, lane = art.HAZARDS[index]
    if lane and lane != path:
        return []
    if at == clip:
        return []
    if kind == 'SWEEP' and -width - 1 <= at - x <= 13:
        return ['down']
    if kind == 'CRACK' and -width <= at - x <= 8:
        return ['a']
    if kind == 'DEBRIS' and -width <= at - x <= 17:
        return ['a']
    return []


def play(run, path, shots, faults=False):
    def word(key):
        return run.word('run_' + key)

    def byte(key):
        return run.byte('run_' + key)

    def capture(label):
        shots.setdefault(label, run.g.screen.image.convert('RGB').copy())

    def pause_check():
        run.press('start')
        assert byte('state') == PAUSE
        stopped = word('x'), word('gap'), word('elapsed')
        run.step(48)
        assert stopped == (word('x'), word('gap'), word('elapsed'))
        run.press('start')
        assert byte('state') == CHASING

    samples = (
        (220, 'Cracking ground'), (477, 'Sweep'), (752, 'Falling debris'),
        (2215, 'Fork approach'), (2266, 'Ridge' if path == UPPER else 'Under cover'),
        (2557, 'Two paths'), (2611, 'Committed jump'), (3938, 'Broken clock'),
        (6698, 'Opening ahead'),
    )
    seen = set()
    events = []
    started = run.g.frame_count
    peak_cells = 0
    min_cover, blown, checked_fall = 57, False, False
    recover_before = recover_min = recover_after = None
    ridge_gaps = {}
    retry = None
    retry_from = None
    samples_audio = {'Distant music': [], 'Storm close': [], 'Clear cue': []}
    for _ in range(8500):
        x, gap, index, state = word('x'), word('gap'), byte('hazard'), byte('state')
        peak_cells = max(peak_cells, run.byte('mind_map_peak'))
        assert not run.byte('mind_vblank_overrun'), ('VBlank overrun', x)
        for at, label in samples:
            if x >= at and label not in seen and state == CHASING:
                seen.add(label)
                capture(label)
        if art.FORK_TOP <= x < art.MERGE_START:
            assert byte('path') == path
            min_cover = min(min_cover, gap / 32)
        for at, width, kind, lane in art.HAZARDS:
            if kind == 'CRACK' and lane == UPPER and path == UPPER:
                if x >= at - 9 and x < at:
                    ridge_gaps.setdefault(at, [gap])
                elif x >= at + width + 5 and at in ridge_gaps and len(ridge_gaps[at]) == 1:
                    ridge_gaps[at].append(gap)
        if state == CLEAR:
            capture('Chapter clear')
            elapsed = word('elapsed')
            ended = run.g.frame_count
            assert x >= art.FINISH and not byte('fail')
            # The clear is already stored in the slot before the story trigger.
            assert run.g.memory[run.symbols['saves'] + 5] == 1
            for _ in range(170):
                if byte('state') == STORY:
                    break
                run.step(1)
                samples_audio['Clear cue'].append(run.g.sound.ndarray.copy())
                if word('x') >= art.FINISH + 12 and byte('state') == CLEAR:
                    capture('Storm falls away')
            else:
                raise AssertionError('Story event did not fire')
            events.append(['story trigger', run.g.frame_count - ended, word('x')])
            run.step(18)
            run.page(LIST, FIRST_RUN_CURSOR)
            if faults:
                assert recover_min < recover_before - 8 * 32
                assert recover_after > recover_min + 8 * 32
                assert [kind for kind, *_ in events if kind.endswith(' retry')] == ['fall retry', 'storm retry']
            else:
                assert 90 <= (ended - started) / FPS <= 120
                assert not events[:-1], events
            audio = {key: round(float(np.sqrt(np.mean(np.concatenate(blocks).astype(float) ** 2))), 2)
                     for key, blocks in samples_audio.items() if blocks}
            assert audio['Clear cue'] > audio['Distant music'] > 0, audio
            if faults:
                assert audio['Storm close'] > audio['Distant music'], audio
            ridge_gain = [round((after - before) / 32, 2) for before, after in ridge_gaps.values()]
            assert path != UPPER or (len(ridge_gain) == 2 and min(ridge_gain) >= 3), ridge_gain
            stumble_gaps = [round(gap / 32, 2) for gap in (recover_before, recover_min, recover_after)] if faults else []
            return dict(active_frames=elapsed, elapsed_seconds=round((ended - started) / FPS, 2),
                        minimum_fork_gap=round(min_cover, 2), ridge_jump_gap_gains=ridge_gain,
                        stumble_gaps=stumble_gaps, peak_map_cells=peak_cells, events=events, audio_rms=audio)
        if state == RETRY:
            assert faults, ('unplanned retry', x, gap, index, byte('fail'))
            if retry is None:
                retry = run.g.frame_count
                retry_from = x
                if byte('fail') == FALL:
                    assert not checked_fall
                    checked_fall = True
                else:
                    assert byte('fail') == OVERTAKEN and not blown
                    blown = True
            if run.g.frame_count - retry == 9:
                capture('Storm catch' if blown else 'Missed ground')
            run.step(1, *(['a'] if checked_fall and not blown and run.g.frame_count - retry == 15 else []))
            if blown:
                samples_audio['Storm close'].append(run.g.sound.ndarray.copy())
            if byte('state') == CHASING:
                assert word('gap') >= 53 * 32
                assert word('x') < retry_from and run.g.frame_count - retry <= 50, (
                    word('x'), retry_from, run.g.frame_count - retry)
                events.append(['storm retry' if blown else 'fall retry', retry_from, word('x'),
                               run.g.frame_count - retry])
                if blown:
                    run.step(4)
                    capture('Safe approach')
                    assert art.HAZARDS[byte('hazard')][0] - word('x') >= 90
                retry = None
            continue
        assert state == CHASING, (state, x)
        if not faults:
            assert not byte('stumble'), ('unplanned stumble', x, gap, index)
        elif 504 <= x <= 615:
            if recover_before is None:
                recover_before = gap
            if byte('stumble') == 62:
                capture('Storm gains after clipping the sweep')
            recover_min = gap if recover_min is None else min(gap, recover_min)
        elif recover_after is None and x >= 760:
            recover_after = gap
            capture('Max regains ground')
        if faults and not blown and 4160 <= x < 4410:
            buttons = ['left']
        elif faults and not checked_fall and 1060 <= x <= 1113:
            buttons = []
        else:
            buttons = controls(x, index, path, 512 if faults else None)
        if faults and 4000 <= x < 4002 and not seen.intersection({'pause'}):
            seen.add('pause')
            pause_check()
        run.step(1, *buttons)
        if 120 <= x < 170:
            samples_audio['Distant music'].append(run.g.sound.ndarray.copy())
        if faults and 4160 <= x < 4410 and not blown and gap < 20 * 32:
            samples_audio['Storm close'].append(run.g.sound.ndarray.copy())
    raise AssertionError(('chase did not finish', word('x'), word('gap'), byte('state')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=ROM,
                        help='Standalone Chapter 4 review ROM with adjacent matching .noi')
    parser.add_argument('--out', type=Path, default=ROOT / 'build/replays/first-run')
    parser.add_argument('--case', choices=('upper', 'lower', 'recovery'))
    args = parser.parse_args()
    try:
        symbols = {m[1]: int(m[2], 16) for m in re.finditer(
            r'DEF _(\w+) 0x(\w+)', args.rom.with_suffix('.noi').read_text())}
    except OSError as error:
        parser.error(f'Matching linker symbols are required beside --rom: {error}')
    if 'campaign_track' in symbols or 'run_state' not in symbols:
        parser.error('Requires the standalone Chapter 4 review ROM; use gameplay-replay.py for V1.')
    args.out.mkdir(parents=True, exist_ok=True)
    report = {'sha256': sha256(args.rom.read_bytes()).hexdigest(), 'runs': {}}
    battery = completed_tape()
    (args.out / 'review.sav').write_bytes(battery)
    shots = {}
    for name, path in [('upper', UPPER), ('lower', LOWER), ('recovery', UPPER)]:
        if args.case and args.case != name:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            run = Run(tmp, symbols, battery, rom=args.rom, sound=True)
            try:
                boot_track(run, shots)
                result = play(run, path, shots, faults=name == 'recovery')
                report['runs'][name] = result
                written = run.restart()
                assert written[:0x40] == battery[:0x40]
                assert written[0x80:0xc0] == battery[0x80:0xc0]
                fresh = written[0x60:0x72]
                assert fresh[:3] == b'MX\x05' and fresh[12] == 2 and fresh[15] == 1
                assert crc_hqx(fresh[1:16], 0xffff) == int.from_bytes(fresh[16:18], 'little')
                run.track_list(0)
                run.page(LIST, FIRST_RUN_CURSOR)
                assert run.g.memory[run.symbols['saves'] + 5] == 1
                run.press('up')
                run.press('a')
                run.page(LIST, 2)  # Track 03 has its own implementation.
                print(name, result, flush=True)
            except BaseException:
                run.g.screen.image.resize((480, 432), Image.Resampling.NEAREST).save(args.out / f'{name} failure.png')
                raise
            finally:
                run.g.stop(save=False)
    (args.out / 'replay.json').write_text(json.dumps(report, indent=2) + '\n')
    names = [
        'Snow Ball', 'Cracking ground', 'Sweep', 'Falling debris',
        'Fork approach', 'Under cover', 'Committed jump', 'Broken clock',
        'Storm gains after clipping the sweep', 'Max regains ground', 'Storm catch',
        'Safe approach', 'Opening ahead', 'Storm falls away',
    ]
    names = [name for name in names if name in shots]
    sheet = Image.new('RGB', (960, 316 * ((len(names) + 2) // 3)), '#191624')
    d = ImageDraw.Draw(sheet)
    for i, title in enumerate(names):
        x, y = (i % 3) * 320, (i // 3) * 316
        sheet.paste(shots[title].resize((320, 288), Image.Resampling.NEAREST), (x, y))
        d.text((x + 8, y + 294), title, fill='#fff1d7')
    sheet.save(args.out / 'First Run frames.png')


if __name__ == '__main__':
    main()

"""Play the Chapter 1 ROM using joypad inputs. Read positions and LCD output for checks."""

import hashlib
import json
import re
import tempfile
from io import BytesIO

from PIL import Image
from openingplay import FPS, ROM, RideLine, Run
from prepare import ROOT, ROUTE

OUT = ROOT / 'build/replays'
GLYPHS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/-:.'!+>#*?"


def hud(run):
    tiles = run.g.memory[0, 0x9C00:0x9C14]
    return ''.join(GLYPHS[tile - 208] for tile in tiles).strip()


def play(run, mode):
    run.title()
    run.press('start')
    run.press('a')
    line = RideLine(fast=mode != 'comfortable')
    # (world position, attempted action, expected visible fall cue).
    probes = (
        {
            204: [
                ('roll', 'MISSED THE LIP'),
                ('early', 'LANDED TOO SHORT'),
                ('late', 'MISSED THE LIP'),
            ],
            418: [
                ('roll', 'GET UNDER THE LINE'),
                ('jump', 'GET UNDER THE LINE'),
                ('stand', 'STAY TUCKED LONGER'),
                ('tail', 'STAY TUCKED LONGER'),
            ],
            635: [('roll', 'BRAKE OR POP OVER')],
            856: [
                ('roll', 'MISSED THE LIP'),
                ('tap', 'LANDED TOO SHORT'),
                ('slow', 'LANDED TOO SHORT'),
            ],
            3596: [
                ('roll', 'BLOCKED / B TO CARVE'),
                ('jump', 'BLOCKED / B TO CARVE'),
                ('tuck', 'BLOCKED / B TO CARVE'),
                ('late carve', 'BLOCKED / B TO CARVE'),
            ],
            3696: [('roll', 'MISSED THE LIP')],
            4170: [('roll', 'MISSED THE LIP')],
            4290: [('roll', 'GET UNDER THE LINE')],
            5814: [('stand', 'STAY TUCKED LONGER')],
            5940: [('tap', 'LANDED TOO SHORT')],
        }
        if mode == 'misses'
        else {}
    )
    start = run.g.frame_count
    history = []
    failures = []
    shots = {}
    counts = {}
    last_attempt = None
    crash_frame = None
    attempted_jump = None
    braked_in_tuck = False
    for _ in range(12000):
        state = run.byte('chapter_state')
        x = run.word('world_x')
        mark = run.byte('mark')
        if state == 5:
            assert mark == len(ROUTE)
            break
        if state in (3, 4):
            assert last_attempt, (mode, 'unexpected fall', mark, x, hud(run))
            if crash_frame is None:
                crash_frame = run.g.frame_count
                at, kind, width = ROUTE[mark]
                action, expected = last_attempt
                run.step(3)  # The crash state leads its VBlank text upload.
                assert hud(run) == expected, (action, x, hud(run), expected)
                failures.append(dict(at=at, action=action, crash_x=x, cue=expected))
                if action in ('early', 'late', 'jump', 'tap', 'slow'):
                    assert attempted_jump is not None, (
                        'missing ollie input',
                        at,
                        action,
                    )
                    failures[-1]['takeoff_input_x'] = attempted_jump
                attempted_jump = None
                counts[at] = counts.get(at, 0) + 1
                if action in ('early', 'stand') or kind == 'block':
                    shots.setdefault(
                        action + str(at), run.g.screen.image.convert('RGB').copy()
                    )
            manual = last_attempt[0] != 'tail'
            run.step(
                1, *(['a'] if manual and run.g.frame_count - crash_frame == 10 else [])
            )
            continue
        assert state == 1, (state, mode, mark, x)
        at, kind, width = ROUTE[mark] if mark < len(ROUTE) else (9999, '', 0)
        gap = at - x
        if crash_frame is not None:
            assert gap >= 49 and run.g.frame_count - crash_frame <= 70, (gap, x, at)
            failures[-1]['retry'] = (
                'automatic' if failures[-1]['action'] == 'tail' else 'A'
            )
            failures[-1].update(
                retry_runway=gap, retry_frames=run.g.frame_count - crash_frame
            )
            crash_frame = None
        history.append(x)
        buttons = line.buttons(mark, x)
        if mode == 'comfortable' and kind != 'cross':
            # Coast between groups. Push for the takeoff, and brake lightly above cruising pace.
            if not (kind in ('log', 'grate') and gap <= 75) and len(history) > 12:
                buttons.discard('right')
                travelled = x - history[-13]
                if travelled < 15:
                    buttons.add('right')
                elif travelled > 19:
                    buttons.add('left')
            if at == 418 and 0 <= x - at <= 4:
                buttons = {'left', 'down'}
                if run.held == buttons and run.byte('shown_pose') == 47:
                    braked_in_tuck = True
        actions = probes.get(at, [])
        n = counts.get(at, 0)
        last_attempt = actions[n] if n < len(actions) else None
        if last_attempt:
            action, _ = last_attempt
            buttons = {'right'}
            if action == 'early' and 32 <= gap <= 34:
                buttons.add('a')
            if action == 'late' and gap <= 2:
                buttons.add('a')
            if action == 'jump' and gap <= 18:
                buttons.add('a')
            if action == 'tuck' and gap <= 20:
                buttons.add('down')
            if action == 'late carve' and gap <= 12:
                buttons.add('b')
            if action == 'stand' and -width // 2 < gap <= 17:
                buttons.add('down')
            if action == 'tail' and -width < gap <= 17:
                buttons.add('down')
            if action == 'tap' and 12 <= gap <= 14:
                buttons.add('a')
            if action == 'slow':
                if 57 <= gap <= 65:
                    buttons = {'left'}
                elif gap < 57:
                    buttons = {'a'} if gap <= 12 else set()
            if 'a' in buttons and 'a' not in run.held:
                attempted_jump = x
        if mode == 'full' and at == 3596:
            if -width + 4 <= gap <= 0:
                assert run.byte('shown_y') == 132, (
                    'board must follow the lower painted line'
                )
            for name, distance in [('approach', 85), ('entry', 47), ('passing', -12)]:
                if gap <= distance and name not in shots:
                    shots[name] = run.g.screen.image.convert('RGB').copy()
        run.step(1, *buttons)
    else:
        raise AssertionError(('timeout', mode, mark, x))
    assert len(failures) == sum(map(len, probes.values())), failures
    if mode == 'comfortable':
        assert braked_in_tuck, 'braking under the flags must keep the tuck pose'
    frames = run.g.frame_count - start
    for _ in range(900):
        if run.byte('chapter_state') == 8:
            break
        run.step(1)
    else:
        raise AssertionError('missing handoff')
    run.press('start')
    assert (run.byte('chapter_state'), run.byte('mind_room')) == (9, 0)
    if shots:
        sheet = Image.new('RGB', (160 * len(shots), 144))
        for i, im in enumerate(shots.values()):
            sheet.paste(im, (160 * i, 0))
        sheet.save(OUT / f'skate-{mode}.png')
    return dict(seconds=round(frames / FPS, 2), cleared=mark, falls=failures)


def first_grate_window(run):
    """Repeat one approach with one-frame taps. Coast out to measure the rim penalty."""
    run.title()
    run.press('start')
    run.press('a')
    for _ in range(150):
        if run.word('world_x') >= 150:
            break
        run.step(1, 'right')
    else:
        raise AssertionError('never reached the grate approach')
    point = BytesIO()
    run.g.save_state(point)
    results = {}
    for lead in range(0, 41):
        point.seek(0)
        run.g.load_state(point)
        run.held = {'right'}
        popped = False
        for _ in range(80):
            x = run.word('world_x')
            if run.byte('chapter_state') == 3:
                run.step(3)
                results[lead] = hud(run)
                break
            if run.byte('mark') == 1:
                run.step(3)
                label = hud(run)
                before = run.word('world_x')
                run.step(12)
                results[lead] = (label, run.word('world_x') - before)
                break
            if not popped and x >= 204 - lead:
                run.step(1, 'right', 'a')
                popped = True
            else:
                run.step(1, 'right')
        else:
            raise AssertionError(('grate window timeout', lead))
    coast = [
        v[1]
        for v in results.values()
        if isinstance(v, tuple) and v[0] != 'ROUGH LANDING'
    ]
    rim = [
        v[1]
        for v in results.values()
        if isinstance(v, tuple) and v[0] == 'ROUGH LANDING'
    ]
    assert min(coast) > max(rim), results
    assert results[0] == 'MISSED THE LIP' and results[32] == 'LANDED TOO SHORT', results
    return dict(clean_coast_px=min(coast), rim_coast_px=max(rim), measured_frames=12)


if __name__ == '__main__':
    syms = {
        m[1]: int(m[2], 16)
        for m in re.finditer(r'DEF _(\w+) 0x(\w+)', ROM.with_suffix('.noi').read_text())
    }
    OUT.mkdir(exist_ok=True)
    report = {'sha256': hashlib.sha256(ROM.read_bytes()).hexdigest()}
    for mode in ('full', 'comfortable', 'misses', 'tap_window'):
        with tempfile.TemporaryDirectory() as tmp:
            run = Run(tmp, syms)
            try:
                report[mode] = (
                    first_grate_window(run) if mode == 'tap_window' else play(run, mode)
                )
            finally:
                run.g.stop(save=False)
        print(mode, report[mode], flush=True)
    assert report['comfortable']['seconds'] > report['full']['seconds'] + 8
    (OUT / 'skate.json').write_text(json.dumps(report, indent=2) + '\n')

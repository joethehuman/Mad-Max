"""Controller replays for the opening, battery journals and campaign handoff."""
from binascii import crc_hqx
from pathlib import Path
import hashlib
import json
import re
import tempfile
import shutil

import numpy as np
from pyboy import PyBoy
from prepare import ROOT, ROUTE

MAIN, NEW, CONTINUE, SLOT, LIST, END, ERASE = range(1, 8)
ROM = ROOT / 'build/Mad Max - Chapters 1 and 2.gbc'
FPS = 262144 / 4389


def skate_home(step, byte, world_x, stop_at_mark=None):
    """Play the existing road with the same push, ollie, tuck and brake inputs as a handheld."""
    braked = set()
    for _ in range(14000):
        state, mark = byte('chapter_state'), byte('mark')
        if stop_at_mark is not None and mark >= stop_at_mark:
            step(4)  # Let the crossing and its journal commit finish on screen.
            return
        if state == 8:
            step(6)
            return
        if state in (5, 6, 7):
            step(1)
            continue
        assert state == 1, ('unexpected ride state', state, mark, world_x())
        buttons = ['right']
        if mark < len(ROUTE):
            at, kind, width = ROUTE[mark]
            gap = at - world_x()
            if kind in ('grate', 'log') and -8 <= gap <= 18:
                buttons.append('a')
            if kind in ('flag', 'branch') and -width-2 <= gap <= 9:
                buttons.append('down')
            if kind == 'cross' and 0 <= gap <= 22 and mark not in braked:
                step(10, 'left')
                braked.add(mark)
                continue
        step(1, *buttons)
    raise AssertionError('ride did not reach the handoff')


def dedication_visible(g):
    pixels = g.screen.ndarray
    return (tuple(pixels[0, 0, :3]) == (32, 40, 56)
            and np.any(pixels[121:129, 16:144, 0] >= 240)
            and len(np.unique(pixels[33:86:4, 34:121:4, 0])) >= 5)


class Run:
    def __init__(self, directory, symbols, battery=None):
        self.symbols = symbols
        self.cart = Path(directory) / 'review.gbc'
        self.ram = self.cart.with_suffix('.gbc.ram')
        shutil.copyfile(ROM, self.cart)
        if battery is not None:
            self.ram.write_bytes(battery)
        self.boot()

    def boot(self):
        self.g = PyBoy(str(self.cart), window='null', cgb=True, sound_emulated=False)
        self.g.set_emulation_speed(0)
        self.held = set()

    def byte(self, key):
        return self.g.memory[self.symbols[key]]

    def word(self, key):
        return self.byte(key) | self.g.memory[self.symbols[key]+1] << 8

    def step(self, n, *buttons):
        buttons = set(buttons)
        for b in self.held-buttons:
            self.g.button_release(b)
        for b in buttons-self.held:
            self.g.button_press(b)
        self.held = buttons
        self.g.tick(n, True, False)

    def press(self, button):
        self.step(3)
        self.step(5, button)
        self.step(12)

    def page(self, expected, cursor=None):
        assert self.byte('chapter_state') == 0 and self.byte('opening_page') == expected, (
            'page', expected, self.byte('chapter_state'), self.byte('opening_page'))
        if cursor is not None:
            assert self.byte('opening_cursor') == cursor, ('cursor', cursor, self.byte('opening_cursor'))

    def title(self):
        self.step(270)
        self.page(MAIN)

    def ride(self, mark=None):
        skate_home(self.step, self.byte, lambda: self.word('world_x'), mark)

    def pause_and_exit(self):
        self.press('start')
        self.press('b')
        self.page(MAIN, 1)

    def restart(self):
        self.g.stop(save=True)
        battery = self.ram.read_bytes()
        self.boot()
        self.title()
        return battery

    def manage(self, slot):
        self.page(MAIN, 1)
        self.press('a')
        self.page(CONTINUE)
        if self.byte('opening_cursor') != slot:
            self.press('down')
        self.press('a')
        self.page(SLOT, 0)

    def track_list(self, slot):
        self.manage(slot)
        self.press('down')
        self.press('a')
        self.page(LIST)

    def journal(self, slot):
        # A fresh emulator has the SRAM gate shut. Inspect battery bytes on disk
        # after a real power-off, never by changing a live mapper register.
        start = 0x40 + 0x40 * slot
        return self.ram.read_bytes()[start:start+64]


def timing(run, skip=None):
    for _ in range(250):
        run.step(1)
        if dedication_visible(run.g):
            break
    else:
        raise AssertionError('dedication never appeared on the LCD')
    first = run.g.frame_count
    if skip:
        run.step(12)
        for _ in range(4):
            run.step(1, skip)
            if not dedication_visible(run.g):
                break
        else:
            raise AssertionError(f'{skip} did not skip the visible dedication promptly')
        run.step(60, skip)
        run.page(MAIN, 0)
        run.step(5)
        run.press(skip)
        run.page(NEW, 0)
        return
    while dedication_visible(run.g):
        assert run.g.frame_count - first <= 153
        run.step(1)
    frames = run.g.frame_count - first
    assert 149 <= frames <= 151, ('visible dedication duration', frames)
    run.step(12)
    run.page(MAIN, 0)
    return frames


def two_slots(run):
    run.title()
    run.press('a'); run.page(NEW, 0)
    run.press('a')
    assert run.byte('chapter_state') == 1 and run.word('world_x') == 34
    run.pause_and_exit()
    run.track_list(0); run.page(LIST, 0)
    for i in range(1, 6):
        run.press('down')
        run.press('start')
        run.page(LIST, i)
    for _ in range(3): run.press('b')
    run.page(MAIN, 1)

    run.press('up'); run.press('a'); run.page(NEW, 1)
    # Occupied Slot 1 needs an explicit erase. A held confirm defaults to keeping it.
    run.press('up'); run.press('a'); run.page(ERASE, 0)
    run.step(45, 'a'); run.page(NEW, 0)
    run.step(3); run.press('down'); run.press('a')
    run.ride(1)
    original = run.restart()
    slot_two = run.journal(1)
    run.manage(1); run.press('a')
    assert (run.byte('chapter_state'), run.byte('mark'), run.word('world_x')) == (1, 1, ROUTE[0][0]+ROUTE[0][2]+3), (run.byte('chapter_state'), run.byte('mark'), run.word('world_x'), slot_two.hex())
    run.pause_and_exit()

    run.manage(0); run.press('a')
    assert run.byte('mark') == 0
    run.ride()
    run.press('start')
    assert run.byte('chapter_state') == 9 and run.byte('mind_room') == 0
    while run.word('mind_x') < 86: run.step(1, 'right')
    run.step(12); run.press('up'); run.press('a')
    assert run.word('mind_flags') & 1
    run.pause_and_exit()
    advanced = run.restart()
    assert run.journal(1) == slot_two
    run.manage(0); run.press('a')
    saved_x = run.word('mind_x')
    assert saved_x >= 86 and run.word('mind_flags') & 1
    run.pause_and_exit()
    before_replay = run.restart()
    run.track_list(0); run.page(LIST, 1)
    run.press('up'); run.press('a')
    assert run.byte('mark') == 0 and run.word('world_x') == 34
    run.ride()
    run.press('b')
    run.page(LIST, 1)  # The handoff's second exit leads straight to the unlocked next track.
    after_replay = run.restart()
    assert before_replay == after_replay
    run.manage(0); run.press('a')
    assert run.byte('chapter_state') == 9 and run.word('mind_x') == saved_x and run.word('mind_flags') & 1
    run.pause_and_exit()
    run.track_list(1); run.page(LIST, 0); run.press('down'); run.press('a'); run.page(LIST, 1)
    assert original[0x80:0xc0] == advanced[0x80:0xc0] == slot_two
    return advanced


def legacy_record(serial, room, x, flags, y):
    record = bytearray(b'MX\x02') + serial.to_bytes(2, 'little') + bytes([room])
    record += x.to_bytes(2,'little') + flags.to_bytes(2,'little') + bytes([y, 0])
    return record + crc_hqx(record[1:], 0xffff).to_bytes(2, 'little')


def legacy(run, original, complete):
    run.title()
    run.manage(0); run.press('a')
    if complete:
        run.page(END)
    else:
        assert run.byte('chapter_state') == 9 and run.byte('mind_room') == 2
        assert (run.word('mind_x'), run.byte('mind_y'), run.word('mind_flags')) == (471, 76, 31)
        run.pause_and_exit()
        assert run.restart()[:64] == original[:64]
    if complete: run.press('b')
    run.press('up'); run.press('a'); run.page(NEW, 1)
    run.press('up'); run.press('a'); run.page(ERASE, 0)
    run.press('down'); run.press('a'); run.page(NEW, 0)
    after = run.restart()
    run.page(MAIN, 0)  # The still-intact v2 records must not resurrect an erased slot.
    assert after[:64] == original[:64]


def main():
    symbols = {m[1]:int(m[2],16) for m in re.finditer(r'DEF _(\w+) 0x(\w+)', ROM.with_suffix('.noi').read_text())}
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        def test(name, exercise, *args, battery=None):
            directory = Path(tmp)/name; directory.mkdir()
            run = Run(directory, symbols, battery)
            try:
                value = exercise(run, *args)
                results[name] = 'passed'
                print(name, 'passed', flush=True)
                return value
            finally:
                run.g.stop(save=False)
        frames = test('dedication-timeout', timing)
        for key in ('a','start'):
            test('held-skip-'+key, timing, key)
        battery = test('two-slots-checkpoints-locks-and-replay', two_slots)
        for complete in (False, True):
            old = bytearray(b'\xff' * 8192)
            old[:14] = legacy_record(65535, 0, 39, 0, 116)
            old[32:46] = legacy_record(0, 2, 471, 31 | (1024 if complete else 0), 76)
            test('legacy-clear' if complete else 'legacy-checkpoint', legacy, old, complete, battery=old)

        # Invalidate the newest commit marker (simulated power cut) or CRC in
        # a copy of Slot 2. Its older copy is the initial, unadvanced ride.
        base = max((0x80, 0xa0), key=lambda p: int.from_bytes(battery[p+3:p+5], 'little'))
        def fallback(run):
            run.title(); run.manage(1); run.press('a')
            assert run.word('world_x') == 34 and run.byte('mark') == 0
            run.pause_and_exit(); run.manage(0); run.press('a')
            assert run.byte('chapter_state') == 9 and run.word('mind_flags') & 1
        for offset, name in [(0, 'interrupted-write'), (15, 'damaged-crc')]:
            damaged = bytearray(battery); damaged[base+offset] ^= 0xff
            test(name, fallback, battery=damaged)
    report = dict(sha256=hashlib.sha256(ROM.read_bytes()).hexdigest(),
                  visible_frames=frames, seconds=round(frames/FPS,3), checks=results)
    out=ROOT/'build/replays';out.mkdir(exist_ok=True)
    (out/'opening.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()

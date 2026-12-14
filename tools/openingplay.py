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
ROM = ROOT / 'build/Mad Max.gbc'
FPS = 262144 / 4389


class RideLine:
    """Controller inputs for rolling through gravel or ollieing the fast line."""
    def __init__(self, fast=False):
        self.fast = fast

    def buttons(self, mark, x):
        if mark >= len(ROUTE):
            return {'right'}
        at, kind, width = ROUTE[mark]
        distance = at-x
        if kind == 'clear':
            return {'right'}
        if kind == 'bird':
            return {'right','b'} if distance<=25 else {'right'}
        if kind == 'rough' and not self.fast:
            return {'right'}
        # Leave both wheels time to clear the far rim. Releasing A at the
        # leading edge shortens the arc at a narrow seam or gravel patch.
        hold_until = -18 if width>=30 else -3
        return {'right','a'} if hold_until <= distance <= 17 else {'right'}


def skate_home(step, byte, world_x, stop_at_mark=None, fast=False):
    line = RideLine(fast)
    for _ in range(7000):
        state, mark = byte('chapter_state'), byte('mark')
        if stop_at_mark is not None and mark >= stop_at_mark:
            step(4)  # Let the crossing and its journal commit finish on screen.
            return
        if state == 8:
            step(6)
            return
        if state in (5, 6, 7):
            step(1,*(['a'] if state==5 and _%12==3 else []))
            continue
        assert state == 1, ('unexpected ride state', state, mark, world_x())
        if byte('field_pending'):
            step(3);step(5,'a');step(3)
            continue
        step(1, *line.buttons(mark, world_x()))
    raise AssertionError('ride did not reach the handoff')


def dedication_visible(g):
    pixels = g.screen.ndarray
    return (tuple(pixels[0, 0, :3]) == (32, 40, 56)
            and np.any(pixels[121:129, 16:144, 0] >= 240)
            and len(np.unique(pixels[33:86:4, 34:121:4, 0])) >= 5)


class Run:
    def __init__(self, directory, symbols, battery=None, *, rom=None, sound=False):
        self.symbols = symbols
        self.cart = Path(directory) / 'review.gbc'
        self.ram = self.cart.with_suffix('.gbc.ram')
        self.sound = sound
        shutil.copyfile(rom if rom is not None else ROM, self.cart)
        if battery is not None:
            self.ram.write_bytes(battery)
        self.boot()

    def boot(self):
        self.g = PyBoy(str(self.cart), window='null', cgb=True, sound_emulated=self.sound)
        self.g.set_emulation_speed(0)
        self.held = set()

    def variable_byte(self, address):
        # Linker symbols in switchable WRAM live in bank 1. During a raster
        # film the CPU can briefly select a different bank for its sound queue.
        if 0xd000 <= address < 0xe000:
            return self.g.memory[1, address]
        return self.g.memory[address]

    def byte(self, key):
        return self.variable_byte(self.symbols[key])

    def word(self, key):
        return self.byte(key) | self.variable_byte(self.symbols[key]+1) << 8

    def step(self, n, *buttons):
        buttons = set(buttons)
        for b in self.held-buttons:
            self.g.button_release(b)
        for b in buttons-self.held:
            self.g.button_press(b)
        self.held = buttons
        self.g.tick(n, True, self.sound)

    def press(self, button):
        self.step(3)
        self.step(5, button)
        self.step(12)

    def intro(self, track, capture=lambda name: None):
        """A directional hold alone must never dismiss or move an entrance."""
        for _ in range(1800):
            if self.byte('intro_active') == track:
                break
            self.step(1)
        self.step(12)
        assert self.byte('intro_active') == track, ('missing chapter card', track)
        assert self.g.memory[0xff40]&0x20 and self.g.memory[0xff4a]==120
        assert self.g.memory[0xff43]==0
        capture(f'intro-{track}')
        view=self.g.screen.ndarray.copy()
        self.step(90, 'right')
        assert self.byte('intro_active')==track and np.array_equal(view, self.g.screen.ndarray)
        self.step(2)
        self.step(1, 'a')
        for _ in range(8):
            if not self.byte('intro_active'):break
            self.step(1,'a')
        self.step(2)
        assert not self.byte('intro_active') and not self.byte('mind_vblank_overrun')
        assert not (self.g.memory[0xff40]&0x20) or track in (3,5)
        # The first field after release must show the same actor and set.
        # Only the 14x3 title footprint and bottom strip can change.
        world = self.g.screen.ndarray[:120].copy()
        world[8:32, 8:120] = view[8:32, 8:120]
        assert np.array_equal(view[:120], world), ('entrance jumped', track)
        capture(f'play-{track}')

    def check_prompt(self):
        """The same visible page must survive idle time and every non-A control."""
        for _ in range(120):
            if self.byte('field_pending'):
                break
            self.step(1)
        self.step(4)
        def page():
            assert self.byte('field_pending') and self.g.memory[0xff40] & 0x20
            assert self.g.memory[0, 0x9c05] == 239  # A beside the speaker or guidance tab.
            return (self.g.memory[0xff4a], *(bytes(self.g.memory[0, row:row+20])
                    for row in (0x9c00,0x9c20,0x9c40)))
        original=page()
        self.step(270)
        assert page()==original
        for button in ('b','start','select','up','down','left','right'):
            self.step(4,button)
            assert page()==original,button
        self.step(3)

    def page(self, expected, cursor=None):
        assert self.byte('chapter_state') == 0 and self.byte('opening_page') == expected, (
            'page', expected, self.byte('chapter_state'), self.byte('opening_page'))
        if cursor is not None:
            assert self.byte('opening_cursor') == cursor, ('cursor', cursor, self.byte('opening_cursor'))

    def title(self):
        self.step(270)
        self.page(MAIN)

    def ride(self, mark=None, fast=False):
        skate_home(self.step, self.byte, lambda: self.word('world_x'), mark, fast)

    def pause_and_exit(self):
        if self.byte('field_pending'):self.press('a')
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
        self.press('down'); self.press('a')
        self.page(CONTINUE)
        if self.byte('opening_cursor') != slot:
            self.press('down')
        self.press('a')
        self.page(LIST)

    def track_list(self, slot):
        self.manage(slot)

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
    began = run.g.frame_count
    run.ride()
    slow_frames = run.g.frame_count - began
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
    began = run.g.frame_count
    run.ride(fast=True)
    fast_frames = run.g.frame_count - began
    assert slow_frames - fast_frames > 120, (slow_frames, fast_frames)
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


def ride_battery(version, marks):
    battery = bytearray(b'\xff' * 8192)
    for slot, mark in enumerate(marks):
        # Slot 1 in town, Slot 2 at the last checkpoint of the original course.
        record = bytearray(b'MX') + bytes([version, 7, 0, 0])
        record += bytes([39, 0, 0, 0, 116, slot, 0, mark, 1])
        record += crc_hqx(record[1:], 0xffff).to_bytes(2, 'little')
        start = 0x40 + slot * 64
        battery[start:start+17] = record
    return bytes(battery)


def migrated_ride(run, original, targets):
    run.title()
    for slot, expected in enumerate(targets):
        run.manage(slot); run.press('a')
        at, kind, width = ROUTE[expected-1]
        margin = 6 if kind in ('flag','branch') else 16 if kind=='block' else 3
        assert run.byte('mark') == expected and run.word('world_x') == at+width+margin
        run.ride(expected+1)
        run.pause_and_exit()
    written = run.restart()
    for slot, previous in enumerate(targets):
        start = 0x40 + slot*64
        assert written[start:start+17] == original[start:start+17]
        assert written[start+32:start+35] == b'MX\x05'
        assert written[start+45] == previous+1
    return written


def interrupted_migration(run, interrupted_slot):
    run.title()
    for slot, old_mark in enumerate((17, 39)):
        run.manage(slot); run.press('a')
        expected = old_mark if slot == interrupted_slot else old_mark+1
        assert run.byte('mark') == expected
        run.pause_and_exit()


def missed_inputs(run):
    """Miss a drain, overhead line, cable and wide jump, then recover each from the road."""
    run.title(); run.press('a'); run.press('a')
    # Re-press A four frames before touchdown, then release it. The buffered
    # edge should launch the next ollie without a second airborne jump.
    run.step(1, 'a'); run.step(18)
    descent = run.byte('shown_y')
    run.step(1, 'a'); run.step(2)
    nearly_down = run.byte('shown_y')
    run.step(8)
    assert descent < nearly_down and run.byte('shown_y') < descent
    run.step(30)
    line = RideLine(fast=True)
    failed = {}
    short_pop = False
    for _ in range(2000):
        mark, state, x = run.byte('mark'), run.byte('chapter_state'), run.word('world_x')
        if mark >= 6:
            break
        if state == 3:
            failed.setdefault(mark, run.g.frame_count)
            buttons = {'a'} if run.g.frame_count-failed[mark] == 9 else set()
        elif state == 4:
            assert run.g.frame_count-failed[mark] < 70
            buttons = set()
        else:
            assert state == 1
            buttons = line.buttons(mark, x)
            if mark in (0,1,2) and mark not in failed:
                buttons = {'right'}
            if mark == 3 and mark not in failed:
                buttons = {'right'}
                if not short_pop and x >= ROUTE[mark][0]-16:
                    buttons.add('a')
                    short_pop = True
        run.step(1, *buttons)
    assert run.byte('mark') == 6 and set(failed) == {0,1,2,3} and short_pop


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
        test('ride-failures-and-quick-retries', missed_inputs)
        v4 = ride_battery(4, (19, 35))
        test('v4-town-and-last-checkpoint', migrated_ride, v4, (21,39), battery=v4)
        v3 = ride_battery(3, (9, 22))
        migrated = test('v3-town-and-last-checkpoint', migrated_ride, v3, (17,39), battery=v3)
        for slot in (0, 1):
            damaged = bytearray(migrated)
            damaged[0x60 + slot*64] = 0  # A power cut between the body write and commit marker.
            test('interrupted-v5-slot-'+str(slot+1), interrupted_migration, slot, battery=damaged)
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

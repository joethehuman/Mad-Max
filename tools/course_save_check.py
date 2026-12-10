"""Exercise both tape slots, cold starts and old journal import through menus."""
from binascii import crc_hqx
from pathlib import Path
import argparse
import re
import tempfile
from openingplay import MAIN, NEW, LIST, Run
from prepare import ROUTE
from course_puzzles import old_tape, wait
from storm_course_play import CHASING, drive

def choose_continue(r,slot):
    r.page(MAIN,1);r.press('a')
    if r.byte('opening_cursor')!=slot:r.press('down')
    r.press('a');r.page(LIST)

def difficulty(r, key):
    page=r.byte('opening_page')
    original=r.byte('opening_cursor')
    while r.byte('opening_cursor')!=(2 if page==NEW else 6):r.press('down')
    r.press(key)
    while r.byte('opening_cursor')!=original:r.press('up')

def enter_storm(r,track):
    for _ in range(1200):
        if r.byte('campaign_track')==track and r.byte('run_state')==CHASING:return
        if r.byte('story_holding'):r.press('a')
        else:r.step(1)
    raise AssertionError('storm entrance timed out')

def storm_cold_start(rom,symbols,track,anchor):
    class CheckpointReached(Exception):
        pass
    class StormRun(Run):
        watch=False
        def step(self,n,*buttons):
            super().step(n,*buttons)
            if self.watch and self.byte('run_support')==anchor:
                self.watch=False
                raise CheckpointReached
    with tempfile.TemporaryDirectory() as folder:
        r=StormRun(folder,symbols,rom=rom,battery=old_tape(track-1))
        try:
            r.title();choose_continue(r,0);difficulty(r,'right');r.press('a')
            enter_storm(r,track)
            r.watch=True
            try:drive(r,track==6)
            except CheckpointReached:pass
            else:raise AssertionError(('missed checkpoint',track,anchor))
            r.step(16);r.restart();choose_continue(r,0);r.press('a')
            enter_storm(r,track)
            assert (r.byte('run_support'),r.byte('course_assist'))==(anchor,1)
            print('Easy cold Continue on track',track,'restored ledge',anchor)
        finally:r.g.stop(save=False)

def previous_review_journals(rom, symbols):
    """Check both old puzzle locations, a mixed-version pair and an interrupted first write."""
    tape = bytearray(8192)
    for slot,cleared in enumerate((1,4)):
        # The two December 8 review slots were 64-byte record pairs. The checksum
        # covers [1,37), with seven mirror bytes at 27..33 and difficulty at 34.
        row = bytearray(39)
        row[:19] = bytes((77,88,10,10,0,7,93,0,1,0x20,80,slot,cleared,0,1,6,11,2,1))
        row[27:34] = bytes((7,35,11,21,9,18,6))
        row[34:37] = bytes((1,1,2))
        row[37:] = crc_hqx(row[1:37],65535).to_bytes(2,'little')
        base = 0x100+128*slot
        tape[base:base+len(row)] = row

    def assert_import(r, slot, cleared):
        start = symbols['saves'] + 13*slot
        state = r.g.memory[start:start+13]
        assert state[0:2] == [1,cleared] and state[3:7] == [0,112,28,0], state
        assert state[7:13] == [0,0x20,0,0,0,1], state

    with tempfile.TemporaryDirectory() as folder:
        r = Run(folder,symbols,battery=tape,rom=rom)
        try:
            r.title()
            assert_import(r,0,1); assert_import(r,1,4)
            choose_continue(r,0)
            assert r.byte('course_assist')==1
            difficulty(r,'left')  # A legitimate tape write; only slot one's mode changed.
            mixed = r.restart()
            assert mixed[0x100:0x140] == tape[0x100:0x140]
            assert mixed[0x142] == 12 and mixed[0x180:0x200] == tape[0x180:0x200]
            choose_continue(r,0)
            assert r.byte('course_assist')==0
            assert_import(r,1,4)
        finally: r.g.stop(save=False)
    interrupted = bytearray(mixed)
    interrupted[0x140] = 0  # Power was lost before the journal's final magic byte.
    with tempfile.TemporaryDirectory() as folder:
        r = Run(folder,symbols,battery=interrupted,rom=rom)
        try:
            r.title(); assert_import(r,0,1)
            choose_continue(r,0)
            assert r.byte('course_assist')==1
        finally: r.g.stop(save=False)
    print('Both prior-review slots imported. A torn first v12 record recovered the original Easy tape.')

    # The old coda can already be owed at power-off. Continue it, then pay the
    # clear once when the film finishes, even though its former room was retired.
    for slot, track in ((0,2),(1,5)):
        owed = bytearray(tape)
        start = 0x100+128*slot
        owed[start+26] = track
        owed[start+37:start+39] = crc_hqx(owed[start+1:start+37],65535).to_bytes(2,'little')
        with tempfile.TemporaryDirectory() as folder:
            r = Run(folder,symbols,battery=owed,rom=rom)
            try:
                r.title(); choose_continue(r,slot); r.press('a')
                for _ in range(2 if track==5 else 1):
                    wait(r,lambda:r.byte('story_holding'));r.press('a')
                wait(r,lambda: r.byte('campaign_track') == track+1,limit=2200)
                r.restart()
                assert r.g.memory[symbols['saves']+13*slot+1] == track
                assert r.g.memory[symbols['pending_tracks']+slot] == 0
            finally: r.g.stop(save=False)
    print('Both owed puzzle codas resumed and unlocked the following chapter across a cold boot.')



def check(rom):
    symbols={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text(),re.M)}
    previous_review_journals(rom,symbols)
    # Prior v9 slot 1 is at the handoff to Vecna's Mind. Slot 2 is empty.
    old=bytearray(29);old[:5]=bytes((77,88,9,2,0))
    old[5]=6;old[6]=64;old[10]=116;old[12]=4;old[14]=1
    old[15:19]=bytes((3,15,1,1))
    old[27:29]=crc_hqx(old[1:27],65535).to_bytes(2,'little')
    battery=bytearray(8192);battery[64:93]=old
    with tempfile.TemporaryDirectory() as folder:
        r=Run(folder,symbols,rom=rom,battery=battery)
        try:
            r.title();r.page(MAIN,1)
            assert r.g.memory[symbols['saves']+1]==4
            r.press('up');r.press('a');r.page(NEW,1)
            difficulty(r,'left');r.press('a');r.step(15)
            assert r.byte('active_slot')==1 and r.byte('course_assist')==1
            r.ride(9,fast=True)
            original=r.restart()
            assert original[64:93]==old
            choose_continue(r,1);r.press('a');r.step(15)
            assert (r.byte('mark'),r.word('world_x'))==(9,ROUTE[8][0]+ROUTE[8][2]+16)
            r.pause_and_exit();choose_continue(r,1);difficulty(r,'left')
            r.restart();choose_continue(r,1);r.press('a')
            assert r.byte('course_assist')==0 and r.byte('mark')==0 and r.word('world_x')==34
            r.pause_and_exit();choose_continue(r,0);r.press('a')
            for _ in range(300):
                if r.byte('campaign_track')==5:break
                r.step(1)
            assert r.byte('campaign_track')==5
            print('v9 tape retained four clears; independent Easy tape cold-resumed at its first checkpoint; switching to Hard restored school after power cycle.')
        finally:r.g.stop(save=False)
    for track,anchors in ((4,(6,14,21,29)),(6,(8,15,23,33))):
        for anchor in anchors:storm_cold_start(rom,symbols,track,anchor)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);check(p.parse_args().rom)

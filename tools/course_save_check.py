"""Exercise both tape slots, cold starts and old journal import through menus."""
from binascii import crc_hqx
from pathlib import Path
import argparse
import re
import tempfile
from openingplay import MAIN, NEW, SLOT, Run
from course_puzzles import old_tape, wait
from storm_course_play import CHASING, drive

def choose_continue(r,slot):
    r.page(MAIN,1);r.press('a')
    if r.byte('opening_cursor')!=slot:r.press('down')
    r.press('a');r.page(SLOT,0)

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
            r.title();choose_continue(r,0);r.press('right');r.press('a')
            wait(r,lambda:r.byte('campaign_track')==track and r.byte('run_state')==CHASING)
            r.watch=True
            try:drive(r,track==6)
            except CheckpointReached:pass
            else:raise AssertionError(('missed checkpoint',track,anchor))
            r.step(16);r.restart();choose_continue(r,0);r.press('a')
            wait(r,lambda:r.byte('campaign_track')==track and r.byte('run_state')==CHASING)
            assert (r.byte('run_support'),r.byte('course_assist'))==(anchor,1)
            print('Easy cold Continue on track',track,'restored ledge',anchor)
        finally:r.g.stop(save=False)

def check(rom):
    symbols={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text(),re.M)}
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
            r.press('left');r.press('a');r.step(15)
            assert r.byte('active_slot')==1 and r.byte('course_assist')==1
            r.ride(11,fast=True)
            original=r.restart()
            assert original[64:93]==old
            choose_continue(r,1);r.press('a');r.step(15)
            assert (r.byte('mark'),r.word('world_x'))==(11,2010)
            r.pause_and_exit();choose_continue(r,1);r.press('left')
            r.restart();choose_continue(r,1);r.press('a')
            assert r.byte('course_assist')==0 and r.byte('mark')==0 and r.word('world_x')==34
            r.pause_and_exit();choose_continue(r,0);r.press('a')
            for _ in range(300):
                if r.byte('campaign_track')==5:break
                r.step(1)
            assert r.byte('campaign_track')==5
            print('v9 tape retained four clears; independent Easy tape cold-resumed at the Hawk; switching to Normal restored school after power cycle.')
        finally:r.g.stop(save=False)
    for track,anchors in ((4,(13,24)),(6,(15,28))):
        for anchor in anchors:storm_cold_start(rom,symbols,track,anchor)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);check(p.parse_args().rom)

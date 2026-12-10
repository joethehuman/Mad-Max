"""Independent player-facing routes through the cassette menu.

Uses private, synthetic battery images only. Run with ModRetro PyBoy Python:
    python tools/menu-flow.py 'build/Mad Max.gbc' /tmp/menu-frames
"""
from argparse import ArgumentParser
from binascii import crc_hqx
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import openingplay as menu

p=ArgumentParser(description=__doc__)
p.add_argument('rom',type=Path)
p.add_argument('frames',type=Path)
a=p.parse_args()
s={k:int(v,16) for k,v in re.findall(
    r'^DEF _(\w+) 0x(\w+)',a.rom.with_suffix('.noi').read_text(),re.M)}
a.frames.mkdir(parents=True,exist_ok=True)
errors=[]

def tape(cleared):
    r=bytearray((77,88,12,1,0,0,39,0,0,0,116,0,cleared,0,1,0,0,0,0))
    r+=bytes((7,3,0,0,0,0,0,0))  # West corridor checkpoint, full hearts, no pending film.
    r+=bytes(7)+bytes((1,0,0))   # Reserved bytes, Easy mode, no runner checkpoints.
    r+=crc_hqx(r[1:],0xffff).to_bytes(2,'little')
    result=bytearray(8192); result[0x100:0x100+len(r)]=r
    return result

def attempt(label, battery, function, last_play=None):
    with TemporaryDirectory(prefix='menu-check-') as d:
        r=menu.Run(d,s,battery,rom=a.rom.resolve())
        assert r.cart.read_bytes()==a.rom.read_bytes()
        try:
            r.title()
            function(r)
        except AssertionError as error:
            errors.append(label)
            print('FAIL',label,repr(error))
            suffix='failure'
        else:
            suffix='pass'
            print('PASS',label)
        finally:
            r.step(5)
            r.g.screen.image.save(a.frames/f'{label}-{suffix}.png')
            r.g.stop(save=True)
        if battery is not None:
            expected=battery.copy()
            if last_play is not None:
                expected[0x200]=last_play|((15-last_play)<<4)
            assert r.ram.read_bytes()==expected, ('browse/test changed checkpoint',label)

def respect_preview(r):
    r.press('up'); r.page(1,2)
    r.press('a'); r.page(9,0)
    r.press('a'); r.page(2,0)
    r.press('b'); r.page(9,0)
    r.press('b'); r.page(1,2)

def track_back(r):
    r.press('down'); r.page(1,2)
    r.press('a'); r.page(3,0)
    r.press('a'); r.page(5,2)
    r.press('b'); r.page(3,0)
    r.press('b'); r.page(1,2)

def next_track(r):
    r.press('down'); r.press('a'); r.press('a'); r.page(5,2)
    r.press('a')
    # Selecting the newest track uses the same west corridor checkpoint as Continue.
    assert (r.byte('chapter_state'),r.byte('pig_room'),r.byte('story_active'))==(10,2,0)

def replay_track(r):
    r.press('down'); r.press('a'); r.press('a'); r.page(5,3)
    r.press('up'); r.press('a')
    assert r.byte('campaign_track')==3 and r.byte('story_active')==7
    r.step(550)
    assert (r.byte('chapter_state'),r.byte('pig_room'),r.byte('story_active'))==(10,0,0)

attempt('fresh-preview-backs-through-liner',None,respect_preview)
attempt('title-track-list-backs-through-slot-picker',tape(2),track_back)
attempt('unlocked-track-retains-west-corridor-checkpoint',tape(2),next_track,last_play=0)
attempt('cleared-track-replays-from-hall',tape(3),replay_track,last_play=3)
print('ROM SHA-256',sha256(a.rom.read_bytes()).hexdigest())
assert not errors,errors

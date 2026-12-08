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

def tape(flags,cleared):
    r=bytearray((77,88,7,1,0,0,39,0,flags&255,flags>>8,116,0,cleared,0,1,0,0,0,0))
    r+=crc_hqx(r[1:],0xffff).to_bytes(2,'little')
    result=bytearray(8192); result[0x40:0x40+len(r)]=r
    return result

def attempt(label, battery, function):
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
            assert r.ram.read_bytes()==battery, ('browse/test changed checkpoint',label)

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
    # Do not wait out the intro: selecting existing Track 03 must start
    # at the retained gym checkpoint just like Continue → Resume.
    assert (r.byte('chapter_state'),r.byte('pig_room'),r.byte('pig_intro'))==(10,5,0), (
        r.byte('chapter_state'),r.byte('pig_room'),r.byte('pig_intro'))

def replay_track(r):
    r.press('down'); r.press('a'); r.press('a'); r.page(5,3)
    r.press('up'); r.press('a')
    assert (r.byte('chapter_state'),r.byte('pig_room'),r.byte('pig_intro'))==(10,0,1)

attempt('fresh-preview-backs-through-liner',None,respect_preview)
attempt('title-track-list-backs-through-slot-picker',tape(8192,2),track_back)
attempt('unlocked-track-retains-gym-checkpoint',tape(8192,2),next_track)
attempt('cleared-track-replays-from-hall',tape(8192,3),replay_track)
print('ROM SHA-256',sha256(a.rom.read_bytes()).hexdigest())
assert not errors,errors

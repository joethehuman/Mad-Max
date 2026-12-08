"""Native controller regressions for returning from two mind-puzzle overlays."""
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
args=p.parse_args()
symbols={k:int(v,16) for k,v in re.findall(
    r'^DEF _(\w+) 0x(\w+)',args.rom.with_suffix('.noi').read_text(),re.M)}
args.frames.mkdir(parents=True,exist_ok=True)
errors=[]

def tape(cleared,room,x,flags,y,vr,pr,stop):
    r=bytearray((77,88,7,1,0,room,x&255,x>>8,flags&255,flags>>8,y,
                 0,cleared,0,1,vr,pr,stop,0))
    r+=crc_hqx(r[1:],0xffff).to_bytes(2,'little')
    result=bytearray(8192); result[0x40:0x40+len(r)]=r
    return result

def test(label, battery, run):
    with TemporaryDirectory(prefix='mind-handoff-') as d:
        g=menu.Run(d,symbols,battery,rom=args.rom.resolve())
        assert g.cart.read_bytes()==args.rom.read_bytes()
        su='error'
        try:
            g.title()
            for expected in (3,4):
                g.press('a');g.page(expected,0)
            g.press('a');g.step(15)
            run(g)
        except AssertionError as err:
            print('FAIL',label,repr(err));errors.append(label);su='failure'
        else:
            print('PASS',label);su='pass'
        finally:
            g.g.screen.image.save(args.frames/f'{label}-{su}.png')
            g.g.stop(False)

def text(r, index):
    return bytes(r.g.memory[0,0x9c00+32*index+i] for i in range(20))

def tuner(r):
    r.press('up'); assert r.byte('mind_modal')==4, ('enter',r.byte('mind_modal'),r.byte('mind_y'),r.word('mind_x'))
    start=text(r,1)
    r.press('right'); dial=text(r,1); assert dial!=start
    r.press('start');r.press('right')
    assert r.byte('mind_modal')==2,'tuner swallowed pause'
    r.press('start');assert r.byte('mind_modal')==4 and text(r,1)==dial
    first=text(r,0)
    r.press('right');r.press('a');assert text(r,0)!=first
    r.press('start');r.press('b');r.page(1,1)

def ladder(r):
    assert r.byte('vecna_room')==5
    for _ in range(50):
        if r.byte('vecna_x')<26: break
        r.step(1,'left')
    r.press('a')
    assert r.byte('vecna_room')==4 and 113<=r.byte('vecna_y')<=119, (r.byte('vecna_room'),r.byte('vecna_y'))
    r.press('a');assert r.byte('vecna_room')==4, 'reverse ladder incorrectly warped to rim'
    for _ in range(120):
        if r.byte('vecna_y')==28:break
        r.step(1,'up')
    r.press('a');assert r.byte('vecna_room')==3

test('radio-pause-retains-live-dial-and-stage',tape(1,2,408,7,79,0,0,0),tuner)
test('mine-returns-to-foot-of-ladder',tape(4,0,39,0,116,5,63,2),ladder)
print('ROM SHA-256',sha256(args.rom.read_bytes()).hexdigest())
assert not errors,errors

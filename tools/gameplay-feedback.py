"""Exact controller checks for combat damage, quit messaging and inspection pause."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import openingplay as menu

p=ArgumentParser(description=__doc__)
p.add_argument('rom',type=Path)
p.add_argument('frames',type=Path)
a=p.parse_args()
symbols={k:int(v,16) for k,v in re.findall(
    r'^DEF _(\w+) 0x(\w+)',a.rom.with_suffix('.noi').read_text(),re.M)}
a.frames.mkdir(parents=True,exist_ok=True)
errors=[]

def dev(r,track):
    r.title()
    r.step(3,'select','start');r.step(10)
    r.page(8,0)
    for _ in range(track-1):r.press('down')
    r.press('a');r.step(225)

def run(label,track,func):
    with TemporaryDirectory(prefix='feedback-check-') as d:
        r=menu.Run(d,symbols,rom=a.rom.resolve())
        assert r.cart.read_bytes()==a.rom.read_bytes()
        try:
            dev(r,track)
            func(r)
        except AssertionError as err:
            errors.append(label);print('FAIL',label,repr(err)); suffix='failure'
        else:
            print('PASS',label); suffix='pass'
        finally:
            r.g.screen.image.save(a.frames/f'{label}-{suffix}.png');r.g.stop(save=False)

def until(r,check,max_frames,*keys):
    for _ in range(max_frames):
        if check():return
        r.step(1,*keys)
    raise AssertionError('controller sequence timed out')

def damage(r,stop_x,from_left):
    for _ in range(480):
        x=r.word('pig_x')
        mem=r.g.memory;a=symbols['pig_enemies']
        enemy_x=mem[a]|(mem[a+1]<<8)
        left=mem[a+7]
        r.step(1,*(['right'] if x<stop_x else []))
        if r.byte('pig_health')==4:
            assert r.byte('pig_cause')==1 and ((enemy_x<x)==from_left) and ((not left)==from_left), (x,enemy_x,left)
            r.step(12)
            end=r.word('pig_x')
            assert abs(x-end)>=6 and ((end>x)==from_left), ('knocked toward enemy',enemy_x,x,end)
            return
    raise AssertionError('lunge did not connect')

def quit_hint(r):
    r.press('start')
    expected=b'B  RETURN TO TITLE' if 'pig_checkpoints' in symbols else b'B TITLE / RESTART'
    assert bytes(r.g.memory[symbols['pig_lines']+42:symbols['pig_lines']+63]).split(b'\0')[0].strip()==expected
    r.press('b');r.page(1,0)

def inspect(r):
    until(r,lambda:r.byte('vecna_x')>=75,75,'right')
    r.press('a');assert r.byte('vecna_view')==6
    r.press('right')
    cel=r.byte('vecna_cel')
    r.press('start')
    r.press('right')
    assert (r.byte('vecna_view'),r.byte('vecna_cel'))==(6,cel), 'Start did not pause inspection'
    r.press('start')
    r.press('right');assert r.byte('vecna_cel')==cel+1
    r.press('start');r.press('b');r.page(1,0)

run('lunge-hits-from-right',3,lambda r:damage(r,153,False))
run('lunge-hits-from-left',3,lambda r:damage(r,211,True))
run('developer-quit-discloses-no-save',3,quit_hint)
run('spyglass-start-pauses-and-exits',5,inspect)
print('ROM SHA-256',sha256(a.rom.read_bytes()).hexdigest())
assert not errors,errors

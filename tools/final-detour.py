"""Native input-only exercise: choose the false covered fork, retry, recover and finish."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json,re,tempfile
import openingplay
import final_run_play as r

p=ArgumentParser(description=__doc__)
p.add_argument('rom',type=Path)
p.add_argument('out',type=Path)
p.add_argument('--expect-honest-cue',action='store_true')
args=p.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
symbols={k:int(v,16) for k,v in re.findall(
    r'^DEF _(\w+) 0x(\w+)',args.rom.with_suffix('.noi').read_text(),re.M)}
events={}
with tempfile.TemporaryDirectory(prefix='final-wrong-fork-') as d:
    g=r.Replay(d,symbols,rom=args.rom.resolve())
    assert g.cart.read_bytes()==args.rom.read_bytes()
    g.title()
    g.step(4,'start','select');g.step(10)
    g.page(8,0)
    for _ in range(5):g.press('down')
    g.press('a')
    r.wait_until(g,lambda:g.byte('run_state')==r.CHASING,180)
    def snap(name):
        events[name]=(g.g.frame_count,g.word('run_x'),g.byte('run_path'))
        g.g.screen.image.save(args.out/f'{name}.png')
    glyph_addr=symbols['glyphs']
    offset=(glyph_addr>>16)*16384+(glyph_addr&16383)
    glyphs=args.rom.read_bytes()[offset:].split(b'\0',1)[0]
    def hud(y):
        return bytes(glyphs[g.g.memory[0,0x9c00+32*y+i]-208] for i in range(20)).decode().strip()
    failed=False
    for _ in range(7100):
        x=g.word('run_x')
        state=g.byte('run_state')
        assert g.byte('mind_vblank_overrun')==0
        if state==r.CLEAR:
            assert failed and x>=2696,events
            snap('recovered and crossed')
            break
        if state==r.RETRY:
            assert not failed and g.byte('run_path')==r.LOWER and g.byte('run_fail')==r.FALL, (x,events)
            snap('covered route collapses')
            if args.expect_honest_cue: assert hud(1)=='UP  TAKE THE RIDGE',hud(1)
            # A is optional; natural recovery still should be quick.
            r.wait_until(g,lambda:g.byte('run_state')==r.CHASING,53)
            snap('back at safe checkpoint')
            assert events['back at safe checkpoint'][1]==1784 and 16<=events['back at safe checkpoint'][0]-events['covered route collapses'][0]<=53,events
            failed=True
            continue
        assert state==r.CHASING, (x,state)
        if not failed and 1970<=x<=1990 and 'covered warning' not in events:
            if args.expect_honest_cue: assert hud(0)=='THE COVER IS GONE',hud(0)
            snap('covered warning')
        buttons=['down'] if not failed and 1812<=x<1864 else r.controls(x,r.UPPER,False,set())
        if x in (1812,1813) and (not failed or 'ridge chosen on retry' not in events):
            snap('ridge chosen on retry' if failed else 'earlier signposted route choice')
        g.step(1,*buttons)
    else:raise AssertionError('could not complete recovered route')
    r.wait_until(g,lambda:g.byte('chapter_state')==14,175)
    g.step(120)
    snap('same hospital coda')
    assert g.byte('dev_mode')==1 and not g.ram.exists()
    g.g.stop(save=False)
print(json.dumps(dict(rom_sha256=sha256(args.rom.read_bytes()).hexdigest(),events=events),indent=2))

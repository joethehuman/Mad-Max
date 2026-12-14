"""New tape to cemetery in a private emulator, including both restart rules."""
import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path
from PIL import Image
from openingplay import FPS, RideLine, Run
from prepare import ROUTE

def ride(run, out, *, easy=False, fast=True, exercise=False, enter_mind=True, mode=None, slot=1):
    run.title()
    run.press('a')
    mode=mode or ('easy' if easy else 'hard')
    assert mode in ('hard','easy','medium') and slot in (1,2)
    easy=mode=='easy'
    if mode!='medium':
        run.press('up');run.press('left' if easy else 'right');run.press('down')
    if slot==2:run.press('down')
    run.press('a')
    assert run.byte('active_slot')==slot-1
    assert run.byte('course_assist')==('hard','easy','medium').index(mode)
    run.intro(1,lambda name:run.g.screen.image.save(out/(name+'.png')))
    assert not run.byte('field_pending') and not run.g.memory[0xff40]&0x20
    run.step(12,'right')
    assert run.word('world_x')>34 and not run.g.memory[0xff40]&0x20
    run.step(185)
    assert not (run.g.memory[0xff40]&0x20)
    line = RideLine(fast)
    frames = 0
    sample = []
    sectors = []
    starts = {0,11,24,38}
    while frames < 16000:
        state, mark, x = run.byte('chapter_state'), run.byte('mark'), run.word('world_x')
        if state==5:
            break
        if exercise and mark==42:
            # Stand upright in the cemetery to meet the incoming swallow.
            while run.byte('chapter_state')==1:
                run.step(1,'right')
            assert run.byte('chapter_state')==3 and run.byte('mark')==42
            # A late duck is still part of the attempt. Holding it through
            # the fall must leave the player on the retry card.
            run.step(26,'right','b')
            assert run.byte("chapter_state")==3
            run.step(69)
            assert run.byte("chapter_state")==3;run.press("a");run.step(20)
            expected_mark,expected_x=(42,ROUTE[41][0]+ROUTE[41][2]+16) if easy else (0,34)
            assert (run.byte('mark'),run.word('world_x'))==(expected_mark,expected_x)
            assert not (run.g.memory[0xff40]&0x20)
            return {'failed_at':mark,'restart_mark':expected_mark,'restart_x':expected_x}
        assert state==1, (state,mark,x,ROUTE[mark] if mark<len(ROUTE) else None)
        if mark in starts and mark not in sectors:
            sectors.append(mark)
        if len(sample)<4 and mark==(1,13,27,44)[len(sample)] and 35<ROUTE[mark][0]-x<65:
            sample.append(run.g.screen.image.convert('RGB').copy())
        run.step(1,*line.buttons(mark,x))
        frames+=1
    assert run.byte('chapter_state')==5 and run.byte('mark')==52
    assert len(sample)==4 and len(sectors)==4
    sheet=Image.new('RGB',(320,288))
    for i,pic in enumerate(sample): sheet.paste(pic,(i%2*160,i//2*144))
    sheet.save(out/'ride.png')
    if enter_mind:
        for _ in range(1200):
            if run.byte('chapter_state')==9:break
            run.step(1,*(["a"] if run.byte("chapter_state")==5 and _%12==2 else []))
        assert run.byte('chapter_state')==9,run.byte('chapter_state')
    return {'marks':len(ROUTE),'active_frames':frames,'seconds':round(frames/FPS,2)}

def run_checks(rom,out):
    syms={m[1]:int(m[2],16) for m in re.finditer(r'DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text())}
    out.mkdir(parents=True,exist_ok=True)
    result={'sha256':hashlib.sha256(rom.read_bytes()).hexdigest()}
    for name,options in [('clean',{}),('roll',{'fast':False}),('normal_fall',{'exercise':True}),('easy_fall',{'exercise':True,'easy':True})]:
        with tempfile.TemporaryDirectory() as folder:
            run=Run(folder,syms,rom=rom)
            try: result[name]=ride(run,out,**options)
            finally: run.g.stop(save=False)
        print(name,result[name],flush=True)
    assert result['roll']['active_frames']>result['clean']['active_frames']
    (out/'ride.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('out',type=Path)
    args=p.parse_args();run_checks(args.rom,args.out)

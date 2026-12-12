"""Drive the two authored courses through the actual cartridge using joypad inputs.

Reads movement state for timing and validation. All setup goes through the title
and its RAM-only track selector. ROM and SRAM live in a temporary directory.
"""
import argparse
import math
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from openingplay import FPS, Run

ROOT=Path(__file__).resolve().parents[1]
CHASING,RETRY,CLEAR,STORY=2,3,5,6
NONE=255
def get_rocks(final=False):
    name='last' if final else 'first'
    text=(ROOT/'src/storm_courses.h').read_text()
    if final:assert 'last_shelves' not in text
    def parse(suffix):
        rows=re.search(rf'{name}_{suffix}\[\] = \{{(.*?)\n\}};',text,re.S)[1]
        return [(int(x),int(w),int(y),k,int(p)) for x,w,y,k,p in
                re.findall(r'\{(\d+),(\d+),(\d+),(\w+),(\d+)\}',rows)]
    return parse('steps'),[] if final else parse('shelves')

def travel(t):
    return round(-8*math.cos((t&63)*math.pi/32))

def lift(t):
    return round(-8*math.cos((t&127)*math.pi/64))

def surface(rock,t):
    x,w,y,kind,p=rock
    if kind=='MOVER':x+=travel(p+t)
    if kind=='LIFT':y+=lift(p+t)
    return x,w,y

def boot(run,track,easy=False):
    run.title()
    run.step(4,'select','start');run.step(6)
    run.page(8,0)
    run.press("up");run.press("left" if easy else "right");run.press("down")
    for _ in range(track-1):run.press('down')
    run.press('a')
    for _ in range(1200):
        if run.byte('run_state')==CHASING and run.byte('chapter_state') in (10,13):
            run.step(2);return
        if run.byte('story_holding'):run.press('a')
        else:run.step(1)
    raise AssertionError(('chapter did not start',track))

def drive(run,final,*,capture=None,alternate=False,stop_on=None):
    main,extra=get_rocks(final)
    capture=Path(capture) if capture else None
    if capture:capture.mkdir(parents=True,exist_ok=True)
    start=run.g.frame_count
    last=None
    landings=[]
    snap=set()
    target=None
    if alternate and final:
        raise ValueError('Only First Run has a recovery route')
    lower_for={3:64,15:65} if alternate else {}
    def geom(i,t):
        return surface(extra[i-64] if i>=64 else main[i],t)
    def dest(i):
        if i in lower_for:return lower_for[i]
        if i>=64:
            return {64:4,65:17}[i]
        return i+1
    held=0
    for _ in range(18000):
        state=run.byte('run_state')
        x=run.word('run_x')
        if state==CLEAR:
            assert run.byte('run_support')==len(main)-1
            if capture:run.g.screen.image.save(capture/f'{6 if final else 4}-finish.png')
            return {'frames':run.g.frame_count-start,'seconds':round((run.g.frame_count-start)/FPS,2),
                    'landings':landings+[len(main)-1],'peak_cells':run.byte('mind_map_peak')}
        if state==RETRY:
            raise AssertionError(('unplanned retry',final,alternate,x,run.byte('run_fail'),landings[-5:],target))
        assert state==CHASING,state
        support=run.byte('run_support')
        t=run.byte('run_phase')
        buttons={'right'}
        if support!=NONE:
            if stop_on is not None and support==stop_on:return
            if last!=support:landings.append(support)
            last=support
            if support==len(main)-1:run.step(1);continue
            target=dest(support)
            l,w,y=geom(support,t)
            _,dw,dy=geom(target,t)
            approach=l+w-x
            # Step off the upper edge to reach the shelves below it.
            drop=(support in lower_for)
            if drop:
                held=0
            elif approach<=11 and 'a' not in run.held:
                # Select an arc by looking 20..70 movement updates ahead, and
                # aim for the centre of short platforms. This is an input policy,
                # never a write to emulator RAM.
                speed=(41 if final else 36)/32
                best=None
                for hold in range(3,25):
                    yy,v=geom(support,t+1)[2]*32,-84
                    previous=dy
                    for step in range(1,75):
                        prev=yy
                        if step>hold and step>3 and v<-24:v=-24
                        yy+=v
                        top=geom(target,t+step)[2]
                        if prev<previous*32 and yy>=top*32:break
                        previous=top
                        v+=3
                    else:
                        continue
                    tx,tw,_=geom(target,t+step)
                    end=x+speed*step+geom(support,t+1)[0]-l
                    inside=(end>=tx+2 and end<=tx+tw-3)
                    if inside:
                        cost=abs(end-(tx+min(14,tw/2)))
                        if best is None or cost<best[0]:best=(cost,hold)
                if best:
                    held=30 if dw>=80 else best[1]
                elif approach<=1:
                    held=42

        if held>0:buttons.add('a')
        if capture and support!=NONE and x>44 and support not in snap and (support in (0,5,9,17,26,34) or support>=64):
            run.g.screen.image.save(capture/f'{6 if final else 4}-{support}.png');snap.add(support)
        run.step(1,*buttons)
        # The arc solver counts physics updates. A tile upload can span a
        # display refresh, during which Max has not yet advanced the jump.
        if held:
            held=max(0,held-((run.byte('run_phase')-t)&255))
    raise AssertionError('course timeout')
def storm_touches_rider(run):
    """Intersect visible player pixels with the storm actually mapped to the LCD."""
    import numpy as np
    from export_ase import frames
    im=next(frames(ROOT/"art/runner/Rolling thunderheads.aseprite"))[0]
    mask=np.asarray(im)[:,:,3]!=0
    # Mixed cells have fixed hardware slots in this order. Verify that the
    # map contains the requested cell before testing its transparent portion.
    full=[];mixed=[]
    for y in range(0,104,8):
        for x in range(0,64,8):
            cell=mask[y:y+8,x:x+8]
            if cell.all():full.append((x,y))
            elif cell.any():mixed.append((x,y))
    slots=[(1,n) for n in range(110,128)]+[(0,n) for n in range(248,251)]
    edge=dict(zip(slots,mixed))
    memory=run.g.memory
    objects=[memory[0xfe00+4*i:0xfe04+4*i] for i in range(40)]
    for y in range(104):
        count=0
        for oy,ox,tile,attr in objects:
            row=y-(oy-16)
            if not 0<=row<8:continue
            count+=1
            if count>10:break
            addr=0x8000+16*tile+2*(7-row if attr&64 else row)
            lo,hi=memory[(attr>>3)&1,addr:addr+2]
            for u in range(8):
                x=ox-8+u
                if not 0<=x<160 or not ((lo|hi)&((1<<u) if attr&32 else (128>>u))):continue
                wx=(x+memory[0xff43])&255
                at=0x9800+(y//8)*32+wx//8
                bg=memory[0,at];bank=(memory[1,at]>>3)&1
                if bank and 161<=bg<161+len(full):return True
                offset=edge.get((bank,bg))
                if offset and mask[offset[1]+y%8,offset[0]+wx%8]:return True
    return False

def check_mechanics(run,track,out):
    from holly_boards_play import caption
    main,_=get_rocks(track==6)
    # Stand on the first shuttle and allow all personal velocity to decay.
    mover=next(i for i,r in enumerate(main) if r[3]=='MOVER')
    drive(run,track==6,stop_on=mover)
    for _ in range(22):run.step(1)
    offsets=[]
    for f in range(34):
        assert run.byte('run_support')==mover,('lost rider',track,mover,f)
        t=(run.byte('run_phase')+main[mover][4])&63
        left=main[mover][0]+travel(t)
        offsets.append(run.word('run_x')-left)
        if out and f in (1,12,25):run.g.screen.image.save(out/f'{track}-rider-{f}.png')
        run.step(1)
    # A video frame can stop between state writes in a movement update.
    assert max(offsets)-min(offsets)<=2,('rider slipped',track,offsets)
    for _ in range(220):
        if run.byte('run_state')==RETRY:break
        run.step(1)
    assert run.byte('run_fail')==2
    run.step(8)
    assert caption(run,1)=="CAUGHT BY THE STORM"
    run.step(132);assert run.byte("run_state")==RETRY;run.press("a")
    for _ in range(140):
        run.step(1)
        if run.byte('run_state')==CHASING:break
    crack=next(i for i,r in enumerate(main) if r[3]=='CRUMBLE')
    drive(run,track==6,stop_on=crack)
    first=run.byte('run_phase')
    while run.byte('run_support')==crack and (run.byte('run_phase')-first)&255<48:
        run.step(1)
    fuse=(run.byte('run_phase')-first)&255
    assert 44<=fuse<=48,('crumble fuse',track,fuse)
    x,width,y,_,_=main[crack]
    depths=set()
    staggered=False
    for _ in range(90):
        if run.byte('run_state')==RETRY:break
        run.step(1)
        visible=set()
        for col in range(x//8,(x+width)//8):
            for row in range(y//8,18):
                addr=0x9800+32*row+(col&31)
                if run.g.memory[1,addr]&7==5 and run.g.memory[0,addr]:
                    visible.add(row-y//8)
        depths.update(visible)
        staggered |= len(visible)>1
    assert run.byte('run_fail')==1
    run.step(8)
    assert caption(run,1)=="THE LEDGE CRUMBLED"
    run.press("a")
    for _ in range(360):
        if run.byte('run_state')==RETRY:break
        run.step(1,"right")
    run.step(8)
    assert run.byte("run_state")==RETRY and caption(run,1)=="MISSED THE LEDGE"
    assert {0,1,2}<=depths and staggered,('no falling fragments on LCD',track,depths)
    if track==6:
        run.press("a")
        for _ in range(140):
            if run.byte('run_state')==CHASING:break
            run.step(1)
        carriers=[i for i,r in enumerate(main) if r[3]=='LIFT']
        assert len(carriers)==3
        for carrier in carriers:
            drive(run,True,stop_on=carrier)
            heights=[]
            for _ in range(88):
                assert run.byte('run_support')==carrier
                feet=surface(main[carrier],run.byte('run_phase'))[2]
                # draw_max records shown_y on return from its VBlank wait.
                run.step(1)
                assert run.byte('shown_y')==feet,('lift separated from Max',carrier,feet,run.byte('shown_y'))
                heights.append(feet)
            assert max(heights)-min(heights)>=10
            assert max(abs(b-a) for a,b in zip(heights,heights[1:]))==1
        # Each stop brought the storm close. Also verify the last departure.
        drive(run,True)
        print('Lift motion, support and feet matched for',len(carriers)*len(heights),'refreshes')
    print(json.dumps({'track':track,'rider_offsets':[min(offsets),max(offsets)],
                      'crumble_updates':fuse}),flush=True)

def easy_retry(run,track):
    stop=23 if track==6 else 21
    main,_=get_rocks(track==6)
    drive(run,track==6,stop_on=stop)
    for _ in range(270):
        run.step(1)
        if run.byte('run_state')==RETRY:break
    assert run.byte('run_state')==RETRY
    run.step(140);assert run.byte("run_state")==RETRY;run.press("a")
    for _ in range(140):
        run.step(1)
        if run.byte('run_state')==CHASING:break
    assert run.word('run_x')==main[stop][0]+12 and run.byte('run_support')==stop
    print(json.dumps({'track':track,'easy_restart_platform':stop,'x':run.word('run_x')}),flush=True)

def run_checks(rom,out,tracks,alternate=False,mechanics=False,easy=False):
    symbols={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text(),re.M)}
    for track in tracks:
        with TemporaryDirectory(prefix='storm-game-') as temp:
            r=Run(temp,symbols,rom=rom)
            try:
                boot(r,track,easy)
                if mechanics:
                    check_mechanics(r,track,out);continue
                if easy:
                    easy_retry(r,track);continue
                # Miss the opening jump. Hold still on the second attempt.
                for reason,keys in [(1,['right']),(2,[])]:
                    warning=None
                    for f in range(700):
                        if r.byte('run_state')==RETRY:break
                        if reason==2 and warning is None and r.byte('run_warning'):
                            warning=f
                            assert not storm_touches_rider(r),'warning after contact'
                        r.step(1,*keys)
                    assert (r.byte('run_state'),r.byte('run_fail'))==(RETRY,reason)
                    if reason==2:
                        assert warning is not None and f-warning>=55,('short storm warning',warning,f)
                    r.step(6)
                    if reason==2:assert storm_touches_rider(r), 'storm catch before visible contact'
                    r.step(119);assert r.byte("run_state")==RETRY;r.press("a")
                    for _ in range(120):
                        r.step(1)
                        if r.byte('run_state')==CHASING:break
                    assert r.word('run_x')==32 and r.byte('run_support')==0
                result=drive(r,track==6,capture=out,alternate=alternate)
                for _ in range(320):
                    r.step(1,*(['a'] if _%30==12 else ['right']))
                    if out and _==25:r.g.screen.image.save(out/f'{track}-inside-light.png')
                    if r.byte('run_state')==STORY:break
                assert r.byte('run_state')==STORY
                print(json.dumps({'track':track,**result}),flush=True)
            finally:r.g.stop(save=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path)
    p.add_argument('--frames',type=Path);p.add_argument('--track',type=int,action='append',choices=(4,6));p.add_argument('--alternate',action='store_true')
    p.add_argument('--mechanics',action='store_true');p.add_argument('--easy',action='store_true')
    a=p.parse_args()
    if a.frames:a.frames.mkdir(parents=True,exist_ok=True)
    if a.alternate and a.track and 6 in a.track:p.error('Only track 4 has an alternate route')
    run_checks(a.rom.resolve(),a.frames,a.track or ([4] if a.alternate else [4,6]),a.alternate,a.mechanics,a.easy)

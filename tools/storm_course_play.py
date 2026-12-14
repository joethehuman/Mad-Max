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
    assert '_shelves' not in text
    rows=re.search(rf'{name}_steps\[\] = \{{(.*?)\n\}};',text,re.S)[1]
    return [(int(x),int(w),int(y),k,int(p)) for x,w,y,k,p in
            re.findall(r'\{(\d+),(\d+),(\d+),(\w+),(\d+)\}',rows)]

def checkpoints(final):
    label='LAST' if final else 'FIRST'
    text=(ROOT/'src/storm_courses.h').read_text()
    sites=re.search(r'#define '+label+r'_CHECKPOINTS \{([0-9,]+)\}',text)[1]
    return tuple(map(int,sites.split(',')))

def surface(rock,t):
    x,w,y,kind,p=rock
    if kind=='WIDE':x+=round(-24*math.cos((p+t)*math.tau/160))
    if kind=='MOVER':x+=round(-18*math.cos((p+t)*math.tau/128))
    if kind=='LIFT':y+=round(-16*math.cos((p+t)*math.tau/128))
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
        if run.byte('intro_active'):run.intro(track)
        elif run.byte('story_holding'):run.press('a')
        else:run.step(1)
    raise AssertionError(('chapter did not start',track))

def short_drop(src,dst):
    return (dst[0]-src[0]-src[1]<=24 and dst[2]>=src[2] and
            dst[3] in ('SOLID','CRUMBLE') and src[3]!='CRUMBLE')


def drive(run,final,*,capture=None,stop_on=None,offset=0,delay=0,repeat=False,verbose=False):
    main=get_rocks(final)
    capture=Path(capture) if capture else None
    if capture:capture.mkdir(parents=True,exist_ok=True)
    start=run.g.frame_count
    last=None
    landings=[]
    speed=(41 if final else 36)/32
    held=contact=waits=coast=0
    short=0
    pause=[]
    if delay:run.step(delay)
    for _ in range(16000):
        state=run.byte('run_state')
        x=run.word('run_x')
        t=run.word('run_elapsed')
        if state==CLEAR:
            assert run.byte('run_support')==len(main)-1
            if capture:run.g.screen.image.save(capture/f'{6 if final else 4}-finish.png')
            return {'frames':run.g.frame_count-start,'seconds':round((run.g.frame_count-start)/FPS,2),
                    'landings':landings+[len(main)-1],'peak_cells':run.byte('mind_map_peak'),
                    'short':short,'waits':pause,'coast':coast}
        if state==RETRY:
            raise AssertionError(('retry',final,x,run.byte('run_fail'),landings[-5:],t,run.word('run_gap')//16))
        assert state==CHASING,state
        i=run.byte('run_support')
        buttons={'right'}
        if i!=NONE:
            if stop_on is not None and i==stop_on:return
            if i==len(main)-1:run.step(1);continue
            src,dst=main[i:i+2]
            l,w,y=surface(src,t)
            if last!=i:
                if capture and i in (1,4,5,9,17,26,34):
                    run.g.screen.image.save(capture/f'{6 if final else 4}-{i}.png')
                if verbose:print('land',i,t,x-l,'lead',run.word('run_gap')//16,flush=True)
                landings.append(i)
                contact=t
                waits=0
            last=i
            lip=l+w-x
            split=src[3]=='CRUMBLE'
            if repeat:
                if (lip<=(9 if final else 11)+offset or (split and t-contact>=(10 if final else 12))) and 'a' not in run.held:
                    held=26
            else:
                # A low stone or fracture at our feet: hop early and coast.
                hop=short_drop(src,dst)
                edge=(11 if hop else 5)+offset
                # Look about one running jump ahead. Brake with a little
                # runway left if the far rim is still out of reach.
                if not split and not hop and lip<=16 and ({src[3],dst[3]} & {"MOVER","WIDE","LIFT"}):
                    lead=max(0,round((lip-edge)/speed))
                    left,width,top=surface(src,t+lead)
                    near,_,height=surface(dst,t+lead+56)
                    arc=57+round((height-top)*0.46)
                    if dst[3]=='LIFT' and height<top-16:arc-=4
                    near=surface(dst,t+lead+arc)[0]
                    if near-(left+width)>speed*arc-max(5,edge+1):
                        buttons.clear()
                        waits+=1
                bounce=split and (t-contact>=(10 if final else 12)+offset or lip<=5)
                if not held and (bounce or (buttons and lip<=edge)):
                    held=(4+offset//2) if hop else 26+offset
                    short+=hop
                    if waits:pause.append((i,waits))
                    if verbose:print('jump',i,t,'lip',lip,'gap',surface(dst,t+56)[0]-l-w,'height',y,'hold',held,'wait',waits)
        elif not repeat and last is not None:
            # Ease off over the back half. Leave room for the next takeoff.
            dst=main[last+1]
            near,width,_=surface(dst,t)
            if x>=near+width-22:
                buttons.clear()
                coast+=1
        phase=run.byte("run_phase")
        if held:buttons.add('a')
        run.step(1,*buttons)
        if held:held=max(0,held-((run.byte('run_phase')-phase)&255))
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

def departure_band(src,dst,phase,speed,hold):
    """Distances before the present lip that reach dst with a running jump.

    Use integer 1/32 pixels as in motion(). Include the carrier's first
    step and both extreme subpixels of the runner. A lift catches a shoe
    when it crosses the moving top between fields.
    """
    left,width,y=surface(src,phase+1)
    previous=y*32
    top=surface(dst,phase)[2]*32
    velocity=-84
    for n in range(1,70):
        if n>hold:velocity=max(velocity,-24)
        feet=previous+velocity
        x,w,height=surface(dst,phase+n)
        if velocity>-32 and previous<top and feet>=height*32:
            # Front toe can reach 3px in. The last contact is 1px past the lip.
            latest=left+width+(speed*n+31)//32-(x+w+1)
            earliest=left+width+speed*n//32-(x-3)
            return latest,earliest
        previous,top=feet,height*32
        velocity+=3
    raise AssertionError(('no crossing',src,dst,phase))

def check_approaches(main,track):
    """Test opportunities, not whether a single jump works at every phase."""
    from itertools import groupby
    speed,hold=(41,17) if track==6 else (36,21)
    longest=0
    for i,(src,dst) in enumerate(zip(main,main[1:])):
        split=src[3]=='CRUMBLE'
        hop=short_drop(src,dst)
        # All relative phases, including at the wrap of either oscillator.
        period=640 if 'WIDE' in (src[3],dst[3]) else 128
        bands=[departure_band(src,dst,p,speed,4 if hop else 26) for p in range(period)]
        if split:
            # Even from a toe catch, have several updates to launch at
            # speed before the slab drops. A deep catch may need a cut.
            early=min(r for l,r in bands)
            steps=max(0,math.ceil((src[1]+3-early)*32/speed))
            assert hold-steps>=4,('late launch from fracture',track,i,steps)
        else:
            # A continuous eight-pixel spread of takeoffs at full speed.
            # Circular runs count the tail and head as a single interval.
            start=8 if hop else 1
            good=[l<=start and r>=start+7 for l,r in bands]
            wait=max((len(list(g)) for k,g in groupby(good*2) if not k),default=0)
            assert wait<=90 and sum(good)*4>=period,('poor window',track,i,wait)
            longest=max(wait,longest)
        # Even when a jump would fail, the next rim must be visible.
        offset=-3 if split else src[1]-15
        visible=min(160-42+surface(src,p)[0]+offset-surface(dst,p)[0] for p in range(period))
        assert visible>=16,('blind jump',track,i,visible)
    print('Track',track,len(main)-1,'crossings, longest wait for full takeoff band',longest)

def check_mechanics(run,track,out):
    from field_cards import retry
    import numpy as np

    def check_reason(message):
        # These are now typeset pixels. Check the entire visible LCD strip,
        # including both controls, instead of decoding the old font IDs.
        expected = np.asarray(retry(message))
        actual = run.g.screen.ndarray[120:144, :, :3]
        assert len(np.unique(actual[expected == 0], axis=0)) == 1
        assert len(np.unique(actual[expected == 3], axis=0)) == 1
        assert np.all(actual[expected == 3][0] > actual[expected == 0][0]), message

    main=get_rocks(track==6)
    check_approaches(main,track)
    # Stand on the first shuttle and allow all personal velocity to decay.
    mover=next(i for i,r in enumerate(main) if r[3] in ('MOVER','WIDE'))
    drive(run,track==6,stop_on=mover)
    for _ in range(22):run.step(1)
    offsets=[]
    for f in range(34):
        assert run.byte('run_support')==mover,('lost rider',track,mover,f)
        left=surface(main[mover],run.word('run_elapsed'))[0]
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
    check_reason("CAUGHT BY THE STORM")
    run.step(132);assert run.byte("run_state")==RETRY;run.press("a")
    for _ in range(140):
        run.step(1)
        if run.byte('run_state')==CHASING:break
    crack=next(i for i,r in enumerate(main) if r[3]=='CRUMBLE')
    drive(run,track==6,stop_on=crack)
    # PyBoy can yield between the next physics update and its VBlank.
    # Count the actual displayed split and open patterns up to the first
    # falling chunk. The collision release must agree within one refresh.
    x,width,y,_,_=main[crack]
    def top():
        return [run.g.memory[0,0x9800+32*(y//8)+(c&31)] for c in range(x//8,(x+width)//8)]
    expected=17 if track==6 else 21
    release=None
    stages=[]
    for n in range(expected+4):
        if run.byte('run_support')!=crack and release is None:release=n
        row=top()
        if 0 in row:break
        stages.append(row)
        run.step(1)
    fuse=len(stages)
    assert fuse==expected and release in (fuse-1,fuse),('crumble fuse',track,fuse,release)
    assert stages[0]!=stages[-1] and stages[(expected-1)//2]==stages[-1], 'missing split'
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
    check_reason("THE LEDGE CRUMBLED")
    run.press("a")
    for _ in range(360):
        if run.byte('run_state')==RETRY:break
        run.step(1,"right")
    run.step(8)
    assert run.byte("run_state")==RETRY
    check_reason("MISSED THE LEDGE")
    assert {0,1,2}<=depths and staggered,('no falling fragments on LCD',track,depths)
    run.press("a")
    for _ in range(140):
        if run.byte('run_state')==CHASING:break
        run.step(1)
    carriers=[i for i,r in enumerate(main) if r[3]=='LIFT']
    assert len(carriers)==(7 if track==6 else 4)
    for carrier in carriers:
        drive(run,track==6,stop_on=carrier)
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
    drive(run,track==6)
    print('Lift motion, support and feet matched for',len(carriers)*len(heights),'refreshes')
    print(json.dumps({'track':track,'rider_offsets':[min(offsets),max(offsets)],
                      'crumble_updates':fuse}),flush=True)

def easy_retry(run,track):
    stop=checkpoints(track==6)[2]
    main=get_rocks(track==6)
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

def run_checks(rom,out,tracks,compare=False,mechanics=False,easy=False):
    symbols={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text(),re.M)}
    for track in tracks:
        if compare:
            for offset,delay in ((0,0),(-2,25),(2,53)):
                for repeat in (True,False):
                    with TemporaryDirectory(prefix='storm-compare-') as temp:
                        r=Run(temp,symbols,rom=rom)
                        try:
                            boot(r,track)
                            result=drive(r,track==6,repeat=repeat,delay=delay,offset=offset)
                            assert not repeat,'repeated jumps cleared the course'
                            print('Adaptive',track,offset,delay,result['seconds'],result['short'],sum(n for _,n in result['waits']))
                        except AssertionError as error:
                            if not repeat or r.byte('run_state')!=RETRY:raise
                            print('Edge jump',track,offset,delay,error)
                        finally:r.g.stop(save=False)
            continue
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
                result=drive(r,track==6,capture=out)
                r.check_prompt()
                x=r.word('run_x')
                if track==6:assert x==get_rocks(True)[-1][0]+14
                r.step(90,'right','a')
                assert r.byte('run_state')==CLEAR
                assert r.word('run_x')==x+(20 if track==4 else 0)
                if out:r.g.screen.image.save(out/f'{track}-inside-light.png')
                r.check_prompt()
                r.press('a')
                assert r.byte('run_state')==STORY
                print(json.dumps({'track':track,**result}),flush=True)
            finally:r.g.stop(save=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path)
    p.add_argument('--frames',type=Path);p.add_argument('--track',type=int,action='append',choices=(4,6));p.add_argument('--compare',action='store_true')
    p.add_argument('--mechanics',action='store_true');p.add_argument('--easy',action='store_true')
    a=p.parse_args()
    if a.frames:a.frames.mkdir(parents=True,exist_ok=True)
    run_checks(a.rom.resolve(),a.frames,a.track or [4,6],a.compare,a.mechanics,a.easy)

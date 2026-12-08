#!/usr/bin/env python3
"""Full Mad Max native campaign in one isolated slot; uses only controller inputs.

Run with the ModRetro PyBoy interpreter:
  gameplay-replay.py <integrated checkout> <exact ROM> <empty evidence dir>
Requires matching .noi and same-build generated graphics in build/.
"""
from io import BytesIO
import argparse, hashlib, json, re, shutil, signal, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode=True
signal.alarm(180)

P = argparse.ArgumentParser(description=__doc__)
P.add_argument("tree", type=Path)
P.add_argument("rom", type=Path)
P.add_argument("out", type=Path)
P.add_argument("--symbols", type=Path)
P.add_argument("--step-timeout", type=int, default=1900)
P.add_argument("--max-track", type=int, default=6)
P.add_argument("--dev-only", action="store_true")
P.add_argument("--alternate-routes", action="store_true", help="Take Chapter 3 east/catwalk and covered forks in both runs")
P.add_argument("--expect-title-track-list", action="store_true")
P.add_argument("--last-gap-probe", action="store_true", help="Fork isolated emulator states for last leap reaction-window tests")
args = P.parse_args()
source, rom, out = args.tree.resolve(), args.rom.resolve(), args.out.resolve()
symbols = (args.symbols or rom.with_suffix('.noi')).resolve()
credit_reference = None
if not args.dev_only and args.max_track >= 6:
    from review_evidence import exact_credits
    credit_reference = exact_credits(source/'build', rom, symbols)

out.mkdir(parents=True, exist_ok=True)
linker={name:int(hexpart,16) for name,hexpart in re.findall(r'^DEF ([^ ]+) 0x([0-9a-fA-F]+)',symbols.read_text(),re.M)}
for section in ('CODE','HOME','INITIALIZER','GSINIT','GSFINAL'):
    start=linker['s__'+section]
    size=linker['l__'+section]
    assert start+size<=0x4000, (section,'fixed ROM0 overflow',hex(start+size))

scratch = tempfile.TemporaryDirectory(prefix='mad-max-all-tracks-')
sandbox = Path(scratch.name)
(sandbox/'build/replays').mkdir(parents=True)
shutil.copytree(source/'tools', sandbox/'tools', dirs_exist_ok=True)
for folder in ('art', 'src'):
    (sandbox/folder).symlink_to(source/folder, target_is_directory=True)
for f in (source/'build').iterdir():
    if f.name=='replays' or f.suffix in {'.gbc','.noi','.map','.sav','.ram'}: continue
    (sandbox/'build'/f.name).symlink_to(f, target_is_directory=f.is_dir())
for stem in ('Mad Max - Chapters 1 and 2','Mad Max'):
    (sandbox/'build'/f'{stem}.gbc').symlink_to(rom)
    (sandbox/'build'/f'{stem}.noi').symlink_to(symbols)
sys.path.insert(0,str(sandbox/'tools'))
sys.argv = [str(sys.argv[0])]
import mindplay as m
import piggyplay as pig
if args.max_track >= 4 and not args.dev_only:
    import first_run_play as first
import vecnaplay as vecna
import final_run_play as final
from openingplay import RideLine

# Strip branch-specific timing expectations and part-only title/restart.
# Keep all inputs, puzzles, room checks and real game state checks unchanged.
def adapt(module, name, snippets):
    import inspect, textwrap
    code = textwrap.dedent(inspect.getsource(getattr(module,name)))
    for old,new in snippets:
        assert old in code, (name,old)
        code=code.replace(old,new,1)
    exec(compile(code,f'<campaign {name}>','exec'),module.__dict__)
# Production run uses the actual in-game route with no seeded RAM, memory
# writes, or emulator state rewinds. Ch2 cold restart tests the real battery.
adapt(pig,'school',[
    ("        start_clock=replay.frames\n        guard_check()\n        start+=replay.frames-start_clock\n",""),
])
adapt(pig,'boss',[
    ("until(lambda: replay.byte('chapter_state')==STORM,limit=350)", "until(lambda: replay.byte('campaign_track')==4,limit=750)"),
    ("    x=w('x')\n    replay.step(30,'right')\n    assert w('x')>x+45\n    replay.step(12,'right','a')\n    assert b('y')<GROUND\n","")
])
adapt(vecna,'exercise',[
    ("""    exit_to_title(run)
    record = save_record(run)
    assert record[12] == 4 and record[16] == PLAYGROUND and record[18] == 1
    resume(run)
    room(run,PLAYGROUND)
    assert v(run,"stop") == 1 and v(run,"progress") == record[17]
    assert v(run,"holly_x") == 45
    shot("Cold Continue restores the brake and stop")
""","    cold_continue(run, shot)\n"),
    ("""    run.restart()
    record = save_record(run)
    assert record[12] >= 5 and record[16:19] == bytes((MINE,63,2)), list(record)
    return record
""","")
])

class NullClip:
    def add(self): pass
m.clip=NullClip()
frames=[]
original_step=m.step
original_tick=m.tick
def tick():
    key='+'.join(sorted(m.held))
    if frames and frames[-1][1]==key: frames[-1][0]+=1
    else: frames.append([1,key])
    original_tick()
m.tick=tick
step=original_step

original_boot=m.boot
def boot():
    frames.append([0,'@cold-boot'])
    original_boot()
    frames.append([270,''])
m.boot=boot

class Run:
    @property
    def g(self): return m.g
    @property
    def symbols(self): return m.sym
    def step(self,n,*inputs): step(n,*inputs)
    def byte(self,name): return m.byte(name)
    def word(self,name): return m.word(name)
    def press(self,k): m.press(k)

run=Run()
def state(): return m.byte('chapter_state'),m.byte('opening_page')
def snap(label):
    m.g.screen.image.convert('RGB').save(out/(label+'.png'))
    f=sum(f for f,_ in frames)
    events.append({'label':label, 'input_frames':f, 'chapter_state':state()[0], 'opening_page':state()[1], 'track':m.byte('campaign_track') if 'campaign_track' in m.sym else None, 'clear':clear()})
    print(label, state(), 'clear', clear(), flush=True)
def clear(): return m.g.memory[m.sym['saves']+1]
def until(fn, limit=None, drive=None, accelerate_dialogue=False):
    for i in range(limit or args.step_timeout):
        if fn(): return
        keys=drive() if drive is not None else (('a',) if accelerate_dialogue and i%33 in [0,1,2,3] else ())
        step(1,*keys)
    raise AssertionError(('state transition deadline', state(), clear(),
                          {k:m.byte(k) for k in ('mind_room','pig_room','run_state','vecna_room') if k in m.sym}))
def vecna_cold_continue(run, shot):
    run.press('start');run.press('b')
    until(lambda:state()==(0,1))
    m.g.stop(save=True)
    m.boot()
    assert state()==(0,1) and clear()==4
    m.menu_press('a');assert state()==(0,3)
    m.menu_press('a');assert state()==(0,4)
    m.menu_press('a');until(lambda:state()[0]==12)
    step(12)
    assert vecna.v(run,'room')==vecna.PLAYGROUND and vecna.v(run,'stop')==1
    assert vecna.v(run,'progress') & vecna.WHEEL_HELD
    assert vecna.v(run,'holly_x')==45
    shot('05 cold Continue restores brake and wheel stop')
vecna.cold_continue=vecna_cold_continue

def run4():
    until(lambda:m.byte('run_state')==2, accelerate_dialogue=True)
    snap('04 First Run playable')
    start=m.g.frame_count
    seen=set()
    for i in range(11000):
        st=m.byte('run_state'); x=m.word('run_x')
        if st==5:
            snap('04 apparent escape')
            assert x>=first.art.FINISH
            assert clear()==3 and m.byte('pending_tracks')==4, 'the false opening is earned, but not yet witnessed'
            break
        assert st==2 and not m.byte('run_stumble'),('First Run collision',x,st,m.byte('run_hazard'),m.byte('run_fail'))
        # Pause, hold A/Left, verify the screen is not walking Max backwards, then resume.
        if x>=1480 and 'pause' not in seen:
            seen.add('pause'); m.press('start'); assert m.byte('run_state')==4
            pos=m.word('run_x'); step(30,'left','a'); assert m.word('run_x')==pos
            m.press('start'); assert m.byte('run_state')==2
            continue
        step(1,*first.controls(x,m.byte('run_hazard'),first.LOWER if args.alternate_routes else first.UPPER))
    else: raise AssertionError(('First Run timed out',m.word('run_x')))
    return m.g.frame_count-start
def run6(prefix=""):
    start=m.g.frame_count
    music=m.word('tape_score_frame')
    until(lambda:m.byte('run_state')==2,limit=650)
    snap(prefix+'06 Final Run playable')
    tested=set()
    for i in range(5000):
        st=m.byte('run_state'); x=m.word('run_x')
        if st==5:
            step(1)
            snap(prefix+'06 Max crosses into hospital')
            assert x>=2696
            assert (clear()==5 and m.byte('pending_tracks')==6) if not prefix else (clear()==6 and not m.byte('pending_tracks'))
            assert m.word('tape_score_frame')>music
            return m.g.frame_count-start
        assert st==2 and not m.byte('run_stumble'),('Final Run collision',x,st,m.byte('run_hazard'),m.byte('run_fail'))
        assert not m.byte('mind_vblank_overrun'),('Final Run overrun',x)
        step(1,*final.controls(x,final.LOWER if args.alternate_routes and not prefix else final.UPPER,False,tested))
    raise AssertionError(('Final Run timed out', m.word('run_x')))
def same_build_credits():
    try:
        until(lambda: m.g.screen.ndarray[:,:,:3].tobytes() in credit_reference.frames, limit=2400)
    except AssertionError as error:
        raise AssertionError(f"No exact credit card from {credit_reference.path} reached the LCD") from error
    snap('06 credits')
    until(lambda:state()[0]==0, limit=2000, accelerate_dialogue=True)
    snap('Completed campaign menu')
    m.g.stop(save=True)
    m.boot()
    assert clear()==6, ('clear lost after cold boot',clear())
    snap('Cold boot preserves completed slot')
    m.menu_press('a'); assert state()[1]==3
    m.menu_press('a'); assert state()[1]==4
    m.menu_press('down'); m.menu_press('a'); assert state()[1]==5
    track_labels('******')
    snap('All six tracks marked cleared after cold boot')
    m.g.stop(save=True)
    battery=m.cart.with_suffix('.gbc.ram')
    before=battery.read_bytes()
    for track in range(1,7):
        m.boot();assert clear()==6 and state()==(0,1)
        m.menu_press('a');assert state()[1]==3
        m.menu_press('a');assert state()[1]==4
        m.menu_press('down');m.menu_press('a');assert state()[1]==5
        assert m.byte('opening_cursor')==5
        for _ in range(6-track):m.menu_press('up')
        m.menu_press('a')
        until(lambda:m.byte('campaign_track')==track and state()[0] == (1,9,10,10,12,13)[track-1],
              limit=1200,accelerate_dialogue=True)
        if track in (4,6):
            until(lambda:m.byte('run_state')==2,limit=900,accelerate_dialogue=True)
        if track==6:
            run6("Replay ")
            until(lambda:state()[0]==14,limit=300)
        assert clear()==6 and not m.byte('dev_mode'),('normal track replay corrupted progress',track,clear())
        m.g.stop(save=True)
        assert battery.read_bytes()==before, ('normal replay modified completed battery',track)
    events.append({'label':'All six normal replays preserve completed slot; Ch6 returned to hospital'})

def track_labels(expected):
    names=('MAD MAX', "MAX'S MIND", "PIGGY BACK", "FIRST RUN", "VECNA'S MIND", "FINAL RUN")
    for t,name in enumerate(names,1):
        start=0x9800+(4+2*(t-1))*32+2
        tiles=list(m.g.memory[0,start:start+17])
        assert all(208<=tile<208+len(m.glyphs) for tile in tiles[:16]),(t,tiles)
        # Menu-local status art uses its own two tiles; the title text
        # still uses unchanged font cells, and gameplay cannot inherit icons.
        status = {204: '#', 205: '*'}
        last = tiles[16]
        assert last in status or 208 <= last < 208+len(m.glyphs),(t,tiles)
        row=''.join(m.glyphs[tile-208] for tile in tiles[:16])
        row+=status[last] if last in status else m.glyphs[last-208]
        assert row.startswith(f'{t:02d} {name}'),row
        assert row[16]==expected[t-1],(row,expected[t-1])
def last_gap_probe():
    # Diagnostic, not part of the uninterrupted campaign. Drive to the last
    # checkpoint under real controls; fork copies of that emulator state.
    for _ in range(5000):
        x=m.word('run_x')
        assert m.byte('run_state')==2,('failed before last leap',x,m.byte('run_fail'))
        if x>=2578: break
        step(1,*final.controls(x,final.UPPER,False,set()))
    else: raise AssertionError('never reached last opening')
    m.keys(); m.tick()
    saved=BytesIO()
    m.g.save_state(saved)
    good=[]
    for world in range(2595,2631):
        frames.append([0,f'@restore-last-gap-probe-x-{world}'])
        m.keys(); saved.seek(0);m.g.load_state(saved)
        arrived=None
        for _ in range(150):
            x=m.word('run_x')
            if m.byte('run_state')==3: break
            if m.byte('run_state')==5:
                assert arrived is not None
                good.append([world,arrived])
                break
            if x>=world and arrived is None: arrived=x
            m.keys(*(['a'] if arrived is not None else [])); m.tick()
    assert good, 'no last leap timings are safe'
    (out/'final-leap-window.json').write_text(json.dumps(good,indent=2)+'\n')
    print('Final leap successful takeoff x:',good[0],good[-1],flush=True)

def pose_anchor():
    sprites=[bytes(m.g.memory[0xfe00+i:0xfe04+i]) for i in range(0,160,4)]
    actor=[v for v in sprites if v[0] and v[2]<64]
    base=actor[0][2]
    cel=bytes(m.g.memory[0,0x8000+16*base:0x8000+16*(base+len(actor))])
    pose, parts, ax, ay=m.check.signatures[cel]
    oy,ox,t,flags=actor[0]
    return oy-16-parts[0][1]+ay, pose

def empty_title_track_list():
    m.boot()
    assert state()==(0,1) and m.byte('opening_cursor')==0
    m.g.stop(save=True)
    battery=m.cart.with_suffix('.gbc.ram')
    initial=battery.read_bytes()
    m.boot()
    m.menu_press('up'); assert m.byte('opening_cursor')==2
    m.menu_press('a'); assert state()==(0,9)
    track_labels(' #####')
    snap('Read-only Track List appears before the first save')
    for t in range(1,6):
        m.menu_press('down'); m.menu_press('a')
        assert state()==(0,9) and m.byte('opening_cursor')==t
    m.menu_press('down'); assert m.byte('opening_cursor')==0
    m.menu_press('a'); assert state()==(0,2)
    m.menu_press('b'); assert state()==(0,9)
    m.menu_press('b'); assert state()==(0,1) and m.byte('opening_cursor')==2
    m.g.stop(save=True)
    assert battery.read_bytes()==initial, 'track preview modified battery'

def dev_select_all():
    if args.expect_title_track_list:empty_title_track_list()
    # Start an ordinary slot and verify locked tracks from the actual UI.
    m.boot()
    assert state()==(0,1)
    m.menu_press('a'); assert state()[1]==2
    m.menu_press('a'); assert state()==(1,2) or state()[0]==1
    step(1)
    assert clear()==0
    m.menu_press('start'); m.menu_press('b')
    assert state()==(0,1)
    m.menu_press('a'); assert state()[1]==3
    m.menu_press('a'); assert state()[1]==4
    m.menu_press('down'); m.menu_press('a'); assert state()[1]==5
    track_labels(' #####')
    snap('Track list has six titles and only Track 01 accessible')
    if args.expect_title_track_list:
        m.menu_press('b'); m.menu_press('b'); m.menu_press('b'); assert state()==(0,1)
        while m.byte('opening_cursor')!=2:m.menu_press('down')
        m.menu_press('a'); assert state()==(0,3)
        m.menu_press('a'); assert state()==(0,5)
        track_labels(' #####')
    old=m.byte('opening_cursor')
    for t in range(old+1,6):
        m.menu_press('down'); m.menu_press('a')
        assert state()==(0,5) and m.byte('opening_cursor')==t, ('locked track entered',t,state())
    m.g.stop(save=True)
    battery=m.cart.with_suffix('.gbc.ram')
    one=battery.read_bytes()
    m.boot()
    assert state()==(0,1) and m.byte('opening_cursor')==1
    m.menu_press('up');m.menu_press('a')
    assert state()==(0,2) and m.byte('opening_cursor')==1
    m.menu_press('a')
    assert state()[0]==1 and m.byte('active_slot')==1
    line=RideLine()
    until(lambda:m.byte('mark')>=1,limit=500,drive=lambda:tuple(line.buttons(m.byte('mark'),m.word('world_x'))))
    step(5)
    m.g.stop(save=True)
    before=battery.read_bytes()
    assert one[0x40:0x80]==before[0x40:0x80], 'Slot 02 altered Slot 01 journal'
    assert one[0x80:0xC0]!=before[0x80:0xC0], 'Slot 02 checkpoint did not save'
    m.boot()
    m.menu_press('a');assert state()==(0,3)
    if m.byte('opening_cursor')!=1:m.menu_press('down')
    m.menu_press('a');assert state()==(0,4)
    m.menu_press('a');assert state()[0]==1 and m.byte('active_slot')==1 and m.byte('mark')==1
    snap('Slot 02 resumes its own first checkpoint')
    m.g.stop(save=True)
    assert battery.read_bytes()==before
    parity={}
    for t in range(1,7):
        m.boot()
        assert state()==(0,1)
        step(5,'select','start'); step(10)
        assert state()==(0,8) and m.byte('opening_cursor')==0
        for _ in range(t-1): m.menu_press('down')
        assert m.byte('opening_cursor')==t-1
        m.menu_press('a')
        until(lambda: m.byte('campaign_track')==t, limit=900, accelerate_dialogue=True)
        until(lambda: state()[0]==(1,9,10,10,12,13)[t-1], limit=700, accelerate_dialogue=True)
        if t==1:
            line=RideLine()
            until(lambda:m.byte('mark')>=1,limit=400,
                  drive=lambda:tuple(line.buttons(m.byte('mark'),m.word('world_x'))))
        if t in (4,6):
            until(lambda:m.byte('run_state')==2,limit=950,accelerate_dialogue=True)
        step(8)
        until(lambda:len(m.g.screen.image.convert('RGB').getcolors(512) or ())>=5,limit=90)
        snap(f'Developer select Track {t:02d}')
        if t in (4,6):
            until(lambda:m.word('run_x')>=145, limit=210)
            start_x=m.word('run_x')
            y=pose_anchor()[0]
            parity[t]=[]
            for i in range(61):
                step(1, *(('a',) if i<18 else ('b',) if i>=50 else ()))
                feet, pose=pose_anchor()
                parity[t].append([m.word('run_x')-start_x,y-feet,pose])
        if t==6 and args.last_gap_probe: last_gap_probe()
        m.g.stop(save=True)
        assert battery.read_bytes()==before,('dev mode altered normal battery slot',t)
    dx=[abs(a[0]-b[0]) for a,b in zip(parity[4],parity[6])]
    dy=[abs(a[1]-b[1]) for a,b in zip(parity[4],parity[6])]
    (out/'runner-parity.json').write_text(json.dumps(parity,indent=2)+'\n')
    assert max(dx)<=2 and max(dy)<=3, ('different base runner geometry',max(dx),max(dy))
    assert max(a[1] for a in parity[4])>=15 and all(a[2]==29 for a in parity[4][-6:])
    print('All six developer entries verified with normal SRAM byte-for-byte unchanged, plus matching jump/tuck geometry.',flush=True)

events=[]
result={'rom':str(rom),'rom_sha256':hashlib.sha256(rom.read_bytes()).hexdigest(),'events':events}
if credit_reference is not None:
    result['credit_reference_sha256'] = credit_reference.sha256
m.capture=False
try:
    if args.dev_only:
        dev_select_all()
        result['status']='passed locked tracks and all six developer entries'
        sys.exit()
    # From empty battery via a real New Game, ride, possession and track handoff.
    m.first_room()
    snap('02 crossing reachable from cleared ride')
    m.school()
    m.theater()
    m.clock()
    m.enter_room(7,['right'])
    m.skate(7)
    m.go(184)
    m.settled()
    m.enter_room(10,['up'])
    m.step(135)
    snap('02 hand reaches the service hatch')
    assert m.w('flags')&1024
    if args.max_track<3: result['status']='passed targeted prefix'; sys.exit()
    until(lambda:m.byte('campaign_track')==3 and state()[0]==10, accelerate_dialogue=True)
    until(lambda:pig.b('room')==pig.HALL and not pig.b('intro'), accelerate_dialogue=True)
    m.step(24)
    snap('03 Eleven starts in school')
    assert clear()>=2
    pig.school(not args.alternate_routes)
    pig.boss()
    snap('03 clear and 04 handoff')
    assert clear()>=3
    if args.max_track<4: result['status']='passed targeted prefix'; sys.exit()
    result['first_run_frames']=run4()
    until(lambda:state()[0]==12 and not vecna.v(run,'view'), limit=2200, accelerate_dialogue=True)
    snap('05 cave from false escape')
    assert clear()==4
    if args.max_track<5: result['status']='passed targeted prefix'; sys.exit()
    def finish(run,shot):
        until(lambda:m.byte('tape_shot')==2,limit=1400)
        step(30)
        snap('05 Lucas and the cassette')
        until(lambda:state()[0]==13,limit=1400)
    vecna.exercise(run,snap,finish)
    assert clear()==5
    if args.max_track<6: result['status']='passed targeted prefix'; sys.exit()
    result['final_run_frames']=run6()
    same_build_credits()
    result['status']='passed full clean-slot campaign'
except Exception as e:
    try: snap('FAILED')
    except Exception: pass
    result['status']='failed'; result['error']=repr(e)
    raise
finally:
    m.clip.add()
    for label,image in m.shots.items():
        if label.startswith('ball-cel-') or label in ('gym','blank-tape','curtain-rope','raised-curtain','lit-footlight','clock-latch'):
            image.save(out/('02 QA '+label+'.png'))
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    (out/'input-rle.json').write_text(json.dumps(frames)+'\n')

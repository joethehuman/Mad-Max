"""Replay Piggy Back from the real Snow Ball handoff with controller inputs."""
from binascii import crc_hqx
from io import BytesIO
from tempfile import TemporaryDirectory
from shutil import copyfile

from pyboy import PyBoy
from pathlib import Path
import hashlib
import json
import sys

from PIL import Image
import mindplay as replay

SCHOOL, STORM = 10, 11
HALL, CLASS, WEST, LOCKERS, CATWALK, LOBBY, BALL = range(7)
GROUND = 120
FPS = 262144 / 4389
OUT = replay.review / 'piggy-back'
OUT.mkdir(exist_ok=True)
shots = {}
clips = {}
report = {}


def b(name):
    return replay.byte('pig_'+name)


def w(name):
    return replay.word('pig_'+name)


def signed(value):
    return value if value<32768 else value-65536


def enemies():
    address = replay.sym['pig_enemies']
    for i in range(3):
        x,y,hp,kind,action,timer,left,flash = unpack_actor(address+i*9)
        if hp:
            yield x,y,hp,kind,action,timer,left,flash


def unpack_actor(addr):
    m = replay.g.memory
    return (signed(m[addr]|m[addr+1]<<8), *m[addr+2:addr+9])


def objects():
    address = replay.sym['pig_objects']
    m = replay.g.memory
    for i in range(4):
        addr=address+i*7
        if m[addr+4]:
            yield signed(m[addr]|m[addr+1]<<8),*m[addr+2:addr+7]


def state():
    return (replay.frames,b('room'),w('x'),b('y'),b('health'),b('wave'),b('barrier'),
            b('boss_phase'),b('boss_action'),b('boss_ticks'),tuple(enemies()),tuple(objects()))


def snap(label):
    shots[label] = replay.g.screen.image.convert('RGB').copy()


def motion(label, frames, *buttons):
    clip = clips.setdefault(label, [])
    for i in range(frames):
        replay.step(1,*buttons)
        if i%2==0:
            clip.append(replay.g.screen.image.convert('RGB').copy())


def until(test, *keys, limit=1200):
    for _ in range(limit):
        if test():
            return
        replay.step(1,*keys)
    raise AssertionError(('timeout',keys,state()))


def checkpoint():
    saved = BytesIO()
    replay.keys()
    replay.step(2)
    replay.g.save_state(saved)
    saved.seek(0)
    return saved


def restore(saved):
    replay.keys()
    saved.seek(0)
    replay.g.load_state(saved)
    replay.step(1)


def door(room):
    replay.step(8)
    until(lambda:b('room')==room,'up',limit=70)
    replay.step(22)
    replay.check_hud()


def tap(*buttons):
    advance(*buttons)
    advance('b',*buttons)
    advance(*buttons)


def walk_to(x):
    for _ in range(500):
        if abs(w('x')-x)<=2:
            replay.step(1)
            return
        replay.step(1,'right' if w('x')<x else 'left')
    raise AssertionError(('walking',x,state()))


ROOTS = {HALL:[280,522,748],CLASS:[275,493,719,927,1193,1451],WEST:[266,478,732,947,1183],
         LOCKERS:[276,516,754],CATWALK:[305,565,827,996,1239,1481]}


def advance(*buttons):
    old=b('beat')
    for _ in range(6):
        replay.step(1,*buttons)
        if b('beat')!=old or b('health')==0:
            return

def to(x):
    # Walk, jump roots and respond to visible actors using only the pad.
    keys=set()
    for _ in range(9000):
        pos=w('x')
        if abs(pos-x)<=2 and not b('barrier'):
            replay.step(1)
            return
        if b('health')==0:
            raise AssertionError(('could not reach',x,state()))
        direction='right' if pos<x else 'left'
        want={direction}
        if 'a' in keys and b('y')<GROUND:
            want.add('a')
        if b('barrier'):
            want=fight_inputs(want,keys)
        else:
            roots=ROOTS.get(b('room'),[])
            if direction=='right' and any(12<=r-pos<=23 for r in roots) and b('y')==GROUND:
                want.add('a')
            if direction=='left' and any(23<=pos-r<=37 for r in roots) and b('y')==GROUND:
                want.add('a')
        if abs(pos-x)<=2 and not b('barrier'):
            want.discard(direction)
        advance(*want)
        keys=want
    raise AssertionError(('stalled',x,state()))


def fight_inputs(want, last):
    x,y=w('x'),b('y')
    nearby=list(enemies())
    if not nearby:
        return set()
    guards=[a for a in nearby if a[3]==2]
    ground=[a for a in nearby if a[3]!=1]
    urgent=[]
    for a in ground:
        ax,_,_,kind,action,timer,left,_=a
        distance=abs(ax-x)
        incoming=(x<ax)==bool(left)
        if distance<=54 and incoming and (action==2 or (action==1 and timer<=8)):
            urgent.append(a)
    jump={'a'} if 'a' in last and y<GROUND else set()
    if urgent and y==GROUND and 'a' not in last:
        threat=min(urgent,key=lambda a:abs(a[0]-x))
        jump={'a'}
        # Move through the lunger, so their recovery stays within shove range.
        return jump|{'right' if threat[0]>x else 'left'}
    a=min(ground or nearby,key=lambda a:abs(a[0]-x))
    if b('held')!=255:
        a=min(nearby,key=lambda a:abs(a[0]-x))
        direction='right' if a[0]>=x else 'left'
        if abs(a[0]-x)<19:
            return jump|{'left','b'}
        if abs(a[0]-x)<94 and abs(a[1]-13-(y-20))<24:
            if (direction=='left')==bool(b('left')):
                return jump
            return jump|{direction,'b'}
        return jump|{direction,'b'}
    thrown=[o for o in objects() if o[3]==2 and abs(o[0]-x)<64]
    chair=[o for o in objects() if o[3]==1 and abs(o[0]-x)<40]
    if thrown or (chair and guards and abs(a[0]-x)>21):
        o=(thrown or chair)[0]
        direction='right' if o[0]>=x else 'left'
        if (direction=='left')==bool(b('left')):
            return jump|{'b'}
        return jump|{direction,'b'}
    ax,ay,_,kind,action,_,left,_=a
    direction='right' if ax>=x else 'left'
    gap=abs(ax-x)
    in_front=(x<ax)==bool(left)
    if kind==1 and gap<60 and abs(y-ay)>19 and y==GROUND and 'a' not in last:
        return {direction,'a'}
    if gap<=60 and abs(y-ay)<=22 and (kind!=2 or action>=3 or not in_front) and action!=2:
        if 'b' in last:
            return jump if (direction=='left')==bool(b('left')) else jump|{direction}
        return jump|({'b'} if (direction=='left')==bool(b('left')) else {direction,'b'})
    if gap>36 or (urgent and y<GROUND):
        return jump|{direction}
    return jump


def snow_ball_handoff():
    replay.first_room()
    replay.school()
    replay.theater()
    replay.clock()
    replay.enter_room(7,['right'])
    replay.skate(7)
    replay.go(184)
    replay.settled()
    replay.enter_room(10,['up'])
    replay.step(135)
    replay.check_ending_pixels()
    snap('01 Chapter 2 contact')
    assert replay.w('flags')&1024
    seed=latest_save()
    assert journal(seed)[1]==2
    (OUT/'Chapter 3 start.sav').write_bytes(seed)
    replay.menu_press('start')
    until(lambda: replay.byte('chapter_state')==SCHOOL and b('intro'))
    replay.step(65)
    snap('02 Snow Ball handoff')
    until(lambda: b('room')==HALL and not b('intro'),limit=260)
    replay.step(22)
    snap('03 Hall and gym window')
    print('entered Eleven section',state(),flush=True)
    return checkpoint()


def guard_check():
    point=checkpoint()
    until(lambda:b('barrier'),'right',limit=120)
    until(lambda:any(a[3]==2 and a[4]==1 for a in enemies()),limit=130)
    motion('Guard and chair',10)
    tap()
    until(lambda:b('cause')==6,limit=30)
    assert any(a[2]==6 for a in enemies()),state()
    snap('07 Guard braces against the shove')
    restore(point)
    until(lambda:b('barrier'),'right',limit=120)
    until(lambda:b('held')!=255,'b',limit=45)
    motion('Guard and chair',10,'b')
    motion('Guard and chair',13)
    until(lambda:any(a[2]<6 for a in enemies()),limit=55)
    snap('07 Thrown chair broke the guard')
    restore(point)


def latest_save():
    with TemporaryDirectory() as temp:
        cart=Path(temp)/'handoff.gbc'
        copyfile(replay.rom,cart)
        clone=PyBoy(str(cart),window='null',cgb=True,sound_emulated=True)
        clone.load_state(checkpoint())
        clone.stop(save=True)
        seed=cart.with_suffix('.gbc.ram').read_bytes()
        assert len(seed)==8192
        return seed


def journal(seed):
    records=[]
    for offset in (0x40,0x60):
        p=seed[offset:offset+17]
        if p[:3]==b'MX\x04' and crc_hqx(p[1:15],0xffff)==int.from_bytes(p[15:17],'little'):
            records.append((int.from_bytes(p[3:5],'little'),p[12],int.from_bytes(p[8:10],'little')))
    return max(records)


def school(west):
    branch = 'West wing' if west else 'Locker room and catwalk'
    start=replay.frames
    mark={}
    to(955)
    mark['hall']=round((replay.frames-start)/FPS,1)
    print(branch,'hall',mark['hall'],flush=True)
    door(CLASS)
    to(1719 if west else 1803)
    mark['class']=round((replay.frames-start)/FPS,1)
    print(branch,'class',mark['class'],flush=True)
    door(WEST if west else LOCKERS)
    if west:
        start_clock=replay.frames
        guard_check()
        start+=replay.frames-start_clock
        to(1411)
    else:
        to(440)
        assert not b('healed')
        replay.press('up')
        assert b('healed') and b('health')==5
        snap('08 First aid')
        to(987)
        door(CATWALK)
        to(765)
        snap('09 Catwalk')
        door(HALL)
        assert b('shortcut')
        door(CATWALK)
        to(1603)
    door(LOBBY)
    mark['gym_doors']=round((replay.frames-start)/FPS,1)
    if abs(w('x')-99)>9:
        walk_to(99)
    if not west:assert b('shortcut') and b('healed')
    print(branch,'gym doors',mark['gym_doors'],flush=True)
    snap('10 Gym checkpoint')
    door(BALL)
    return start,mark,branch


def clear_sweep():
    until(lambda:b('boss_action')==1,limit=480)
    motion('Floor sweep',20)
    until(lambda:b('boss_action')==2,limit=70)
    motion('Floor sweep',9,'a')
    snap('11 Jumping the sweep')
    until(lambda:b('boss_action')==4,'a',limit=60)
    tap('a')


def boss():
    walk_to(66)
    inside=replay.g.screen.ndarray[81:117,136:158,:3].copy()
    for phase in range(4):
        until(lambda: b('boss_action') in (1,3),limit=480)
        if b('boss_action')==1:
            clear_sweep()
        else:
            motion('Chair and catch',20)
            until(lambda:b('boss_action')==4,limit=75)
            until(lambda:b('held')!=255,'b',limit=28)
            motion('Chair and catch',8,'b')
            assert b('held')!=255,state()
            snap('12 Catching Vecna’s chair')
            motion('Chair and catch',15)
        until(lambda: b('boss_phase')==phase+1,limit=70)
        replay.step(10)
        snap(f'14 Counter {phase+1}')
        if phase==0:assert not b('door_open') and b('boss_phase')==1
        if phase==1:assert not b('door_open') and b('boss_phase')==2
        if phase==2:assert not b('door_open') and b('boss_phase')==3
    assert b('door_open') and b('outro')
    assert (inside!=replay.g.screen.ndarray[81:117,136:158,:3]).any()
    motion('Max is free',75)
    snap('15 Max runs')
    until(lambda: replay.byte('chapter_state')==STORM,limit=350)
    replay.step(18)
    snap('16 First Run')
    x=w('x')
    replay.step(30,'right')
    assert w('x')>x+45
    replay.step(12,'right','a')
    assert b('y')<GROUND
    return replay.frames


def boss_retry():
    walk_to(66)
    until(lambda:b('boss_action')==1,limit=150)
    tap()
    replay.step(6)
    assert b('boss_phase')==0 and b('cause')==6,state()
    snap('13 Early shove met Vecna’s guard')
    clear_sweep()
    until(lambda:b('boss_phase')==1,limit=70)
    until(lambda:any(o[3]==2 for o in objects()),limit=400)
    until(lambda:any(o[3]==2 and abs(o[0]-w('x'))<=11 for o in objects()),limit=80)
    old=b('health')
    motion('Mistimed catch',16,'b')
    assert b('health')==old-1 and b('held')==255 and b('cause')==5,state()
    snap('13 Late catch took the chair hit')
    until(lambda:not b('health'),limit=3300)
    snap('13 Fell in the gym')
    replay.press('a')
    until(lambda:b('room')==LOBBY and b('health')==4,limit=250)
    replay.step(22)
    snap('13 Retry at the gym doors')
    assert b('boss_phase')==0
    door(BALL)
    boss()


def tutorial_checks():
    # First lunge. Wait for the crouch before tapping. The power should interrupt it.
    until(lambda:b('barrier'),'right',limit=250)
    walk_to(116)
    until(lambda:any(a[4]==1 for a in enemies()),limit=160)
    motion('Lunge windup',8)
    old=list(enemies())[0][2]
    tap()
    until(lambda:any(a[2]<old and a[4]==4 for a in enemies()),limit=14)
    motion('Lunge windup',14)
    snap('04 Crouch interrupted')
    to(955)
    door(CLASS)
    walk_to(43)
    start=w('x')
    for _ in range(10):advance('right')
    free=w('x')-start
    until(lambda:b('held')!=255,'b',limit=50)
    snap('05 Loose classroom chair caught')
    start=w('x')
    for _ in range(10):advance('right','b')
    assert 0<w('x')-start<free,state()
    motion('Classroom catch and throw',10,'b')
    until(lambda:b('barrier'),'right','b',limit=180)
    motion('Classroom catch and throw',15)
    assert any(o[3]==3 for o in objects()) or not list(enemies()) or any(a[2]<3 for a in enemies()),state()
    to(305)
    until(lambda:b('barrier'),'right',limit=70)
    old=b('health')
    until(lambda:b('health')<old,limit=400)
    replay.step(12)
    assert b('cause') in (1,2),state()
    snap('06 Hit in the mixed classroom')
    assert b('invincible')>0
    to(1719)
    assert b('health')>0


def save_evidence():
    if shots:
        sheet=Image.new('RGB',(640,144*((len(shots)+3)//4)))
        for i,(title,im) in enumerate(sorted(shots.items())):
            im.save(OUT/(title+'.png'))
            sheet.paste(im,(i%4*160,i//4*144))
        sheet.save(OUT/'Native frame sheet.png')
    for label,clip in clips.items():
        clip[0].save(OUT/(label+'.gif'),save_all=True,append_images=clip[1:],
                     duration=34,loop=0,optimize=False)
    report['vblank_map_peak']=replay.max_map_cells
    (OUT/'Replay.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    report['sha256']=hashlib.sha256(replay.rom.read_bytes()).hexdigest()
    try:
        hall=snow_ball_handoff()
        tutorial_checks()
        report['classroom']='Interrupted a lunge, caught a loose chair, measured slower movement, threw it, took a mixed encounter hit and recovered.'
        for west in (True,False):
            restore(hall)
            start,marks,branch=school(west)
            _,clear,flags=journal(latest_save())
            assert clear==2 and flags&8192, (clear,flags)
            if not west:assert flags&16384,flags
            entry=checkpoint() if west else None
            finished=boss()
            assert journal(latest_save())[1]==3
            report[branch]={'elapsed_seconds':round((finished-start-2)/FPS,1),'splits':marks}
            print(branch,report[branch],flush=True)
            if entry is not None:
                restore(entry);boss_retry()
                report['checkpoint']='Mistimed both powers, lost the fight, retried from the doors and cleared all counters.'
    except BaseException:
        snap('Failure')
        print('replay stopped',state(),flush=True)
        raise
    finally:
        save_evidence()
        replay.g.stop(save=False)
        replay.tmp.cleanup()

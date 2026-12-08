"""Controller-only safe-door/save regression on two isolated battery copies.

Only the already-completed Ch1/Ch2 precondition is a synthetic v7 journal.
The player traverses every tested Ch3 doorway and battle using the pad;
a cold Continue creates a new PyBoy reading the ROM's own persisted battery.
Usage: pyboy-venv/bin/python tools/piggy-save-check.py 'build/Mad Max.gbc'
"""
from binascii import crc_hqx
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
import argparse, hashlib, re, shutil, sys
from pyboy import PyBoy

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('rom',type=Path)
args=ap.parse_args()
symbols={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',args.rom.with_suffix('.noi').read_text(),re.M)}
def row(slot,seq,clear,version=7,point=None):
    b=bytearray((77,88,version,seq&255,seq>>8,0,39,0,0,0,116,slot,clear,0,1,0,0,0,0))
    if version==8:b.extend(point or bytes(7))
    return b+crc_hqx(b[1:],65535).to_bytes(2,'little')
def records(data,slot):
    valid=[]
    for addr in (0x40+64*slot,0x60+64*slot):
        r=data[addr:addr+32];end={7:19,8:26}.get(r[2],0)
        if r[:2]==b'MX' and end and crc_hqx(r[1:end],65535)==int.from_bytes(r[end:end+2],'little'):
            valid.append((int.from_bytes(r[3:5],'little'),addr,r))
    return sorted(valid)

with TemporaryDirectory() as tmp:
    d=Path(tmp);cart=d/'game.gbc';shutil.copyfile(args.rom,cart)
    battery=cart.with_suffix('.gbc.ram')
    m=ModuleType('mindplay');m.review=d;m.frames=0;m.sym=symbols
    def boot():
        global held
        held=set();m.g=PyBoy(str(cart),window='null',cgb=True,sound_emulated=True);m.g.set_emulation_speed(0)
        m.g.tick(270,False,True)
    def step(n,*keys):
        global held
        now=set(keys)
        for k in held-now:m.g.button_release(k)
        for k in now-held:m.g.button_press(k)
        held=now;m.g.tick(n,False,True);m.frames+=n
    def read(k,off=0):return m.g.memory[symbols[k]+off]
    def press(k):step(6);step(5,k);step(22)
    m.step=step;m.byte=read;m.word=lambda k:read(k)+read(k,1)*256;m.press=press;m.check_hud=lambda:None
    sys.modules['mindplay']=m
    import piggyplay as play
    def cold(slot,room,anchor=None,waves=None):
        boot();assert read('opening_page')==1
        press('a');assert read('opening_page')==3
        if read('opening_cursor')!=slot:press('down')
        press('a');press('a')
        play.until(lambda: read('campaign_track')==3 and play.b('room')==room,limit=500)
        if play.b('intro'):play.until(lambda: not play.b('intro'),limit=400)
        step(12)
        assert read('active_slot')==slot and read('saves',slot*13+1)==2
        if anchor is not None:
            assert read('pig_checkpoints',slot*7)==anchor
        if waves is not None:assert play.b('cleared_waves')==waves
    def quit_to_title():
        press('start');press('b');step(135)
        assert read('opening_page')==1 and read('chapter_state')==0
        m.g.stop(save=True)
    def init(slot):
        data=bytearray(8192)
        for i,c in enumerate((2 if slot==0 else 1,2 if slot==1 else 1)):
            r=row(i,11,c);addr=0x40+i*64;data[addr:addr+len(r)]=r
        battery.write_bytes(data);return bytes(data)
    for slot,west in enumerate((True,False)):
        original=init(slot);cold(slot,play.HALL)
        play.to(955);play.door(play.CLASS)
        # Cut power without pressing Pause/B directly after a real door.
        m.g.stop(save=True);cold(slot,play.CLASS,4,0)
        assert play.w('x')==26
        play.to(1719 if west else 1803);play.door(play.WEST if west else play.LOCKERS)
        if west:
            play.to(430)
            assert play.b('cleared_waves')&3==3
            # Redo only the live group; dropped chair or partially damaged AI are not persisted.
            play.until(lambda: play.b('barrier'),'right',limit=1200)
            assert play.b('wave')>=2
        else:
            play.to(440);press('up');assert play.b('healed')
            play.to(987);play.door(play.CATWALK)
            play.to(765);play.door(play.HALL);play.door(play.CATWALK)
        room=play.b('room'); waves=play.b('cleared_waves');hp=play.b('health');healed=play.b('healed')
        anchor=7 if west else 12
        quit_to_title()
        saved=battery.read_bytes();theirs=slice(0x40+64*(1-slot),0x80+64*(1-slot))
        assert saved[theirs]==original[theirs]
        seq,addr,r=records(saved,slot)[-1]
        assert r[2]==8 and r[12]==2 and r[19]==anchor and r[20]==hp+healed*8 and r[21+room]==waves
        cold(slot,room,anchor,waves)
        assert play.w('x')==(26 if west else 765) and play.b('health')==hp and play.b('healed')==healed
        assert not play.b('barrier') and not play.b('boss_phase')
        # Real door/boss remains reachable from the cold resume, also tests that the barrier recipes still work.
        play.to(1411 if west else 1603);play.door(play.LOBBY)
        play.walk_to(99);play.door(play.BALL)
        quit_to_title();cold(slot,play.LOBBY,14)
        assert play.w('x')==99
        m.g.stop(save=False)
        print('PASS',('west' if west else 'catwalk'),f'Slot {slot+1}: migrated v7; cold room',room, 'door',anchor,'waves',hex(waves),'HP',hp,'first aid',healed,'then gym -> boss -> safe lobby; other slot unchanged.',flush=True)
    for dev in (False,True):
        data=bytearray(init(0));r=row(0,21,6);data[0x40:0x40+len(r)]=r
        battery.write_bytes(data);boot()
        if dev:
            step(5,'select','start');step(18);assert read('opening_page')==8
        else:
            press('a');press('a');press('down');press('a');assert read('opening_page')==5
        while read('opening_cursor')!=2:press('down')
        press('a');play.until(lambda:read('campaign_track')==3 and play.b('room')==play.HALL)
        play.until(lambda: not play.b('intro'),limit=400)
        play.to(955);play.door(play.CLASS);quit_to_title()
        assert battery.read_bytes()==bytes(data)
        print('PASS',('developer' if dev else 'normal completed replay'),'after fights, automatic safe-door and Pause/B leave both journals byte-identical',flush=True)
    # The older side remains valid after a delete of a migrated high-quality checkpoint.
    # Its newer empty tombstone must suppress it, including on cold boot.
    data=bytearray(init(0));r=row(0,12,2,8,[7,4,15,127,3,0,0]);data[0x60:0x60+len(r)]=r
    battery.write_bytes(data);boot();press('up');press('a');assert read('opening_page')==2
    if read('opening_cursor')!=0:press('up')
    press('a');assert read('opening_page')==7;press('down');press('a')
    m.g.stop(save=True);after=battery.read_bytes()
    assert records(after,0)[-1][2][14]==0 and after[0x80:0xc0]==data[0x80:0xc0]
    boot();assert read('saves')==0 and read('saves',13)==1 and not read('pig_checkpoints')
    m.g.stop(save=False);print('PASS tombstone survives cold boot; other tape preserved',flush=True)
    # Damage a newly written v8 record: older plausible v7 is still meaningful,
    # and a marker torn mid-write must never displace the older side.
    for mode in ('bad CRC','torn marker','unknown anchor','invalid health','invalid waves','sequence wrap'):
        data=bytearray(8192)
        old=row(0,65535 if mode=='sequence wrap' else 31,2);data[0x40:0x40+len(old)]=old
        flags=[7,4,15,127,3,0,0];chosen=7 if mode=='sequence wrap' else 0
        if mode=='unknown anchor':flags[0]=29
        if mode=='invalid health':flags[1]=7
        if mode=='invalid waves':flags[4]=255
        new=row(0,0 if mode=='sequence wrap' else 32,2,8,flags)
        if mode=='bad CRC':new[-1]^=64
        if mode=='torn marker':new[0]=0
        data[0x60:0x60+len(new)]=new;battery.write_bytes(data)
        cold(0,play.WEST if chosen else play.HALL,chosen)
        m.g.stop(save=False); print('PASS',mode,flush=True)
    print('ROM SHA-256',hashlib.sha256(args.rom.read_bytes()).hexdigest())

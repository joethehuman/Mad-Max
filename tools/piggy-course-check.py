"""Controller replay of the new school course using a private completed-Ch2 tape."""
import argparse
from binascii import crc_hqx
import hashlib
import io
from pathlib import Path
import re
import tempfile

from pyboy import PyBoy


def seeded_tape():
    record=bytearray((77,88,7,1,0,0,39,0,0,0,116,0,2,0,1,0,0,0,0))
    record+=crc_hqx(record[1:],65535).to_bytes(2,'little')
    data=bytearray(8192);data[0x40:0x40+len(record)]=record
    return data


class Run:
    def __init__(self,rom,artifacts):
        self.symbols={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text(),re.M)}
        self.temp=tempfile.TemporaryDirectory()
        cart=Path(self.temp.name)/'school.gbc';cart.write_bytes(rom.read_bytes())
        self.cart=cart;cart.with_suffix('.gbc.ram').write_bytes(seeded_tape())
        self.open_emulator();self.frames=0;self.artifacts=artifacts
        if artifacts:artifacts.mkdir(parents=True,exist_ok=True)

    def open_emulator(self):
        self.held=set()
        self.gb=PyBoy(str(self.cart),window='null',cgb=True,sound_emulated=False)
        self.gb.set_emulation_speed(0)

    @classmethod
    def attach(cls,gb,symbols,held=()):
        """Attach to an already-running replay. buttons() returns next pad set."""
        instance=cls.__new__(cls)
        instance.gb=gb;instance.symbols=symbols;instance.held=set(held)
        instance.frames=0;instance.artifacts=None
        return instance

    def mem(self,k,off=0):
        return self.gb.memory[self.symbols[k]+off]

    def val(self,k):return self.mem('pig_'+k)
    def word(self,k):return self.val(k)+256*self.mem('pig_'+k,1)

    def actors(self):
        for n in range(2):
            a=self.symbols['pig_enemies']+n*9
            v=self.gb.memory[a:a+9]
            yield (v[0]+256*v[1],*v[3:])

    def step(self,buttons=(),n=1):
        now=set(buttons)
        for b in self.held-now:self.gb.button_release(b)
        for b in now-self.held:self.gb.button_press(b)
        self.held=now
        self.gb.tick(n,False,False);self.frames+=n

    def tap(self,b):
        self.step([],5);self.step([b],5);self.step([],22)

    def snap(self,label):
        if not self.artifacts:return
        self.gb.tick(1,True,False);self.frames+=1
        self.gb.screen.image.save(self.artifacts/(label+'.png'))

    def boot(self,easy=False,room=0,cold=False):
        self.step([],300);assert self.mem('opening_page')==1
        for _ in range(2):self.tap('a')
        assert self.mem('opening_page')==4
        if easy and not cold:self.tap('right')
        if easy:assert self.mem('course_assist')==1
        self.tap('a')
        for _ in range(550):
            if self.mem('campaign_track')==3 and self.mem('chapter_state')==10 and not self.val('intro'):break
            self.step()
        assert self.val('room')==room and self.val('health')==3 and not self.val('intro')

    def snapshot(self):
        state=io.BytesIO();self.gb.save_state(state)
        return state.getvalue(),self.held.copy(),self.frames

    def restore(self,state):
        data,self.held,self.frames=state
        self.held=self.held.copy()
        self.gb.load_state(io.BytesIO(data))

    def boss_buttons(self):
        action,timer=self.val('boss_action'),self.val('boss_ticks')
        x=self.word('x')
        buttons={'right'}
        if action==1 and timer<11:buttons.add('a')
        if action==2 and ('a' in self.held or self.val('y')<120):buttons.add('a')
        if action==4 and x>=94 and self.val('y')==120 and 'b' not in self.held:buttons.add('b')
        return buttons

    def buttons(self,bypass=False):
        if self.val('room')==6:return self.boss_buttons()
        x,y=self.word('x'),self.val('y')
        keys={'right'}
        if y<120 and 'a' in self.held:keys.add('a')
        for ax,hp,kind,action,timer,left,flash in self.actors():
            if not hp or not (-5<=ax-x<=65):continue
            if not bypass or action==6:
                if y>=106 and 0<=ax-x<=18 and (kind==0 or action==3) and 'b' not in self.held:
                    keys.add('b');continue
            if (kind==2 or bypass) and y==120 and action in (1,2) and (action==2 or timer<13) :
                keys.add('a')
        return keys

    def play(self,bypass=False):
        start=self.frames;seen=set();entrances={0:self.snapshot()};hearts=3;history=[];photographed=set()
        while self.frames-start<14500:
            r,w,h=self.val('room'),self.val('wave'),self.val('health')
            if h>hearts:raise AssertionError(('unplanned chapter restart',r,w,history))
            if h!=hearts:history.append((self.frames-start,r,w,h));hearts=h
            assert h,('defeated',r,w,self.word('x'),history)
            if self.mem('campaign_track')==4:break
            if not self.val('outro') and self.val('encounter_live') and w not in seen:
                seen.add(w)
            if self.artifacts and r!=6 and w in seen and w not in photographed:
                for ax,hp,kind,action,timer,left,flash in self.actors():
                    if hp and action==1 and 0<ax-self.word('camera')<150:
                        self.snap(f'placement-{w+1:02d}')
                        photographed.add(w);break
            if r not in entrances:
                entrances[r]=self.snapshot()
                print('door',r,'frames',self.frames-start,'hearts',h,flush=True)
            if self.val('outro'):
                active=self.frames-start
                self.snap('rescue')
                assert seen==set(range(10)),seen
                assert self.mem('pending_tracks')==3
                for _ in range(800):
                    if self.mem('campaign_track')==4:break
                    self.step()
                assert self.mem('campaign_track')==4
                print('PASS','bypass' if bypass else 'combat',f'{active} emulator fields ({active/59.7275:.1f} s), ten encounters, health history {history}, rescue saved then Track 4',flush=True)
                return entrances
            self.step(self.buttons(bypass))
        raise AssertionError(('no rescue',self.val('room'),self.word('x'),self.val('boss_action'),self.val('y')))

    def wrong_inputs(self,entrances):
        self.restore(entrances[0])
        for _ in range(1000):
            enemy=next(self.actors())
            if (self.val('encounter_live') and enemy[1] and
                25<enemy[0]-self.word('x')<35):break
            self.step({'right'})
        assert self.val('encounter_live') and self.val('wave')==0
        self.step({'b'},4)
        assert next(self.actors())[1] and self.val('fx_ticks')
        self.restore(entrances[0])
        for _ in range(2200):
            if self.val('barrier') and self.word('x')>=934:break
            keys=self.buttons(bypass=True);keys.discard('b');self.step(keys)
        assert self.val('barrier') and self.word('x')==934 and self.val('health')
        self.step({'right'},12);self.step({'right','a'},44);self.step({'right'},8)
        assert self.val('barrier') and self.word('x')==934
        self.snap('fire-door-wedged')
        self.step({'b'},6);assert not self.val('barrier')
        self.step({'right'},95);assert self.val('room')==1
        self.restore(entrances[1])
        for _ in range(900):
            x,hp,kind,action,*_=next(self.actors())
            if hp and kind==2 and action==1 and 12<=x-self.word('x')<=18:break
            self.step({'right'})
        assert 12<=next(self.actors())[0]-self.word('x')<=18
        self.step({'right','b'},3)
        assert self.val('cause')==3 and next(self.actors())[1]==1
        self.snap('guard-blocks-frontal-palm')
        hp=self.val('health')
        for _ in range(160):
            if self.val('health')<hp:break
            self.step()
        assert self.val('health')==hp-1 and self.val('invincible')
        self.step([],20);assert self.val('health')==hp-1
        print('PASS out-of-range palm misses, wedged door resists jump until struck, frontal guard blocks, a rush costs one heart')

    def failed(self,entrance,easy):
        self.restore(entrance)
        hp=self.val('health')
        for _ in range(2200):
            if not self.val('health'):break
            self.step()
        assert self.val('health')==0,(hp,self.val('boss_action'),self.word('x'))
        self.tap('a')
        assert self.val('room')==(2 if easy else 0) and self.val('health')==3 and not self.val('intro')
        print('PASS ballroom defeat, A restores three hearts at',('gym corridor' if easy else 'first hall'))

    def cold_continue(self,entrances):
        for room,anchor in ((1,4),(2,7)):
            self.restore(entrances[room])
            for _ in range(180):
                self.step()
                if self.mem('pig_checkpoints')==anchor:break
            assert self.mem('pig_checkpoints')==anchor
            self.step([],14)
            # Cut power after the in-game doorway write, boot a new emulator
            # on this test-only battery, then select Continue -> Tape -> Resume.
            self.gb.stop(save=True)
            self.open_emulator()
            self.boot(easy=True,room=room,cold=True)
            assert self.word('x')==24 and self.val('health')==3
            assert self.mem('saves',1)==2 and self.mem('pig_checkpoints')==anchor
            print('PASS cold Continue preserved Easy and returned to',('classrooms' if room==1 else 'gym corridor'))

    def close(self):self.gb.stop(save=False);self.temp.cleanup()


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('rom',type=Path);cli.add_argument('--captures',type=Path)
    cli.add_argument('--easy',action='store_true');cli.add_argument('--bypass',action='store_true')
    args=cli.parse_args();run=Run(args.rom,args.captures)
    try:
        run.boot(args.easy);entrances=run.play(args.bypass)
        run.wrong_inputs(entrances);run.failed(entrances[6],args.easy)
        if args.easy:run.cold_continue(entrances)
        print('ROM SHA-256',hashlib.sha256(args.rom.read_bytes()).hexdigest())
    finally:run.close()

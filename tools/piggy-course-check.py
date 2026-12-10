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
        assert self.val('room')==room and self.val('health')==9 and not self.val('intro')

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
        buttons={'b'}
        if action in (3,7):
            # The red floor markers stay where Eleven stood at the wind-up.
            target=self.val('drop_x')
            if target>=72 and x>target-19:buttons.add('left')
            elif target<72 and x<target+19:buttons.add('right')
        else:
            if x<94 or self.val('left'):buttons.add('right')
            if action==1 and timer<=9:buttons.add('a')
            if action==2 and 'a' in self.held:buttons.add('a')
        return buttons

    def buttons(self,bypass=False):
        if self.val('room')==6:return self.boss_buttons()
        keys={'right'}
        if not bypass:
            keys.add('b')
            return keys
        if 'a' in self.held and self.val('y')<120:keys.add('a')
        for ax,hp,kind,action,timer,left,flash in self.actors():
            gap=ax-self.word('x')
            if not hp or not -5<=gap<=68:continue
            if action==6:keys.add('b')
            elif self.val('y')==120 and (action==2 or action==1 and timer<12):keys.add('a')
        return keys

    def play(self,bypass=False):
        start=self.frames;seen=set();entrances={0:self.snapshot()};hearts=9;history=[];photographed=set();boss_hits=[];boss_moves=set()
        while self.frames-start<14500:
            r,w,h=self.val('room'),self.val('wave'),self.val('health')
            if h>hearts:raise AssertionError(('unplanned chapter restart',r,w,history))
            if h!=hearts:history.append((self.frames-start,r,w,h));hearts=h
            assert h,('defeated',r,w,self.word('x'),history)
            if self.mem('campaign_track')==4:break
            if not self.val('outro') and self.val('encounter_live') and w not in seen:
                seen.add(w)
            if r==6 and not self.val('outro'):
                hp=self.val('boss_hp')
                if not boss_hits or boss_hits[-1]!=hp:
                    boss_hits.append(hp)
                move=(self.val('boss_phase'),self.val('boss_action'))
                if move not in boss_moves:
                    boss_moves.add(move)
                    if move[1] in (1,3,4):self.snap(f'vecna-{move[0]}-{move[1]}')
            if self.artifacts and r!=6 and w in seen and w not in photographed:
                for ax,hp,kind,action,timer,left,flash in self.actors():
                    if hp and action in (0,1,2,4) and 0<ax-self.word('x')<58:
                        self.snap(f'placement-{w+1:02d}')
                        photographed.add(w);break
            if r not in entrances:
                entrances[r]=self.snapshot()
                print('door',r,'frames',self.frames-start,'hearts',h,flush=True)
            if self.val('outro'):
                active=self.frames-start
                self.snap('rescue')
                assert seen==set(range(10)),seen
                assert boss_hits==list(range(9,0,-1)),boss_hits
                assert {(0,2),(1,7),(2,2),(2,7)}<=boss_moves,boss_moves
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
        while next(self.actors())[0]-self.word('x')>57 or not self.val('encounter_live'):
            self.step({'right'})
        self.step({'b'})
        self.step([],20)
        assert next(self.actors())[1]==0,'One tap must defeat the first Demodog from range.'
        self.restore(entrances[0])
        while not self.val('encounter_live') or next(self.actors())[0]-self.word('x')>43:
            self.step({'right'})
        self.step({'a','b','right'},12)
        assert self.val('y')<120 and next(self.actors())[1]==0,'A rising push should cross a nearby Demodog.'
        self.restore(entrances[0])
        for _ in range(2500):
            if self.val('barrier') and self.word('x')>=934:break
            keys=self.buttons(bypass=True);keys.discard('b');self.step(keys)
        assert self.val('barrier') and self.word('x')==934 and self.val('health')
        self.step({'right'},12);self.step({'right','a'},44);self.step({'right'},8)
        assert self.val('barrier') and self.word('x')==934
        self.snap('fire-door-wedged')
        self.step({'b'},12);assert not self.val('barrier')
        self.restore(entrances[1])
        values=[];hearts=self.val('health')
        for _ in range(600):
            self.step({'right','b'})
            hp=next(self.actors())[1]
            if hp or values:
                if not values or values[-1]!=hp:values.append(hp)
            if values and hp==0:break
        assert values==[3,2,1,0] and self.val('health')==hearts,values
        print('PASS ranged tap defeats the Demodog, sustained pushes stagger and defeat the Demogorgon in three hits, fire door clears.')

    def failed(self,entrance,easy):
        self.restore(entrance)
        hp=self.val('health')
        losses=[]
        for _ in range(4200):
            if not self.val('health'):break
            self.step()
            current=self.val('health')
            if current==hp:continue
            assert current==hp-1 and self.val('invincible')>0
            if losses:assert self.frames-losses[-1]>=60
            hp=current;losses.append(self.frames)
            self.step([],5)
            # The HUD stores empty, one-third, two-thirds and full heart tiles.
            if current:
                tiles=(205,202,203,206)
                expected=[tiles[min(3,max(0,current-i*3))] for i in range(3)]
                assert self.gb.memory[0x9c11:0x9c14]==expected
        assert self.val('boss_hp')==9 and len(losses)>=7
        assert self.val('health')==0,(hp,self.val('boss_action'),self.word('x'))
        self.tap('a')
        assert self.val('room')==(2 if easy else 0) and self.val('health')==9 and not self.val('intro')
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
            assert self.word('x')==24 and self.val('health')==9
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

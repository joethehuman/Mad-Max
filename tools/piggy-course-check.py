"""Controller replay of the new school course using a private completed-Ch2 tape."""
import argparse
from binascii import crc_hqx
import hashlib
import io
from pathlib import Path
import re
import tempfile

from pyboy import PyBoy


DORMANT, EMERGE = 8, 7
FULL_HEALTH = 9
AMBUSH_DOORS = {1: 352, 5: 1096, 6: 124}
WAFFLES = (460, 684, 792)
EXIT_CENTERS = (947, 1304, 1496)
EXIT_WAVES = (3, 6, 10)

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
            # Each marked lane stays fixed as the rock crosses from its rafter.
            target=self.val('drop_target')
            if target>=72 and x>target-19:buttons.add('left')
            elif target<72 and x<target+19:buttons.add('right')
        else:
            if x<94 or self.val('left'):buttons.add('right')
            if action==1 and timer<=9:buttons.add('a')
            if action==2 and 'a' in self.held:buttons.add('a')
        return buttons

    def buttons(self,crouch=False):
        if self.val('room')==6:return self.boss_buttons()
        x=self.word('x')
        targets=[(abs(ax-x),ax,kind,action) for ax,hp,kind,action,*_ in self.actors()
                 if hp and action not in (DORMANT, EMERGE)]
        if not targets:return {'right','b'}
        gap,ax,kind,action=min(targets)
        direction='left' if ax<x else 'right'
        if crouch and kind==0 and action in (1,2) and gap<76:
            return {'down',direction}
        return {direction,'b'}

    def presented_at_exit(self, room):
        """Compare the displayed OAM and scroll with the linked Eleven cel."""
        center = EXIT_CENTERS[room]
        width_addr = self.symbols['pig_widths'] + room * 2
        width = int.from_bytes(self.gb.memory[width_addr:width_addr + 2], 'little')
        camera = width - 160
        if self.gb.memory[0xff43] != camera % 256 or self.gb.memory[0xff40] & 0x82 != 0x82:
            return False
        # Eleven is first in hardware OAM. The current logic pose may be one
        # update ahead of the LCD, so accept any complete grounded cel.
        for pose in range(8):
            address = self.symbols[f'pig_pose_{pose}']
            bank, start = divmod(address, 65536)
            count = self.gb.memory[bank, start]
            parts = self.gb.memory[bank, start + 1:start + 1 + 3 * count]
            for i in range(count):
                dx, dy, tile = parts[i * 3:i * 3 + 3]
                oy, ox, shown_tile, flags = self.gb.memory[0xfe00 + i * 4:0xfe04 + i * 4]
                offset = 16 - (dx & 31) if flags & 0x20 else dx & 31
                if (ox, oy, shown_tile) != (center - camera - 4 + offset, 104 + dy, tile):
                    break
            else:
                return True
        return False

    def play(self,crouch=False):
        start=self.frames;seen=set();entrances={0:self.snapshot()};hearts=9;history=[];photographed=set();boss_hits=[];boss_moves=set();rafters=set()
        centered = set()
        reached_center = set()
        last_waffle = self.word('waffle_x')
        while self.frames-start<14500:
            r,w,h=self.val('room'),self.val('wave'),self.val('health')
            if r < 3 and w == EXIT_WAVES[r]:
                x = self.word('x')
                if r in reached_center:
                    assert x == EXIT_CENTERS[r], ('moved past the doorway', r, x)
                if x == EXIT_CENTERS[r]:
                    reached_center.add(r)
                    if self.presented_at_exit(r):
                        centered.add(r)
            waffle = self.word('waffle_x')
            if h > hearts:
                ballroom_refill = r == 6 and r not in entrances and h == FULL_HEALTH
                picked_up = (r < 3 and last_waffle and not waffle
                             and h == min(FULL_HEALTH, hearts + 3))
                assert ballroom_refill or picked_up, ('unexpected health gain', r, w, history)
            last_waffle = waffle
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
                if move[1]==3:rafters.add((self.val('drop_x'),self.val('drop_target')))
                if move not in boss_moves:
                    boss_moves.add(move)
                    if move[1] in (1,3,4):self.snap(f'vecna-{move[0]}-{move[1]}')
            if self.artifacts and r!=6 and w in seen and w not in photographed:
                for ax,hp,kind,action,timer,left,flash in self.actors():
                    if hp and action in (0,1,2,4) and 0<ax-self.word('x')<58:
                        self.snap(f'placement-{w+1:02d}')
                        photographed.add(w);break
            if r not in entrances:
                previous = {1: 0, 2: 1, 6: 2}[r]
                # The next room's state can initialize during the final LCD
                # field of the outgoing doorway. Hardware OAM still owns it.
                if previous in reached_center and self.presented_at_exit(previous):
                    centered.add(previous)
                assert previous in centered, ('missing centered exit frame', previous, EXIT_CENTERS[previous])
                entrances[r]=self.snapshot()
                print('door',r,'frames',self.frames-start,'hearts',h,flush=True)
            if self.val('outro'):
                active=self.frames-start
                self.snap('rescue')
                assert seen==set(range(10)),seen
                assert centered == {0, 1, 2}
                print('PASS grounded Eleven presented at the Fire Exit, Gym and Snow Ball door centers.', flush=True)
                assert boss_hits==list(range(9,0,-1)),boss_hits
                assert {(0,2),(1,7),(2,2),(2,7)}<=boss_moves,boss_moves
                assert rafters=={(16,36),(132,96),(64,60)},rafters
                for _ in range(12):
                    if self.mem('pending_tracks')==3:break
                    self.step()
                assert self.mem('pending_tracks')==3
                for _ in range(800):
                    if self.mem('campaign_track')==4:break
                    self.step()
                assert self.mem('campaign_track')==4
                print('PASS','crouch and counter' if crouch else 'combat',f'{active} emulator fields ({active/59.7275:.1f} s), ten encounters, health history {history}, rescue saved then Track 4',flush=True)
                return entrances
            self.step(self.buttons(crouch))
        raise AssertionError(('no rescue',self.val('room'),self.word('x'),self.val('boss_action'),self.val('y')))

    def waffle_checks(self, entrances):
        # Walk to each pickup with health missing, including the two raised
        # props. All damage, contact and pickup actions use ordinary joypad input.
        for room, center in enumerate(WAFFLES):
            self.restore(entrances[room])
            self.step([], 4)
            assert self.word('waffle_x') == center
            # Take enough hits to see a full three-tick recovery in the hall.
            target_health = 6 if room == 0 else 8
            for _ in range(1400):
                if self.val('health') <= target_health:
                    break
                self.step({'right'} if self.word('x') < 85 else ())
            assert 0 < self.val('health') <= target_health
            for _ in range(2800):
                if self.word('x') == center or not self.word('waffle_x'):
                    break
                hp = self.val('health')
                self.step(self.buttons())
            if room < 2:
                assert self.word('x') == center, (room, center, self.word('x'))
                assert self.word('waffle_x') == center, 'walking cannot reach a raised waffle'
                self.step([], 6)
                hp = self.val('health')
                self.snap(f'waffle-{room}-before')
                self.step({'a'}, 36)
            assert self.val('health') == min(FULL_HEALTH, hp + 3)
            assert not self.word('waffle_x'), ('missed waffle', room, self.word('x'))
            self.step([], 52)
            hp = self.val('health')
            tiles = (205, 202, 203, 206)
            assert self.gb.memory[0x9c11:0x9c14] == [tiles[min(3, max(0, hp-i*3))] for i in range(3)]
            self.snap(f'waffle-{room}-after')
            # Leave its original position and make a second pass.
            self.step({'left'}, 25)
            self.step({'right', 'a'}, 52)
            assert not self.word('waffle_x') and self.val('health') <= hp

        # At full health, actually jump through the hall waffle. Go past it,
        # take damage at the next encounter, and return for the same pickup.
        self.restore(entrances[0])
        center = WAFFLES[0]
        for _ in range(1600):
            if self.word('x') == center:
                break
            self.step(self.buttons())
        assert self.word('x') == center and self.val('health') == FULL_HEALTH
        self.step({'a'}, 52)
        assert self.word('waffle_x') == center
        for _ in range(1000):
            if self.val('health') < FULL_HEALTH:
                break
            self.step({'right'})
        assert 0 < self.val('health') < FULL_HEALTH and self.word('x') > center
        for _ in range(1000):
            if self.word('x') == center:
                break
            self.step({'left', 'b'})
        assert self.word('x') == center and self.word('waffle_x') == center
        hp = self.val('health')
        self.step({'a'}, 36)
        assert self.val('health') == min(FULL_HEALTH, hp + 3) and not self.word('waffle_x')
        print('PASS three waffle positions, two jump pickups, one floor pickup, full-health return and single use.')

    def ambush_checks(self, entrances):
        for room, (wave, door_x) in enumerate(AMBUSH_DOORS.items()):
            self.restore(entrances[room])
            for _ in range(3000):
                if self.val('wave') == wave and self.val('encounter_live'):
                    break
                self.step(self.buttons())
            assert self.val('wave') == wave and self.word('x') < door_x + 18
            approach = self.snapshot()
            for _ in range(460):
                front, rear = self.actors()
                if rear[3] == EMERGE:
                    break
                assert front[1], 'the front actor should still be alive'
                self.step({'right'})
            assert rear[3] == EMERGE and front[1], (room, door_x, self.word('x'), front, rear)
            self.restore(approach)
            # Defeat the front actor at range. The rear dog must wait inside
            # the actual painted door even after its partner has disappeared.
            for _ in range(650):
                front, rear = self.actors()
                assert rear[0] == door_x and rear[1] and rear[3] == DORMANT
                if not front[1]:
                    break
                self.step({'right', 'b'} if self.word('x') < door_x + 12 else {'b'})
            assert not next(self.actors())[1]
            self.step([], 22)
            assert list(self.actors())[1][3] == DORMANT
            for _ in range(300):
                if self.word('x') >= door_x + 18:
                    break
                assert list(self.actors())[1][3] == DORMANT
                self.step({'right'})
            assert self.word('x') == door_x + 18
            timers = set()
            for _ in range(20):
                anchor, hp, _, state, timer, left, _ = list(self.actors())[1]
                if state == EMERGE:
                    assert hp and door_x <= anchor <= door_x + 6 and not left
                    if timer == 12:
                        assert anchor == door_x, (room, anchor, door_x)
                    timers.add(timer)
                if timers and state != EMERGE:
                    break
                self.step([])
            assert timers == set(range(1, 13)), (room, timers)
            self.snap(f'ambush-{room}-door')
        print('PASS three rear dogs hold for the door crossing and emerge for twelve updates at their painted doors.')

    def pursuit_checks(self,entrances):
        self.restore(entrances[0])
        for _ in range(500):
            if self.val('encounter_live') and next(self.actors())[3]==1:break
            self.step({'right'})
        assert next(self.actors())[3]==1
        warning=self.snapshot()
        for crouch in (False,True):
            self.restore(warning)
            crossed=False
            for _ in range(110):
                self.step({'down'} if crouch else ())
                ax,hp,kind,action,*_=next(self.actors())
                if crouch and self.val('crouch') and action==2 and abs(ax-self.word('x'))<=3:
                    self.snap('crouch-under-pounce')
                crossed |= ax<self.word('x')-5
                if action==3:break
            assert crossed and self.val('health')==(9 if crouch else 8),(crouch,self.val('health'),crossed)
        # Move beyond the first hidden dog. It must close from behind, commit
        # a rightward attack, and survive until Eleven turns her wave on it.
        self.restore(entrances[0])
        rear_attack=False
        for _ in range(1800):
            actors=list(self.actors())
            ax,hp,kind,act,timer,left,_=actors[1]
            if self.val('wave')==1 and self.val('encounter_live') and hp and act==2 and not left:
                rear_attack=True
                self.snap('rear-pounce')
                break
            self.step({'right','b'})
        assert rear_attack
        for _ in range(250):
            self.step(self.buttons())
            if not list(self.actors())[1][1]:break
        assert not list(self.actors())[1][1]
        self.restore(entrances[2])
        for _ in range(3500):
            if self.val('wave') == 9 and self.word('x') == EXIT_CENTERS[2]:break
            self.step(self.buttons() if self.val('wave')<9 else {'right'})
        assert self.word('x') == EXIT_CENTERS[2] and self.val('room') == 2 and self.val('wave') == 9
        self.step({'right'},30)
        assert self.val('room') == 2 and self.word('x') == EXIT_CENTERS[2]
        assert any(hp for _,hp,*_ in self.actors())
        for _ in range(700):
            self.step(self.buttons())
            if self.val('room')==6 and self.val('health')==9:break
        assert self.val('room')==6 and self.val('health')==9,(self.word('x'),self.val('health'),list(self.actors()))
        self.restore(entrances[6])
        for _ in range(450):
            self.step()
            if self.val('boss_action')==4:break
        assert self.val('health')==8 and self.val('boss_action')==4
        for _ in range(180):
            self.step({'right','b'})
            if self.val('boss_hp')<9:break
        assert self.val('boss_hp')<9
        print('PASS identical pounce hits standing Eleven and clears crouching Eleven; hidden dog attacks from behind; a missed sweep still allows a counter.')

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
            keys=self.buttons() if self.word('x')<825 else {'right'}
            self.step(keys)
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
        assert self.word('waffle_x') == WAFFLES[self.val('room')]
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
    cli.add_argument('--easy',action='store_true');cli.add_argument('--crouch','--bypass',action='store_true')
    args=cli.parse_args();run=Run(args.rom,args.captures)
    try:
        run.boot(args.easy);entrances=run.play(args.crouch)
        run.waffle_checks(entrances);run.ambush_checks(entrances)
        run.pursuit_checks(entrances);run.wrong_inputs(entrances);run.failed(entrances[6],args.easy)
        if args.easy:run.cold_continue(entrances)
        print('ROM SHA-256',hashlib.sha256(args.rom.read_bytes()).hexdigest())
    finally:run.close()

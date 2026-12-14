"""Controller replay of the new school course using a private completed-Ch2 tape."""
import argparse
from binascii import crc_hqx
import hashlib
import io
from pathlib import Path
import re
import tempfile

from pyboy import PyBoy


EMERGE, DORMANT, PERCH, DIVE = range(6, 10)
FULL_HEALTH = 9
WAIT, BOLT_TELL, BOLT, FALL_TELL, OPEN, REEL, DOWN, FALL, LEAP_TELL, LEAP, PUNCH_TELL, PUNCH = range(12)
AMBUSH_DOORS = {1: 256, 5: 712, 6: 124}
WAFFLES = (364, 396, 504)
EXIT_CENTERS = (659, 824, 1016)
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

    def signed_word(self, key):
        value = self.word(key)
        return value - 65536 if value >= 32768 else value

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
        self.gb.tick(n,bool(self.artifacts),False);self.frames+=n

    def tap(self,b):
        self.step([],5);self.step([b],5);self.step([],22)

    def snap(self,label):
        if not self.artifacts:return
        self.gb.screen.image.save(self.artifacts/(label+'.png'))

    def boot(self,easy=False,room=0,cold=False):
        self.step([],300);assert self.mem('opening_page')==1
        self.tap('down')  # Track List opens the saved tape's track and difficulty controls.
        for _ in range(2):self.tap('a')
        assert self.mem('opening_page')==5
        if easy and not cold:
            for _ in range(4):self.tap('down')
            self.tap('right')
            for _ in range(4):self.tap('up')
        if easy:assert self.mem('course_assist')==1
        self.tap('a')
        for _ in range(550):
            if self.mem('campaign_track')==3 and self.mem('chapter_state')==10:break
            assert not self.mem('story_holding')
            self.step()
        self.step([],20)
        if self.mem('intro_active'):
            self.tap('a')
        assert self.val('room')==room and self.val('health')==9
        assert not self.mem('field_pending')

    def snapshot(self):
        state=io.BytesIO();self.gb.save_state(state)
        return state.getvalue(),self.held.copy(),self.frames

    def restore(self,state):
        data,self.held,self.frames=state
        self.held=self.held.copy()
        self.gb.load_state(io.BytesIO(data))

    def boss_buttons(self):
        action = self.val('boss_action')
        x, boss = self.word('x'), self.val('boss_x')
        buttons = {'b'}
        if action in (PUNCH_TELL, PUNCH):
            return {'down'}
        if action in (FALL_TELL, FALL):
            target = self.val('drop_target')
            if abs(target - x) < 22:
                buttons.add('right' if target < 80 else 'left')
            return buttons
        if action == BOLT:
            # The vine can travel either way. Jump as its leading edge nears,
            # then hold A for the full arc even after it passes under Eleven.
            bolt = self.signed_word('sweep_x')
            if abs(bolt - x) <= 24 or self.val('y') < 120:
                buttons.add('a')
            return buttons
        if action in (LEAP_TELL, LEAP):
            return buttons
        left = boss < x
        if abs(boss - x) > 34 or bool(self.val('left')) != left:
            buttons.add('left' if left else 'right')
        return buttons

    def buttons(self,crouch=False):
        if self.mem('field_pending'):return set() if 'a' in self.held else {'a'}
        if self.val('room')==6:return self.boss_buttons()
        x=self.word('x')
        targets=[(abs(ax-x),ax,kind,action,timer) for ax,hp,kind,action,timer,*_ in self.actors()
                 if hp and action not in (DORMANT, EMERGE)]
        if not targets:return {'right','b'}
        gap,ax,kind,action,timer=min(targets)
        if action in (PERCH,DIVE):
            if action==DIVE or gap<=74:
                return {'down'}
            return {'right','b'}
        if kind==2 and action in (1,2):
            if action==2 or timer<=10:
                return {'a','b','left' if ax<x else 'right'}
            return {'b'}
        if self.val('y')<120:
            return {'a','b','left' if ax<x else 'right'}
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
        leap_positions = set()
        leap_directions = set()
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
                if move[1] == FALL_TELL:
                    rafters.add(self.val('drop_target'))
                if move[1] == LEAP:
                    leap_positions.add((self.val('boss_x'), self.val('boss_y')))
                    leap_directions.add(self.val('boss_left'))
                if move not in boss_moves:
                    boss_moves.add(move)
                    if move[1] in (BOLT_TELL,FALL_TELL,OPEN,LEAP,PUNCH_TELL):self.snap(f'vecna-{move[0]}-{move[1]}')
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
                print('PASS grounded Eleven presented at the Classroom, Gym and Snow Ball door centers.', flush=True)
                # The last hit and the start of the outro can straddle a scanout.
                assert self.val('boss_hp')==0
                if boss_hits[-1]!=0:boss_hits.append(0)
                assert boss_hits==list(range(9,-1,-1)),boss_hits
                assert {BOLT, FALL, LEAP, PUNCH, OPEN} <= {action for _, action in boss_moves}, boss_moves
                assert len(rafters) >= 2, ('identical ceiling lanes', rafters)
                assert min(x for x, y in leap_positions) < 40 and max(x for x, y in leap_positions) > 120
                assert min(y for x, y in leap_positions) < 95 and leap_directions == {0, 1}
                print(f'PASS Vecna crossed the room in both directions and dropped vines from x={sorted(rafters)}.', flush=True)

                for _ in range(12):
                    if self.mem('pending_tracks')==3:break
                    self.step()
                assert self.mem('pending_tracks')==3
                for _ in range(800):
                    if self.mem('campaign_track')==4:break
                    assert not self.mem('story_holding')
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
                self.step({'right'} if self.word('x') < (134 if room == 2 else 85) else ())
            assert 0 < self.val('health') <= target_health
            for _ in range(2800):
                if abs(self.word('x') - center) <= 1 or not self.word('waffle_x'):
                    break
                hp = self.val('health')
                self.step(self.buttons())
            if room < 2:
                assert abs(self.word('x') - center) <= 1, (room, center, self.word('x'))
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
            assert not self.mem('field_pending')
            # Leave its original position and make a second pass.
            self.step({'left'}, 25)
            self.step({'right', 'a'}, 52)
            assert not self.word('waffle_x') and self.val('health') <= hp

        # At full health, actually jump through the hall waffle. Go past it,
        # take damage at the next encounter, and return for the same pickup.
        self.restore(entrances[0])
        center = WAFFLES[0]
        for _ in range(1600):
            if abs(self.word('x') - center) <= 1:
                break
            self.step(self.buttons())
        assert abs(self.word('x') - center) <= 1 and self.val('health') == FULL_HEALTH
        self.step({'a'}, 52)
        assert self.word('waffle_x') == center
        for _ in range(1000):
            if self.val('health') < FULL_HEALTH:
                break
            self.step({'right'})
        assert 0 < self.val('health') < FULL_HEALTH and self.word('x') > center
        for _ in range(1000):
            if abs(self.word('x') - center) <= 1:
                break
            self.step({'left', 'b'})
        assert abs(self.word('x') - center) <= 1 and self.word('waffle_x') == center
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
                if room==2:
                    self.step(self.buttons())
                else:
                    self.step({'right', 'b'} if self.word('x') < door_x + 12 else {'b'})
            assert not next(self.actors())[1]
            self.step([], 22)
            assert list(self.actors())[1][3] == DORMANT
            for _ in range(300):
                if self.word('x') >= door_x + 18:
                    break
                assert list(self.actors())[1][3] == DORMANT
                self.step({'right'})
            assert 18 <= self.word('x')-door_x <= 19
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
        print('PASS identical pounce hits standing Eleven and clears crouching Eleven; hidden dog attacks from behind.')

    def recoil_checks(self, entrances):
        for room, health in ((0, 1), (1, 3)):
            self.restore(entrances[room])
            for _ in range(650):
                ax, hp, *_ = next(self.actors())
                if self.val('encounter_live') and hp == health and 0 < ax - self.word('x') <= 44:
                    break
                self.step({'right'})
            assert hp == health
            if room and self.mem('course_assist')==0:
                # On Hard the first frontal push meets a raised guard.
                self.step({'a'},4)
            self.step({'b'})
            for _ in range(30):
                ax, hp, *_ = next(self.actors())
                if hp == health - 1:
                    break
                self.step()
            assert hp == health - 1
            origin = ax
            path = []
            for _ in range(65):
                ax, hp, _, action, timer, *_ = next(self.actors())
                y = self.gb.memory[self.symbols['pig_enemies'] + 2]
                if action != 4 or timer == 0:
                    break
                if y <= 109 and all(previous_y > 109 for _, previous_y in path):
                    self.snap('recoil-' + ('defeated' if health == 1 else 'surviving'))
                path.append((ax, y))
                self.step()
            assert max(x for x, _ in path) - origin >= 18 and min(y for _, y in path) <= 109, (room, path)
            if health > 1:
                for _ in range(4):
                    if action != 4:
                        break
                    self.step()
                    _, hp, _, action, *_ = next(self.actors())
                assert hp == health - 1 and y == 120 and action != 4, (room, hp, action, y, path)
        print('PASS a defeated Demodog and a surviving Demogorgon both leave the floor and slide away from the hit.')

    def boss_attack_checks(self, entrance):
        self.restore(entrance)
        tells = {}
        for _ in range(3500):
            action = self.val('boss_action')
            if action in (BOLT_TELL, PUNCH_TELL) and action not in tells and not self.val('invincible'):
                tells[action] = self.snapshot()
            if len(tells) == 2:
                break
            self.step(self.boss_buttons())
        assert set(tells) == {BOLT_TELL, PUNCH_TELL}, tuple(tells)

        for tell, attack, responses in ((BOLT_TELL, BOLT, ('stand', 'jump')),
                                        (PUNCH_TELL, PUNCH, ('stand', 'duck', 'jump'))):
            for response in responses:
                self.restore(tells[tell])
                health, hit_x, hit_y = self.val('health'), None, None
                low_y, crossed, jump_started, cleared_tip = 120, False, False, False
                for _ in range(300):
                    action = self.val('boss_action')
                    x, y = self.word('x'), self.val('y')
                    low_y = min(low_y, y)
                    if self.val('health') < health and hit_x is None:
                        hit_x, hit_y = x, y
                        self.snap(f'vecna-hit-{attack}-{response}')
                    if action==PUNCH and response=='duck' and self.val('vine_tip') in (0,159):
                        self.snap('vecna-duck-clearance')
                    if action == attack:
                        if attack == BOLT:
                            near = abs(x - self.signed_word('sweep_x')) <= 7
                            safe = y <= 105
                        else:
                            near = abs(x - self.val('vine_tip')) <= 7
                            safe = self.val('crouch')
                            if near and response == 'jump' and y < 96:
                                cleared_tip = True
                                self.snap('vecna-jump-over-vine-tip')
                        if near and safe and not crossed:
                            crossed = True
                            self.snap('vecna-clear-' + response)
                    elif action != tell:
                        break
                    keys = ()
                    if response == 'duck':
                        keys = {'down'}
                    elif response == 'jump':
                        if attack == BOLT and action == BOLT:
                            keys = self.boss_buttons()
                        elif attack == PUNCH:
                            # Start the full jump before launch so the arm is
                            # under Eleven while she is high in the air.
                            if action == PUNCH_TELL:
                                travel = abs(x - self.val('boss_x')) // 4
                                jump_started |= self.val('boss_ticks') + travel <= 16
                            elif abs(x - self.val('vine_tip')) <= 64:
                                jump_started = True
                            if jump_started:
                                keys = {'a'}
                    self.step(keys)
                if response == 'duck' or (attack == BOLT and response == 'jump'):
                    assert crossed and self.val('health') == health, (response, attack, crossed, health, self.val('health'))
                else:
                    assert self.val('health') == health - 1, (response, attack, health, self.val('health'))
                    if attack == PUNCH:
                        if response == 'jump':
                            assert cleared_tip and low_y <= 90 and hit_y is not None and hit_y > low_y + 5, ('punch on descent', cleared_tip, low_y, hit_y)
                        for _ in range(40):
                            x = self.word('x')
                            if x in (10, 149):
                                break
                            self.step()
                        assert hit_x is not None and abs(x - hit_x) >= 20 and x in (10, 149), ('wall shove', hit_x, x)
                        self.snap('vecna-wall-' + response)
        print('PASS jump clears the low bolt, duck clears the high punch, and the punch drives both standing and descending Eleven to the wall once.')

    def classroom_check(self,entrance):
        """The last door must open from the near side without a jump."""
        self.restore(entrance)
        door=EXIT_CENTERS[0]
        for _ in range(1600):
            if self.word('x')>=door-84:break
            self.step(self.buttons())
        assert self.val('room')==0 and self.val('wave')==2
        self.step([],24)
        x,hp,kind,action,*_=list(self.actors())[1]
        assert (x,hp,kind,action)==(door,1,0,DORMANT)
        for _ in range(20):
            self.step({'right'})
            if list(self.actors())[1][3]==EMERGE:break
        assert self.word('x')<door
        for tick in range(12,0,-1):
            x,hp,_,action,timer,left,_=list(self.actors())[1]
            assert (hp,action,timer,left)==(1,EMERGE,tick,1) and door-6<=x<=door
            self.step()
        assert self.mem('pig_enemies',9+2)==120
        self.snap('classroom-door')
        hearts=self.val('health')
        for _ in range(60):
            self.step({'b'})
            if not list(self.actors())[1][1]:break
        assert not list(self.actors())[1][1] and self.val('health')==hearts
        for _ in range(160):
            self.step({'right'})
            if self.val('room')==1:break
        assert self.val('room')==1 and self.val('wave')==3
        print('PASS classroom dog emerged facing left, fell to a standing shot and allowed entry.')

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
        self.restore(entrances[1])
        values=[];hearts=self.val('health')
        for _ in range(600):
            self.step(self.buttons())
            hp=next(self.actors())[1]
            if hp or values:
                if not values or values[-1]!=hp:values.append(hp)
            if values and hp==0:break
        assert values==[3,2,1,0] and self.val('health')==hearts,values
        print('PASS ranged tap defeats the Demodog, a clean counter defeats the Demogorgon in three hits.')

    def failed(self,entrance,easy):
        self.restore(entrance)
        hp=self.val('health')
        losses=[]
        # At a wall, the idle player may only be caught by the next full vine.
        for _ in range(7800):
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
        defeat=self.snapshot()
        self.step([],180);assert not self.val('health')
        self.snap('eleven-defeated');self.tap('b');self.step([],40)
        assert self.mem('opening_page')==1 and self.mem('chapter_state')==0
        self.restore(defeat);self.tap('a')
        assert self.val('room')==(6 if easy else 0) and self.val('health')==9
        assert self.val('boss_hp')==9 and not self.val('boss_phase')
        assert self.word('waffle_x') == (0 if easy else WAFFLES[0])
        print('PASS ballroom defeat, A restores three hearts at',('Snow Ball' if easy else 'first hall'))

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
        run.recoil_checks(entrances);run.boss_attack_checks(entrances[6])
        run.pursuit_checks(entrances);run.classroom_check(entrances[0]);run.wrong_inputs(entrances);run.failed(entrances[6],args.easy)
        if args.easy:run.cold_continue(entrances)
        print('ROM SHA-256',hashlib.sha256(args.rom.read_bytes()).hexdigest())
    finally:run.close()

"""Controller replay of the new school course using a private completed-Ch2 tape."""
import argparse
from binascii import crc_hqx
from functools import lru_cache
import hashlib
import io
from pathlib import Path
import re
import tempfile

from pyboy import PyBoy
from export_ase import frames
from piggy_hud import EFFECTS, FX_BASE, WAFFLE_BASE


EMERGE, DORMANT, PERCH, DIVE = range(6, 10)
FULL_HEALTH = 9
WAIT, BOLT_TELL, BOLT, FALL_TELL, OPEN, REEL, DOWN, FALL, LEAP_TELL, LEAP, PUNCH_TELL, PUNCH = range(12)
AMBUSH_DOORS = {1: 256, 5: 712, 6: 124}
WAFFLES = (364, 396, 504)
EXIT_CENTERS = (659, 824, 1016)
EXIT_WAVES = (3, 6, 10)


@lru_cache(None)
def meter_cels(name, punch=False):
    path=Path(__file__).resolve().parents[1]/'art/piggy'/(name+'.aseprite')
    cels=[im.convert('RGB').point(lambda n: n & 248) for im,_ in frames(path)]
    if punch:
        # The binding meter borrows the warmer attack inks during the punch.
        warmer={(176,64,96):(176,72,80), (248,144,136):(248,168,128)}
        for cel in cels:
            for y in range(cel.height):
                for x in range(cel.width):
                    color=cel.getpixel((x,y))
                    if color in warmer:cel.putpixel((x,y),warmer[color])
    return cels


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

    def boot(self,mode=0,room=0,cold=False):
        self.step([],300)
        assert self.mem('opening_page')==1 and self.mem('opening_cursor')==1
        if not cold:
            self.tap('down')  # Track List opens the saved tape's difficulty controls.
            for _ in range(2):self.tap('a')
            assert self.mem('opening_page')==5
            if mode:
                for _ in range(4):self.tap('down')
                self.tap('right' if mode==1 else 'left')
                for _ in range(4):self.tap('up')
        # Cold boots use Continue directly on the title.
        self.tap('a')
        assert self.mem('course_assist')==mode
        for _ in range(550):
            if self.mem('campaign_track')==3 and self.mem('chapter_state')==10:break
            assert not self.mem('story_holding')
            self.step()
        self.step([],20)
        if room==0:
            assert self.mem('intro_active')==3 and self.gb.memory[0xff4a]==120
            self.snap('intro')
            title=self.gb.screen.image.crop((8,8,104,32))
            for field in range(8):
                self.step(['a'] if field<5 else [])
                if self.artifacts and self.gb.screen.image.crop((8,8,104,32))!=title:
                    # First scanned field without the title, including its bottom 16 lines.
                    self.check_hud()
                    self.snap('first-hud')
                    break
            else:
                assert not self.artifacts, 'title still visible after Play'
            self.step([],8)
        assert not self.mem('intro_active')
        self.check_hud()
        assert self.val('room')==room and self.val('health')==9
        assert not self.mem('field_pending')

    def check_hud(self):
        """Read both map banks and the LCD enable, then compare the actual pixels
        to the editable cels on rendered replays. Call after a settled display."""
        mem=self.gb.memory
        row=int(self.val('strip')!=255)
        assert mem[0xff40]&0xe3==0xe3 and mem[0xff4b]==7 and mem[0xff4a]==128-8*row
        assert not self.mem('mind_vblank_overrun') and self.mem('mind_map_peak')<=60
        for i in range(3):
            fill=min(3,max(0,self.val('health')-3*i))
            for dy in range(2):
                addr=0x9c00+32*(row+dy)+14+2*i
                tile=WAFFLE_BASE+4*fill+2*dy
                assert mem[0,addr:addr+2]==[tile,tile+1] and mem[1,addr:addr+2]==[15,15]
            if self.artifacts:
                x=112+i*16
                image=self.gb.screen.image.crop((x,128,x+16,144)).convert('RGB')
                assert image==meter_cels('Health and bindings')[fill], ('waffle',i,fill,self.frames)
            if self.val('room')==6:
                hp=min(3,max(0,self.val('boss_hp')-3*i))
                addr=0x9c00+32*(row+1)+3*i
                tile=224+3*hp
                assert mem[0,addr:addr+3]==[tile,tile+1,tile+2] and mem[1,addr:addr+3]==[1]*3
                if self.artifacts:
                    x=i*24
                    image=self.gb.screen.image.crop((x,136,x+24,144)).convert('RGB')
                    assert image==meter_cels('Vecna meter',self.val('boss_action')==PUNCH)[hp], ('binding',i,hp,self.frames)

    def room_checks(self,entrances):
        for room,entry in entrances.items():
            self.restore(entry)
            self.step([],44)
            self.check_hud()
            self.snap(f'room-{room}')
            # The two meters must stay put while the pause row opens and closes.
            for tick in range(26):
                self.step({'start'} if tick in (2,3,15,16) else ())
                if self.artifacts:
                    for n in range(3):
                        x=112+n*16
                        fill=min(3,max(0,self.val('health')-3*n))
                        assert self.gb.screen.image.crop((x,128,x+16,144)).convert('RGB')==meter_cels('Health and bindings')[fill]
                if tick in (11,25):
                    assert (self.val('strip')==255)==(tick==25)
                    self.check_hud()
                    self.snap(f'room-{room}-'+('pause' if tick==11 else 'resume'))
        self.restore(entrances[0])
        self.step([],225)
        assert self.val('strip')==255
        self.check_hud()
        print('PASS window, palette attributes, persistent waffles and pause/resume in every room.')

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
        # Wait for the counter pose and come down from the jump before
        # shooting. No neutral hits or continuous fire needed to win.
        buttons = {'b'} if action == OPEN and self.val('y') >= 108 else set()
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
        if abs(boss - x) > 54 or bool(self.val('left')) != left:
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
        start=self.frames;seen=set();entrances={0:self.snapshot()};health=9;history=[];photographed=set();boss_hits=[];boss_moves=set();rafters=set()
        leap_positions = set()
        leap_directions = set()
        centered = set()
        reached_center = set()
        meter_frame = None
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
            if h > health:
                ballroom_refill = r == 6 and r not in entrances and h == FULL_HEALTH
                picked_up = (r < 3 and last_waffle and not waffle
                             and h == min(FULL_HEALTH, health + 3))
                assert ballroom_refill or picked_up, ('unexpected health gain', r, w, history)
            last_waffle = waffle
            if h!=health:history.append((self.frames-start,r,w,h));health=h
            assert h,('defeated',r,w,self.word('x'),history)
            if self.mem('campaign_track')==4:break
            if not self.val('outro') and self.val('encounter_live') and w not in seen:
                seen.add(w)
            if r==6 and not self.val('outro'):
                hp=self.val('boss_hp')
                if not boss_hits or boss_hits[-1]!=hp:
                    boss_hits.append(hp)
                    if hp<9:meter_frame=self.frames+3
                if self.frames==meter_frame:
                    self.check_hud()
                    assert self.val('boss_phase')==(9-hp)//3
                    self.snap(f'vecna-health-{hp}')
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
                print('door',r,'frames',self.frames-start,'health',h,flush=True)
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
                self.step((),5)
                self.check_hud()
                self.snap('vecna-health-0')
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
            self.check_hud()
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
                        self.check_hud()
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
        health=self.val('health')
        for _ in range(60):
            self.step({'b'})
            if not list(self.actors())[1][1]:break
        assert not list(self.actors())[1][1] and self.val('health')==health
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
        values=[];health=self.val('health')
        for _ in range(600):
            self.step(self.buttons())
            hp=next(self.actors())[1]
            if hp or values:
                if not values or values[-1]!=hp:values.append(hp)
            if values and hp==0:break
        assert values==[3,2,1,0] and self.val('health')==health,values
        print('PASS ranged tap defeats the Demodog, a clean counter defeats the Demogorgon in three hits.')

    def feedback_checks(self,entrance):
        # Check the actual sprites for a split block, a clear kneeling pose,
        # a complete incoming wave and a burst only once the shot connects.
        self.restore(entrance)
        seen=set()
        def parts(symbol):
            bank,offset=divmod(self.symbols[symbol],65536)
            count=self.gb.memory[bank,offset]
            data=self.gb.memory[bank,offset+1:offset+1+3*count]
            return {(data[i+2],bool(data[i]&128)) for i in range(0,len(data),3)}
        wave=parts('pig_pose_34')  # SWISH
        kneel=parts('pig_motion_4')  # WINDED
        for _ in range(400):
            keys=self.boss_buttons()
            if self.val('boss_action')==BOLT_TELL and 'blocked' not in seen:
                keys.add('b')
            self.step(keys)
            if self.val('room')!=6:break
            raw=self.gb.memory[0xfe00:0xfea0]
            sprites=[(raw[n+2],bool(raw[n+3]&8)) for n in range(0,160,4) if raw[n]]
            effects=[EFFECTS[t-FX_BASE] for t,bank in sprites if not bank and FX_BASE<=t<FX_BASE+len(EFFECTS)]
            assert not {'GUARD_ARC','GUARD_STOP'}.intersection(effects), effects
            if 'DEFLECT' in effects and 'blocked' not in seen:
                assert self.val('boss_hp')==9 and effects.count('DEFLECT')==2
                seen.add('blocked')
                self.snap('blocked')
            if 'SPARKS' in effects:seen.add('dispersed')
            if self.val('boss_action')==OPEN and kneel<=set(sprites):
                # The last blocked wave may still be dissolving as he kneels.
                assert set(effects)<={'DEFLECT','SPARKS'}, ('unexpected overlay while kneeling',effects)
                if wave<=set(sprites) and not effects:seen.add('counter')
            if 'BURST' in effects:
                assert self.val('boss_hp')==8
                seen.add('strike')
                break
        assert seen=={'blocked','dispersed','counter','strike'},seen
        self.step((),3)
        self.check_hud()
        self.snap('strike')
        self.tap('start')
        assert self.val('strip')!=255 and self.val('boss_hp')==8
        self.check_hud()
        self.tap('start')
        assert self.val('strip')==255 and self.val('boss_hp')==8
        self.check_hud()
        print('PASS windup deflection, unmarked kneel, intact counter, hit and paused boss health.')

    def counter_checks(self,entrance,mode):
        """Fork the same attack into a dodge and a hit, with no memory edits."""
        self.restore(entrance)
        tells={BOLT_TELL:BOLT,FALL_TELL:FALL,PUNCH_TELL:PUNCH}
        duration={0:58,1:72,2:64}[mode]
        # No shots the first time through. Exercise both drops of the volley.
        starts=[]
        previous=None
        for _ in range(1600):
            action=self.val('boss_action')
            if action in tells and action!=previous:
                starts.append((action,self.snapshot()))
                if action==PUNCH_TELL:break
            previous=action
            self.step(self.boss_buttons()-{'b'})
        assert [a for a,_ in starts]==[BOLT_TELL,FALL_TELL,FALL_TELL,PUNCH_TELL]
        assert self.val('health')==9 and self.val('boss_hp')==9
        for i,(tell,start) in enumerate(starts):
            for dodge in (True,False):
                self.restore(start)
                face='left' if self.val('boss_x')<self.word('x') else 'right'
                # A tap during windup always breaks into sparks.
                self.step({face,'b'},3)
                blocked=False
                for _ in range(250):
                    action=self.val('boss_action')
                    if action==OPEN:break
                    assert action in (tell,tells[tell]), (tell,action)
                    blocked |= bool(self.val('guard_contact'))
                    if dodge:keys=self.boss_buttons()-{'b'}
                    elif tell==FALL_TELL:
                        dx=self.val('drop_target')-self.word('x')
                        keys=({'left'} if dx<0 else {'right'}) if abs(dx)>1 else set()
                    else:keys=set()
                    self.step(keys)
                assert blocked and self.val('boss_hp')==9
                assert action==OPEN and self.val('boss_ticks') in (duration,duration-1)
                assert self.val('health')==(9 if dodge else 8), (i,dodge,self.val('health'))
                if not dodge and tell==PUNCH_TELL:
                    assert abs(self.val('boss_x')-self.word('x'))==139
                # Allow a human reaction and finish descending. One tap
                # must now take a segment, even from the opposite wall.
                self.step((),15)
                for _ in range(18):
                    if self.val('y')>=110:break
                    self.step()
                self.snap(f'opening-{i}-{"dodge" if dodge else "hit"}')
                self.step({face,'b'},3)
                for _ in range(32):
                    if self.val('boss_hp')!=9:break
                    self.step()
                assert self.val('boss_hp')==8 and self.val('boss_action')==OPEN, (i,dodge)
                self.step((),4)
                self.check_hud()
                self.snap(f'counter-{i}-{"dodge" if dodge else "hit"}')
        self.restore(entrance)
        for _ in range(90):
            self.step({'b'})
            if self.val('boss_hp')!=9:break
        assert self.val('boss_hp')==8 and self.val('boss_action')==WAIT
        print('PASS neutral hit, defended windups and single-tap counters after the low bolt, each ceiling vine and the full-width punch, dodged or taken.')

    def final_push_checks(self,entrance):
        """Finish on both sides by waiting for the chosen opening at one HP.
        Follow Vecna's visible 8x8 objects all the way out of the room."""
        for right in (False,True):
            self.restore(entrance)
            for _ in range(3500):
                if self.val('outro'):break
                keys=self.boss_buttons()
                if self.val('boss_hp')==1 and (self.val('boss_x')>80)!=right:
                    keys.discard('b')
                self.step(keys)
            assert self.val('outro') and not self.val('boss_hp')
            assert (self.val('boss_x')>80)==right and self.val('left')!=right
            side='right' if right else 'left'
            top,counts,poses=[],[],set()
            for tick in range(1,57):
                self.step()
                assert not self.mem('story_active') and not self.val('door_open')
                poses.add(self.val('pose'))
                raw=self.gb.memory[0xfe00:0xfea0]
                body=[(raw[n+1]-8,raw[n]-16) for n in range(0,160,4)
                      if raw[n] and raw[n+3]&7==3]  # VECNA_INK
                counts.append(len(body))
                if body:
                    assert all((x>80)==right for x,_ in body), (side,tick,body)
                    top.append(min(y for _,y in body))
                if tick in (5,14,21,31,50):
                    self.check_hud()
                    self.snap(f'launch-{side}-{tick:02}')
            assert {0,4,5} <= poses  # stand, brace, push
            assert top[0]-min(top)>=35 and counts[-16:]==[0]*16
            assert counts[:12]==[12]*12 and 8 in counts and 4 in counts
            assert counts[25:]==sorted(counts[25:],reverse=True), counts
            assert self.mem('pending_tracks')==3
            for _ in range(40):
                if self.mem('story_active'):break
                self.step()
            assert self.mem('story_active')==3
        print('PASS last push lifts Vecna, clips through either wall and clears before the saved release film.')

    def contact_checks(self,entrance):
        self.restore(entrance)
        # No shooting. Stand by the left corner and hop over the low vine.
        for _ in range(400):
            action=self.val('boss_action')
            if action==LEAP_TELL:break
            jump=action==BOLT and (abs(self.signed_word('sweep_x')-self.word('x'))<24 or self.val('y')<120)
            self.step({'a'} if jump else ())
        assert action==LEAP_TELL and self.val('health')==9
        tell=self.snapshot()
        def land(state,mark,targets):
            for target in targets:
                self.restore(state)
                for _ in range(120):
                    if self.val('boss_action')==WAIT:break
                    x=self.word('x')
                    self.step({'left'} if x>target else {'right'} if x<target else ())
                assert self.val('boss_x')==mark and self.word('x')==target
                self.step((),18)
                if abs(target-mark)<14:
                    assert self.val('health')==8 and self.val('cause')==6 and self.val('invincible')
                    assert self.word('x')>=39 if mark==17 else self.word('x')<=121
                    self.snap(f'land-{target}')
                else:
                    assert self.val('health')==9 and self.word('x')==target
                self.check_hud()

        land(tell,17,(10,17,30,31,60))
        # Approach on foot from x=60. Keep leaning into him past the i-frames.
        for _ in range(48):
            self.step({'left'})
            if self.val('health')!=9:break
        assert self.val('health')==8 and self.val('cause')==7 and self.val('invincible')
        self.step({'left'},12)
        assert self.word('x')>=39
        self.snap('body-contact')
        self.step({'left'},54)
        assert self.val('health')==8 and not self.val('invincible')
        self.check_hud()
        # Same launch, this time deliberately run through his shadow.
        self.restore(tell)
        crossed=False
        for _ in range(110):
            self.step({'right'})
            if self.val('boss_action')==LEAP and abs(self.word('x')-self.val('boss_x'))<=2:
                crossed=True
                self.snap('under-leap')
            if self.val('boss_action')==WAIT:break
        assert crossed and self.val('health')==9 and self.word('x')>90
        # Sidestep the falling vines and try the return leap at the far wall.
        for _ in range(600):
            action=self.val('boss_action')
            if action==LEAP_TELL:break
            x,target=self.word('x'),self.val('drop_target')
            keys={'right'} if x<113 else ()
            if action in (FALL_TELL,FALL):
                keys={'left' if target>110 else 'right'} if abs(x-target)<25 else ()
            self.step(keys)
        assert action==LEAP_TELL and self.val('health')==9
        land(self.snapshot(),143,(129,130,143,149))
        print('PASS both corner landings, one-pixel escapes, held body contact and running under a leap.')

    def school_health_checks(self,entrances,mode):
        # Take a real bite and leave the elevated pickup in place. A damaged
        # waffle must survive both doorways and a pause in the new room.
        self.restore(entrances[0])
        for _ in range(300):
            if self.val('health')<9:break
            self.step({'right'} if self.word('x')<85 else ())
        assert self.val('health')==8
        for room in (1,2):
            for _ in range(1800):
                if self.val('room')==room:break
                self.step(self.buttons())
            self.step((),32)
            assert self.val('room')==room and self.val('health')==8
            self.check_hud()
            self.tap('start')
            self.check_hud()
            self.tap('start')
            self.check_hud()
            self.snap(f'carried-{room}')

        for room in (0,1,2):
            self.restore(entrances[room])
            for _ in range(2200):
                if not self.val('health'):break
                self.step({'right'} if self.word('x')<(134 if room==2 else 85) else ())
            self.step((),12)
            assert not self.val('health') and self.val('strip')!=255
            self.check_hud()
            self.tap('a')
            self.step((),20)
            assert self.val('room')==(room if mode==1 else min(room,1) if mode==2 else 0)
            assert self.val('health')==9 and self.val('strip')==255
            self.check_hud()
        print('PASS partial health across both school doors and retries from all three wings.')

    def failed(self,entrance,mode):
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
            self.check_hud()
            self.snap(f'health-{hp}')
        assert self.val('boss_hp')==9 and len(losses)>=7
        assert self.val('health')==0,(hp,self.val('boss_action'),self.word('x'))
        defeat=self.snapshot()
        self.step([],180);assert not self.val('health')
        self.snap('eleven-defeated');self.tap('b');self.step([],40)
        assert self.mem('opening_page')==1 and self.mem('chapter_state')==0
        self.restore(defeat);self.tap('a')
        self.step([],24);self.check_hud()
        assert self.val('room')==(6 if mode else 0) and self.val('health')==9
        assert self.val('boss_hp')==9 and not self.val('boss_phase')
        assert self.word('waffle_x') == (0 if mode else WAFFLES[0])
        print('PASS ballroom defeat, A restores three waffles at',('Snow Ball' if mode else 'first hall'))

    def cold_continue(self,entrances,mode):
        # The saved school door and the one-attempt ballroom retry differ.
        for room in (1,2,6):
            self.restore(entrances[room])
            self.step([],48)
            resume=0 if not mode else 1 if mode==2 or room==1 else 2
            anchor=(0,4,7)[resume]
            assert self.mem('pig_checkpoints')==anchor
            self.gb.stop(save=True)
            self.open_emulator()
            self.boot(mode,room=resume,cold=True)
            self.step([],44)
            assert self.word('x')==24 and self.val('health')==9
            assert self.mem('saves',1)==2 and self.mem('pig_checkpoints')==anchor
            self.check_hud()
            self.snap(f'cold-{room}-to-{resume}')
        print('PASS cold title Continue after classroom, west wing and ballroom entry.')

    def close(self):self.gb.stop(save=False);self.temp.cleanup()


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('rom',type=Path);cli.add_argument('--captures',type=Path)
    modes=cli.add_mutually_exclusive_group()
    modes.add_argument('--easy',dest='mode',action='store_const',const=1,default=0)
    modes.add_argument('--medium',dest='mode',action='store_const',const=2)
    cli.add_argument('--crouch','--bypass',action='store_true')
    args=cli.parse_args();run=Run(args.rom,args.captures)
    try:
        run.boot(args.mode);entrances=run.play(args.crouch)
        run.room_checks(entrances);run.feedback_checks(entrances[6]);run.contact_checks(entrances[6])
        run.counter_checks(entrances[6],args.mode)
        run.final_push_checks(entrances[6])
        run.waffle_checks(entrances);run.ambush_checks(entrances)
        run.recoil_checks(entrances);run.boss_attack_checks(entrances[6])
        run.pursuit_checks(entrances);run.classroom_check(entrances[0]);run.wrong_inputs(entrances);run.failed(entrances[6],args.mode)
        run.school_health_checks(entrances,args.mode)
        run.cold_continue(entrances,args.mode)
        print('ROM SHA-256',hashlib.sha256(args.rom.read_bytes()).hexdigest())
    finally:run.close()

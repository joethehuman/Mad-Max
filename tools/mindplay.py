"""Controller-only PyBoy replay of the cartridge, using isolated battery SRAM."""
from pathlib import Path
import io,json,os,re,sys,tempfile,subprocess,shutil,hashlib
from collections import Counter
import numpy as np
from PIL import Image
from pyboy import PyBoy
from coherence import MindCoherence
from flightcheck import FlightCheck
from openingplay import skate_home, MAIN, NEW, SLOT, LIST, END
root=Path(__file__).resolve().parents[1]
rom=root/'build/Mad Max - Chapters 1 and 2.gbc'
sym={m[1]:int(m[2],16) for m in re.finditer(r'DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text())}
binary=rom.read_bytes();check=MindCoherence(root,binary,sym)
flight=FlightCheck(root)
stage=sys.argv[1] if len(sys.argv)>1 else 'campaign'
review=root/'build/replays'; review.mkdir(exist_ok=True)
tmp=tempfile.TemporaryDirectory()
class Clip:
    def __init__(self,name):
        self.name=name;self.n=0;self.v=open(Path(tmp.name)/(name+'.rgb'),'wb');self.a=open(Path(tmp.name)/(name+'.pcm'),'wb')
    def add(self):
        self.v.write(g.screen.ndarray[:,:,:3].tobytes());self.a.write(g.sound.ndarray.tobytes());self.n+=1
    def finish(self):
        self.v.close();self.a.close()
        if not self.n:return
        ff=os.getenv('FFMPEG') or shutil.which('ffmpeg') or str(next((Path.home()/'Documents/Codex').glob('*/**/binaries/ffmpeg-macos-aarch64-*')))
        subprocess.run([ff,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','160x144','-framerate','262144/4389','-i',self.v.name,
            '-f','s8','-ar',str(g.sound.sample_rate),'-ac','2','-i',self.a.name,'-vf','scale=480:432:flags=neighbor','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-shortest','-movflags','+faststart',str(review/(self.name+'.mp4'))],check=True)
clip=Clip('Gate and gym' if stage=='opening' else 'Maxs Mind - '+stage)
cart=Path(tmp.name)/rom.name;shutil.copyfile(rom,cart);held=set();events=[];frames=0;max_map_cells=0;shots={};capture=False;rooms_seen=set()
glyph_at=(sym['glyphs']>>16)*16384+(sym['glyphs']&0x3fff)
glyphs=binary[glyph_at:binary.index(0,glyph_at)].decode('ascii')
def boot():
    global g,held
    held=set();g=PyBoy(str(cart),window='null',cgb=True,sound_emulated=True);g.set_emulation_speed(0);g.tick(270,True,True)
def byte(k):return g.memory[sym[k]]
def m(k):return byte('mind_'+k)
def word(k):
    a=sym[k];return g.memory[a]+256*g.memory[a+1]
def w(k):return word('mind_'+k)
def state():return (m('room'),w('x'),m('y'),m('modal'),m('tape'),w('flags'),w('mask'),m('loss'),w('time'))
def keys(*buttons):
    global held
    s=set(buttons)
    for k in held-s:g.button_release(k)
    for k in s-held:g.button_press(k)
    held=s
def tick():
    global frames,max_map_cells
    g.tick(1,True,True);frames+=1
    max_map_cells=max(max_map_cells,byte('mind_map_peak'))
    assert byte('mind_vblank_overrun')==0,('map upload crossed VBlank',state())
    if capture:clip.add()
    if (byte('chapter_state')==9 and m('room')<10 and m('age')>8 and not m('caught')
        and not m('changed') and not m('modal') and g.memory[0xff40]&2):
        check.frame(g,w('x'),w('camera'),m('y'))
        if m('room') in (2,5):
            flight.verify(g,m('room'),w('camera'),w('display_mask'),check.previous,check.pixels)
        else:flight.previous=None
    else:check.reset_frame_pair();flight.previous=None
    if byte('chapter_state')==9:rooms_seen.add(m('room'))
def step(n,*buttons):
    keys(*buttons)
    for _ in range(n):tick()
def until(fn,buttons,limit=900):
    keys(*buttons)
    for _ in range(limit):
        if fn():return
        tick()
    raise AssertionError(('stalled',buttons,state()))
def press(k):
    step(3);step(3,k);step(3)
def close():
    assert m('modal') in (1,3),state();press('a');assert m('modal')==0,state()
def go(x,*extra):
    right=w('x')<x
    until(lambda:(w('x')>=x if right else w('x')<=x),['right' if right else 'left',*extra])
def settled():step(9)
def enter_room(n,buttons,limit=900):
    until(lambda:m('room')==n,buttons,limit);until(lambda:w('time')>=3,[],150);step(3)
def log(s):events.append((frames,s,state()));print(s,state(),flush=True)
def snap(s):
    shots[s]=g.screen.image.convert('RGB').copy()
    if s!='title':check_hud()
def hud(row=0):
    return ''.join(glyphs[i-208] for i in g.memory[0,0x9c00+32*row:0x9c14+32*row]).rstrip()
def note(expected):
    assert m('modal')==1 and hud()==expected,(state(),hud())
def record(bit,k='up'):
    name={1:'LEVER',2:'BALL',4:'CURTAIN',8:'LAMP',16:'LEFT PIPE',32:'RIGHT PIPE'}[bit]
    press('b');assert m('tape')==1,state()
    step(52,k);assert m('real')&bit,state()
    assert m('tape_action')==bit and hud()=='REC  '+name,(state(),hud())
    step(3,k,'b');step(12)
    assert m('tape')==2 and hud()=='LOOP '+name,(state(),hud())
def menu_press(key):
    step(3);step(5,key);step(12)

def continue_slot():
    assert byte('opening_page')==MAIN and byte('opening_cursor')==1
    menu_press('start');menu_press('a')
    assert byte('opening_page')==SLOT and byte('opening_cursor')==0
    menu_press('a')

def first_room(gym_first=True):
    global capture
    boot();snap('title');menu_press('start');assert byte('opening_page')==NEW
    menu_press('a');assert byte('chapter_state')==1
    skate_home(step,byte,lambda:word('world_x'))
    menu_press('start');until(lambda:byte('chapter_state')==9 and w('time')>5,[])
    log('cold boot, new slot, school ride and chapter handoff')
    snap('grave');go(86);settled();press('up');assert w('flags')&1;close()
    press('b');step(9);press('b');note('TAPE IS BLANK');snap('blank-tape');close()
    go(174);settled();snap('closed-gate');step(24,'up');assert w('mask')&2;snap('held-gate')
    step(10);assert not w('mask')&2;note('LET GO. GATE SHUT.');close()
    capture=True;record(1);snap('lever');go(271);step(12);assert w('flags')&2;capture=False
    log('blank tape cue and lever release, then recorded gate crossing')
    go(345);settled();snap('bike-radio');press('up');assert w('flags')&4;close()
    enter_room(1,['right']);snap('crossing');log('bike radio and crossing')
    if gym_first:go(102);settled();press('up');enter_room(2,[])
def school(ladder=True):
    global capture,g
    go(112);settled();snap('gym')
    until(lambda:m('caught')>0,['right','down'],210);snap('caught')
    until(lambda:m('modal')==1,[],180);note('IT HEARD YOU FIRST.');snap('gym-retry');close()
    go(94);settled();capture=True
    assert byte('beast_left')==0
    bounce=set();previous=None
    for _ in range(32):
        step(1,'up')
        current=byte('mind_ball_frame')
        if current==previous and current not in bounce:
            frame=g.screen.image.convert('RGB')
            x=104-w('camera')
            pixels=set(frame.crop((x,88,x+16,120)).get_flattened_data())
            if {(248,144,40),(248,200,112),(32,24,48)} <= pixels:
                bounce.add(current);snap(f'ball-cel-{current}')
        previous=current
    assert bounce=={0,1,2,3} and byte('beast_left')==1,(bounce,state())
    step(3)
    if ladder:
        press('b');step(9,'up');step(125);press('b')
        assert hud()=='LOOP BALL'
        step(35);go(160)
        until(lambda:m('caught')>0,['right','down'],145)
        until(lambda:m('modal')==1,[],180)
        note('THE BOUNCE FADED.');snap('late-gym-retry');close()
        go(94);settled()
    record(2);step(65)
    log('safe bounce, all four ball cels, Listener turns, and retry after early entry')
    if ladder:
        go(153);settled();step(48,'a');assert m('y')==100,state()
        step(4);step(5,'left','a');go(113,'a');step(36)
    go(167);go(226,'down');snap('under');capture=False
    go(353,'down');go(366);step(2);step(3,'right','a');go(405,'a');step(43)
    assert m('y')==94,state()
    press('up');assert m('modal')==4,state()
    press('a');assert m('modal')==4 and not w('flags')&8
    for _ in range(2):press('right')
    press('a')
    for _ in range(5):press('right')
    snap('receiver');press('a');close();assert w('flags')&8
    if not ladder:
        enter_room(1,['right']);return
    go(435);step(3,'right','a');go(465,'a');step(45);assert m('y')==76,state()
    press('up');close();assert w('flags')&16;snap('gym-ladder');log('listener, receiver and rooftop ladder')
    press('start');assert m('modal')==2;px=w('x');step(24,'left');assert w('x')==px
    press('select');press('start');assert m('modal')==0;press('start')
    press('b');until(lambda:byte('chapter_state')==0,[]);g.stop(save=True)
    boot();continue_slot();until(lambda:byte('chapter_state')==9 and w('time')>=4,[])
    assert m('room')==2 and w('flags')&24==24 and m('y')==76;log('pause, battery save and cold continue')
    enter_room(1,['right'])
def theater():
    global capture
    go(354);settled();press('up');enter_room(3,[]);snap('cinema')
    go(111);settled();record(4);assert w('mask')&16;snap('curtain-rope')
    # Take the ground-floor detour before crossing the balcony.
    go(433);settled();press('up');assert m('modal')==3 and w('flags')&64;close()
    go(243);step(12);step(48,'a');assert m('y')==92,state()
    step(4);step(4,'a','right');go(282,'a');step(40);assert m('y')==79,state()
    go(311);settled();snap('raised-curtain')
    # The floor diamond must match the authored cue even with the curtain lifted.
    cam=w('camera')
    mark=g.screen.ndarray[72:79,370-cam:382-cam,:3]
    ref=np.load(root/'build/mind/cinema-lcd.npz')['frames'][:,72:79,370:382]
    ink=(184,208,192)
    for cel in ref:
        assert (cel==ink).all(axis=2).sum()==22, "incomplete stage mark in packed art"
    assert np.array_equal(mark,ref[0]),('stage mark mismatch',state(),cam)
    go(429);settled();press('up');note('THE MARK IS DARK.');close()
    capture=True;go(372);settled();assert w('mask')&8;snap('lit-footlight')
    step(130);assert w('mask')&14==14 and w('flags')&4096;snap('booth-unlocked')
    go(429);settled();step(170);assert w('mask')&14==6;press('up');enter_room(4,[])
    go(30);settled();record(8);assert w('mask')&256;snap('wrong-first-reflection')
    go(81);settled();press('up');assert w('mask')&512 and not w('mask')&64
    go(161);settled();snap('wrong-second-reflection');press('up')
    assert w('mask')&1024 and not w('mask')&128
    go(241);settled();snap('wrong-third-reflection');press('up');step(6);snap('beam')
    capture=False
    assert w('flags')&32 and m('modal')==1,state();close()
    log('delayed projection, curtain, bonus cassette and three reflections')
    enter_room(1,['right'])
def clock(short_first=False):
    global capture
    go(234);settled();snap('revealed-clock-door');press('up');enter_room(5,[]);snap('clock-entry')
    go(235);settled()
    press('up');step(12);press('up');step(12);press('up')
    assert m('modal')==1 and m('knocks')==0;close()
    press('up');step(4 if short_first else 34);press('up');step(34 if short_first else 4);press('up')
    # Check actual replies: the left pipe is even, the right copies our long-short signature.
    left=[];right=[];old=(0,0)
    capture=True
    for i in range(340):
        now=m('rep0'),m('rep1')
        if now[0] and not old[0]:
            left.append(i)
        if now[1] and not old[1]:
            right.append(i)
        if now[0] and left and i==left[0]+2:snap('left-pulse')
        if now[1] and right and i==right[0]+2:snap('right-pulse')
        old=now;step(1)
    capture=False
    snap('own-signature');signature=hud()
    assert len(left)>=3 and len(right)==3,(left,right)
    if short_first:assert abs((right[2]-right[1])-(right[1]-right[0]))<=7 and left[2]-left[1]>left[1]-left[0]+12
    else:assert abs((left[2]-left[1])-(left[1]-left[0]))<=7 and right[1]-right[0]>right[2]-right[1]+12,(left,right)
    go(275 if short_first else 191);settled();assert hud()[4:]!=signature[4:]
    press('up');note('THAT IS THE CLOCK.');assert not w('flags')&128;snap('wrong-pipe');close()
    go(190 if short_first else 275);settled();assert hud()[4:]==signature[4:]
    press('up');note('LUCAS. THE WAY OUT');assert w('flags')&384==(128 if short_first else 384);close()
    if not short_first:
        record(32);until(lambda:m('caught')>0,['right'],230)
        until(lambda:m('modal')==1,[],180);note('IT HEARD YOUR STEPS.');close()
    capture=True;go(275 if short_first else 190);settled();record(32 if short_first else 16);snap('pipes');go(325);capture=False
    go(439);settled();assert w('flags')&512;snap('clock-latch');press('up');enter_room(6,[]);snap('splice')
    log('original knock, both answers, wrong pipe and sound decoy')
def skate(room):
    global capture
    gaps=(130,205) if room==8 else (172,415,611)
    rails=((302,327),) if room==8 else ((292,324),(528,555))
    jumped=set();start_loss=m('loss')
    for i in range(1100):
        if m('room')==9:break
        x=w('x');bs=['right']
        for gx in gaps:
            if gx-24<=x<gx-12 and gx not in jumped:
                jumped.add(gx);bs.append('a');break
            if gx in jumped and gx-24<=x<=gx+7:bs.append('a')
        if any(a-12<=x<=b+8 for a,b in rails):bs.append('down')
        step(1,*bs)
        if x==0:raise AssertionError(state())
        if room==8 and 189<x<196:snap('roof')
        assert not m('caught'),('skate hit',room,x,state())
    assert jumped==set(gaps) and m('loss')==start_loss,state()
    enter_room(9,[]);log('roof clear' if room==8 else 'aisle clear')
def finale():
    global capture
    checkpoint=io.BytesIO();g.save_state(checkpoint)
    # Main aisle on the first pass, with a deliberately missed gap.
    enter_room(7,['right']);go(132);snap('aisle');until(lambda:m('caught')>0,['right']);step(3);snap('miss')
    until(lambda:m('caught')==0,[]);assert w('x')<50
    skate(7)
    checkpoint.seek(0);keys();g.load_state(checkpoint);step(4)
    go(138);step(3,'left');press('up');enter_room(8,[])
    capture=True;skate(8);capture=False
    go(182);settled();capture=True;step(22,'up');assert 0<m('reel')<64;snap('hatch')
    enter_room(10,['up']);step(148);snap('contact');check_ending_pixels();capture=False
    assert w('flags')&1024;menu_press('start');until(lambda:byte('opening_page')==END,[])
    step(12);shots['end-of-side']=g.screen.image.convert('RGB').copy()
    menu_press('a');assert byte('opening_page')==LIST and byte('opening_cursor')==1
    shots['cleared-tracks']=g.screen.image.convert('RGB').copy()
    for i in range(2,6):
        menu_press('down');menu_press('start')
        assert byte('opening_page')==LIST and byte('opening_cursor')==i and byte('chapter_state')==0
    log('service hatch, contact, end of build, all four future tracks blocked')
    g.stop(save=True);battery=cart.with_suffix('.gbc.ram').read_bytes()
    boot();continue_slot();assert byte('opening_page')==END
    menu_press('a');menu_press('a');until(lambda:byte('chapter_state')==9 and w('time')>=3,[])
    assert m('room')==0 and w('flags')==0, 'cleared Chapter 2 did not replay from the cemetery'
    menu_press('start');menu_press('b');g.stop(save=True)
    assert cart.with_suffix('.gbc.ram').read_bytes()==battery, 'replay wrote over the completed tape'
    boot();continue_slot();assert byte('opening_page')==END
    log('completion and both replayable tracks survive cold restart')

def check_hud():
    bank_addr=sym['font'];start=(bank_addr>>16)*16384+(bank_addr&0x3fff)
    letters=sym['glyphs'];addr=(letters>>16)*16384+(letters&0x3fff)
    size=(binary.index(0,addr)-addr)*16
    assert bytes(g.memory[1,0x8d00:0x8d00+size])==binary[start:start+size],('HUD glyph altered',state())
def check_ending_pixels():
    expected=np.load(root/'build/mind/hand-lcd.npz')['frames'][1]
    assert np.array_equal(g.screen.ndarray[:128,:,:3],expected),'ending LCD differs from the cartridge painting'
def reverse_route():
    first_room(gym_first=False);theater()
    # The exposed door still asks for Lucas's radio. Try it before tuning the gym.
    go(234);settled();press('up');assert m('modal')==1 and m('room')==1;close()
    go(102);settled();press('up');enter_room(2,[]);school(ladder=False)
    clock(short_first=True);go(140);step(4,'left');press('up');assert m('room')==6
    enter_room(7,['right']);skate(7);go(184);settled();enter_room(10,['up']);step(130);check_ending_pixels()
    assert w('flags')&1024
    menu_press('start');until(lambda:byte('opening_page')==END,[])
    step(12);snap('end-of-side')
    log('cinema first, short-long knock, no ladder, aisle ending and end of side')

def compose():
    if not shots:return
    sheet=Image.new('RGB',(160*min(4,len(shots)),144*((len(shots)+3)//4)))
    for i,im in enumerate(shots.values()):sheet.paste(im,(i%4*160,i//4*144))
    name={'opening':'Opening frames','reverse':'Chapter 2 reverse frames','campaign':'Chapter 2 frames'}[stage]
    sheet.save(review/(name+' native.png'))
    sheet.resize((sheet.width*2,sheet.height*2),0).save(review/(name+'.png'))
if __name__=='__main__':
    try:
        if stage=='reverse':reverse_route()
        else:
            first_room();school()
            if stage!='opening':theater();clock();finale()
        clip.finish();compose()
        if stage=='campaign':
            assert flight.seen=={2,5} and flight.tested_poses==set(range(5))
            assert all(flight.counts[k] for k in ('Max_in_front','scrolling','creature_and_pipe_pulse'))
        (review/(stage+' run.json')).write_text(json.dumps(dict(sha256=hashlib.sha256(rom.read_bytes()).hexdigest(),frames=frames,rooms=sorted(rooms_seen),events=events,max_vblank_map_cells=max_map_cells,flight_band=dict(flight.counts),flight_poses=sorted(flight.tested_poses),flight_rooms=sorted(flight.seen),matched_lcd_frames=check.framebuffer_frames,poses=sorted(check.poses),directions=check.flips,max_objects_per_scanline=check.max_scanline,max_camera_step=check.camera_step),indent=2)+'\n')
    except BaseException:
        print('failure',state(),flush=True);g.screen.image.resize((480,432),0).save(f'/tmp/maxmind-{stage}-fail.png');raise
    finally:g.stop(save=False);tmp.cleanup()

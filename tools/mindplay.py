"""Controller-only PyBoy replay of the cartridge, using isolated battery SRAM."""
from pathlib import Path
import io,json,os,re,sys,tempfile,subprocess,shutil,hashlib
from collections import Counter
import numpy as np
from PIL import Image
from pyboy import PyBoy
from coherence import MindCoherence
from flightcheck import FlightCheck
from lettering import GLYPHS
from snowball_palettes import LIGHTING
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
clip=Clip('Gate and gym' if stage=='opening' else 'Maxs Mind')
film_clip=Clip('Snow Ball') if stage=='campaign' else None
film_reference=np.load(root/'build/snowball-lcd.npz')['frames']
film_frames=Counter()
film_poses=MindCoherence(root,binary,sym)
vecna_caption=np.empty((16,160,3),dtype=np.uint8)
vecna_colors=np.asarray(LIGHTING[-1][7],dtype=np.uint8)&248
vecna_caption[:]=vecna_colors[0]
for col,ch in enumerate("    VECNA / MAX..."):
    for row,bits in enumerate(bytes.fromhex(GLYPHS[ch])):
        for pixel in range(5):
            if bits & (16>>pixel):
                vecna_caption[row,8*col+pixel+1]=vecna_colors[3]
capture_film=False
cart=Path(tmp.name)/rom.name;shutil.copyfile(rom,cart);held=set();events=[];frames=0;max_map_cells=0;shots={};capture=False;rooms_seen=set()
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
    if capture_film and film_clip:film_clip.add()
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
def record(bit,k='up'):
    press('b');assert m('tape')==1,state()
    step(52,k);assert m('real')&bit,state()
    step(3,k,'b');step(12)
    assert m('tape')==2,state()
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
    cemetery()
    if gym_first:go(102);settled();press('up');enter_room(2,[])

def cemetery():
    global capture
    snap('grave');go(86);settled();press('up');assert w('flags')&1;close()
    press('b');step(9);press('b');assert m('modal')==1;close()
    go(174);settled();step(24,'up');assert w('mask')&2;step(10);assert not w('mask')&2
    capture=True;record(1);snap('lever');go(271);step(12);assert w('flags')&2;capture=False
    go(345);settled();press('up');assert w('flags')&4;close()
    enter_room(1,['right']);log('bike radio and crossing')
def school(ladder=True):
    global capture,g
    go(112);settled();snap('gym')
    go(179,'down');until(lambda:m('caught')>0,['right','down'],210);snap('caught');until(lambda:m('caught')==0,[],180)
    go(113);settled();capture=True;record(2);step(65)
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
    press('up');close();assert w('flags')&16;log('listener, receiver and rooftop ladder')
    press('start');assert m('modal')==2;px=w('x');step(24,'left');assert w('x')==px
    press('select');press('start');assert m('modal')==0;press('start')
    press('b');until(lambda:byte('chapter_state')==0,[]);g.stop(save=True)
    boot();continue_slot();until(lambda:byte('chapter_state')==9 and w('time')>=4,[])
    assert m('room')==2 and w('flags')&24==24 and m('y')==76;log('pause, battery save and cold continue')
    enter_room(1,['right'])
def theater():
    global capture
    go(354);settled();press('up');enter_room(3,[])
    go(111);settled();record(4)
    # Take the ground-floor detour before crossing the balcony.
    go(433);settled();press('up');assert m('modal')==3 and w('flags')&64;close()
    go(243);step(12);step(48,'a');assert m('y')==92,state()
    step(4);step(4,'a','right');go(282,'a');step(40);assert m('y')==79,state()
    go(351);go(429);settled();press('up')
    assert m('modal')==1 and not w('flags')&4096,state();close()
    capture=True;go(372);settled();assert w('mask')&8
    step(110);assert w('mask')&10==10;snap('curtain')
    go(429);settled();assert w('mask')&10==2;press('up');assert w('flags')&4096 and m('modal')==1,state();close();press('up');enter_room(4,[]);capture=False
    # Power on the lamp, then walk the light from mirror to mirror.
    go(30);settled();record(8)
    for x in (81,161,241):
        go(x);settled();press('up');step(6)
        if x==161:snap('beam')
    assert w('flags')&32 and m('modal')==1,state();close()
    log('delayed projection, curtain, bonus cassette and three reflections')
    enter_room(1,['right'])
def clock(short_first=False):
    global capture
    go(234);settled();press('up');enter_room(5,[])
    go(235);settled()
    press('up');step(12);press('up');step(12);press('up')
    assert m('modal')==1 and m('knocks')==0;close()
    press('up');step(4 if short_first else 34);press('up');step(34 if short_first else 4);press('up')
    # Check actual replies: the left pipe is even, the right copies our long-short signature.
    left=[];right=[];old=(0,0)
    for i in range(340):
        now=m('rep0'),m('rep1')
        if now[0] and not old[0]:left.append(i)
        if now[1] and not old[1]:right.append(i)
        old=now;step(1)
    assert len(left)>=3 and len(right)==3,(left,right)
    if short_first:assert abs((right[2]-right[1])-(right[1]-right[0]))<=7 and left[2]-left[1]>left[1]-left[0]+12
    else:assert abs((left[2]-left[1])-(left[1]-left[0]))<=7 and right[1]-right[0]>right[2]-right[1]+12,(left,right)
    go(275 if short_first else 191);settled();press('up');assert m('modal')==1 and not w('flags')&128;close()
    go(190 if short_first else 275);settled();press('up');assert m('modal')==1 and w('flags')&384==(128 if short_first else 384);close()
    capture=True;go(275 if short_first else 190);settled();record(32 if short_first else 16);snap('pipes');go(325);capture=False
    go(439);settled();assert w('flags')&512;press('up');enter_room(6,[]);log('original knock, both answers, wrong pipe and sound decoy')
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
    enter_room(7,['right']);until(lambda:m('caught')>0,['right']);snap('miss')
    until(lambda:m('caught')==0,[]);assert w('x')<50
    skate(7)
    checkpoint.seek(0);keys();g.load_state(checkpoint);step(4)
    go(138);step(3,'left');press('up');enter_room(8,[])
    capture=True;skate(8);capture=False
    finish_hatch()
    check_finished_save()
    film_clip.finish()

def finish_hatch():
    global capture_film
    go(182);settled()
    assert not w('flags')&1024
    capture_film=True
    step(22,'up')
    assert m('room')==9 and 0<m('reel')<64
    snap('hatch')
    enter_room(10,['up'])
    assert w('flags')&1024
    snap('contact')
    step(66)
    snap('radio reply')
    until(lambda:byte('snow_frame')!=0,[],120)
    previous=None
    observed=Counter()
    caption_matches=0
    poses_seen=set()
    facings=set()
    film_poses.reset_frame_pair()
    for tick_in_film in range(18*60):
        frame=byte('snow_frame')
        if not frame:
            break
        lcd=g.screen.ndarray[:,:,:3]
        title=frame==len(film_reference)
        caption=bool(g.memory[0xff40]&0x20)
        phase=(frame,caption)
        if title:
            if phase==previous:
                assert not (g.memory[0xff40]&2), 'sprite leaked into title'
                assert np.array_equal(lcd,film_reference[frame-1]), 'incorrect Piggy Back card'
                observed[frame]+=1
        else:
            prev_pose=film_poses.previous
            film_poses.frame(g,byte('shown_x'),0,byte('shown_y'))
            pose,x,y,flip=film_poses.previous
            poses_seen.add(pose)
            facings.add(flip)
            if phase==previous:
                mask=np.ones((128 if caption else 144,160),dtype=bool)
                for _,sx,sy,_ in (film_poses.previous,prev_pose or film_poses.previous):
                    mask[max(0,sy-40):sy+2,max(0,sx-32):sx+32]=False
                ref=film_reference[frame-1][:mask.shape[0]]
                assert np.array_equal(lcd[:mask.shape[0]][mask],ref[mask]),('Snow Ball lighting mismatch',frame)
                observed[frame]+=1
                if caption:
                    assert np.array_equal(lcd[128:],vecna_caption),'incorrect Vecna text'
                    caption_matches+=1
                    if caption_matches==3:
                        shots['Vecna calls Max']=g.screen.image.convert('RGB').copy()
        if observed[frame]==2 and phase==previous:
            shots[f'Snow Ball plate {frame}']=g.screen.image.convert('RGB').copy()
        previous=phase
        step(1)
    else:
        raise AssertionError('Snow Ball did not exit')
    assert set(observed)==set(range(1,len(film_reference)+1)),observed
    assert set(range(4,12))<=poses_seen and facings=={True,False},(poses_seen,facings)
    assert caption_matches>=100,caption_matches
    assert 12*60 <= 100+tick_in_film <= 18*60,observed
    film_frames.update(observed)
    until(lambda:byte('opening_page')==END,[],120)
    step(44)
    capture_film=False
    log('hatch reel, radio exchange, normal Max cels, Vecna text, Chapter 3 card and automatic End of Side')

def check_finished_save(full_replay=False):
    step(12);shots['end-of-side']=g.screen.image.convert('RGB').copy()
    menu_press('a');assert byte('opening_page')==LIST and byte('opening_cursor')==1
    shots['cleared-tracks']=g.screen.image.convert('RGB').copy()
    for i in range(2,6):
        menu_press('down');menu_press('start')
        assert byte('opening_page')==LIST and byte('opening_cursor')==i and byte('chapter_state')==0
    log('Track 02 cleared and all four future tracks blocked')
    g.stop(save=True);battery=cart.with_suffix('.gbc.ram').read_bytes()
    boot();continue_slot();assert byte('opening_page')==END
    menu_press('a');menu_press('a');until(lambda:byte('chapter_state')==9 and w('time')>=3,[])
    assert m('room')==0 and w('flags')==0, 'cleared Chapter 2 did not replay from the cemetery'
    if full_replay:
        cemetery();reverse_escape();finish_hatch()
    else:
        menu_press('start');menu_press('b')
    g.stop(save=True)
    assert cart.with_suffix('.gbc.ram').read_bytes()==battery, 'replay wrote over the completed tape'
    boot();continue_slot();assert byte('opening_page')==END
    log('completion survives cold restart and cleared-track replay')

def check_hud():
    bank_addr=sym['font'];start=(bank_addr>>16)*16384+(bank_addr&0x3fff)
    letters=sym['glyphs'];addr=(letters>>16)*16384+(letters&0x3fff)
    size=(binary.index(0,addr)-addr)*16
    assert bytes(g.memory[1,0x8d00:0x8d00+size])==binary[start:start+size],('HUD glyph altered',state())
def reverse_escape():
    theater()
    # Try the exposed door before tuning the gym.
    go(234);settled();press('up');assert m('modal')==1 and m('room')==1;close()
    go(102);settled();press('up');enter_room(2,[]);school(ladder=False)
    clock(short_first=True);go(140);step(4,'left');press('up');assert m('room')==6
    enter_room(7,['right']);skate(7)
    log('cinema first, short-long knock, no ladder and aisle ending')

def reverse_route():
    first_room(gym_first=False);reverse_escape();finish_hatch()
    check_finished_save(full_replay=True)

def compose():
    if not shots:return
    sheet=Image.new('RGB',(160*min(4,len(shots)),144*((len(shots)+3)//4)))
    for i,im in enumerate(shots.values()):sheet.paste(im,(i%4*160,i//4*144))
    sheet.resize((sheet.width*2,sheet.height*2),0).save(review/('Opening frames.png' if stage=='opening' else f'Chapter 2 {stage} frames.png'))
if __name__=='__main__':
    try:
        if stage=='reverse':reverse_route()
        else:
            first_room();school()
            if stage!='opening':theater();clock();finale()
            clip.finish()
        compose()
        if stage=='campaign':
            assert flight.seen=={2,5} and flight.tested_poses==set(range(5))
            assert all(flight.counts[k] for k in ('Max_in_front','scrolling','creature_and_pipe_pulse'))
        (review/(stage+' run.json')).write_text(json.dumps(dict(sha256=hashlib.sha256(rom.read_bytes()).hexdigest(),frames=frames,rooms=sorted(rooms_seen),events=events,max_vblank_map_cells=max_map_cells,flight_band=dict(flight.counts),flight_poses=sorted(flight.tested_poses),flight_rooms=sorted(flight.seen),matched_lcd_frames=check.framebuffer_frames,poses=sorted(check.poses),directions=check.flips,max_objects_per_scanline=check.max_scanline,max_camera_step=check.camera_step,snowball_plates=dict(film_frames)),indent=2)+'\n')
    except BaseException:
        print('failure',state(),flush=True);g.screen.image.resize((480,432),0).save('/tmp/maxmind-fail.png');raise
    finally:g.stop(save=False);tmp.cleanup()

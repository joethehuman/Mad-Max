"""Input-only chapter replay. Read hardware state for assertions, never write it."""
from collections import Counter
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,tempfile
import numpy as np
from PIL import Image
from pyboy import PyBoy
from coherence import Coherence
from prepare import ROOT,ROUTE
from openingplay import dedication_visible, MAIN, NEW

ROM=ROOT/'build/Mad Max - Chapters 1 and 2.gbc';review=ROOT/'build/replays';review.mkdir(exist_ok=True)
symbols={m[1]:int(m[2],16) for m in re.finditer(r'DEF _(\w+) 0x(\w+)',ROM.with_suffix('.noi').read_text())}
cart_folder=tempfile.TemporaryDirectory();cart=Path(cart_folder.name)/ROM.name;shutil.copyfile(ROM,cart)
g=PyBoy(str(cart),window='null',cgb=True,sound_emulated=True)
g.set_emulation_speed(0)
def mem(k):return g.memory[symbols[k]]
def word(k):return mem(k)+256*g.memory[symbols[k]+1]
check=Coherence(ROOT,ROM.read_bytes(),symbols)
held=set();events=[];shots={};temp=tempfile.TemporaryDirectory()
class Movie:
    def __init__(self,name):
        self.name=name;self.n=0
        self.v=open(Path(temp.name)/(name+'.rgb'),'wb');self.a=open(Path(temp.name)/(name+'.pcm'),'wb')
    def add(self):
        self.v.write(g.screen.ndarray[:,:,:3].tobytes())
        self.a.write(g.sound.ndarray.tobytes());self.n+=1
    def save(self):
        self.v.close();self.a.close()
        ff=os.environ.get('FFMPEG') or shutil.which('ffmpeg')
        if not ff:ff=str(next((Path.home()/'Documents/Codex').glob('*/**/binaries/ffmpeg-macos-aarch64-*')))
        # CGB runs at 4194304 / 70224 Hz. Preserve that cadence and the native APU track.
        subprocess.run([ff,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','160x144',
            '-framerate','262144/4389','-i',self.v.name,'-f','s8','-ar',str(g.sound.sample_rate),'-ac','2','-i',self.a.name,
            '-vf','scale=480:432:flags=neighbor','-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p',
            '-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',str(review/(self.name+'.mp4'))],check=True)
montage=Movie('The long way home');cut=Movie('The fourth chime')
def keys(values):
    global held
    values=set(values)
    for k in held-values:g.button_release(k)
    for k in values-held:g.button_press(k)
    held=values
def tick():g.tick(1,True,True)
def snap(name):shots[name]=g.screen.image.convert('RGB').copy()
def event(name):events.append((g.frame_count,name))
try:
    reference=np.load(ROOT/'build/film-reference.npz')['frames']
    film_lookup={hashlib.sha256(f.tobytes()).digest():i for i,f in enumerate(reference)}
    film_bad=Counter();film_matches=Counter()
    opening=Movie('Opening')
    for _ in range(220):
        tick()
        if dedication_visible(g): break
    else: raise AssertionError('dedication did not reach the LCD')
    opening.add()
    for _ in range(220): tick();opening.add()
    assert mem('opening_page')==MAIN
    snap('title')
    keys(['start'])
    for _ in range(5): tick();opening.add()
    keys([])
    for _ in range(62): tick();opening.add()
    assert mem('opening_page')==NEW and mem('opening_cursor')==0
    keys(['start']);tick();opening.add();keys([])
    for _ in range(90):
        tick();opening.add()
        if mem('chapter_state')==1 and mem('shown_pose')==43:break
    g.tick(2,True,True);assert mem('chapter_state')==1
    start=g.frame_count;event('ride begins')
    pause_tested=False;paused_at=0;stress_frames=0;crash_at=None;retry_at=None
    last_state=1;first_film=None;first_wake=None;filmpics={};lastx=0;yield_pulses=set();peak_audio=0
    for t in range(16000):
        state=mem('chapter_state');x=word('world_x');mark=mem('mark')
        buttons={'right'}
        if state==1:
            if 83<x<119:buttons=set()
            if 136<=x<191 and stress_frames<64:
                buttons=[{'right'},{'down','right'},{'left'},{'right'}][stress_frames%4];stress_frames+=1
            if not pause_tested and x>=195:
                buttons={'start'};paused_at=x
            if mark<len(ROUTE):
                at,kind,w=ROUTE[mark];gap=at-x
                if kind in ('log','grate') and (-8<=gap<=18) and (mark or retry_at):buttons.add('a')
                if kind in ('flag','branch') and -w-2<=gap<=9:buttons.add('down')
                if kind=='cross' and 0<=gap<=22 and mark not in yield_pulses:
                    if not hasattr(check,'brake'):check.brake=0
                    buttons={'left'};check.brake+=1
                    if check.brake==10:yield_pulses.add(mark);check.brake=0
        elif state==2:
            event('pause');keys([]);hold=g.screen.ndarray.copy()
            for _ in range(24):tick()
            assert word('world_x')==paused_at and mem('chapter_state')==2
            keys(['start']);tick();keys([]);pause_tested=True;event('resume');continue
        elif state==3:
            if crash_at is None:crash_at=g.frame_count;event('missed first grate')
            assert mark==0 and retry_at is None,('unexpected crash',x,mark,g.frame_count)
            buttons={'a'} if g.frame_count-crash_at==10 else set()
        elif state==4:
            if retry_at is None:retry_at=g.frame_count;event('quick retry')
            buttons=set()
        else:buttons=set()
        keys(buttons);tick()
        if t<95:opening.add()
        state=mem('chapter_state');x=word('world_x')
        if state in (1,2,3,4,5):
            assert g.memory[0xff40]&2,'rider layer unexpectedly disabled'
            check.frame(g,x,word('camera'))
        if state!=last_state:event('state '+str(state));last_state=state
        if 1<=state<=5 and ((48<=x<160) or (306<=x<373) or (2850<=x<2950) or (5510<=x<5730)):montage.add()
        if state==5 or state==6 or state==7 or state==8:
            montage.add();cut.add()
        if state==1 and x>=94 and 'school' not in shots:snap('school')
        if state==3 and crash_at and g.frame_count-crash_at==9:snap('miss')
        if state==1 and 2895<=x<2900 and 'hawk' not in shots:snap('hawk')
        if state==1 and 5556<=x<5563 and 'span' not in shots:snap('span')
        if state==6:
            if first_film is None:first_film=g.frame_count
            im=g.screen.image.convert('RGB')
            if im.getextrema()[0][1]>120:
                digest=hashlib.sha256(im.tobytes()).digest()
                filmpics[digest]=im
                if digest in film_lookup:film_matches[film_lookup[digest]]+=1
                elif g.frame_count-first_film>3:
                    film_bad[digest.hex()]+=1
                    if len(film_bad)<6:im.save(f'/tmp/lastbell-film-error-{len(film_bad)}.png')
            peak_audio=max(peak_audio,int(np.abs(g.sound.ndarray.astype(int)).max(initial=0)))
        if state==7:
            if first_wake is None:first_wake=g.frame_count
            if g.frame_count-first_wake==42:snap('wake')
        if state==8:
            for _ in range(75):tick();montage.add();cut.add()
            snap('handoff');break
    else:raise AssertionError(('route timeout',mem('chapter_state'),word('world_x'),mem('mark')))
    assert mark==len(ROUTE) and retry_at and pause_tested and stress_frames==64
    assert len(filmpics)>=22 and peak_audio>0,(len(filmpics),peak_audio)
    valid=list(filmpics.values());shots['rise']=valid[len(valid)//2];valid[-1].save('/tmp/lastbell-normal-apex.png')
    print('Film validation',dict(film_matches),dict(film_bad),flush=True)
    assert not film_bad and len(film_matches)==len(film_lookup)
    opening.save();montage.save();cut.save()
    for name in ('title','school','miss','hawk','span','rise','wake','handoff'):
        assert name in shots,name
    sheet=Image.new('RGB',(640,288))
    for i,name in enumerate(('title','school','miss','hawk','span','rise','wake','handoff')):sheet.paste(shots[name],((i%4)*160,(i//4)*144))
    sheet.resize((1280,576),0).save(review/'Chapter frames.png')
    keys(['start']);g.tick(80,True,True);assert mem('chapter_state')==9 and mem('mind_room')==0
    end=next(f for f,s in events if s=='state 5')
    report={'rom_sha256':hashlib.sha256(ROM.read_bytes()).hexdigest(),'obstacles':mark,
      'ride_seconds_including_retry':round((end-start)/59.7275,1),'ending_seconds':round((g.frame_count-end-12-75)/59.7275,1),
      'pause_frames':24,'stress_input_frames':stress_frames,'retry_frame':retry_at,'checked_OAM_and_framebuffer_frames':check.frames,
      'pose_ids':sorted(check.poses),'max_objects_on_scanline':check.max_scanline,'largest_camera_step_pixels':check.camera_step,
      'largest_horizontal_anchor_step_pixels':check.anchor_step,'distinct_film_images':len(filmpics),'verified_film_frames':sum(film_matches.values()),'peak_film_pcm':peak_audio,'events':events}
    print(json.dumps(report,indent=2));(review/'Emulator run.json').write_text(json.dumps(report,indent=2)+'\n')
finally:g.stop(save=False);temp.cleanup();cart_folder.cleanup()

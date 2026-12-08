"""Input-only chapter replay. Read hardware state for assertions, never write it."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,tempfile
import numpy as np
from PIL import Image
from pyboy import PyBoy
from pyboy_pcm import pcm as current_pcm
from coherence import Coherence
from prepare import ROOT,ROUTE
from openingplay import dedication_visible, RideLine, MAIN, NEW

ROM=ROOT/'build/Mad Max.gbc';review=ROOT/'build/replays';review.mkdir(exist_ok=True)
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
        self.a.write(current_pcm(g).tobytes());self.n+=1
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
    # SHA-256 of the refined 160x144 RGB24 frame with Lucas reaching.
    cemetery_rgb='15bb4cc56e31b64160e217d0bfe9af32697d09340e172db24cf23d0a05242f07'
    sequence=np.load(ROOT/'build/film-reference.npz')
    cemetery_hashes=[hashlib.sha256(cel.tobytes()).hexdigest() for cel in sequence['frames']]
    cemetery_ticks=sequence['ticks'].tolist()
    # The same approved apex is held before and after a single, localized fork.
    # Compare the timeline in order: the final image deliberately repeats.
    assert cemetery_hashes[-4]==cemetery_hashes[-1]==cemetery_rgb
    assert len(set(cemetery_hashes))==len(cemetery_hashes)-1
    cemetery_lookup=set(cemetery_hashes)
    cemetery_timeline=[i for i, ticks in enumerate(cemetery_ticks) for _ in range(ticks)]
    cemetery_index=0
    fork_mask=np.any(sequence['frames'][-3] != sequence['frames'][-4], axis=2)
    fade_mask=np.any(sequence['frames'][-2] != sequence['frames'][-4], axis=2)
    assert 0 < fade_mask.sum() < fork_mask.sum() < 80 and not (fade_mask & ~fork_mask).any()
    assert np.all(sequence['frames'][-4][fork_mask] == [200,184,200]), 'fork must stay behind the trees and actors'
    # Forearm appears from the lower edge, accelerates, then settles at the
    # raised hand. Track its leading ink over every distinct native rise cel.
    reach_inks=np.array([(136,72,48),(176,104,72),(200,136,96)])
    reach_y=[]
    for frame in sequence['frames'][:-3]:
        hand=(frame[102:,97:117,None,:]==reach_inks).all(-1).any(-1)
        if hand.any(): reach_y.append(int(np.where(hand)[0].min())+102)
    reach_steps=np.diff(reach_y)
    assert reach_y[-1]==105 and max(reach_steps)<=0 and min(reach_steps)>=-4, reach_y
    cemetery_dwell=[0]*len(cemetery_hashes)
    cemetery_cel=-1
    last_cemetery=None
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
    last_state=1;first_wake=None;peak_chime=0
    last_trance=None;ride_line=RideLine()
    for t in range(16000):
        state=mem('chapter_state');x=word('world_x');mark=mem('mark')
        buttons={'right'}
        if state==1:
            buttons = ride_line.buttons(mark,x)
            if 46<x<63:buttons=set()
            if x>=69 and stress_frames<64:
                buttons=[{'right'},{'down','right'},{'left'},{'right'}][stress_frames%4];stress_frames+=1
            if not pause_tested and stress_frames==64 and x>=126:
                buttons={'start'};paused_at=x
            if mark==0 and retry_at is None:buttons.discard('a')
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
        if 1<=state<=5 and ((48<=x<160) or (170<=x<240) or (2850<=x<2950) or (5510<=x<5730)):montage.add()
        if state==5 or state==6 or state==7 or state==8:
            montage.add();cut.add()
        if state==1 and x>=94 and 'school' not in shots:snap('school')
        if state==3 and crash_at and g.frame_count-crash_at==9:snap('miss')
        if state==1 and 2895<=x<2900 and 'hawk' not in shots:snap('hawk')
        if state==1 and 5556<=x<5563 and 'span' not in shots:snap('span')
        if state in (5,6,7):
            rgb=g.screen.ndarray[:,:,:3]
            digest=hashlib.sha256(rgb.tobytes()).hexdigest()
            if digest in cemetery_lookup:
                assert cemetery_index<len(cemetery_timeline), ('extra cemetery frame',g.frame_count)
                cel=cemetery_timeline[cemetery_index]
                assert digest==cemetery_hashes[cel],('unexpected cemetery pose or dwell',g.frame_count,cel,cemetery_index)
                cemetery_index+=1
                assert last_cemetery is None or g.frame_count==last_cemetery+1,'interrupted rise'
                last_cemetery=g.frame_count
                cemetery_cel=cel
                cemetery_dwell[cel]+=1
                if cemetery_dwell[cel]==1:
                    g.screen.image.save(review / f'witness-{cel:02}.png')
                if digest==cemetery_rgb and cemetery_dwell[cel]==1:snap('rise')
                if cel==len(cemetery_hashes)-3:
                    assert g.memory[0xff22]==0x64, 'fourth-chime thunder did not coincide with the fork'
                    peak_chime=max(peak_chime,int(np.abs(current_pcm(g).astype(int)).max(initial=0)))
            elif state==5:
                last_trance=digest
            elif state==6:
                # The upload at the entrance and the cut to the wake are covered by black.
                if rgb.any() and not (cemetery_cel<0 and digest==last_trance):
                    g.screen.image.save(review/'Unexpected cemetery frame.png')
                    raise AssertionError(('unexpected cemetery image',g.frame_count,cemetery_cel,digest))
        if state==7:
            if first_wake is None:first_wake=g.frame_count
            if g.frame_count-first_wake==42:snap('wake')
        if state==8:
            for _ in range(75):tick();montage.add();cut.add()
            # Blank caption margins must display the same empty font tile as the
            # space inside the title. A scenery tile here appears gold in the UI palette.
            for y,columns in ((1,(1,9,11,12)),(2,(1,7,12))):
                for col in columns:
                    assert g.memory[0x9800 + 32*y + col] == 208, ('caption margin',col,y)
            snap('handoff');break
    else:raise AssertionError(('route timeout',mem('chapter_state'),word('world_x'),mem('mark')))
    assert mark==len(ROUTE) and retry_at and pause_tested and stress_frames==64
    assert cemetery_dwell==cemetery_ticks,('cemetery timing',cemetery_dwell,cemetery_ticks)
    assert peak_chime>0,'fourth chime was silent during the cemetery hold'
    print('Verified every rise and apex framebuffer:',cemetery_dwell,flush=True)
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
      'largest_horizontal_anchor_step_pixels':check.anchor_step,'cemetery_rgb_sha256':cemetery_rgb,
      'reach_leading_y':reach_y,'fork_pixels':int(fork_mask.sum()),'cemetery_cel_ticks':cemetery_dwell,'verified_cemetery_frames':sum(cemetery_dwell),'peak_fourth_chime_pcm':peak_chime,'events':events}
    print(json.dumps(report,indent=2));(review/'Emulator run.json').write_text(json.dumps(report,indent=2)+'\n')
finally:g.stop(save=False);temp.cleanup();cart_folder.cleanup()

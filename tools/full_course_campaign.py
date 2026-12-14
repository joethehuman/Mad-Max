"""Play a new cartridge from the title through both actual credit cards."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import tempfile
from course_puzzles import wait
from maze_play import maze
from holly_journey_play import journey
from course_ride_play import ride
from openingplay import Run
from review_evidence import exact_credits
from storm_course_play import CHASING, CLEAR, drive

HERE=Path(__file__).resolve().parent

def combat_controller():
    spec=importlib.util.spec_from_file_location('school_combat',HERE/'piggy-course-check.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod.Run

def campaign(rom,out,run_factory=Run,*,mode='hard',slot=1):
    out.mkdir(exist_ok=True,parents=True)
    syms={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text(),re.M)}
    save=syms['saves']+13*(slot-1)
    other=syms['saves']+13*(2-slot)
    credits=exact_credits(rom.parent,rom,rom.with_suffix('.noi'))
    report={'sha256':hashlib.sha256(rom.read_bytes()).hexdigest(),'events':[],'mode':mode,'slot':slot}
    with tempfile.TemporaryDirectory() as folder:
        r=run_factory(folder,syms,rom=rom)
        def snap(label):
            r.g.screen.image.convert('RGB').save(out/(label+'.png'))
            report['events'].append([label,r.g.frame_count,r.byte('campaign_track'),r.g.memory[save+1]])
        def chapter(track):
            wait(r,lambda:r.byte('campaign_track')==track,limit=2000)
            assert r.g.memory[save+1]==track-1 and r.byte('active_slot')==slot-1
            assert r.byte('course_assist')==('hard','easy','medium').index(mode)
            print('Track',track,'frame',r.g.frame_count,flush=True)
        def enter_opening():
            # Only the false light calls Max forward. Both lines require fresh presses.
            threshold = r.word('run_x') + (20 if r.byte('campaign_track')==4 else 0)
            r.check_prompt()
            r.step(150,'a')
            assert r.word('run_x')==threshold and r.byte('run_state')==CLEAR
            r.check_prompt()
            r.press('a')

        try:
            report['skate']=ride(r,out,mode=mode,slot=slot)
            chapter(2);maze(r,capture=snap)
            chapter(3)
            wait(r,lambda:r.byte('story_active')==7)
            for _ in range(600):
                if r.byte('story_active')==0:break
                assert not r.byte('story_holding')
                r.step(1)
            r.intro(3,snap)
            combat_controller().attach(r.g,syms,r.held).check_hud()
            wait(r,lambda:r.byte('chapter_state')==10 and r.byte('pig_beat')>2)
            assert not r.byte('field_pending') and r.g.memory[0xff40]&0x20
            start_x=r.word('pig_x')
            r.step(8,'right')
            assert r.word('pig_x')>start_x and not r.byte('field_pending')
            health_check=r.g.frame_count+185
            driver=combat_controller().attach(r.g,syms,r.held)
            for _ in range(13000):
                if r.byte('campaign_track')==4:break
                if r.g.frame_count==health_check:
                    assert r.g.memory[0xff4a]==128  # Two rows for the waffle HUD.
                    driver.check_hud()
                if (r.byte('pig_wave')==4 and r.byte('pig_encounter_live') and not (out/'school-fight.png').exists()
                    and any(hp and action==1 and 8<ax-r.word('pig_camera')<145 for ax,hp,kind,action,timer,left,flash in driver.actors())):
                    snap('school-fight')
                assert not r.byte('field_pending') and not r.byte('story_holding')
                driver.held=r.held;r.step(1,*driver.buttons())
            chapter(4);r.intro(4,snap)
            wait(r,lambda:r.byte('run_state')==CHASING)
            report['first_run']=drive(r,False,capture=out)
            snap('false-opening-landed')
            enter_opening()
            chapter(5);journey(r,capture=snap)
            chapter(6);r.intro(6,snap)
            wait(r,lambda:r.byte('chapter_state')==13 and r.byte('run_state')==CHASING)
            report['final_run']=drive(r,True,capture=out)
            snap('real-opening-landed')
            enter_opening()
            wait(r,lambda:r.byte('chapter_state')==14,limit=700)
            r.step(220);snap('hospital')
            observed=set()
            for _ in range(2600):
                rgb=r.g.screen.ndarray[:,:,:3].tobytes()
                if rgb in credits.frames and rgb not in observed:
                    observed.add(rgb);snap('credits-'+str(len(observed)))
                if r.byte('chapter_state')==0:break
                r.step(1)
            assert observed==credits.frames and r.g.memory[save+1]==6
            if hasattr(r,'verify_films'):
                r.verify_films(out)
            r.restart();assert r.g.memory[save+1]==6
            assert r.g.memory[other]==0
            print('Both exact credit cards observed. All six clears persisted across a cold restart.',flush=True)
        finally:r.g.stop(save=False)
    (out/'campaign.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--films',action='store_true',help='check every film refresh with audio emulation enabled')
    p.add_argument('--mode',choices=('hard','easy','medium'),default='hard')
    p.add_argument('--slot',type=int,choices=(1,2),default=1)
    a=p.parse_args()
    from filmplay import FilmCheckRun
    campaign(a.rom.resolve(),a.out,FilmCheckRun if a.films else Run,mode=a.mode,slot=a.slot)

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

def campaign(rom,out,run_factory=Run):
    out.mkdir(exist_ok=True,parents=True)
    syms={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text(),re.M)}
    credits=exact_credits(rom.parent,rom,rom.with_suffix('.noi'))
    report={'sha256':hashlib.sha256(rom.read_bytes()).hexdigest(),'events':[]}
    with tempfile.TemporaryDirectory() as folder:
        r=run_factory(folder,syms,rom=rom)
        def snap(label):
            r.g.screen.image.convert('RGB').save(out/(label+'.png'))
            report['events'].append([label,r.g.frame_count,r.byte('campaign_track'),r.g.memory[syms['saves']+1]])
        def chapter(track):
            wait(r,lambda:r.byte('campaign_track')==track,limit=2000)
            assert r.g.memory[syms['saves']+1]==track-1
            print('Track',track,'frame',r.g.frame_count,flush=True)
        def enter_opening():
            # A starts the final twenty steps. The line at the threshold needs a new press.
            threshold = r.word('run_x') + 20
            r.check_prompt()
            r.step(150,'a')
            assert r.word('run_x')==threshold and r.byte('run_state')==CLEAR
            r.check_prompt()
            r.press('a')

        try:
            report['skate']=ride(r,out)
            chapter(2);maze(r,capture=snap)
            chapter(3)
            # Let the skippable arrival finish before the combat controller presses A.
            wait(r,lambda:r.byte('story_active')==7)
            for page in range(2):
                wait(r,lambda:r.byte('story_holding'))
                r.step(4)
                cel=r.byte('story_cel')
                if page:assert cel!=previous_cel
                picture=r.g.screen.image.tobytes()
                r.step(270,'b','start','right')
                assert r.byte('story_holding') and r.g.screen.image.tobytes()==picture
                if not page:
                    previous_cel=cel
                    r.step(300,'a')  # The second caption needs its own press.
                    assert r.byte('story_holding') and r.byte('story_cel')!=cel
                else:r.press('a')
            wait(r,lambda:r.byte('story_active')==0)
            driver=combat_controller().attach(r.g,syms,r.held)
            for _ in range(13000):
                if r.byte('campaign_track')==4:break
                if (r.byte('pig_wave')==4 and r.byte('pig_encounter_live') and not (out/'school-fight.png').exists()
                    and any(hp and action==1 and 8<ax-r.word('pig_camera')<145 for ax,hp,kind,action,timer,left,flash in driver.actors())):
                    snap('school-fight')
                if r.byte('field_pending'):
                    r.check_prompt();r.press('a')
                elif r.byte('story_holding'):
                    r.press('a')
                else:
                    driver.held=r.held;r.step(1,*driver.buttons())
            chapter(4)
            wait(r,lambda:r.byte('run_state')==CHASING)
            report['first_run']=drive(r,False,capture=out)
            snap('false-opening-landed')
            enter_opening()
            chapter(5);journey(r,capture=snap)
            chapter(6)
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
            assert observed==credits.frames and r.g.memory[syms['saves']+1]==6
            if hasattr(r,'verify_films'):
                r.verify_films(out)
            r.restart();assert r.g.memory[syms['saves']+1]==6
            assert r.g.memory[syms['saves']+13]==0
            print('Both exact credit cards observed. All six clears persisted across a cold restart.',flush=True)
        finally:r.g.stop(save=False)
    (out/'campaign.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--films',action='store_true',help='check every film refresh with audio emulation enabled')
    a=p.parse_args()
    from filmplay import FilmCheckRun
    campaign(a.rom.resolve(),a.out,FilmCheckRun if a.films else Run)

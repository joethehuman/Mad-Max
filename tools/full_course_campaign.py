"""Play a new cartridge from the title through both actual credit cards."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import tempfile
from course_puzzles import mine, school, wait
from course_ride_play import ride
from openingplay import Run
from review_evidence import exact_credits
from storm_course_play import CHASING, drive

HERE=Path(__file__).resolve().parent

def combat_controller():
    spec=importlib.util.spec_from_file_location('school_combat',HERE/'piggy-course-check.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod.Run

def campaign(rom,out,wing):
    out.mkdir(exist_ok=True,parents=True)
    syms={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',rom.with_suffix('.noi').read_text(),re.M)}
    credits=exact_credits(rom.parent,rom,rom.with_suffix('.noi'))
    report={'sha256':hashlib.sha256(rom.read_bytes()).hexdigest(),'wing':wing,'events':[]}
    with tempfile.TemporaryDirectory() as folder:
        r=Run(folder,syms,rom=rom)
        def snap(label):
            r.g.screen.image.convert('RGB').save(out/(label+'.png'))
            report['events'].append([label,r.g.frame_count,r.byte('campaign_track'),r.g.memory[syms['saves']+1]])
        def chapter(track):
            wait(r,lambda:r.byte('campaign_track')==track,limit=2000)
            assert r.g.memory[syms['saves']+1]==track-1
            print('Track',track,'frame',r.g.frame_count,flush=True)
        try:
            report['skate']=ride(r,out)
            chapter(2);school(r,wing,snap)
            chapter(3);driver=combat_controller().attach(r.g,syms,r.held)
            for _ in range(13000):
                if r.byte('campaign_track')==4:break
                if (r.byte('pig_wave')==4 and r.byte('pig_encounter_live') and not (out/'school-fight.png').exists()
                    and any(hp and action==1 and 8<ax-r.word('pig_camera')<145 for ax,hp,kind,action,timer,left,flash in driver.actors())):
                    snap('school-fight')
                driver.held=r.held;r.step(1,*driver.buttons())
            chapter(4)
            wait(r,lambda:r.byte('run_state')==CHASING)
            report['first_run']=drive(r,False,capture=out)
            snap('false-opening-landed')
            chapter(5);mine(r,snap)
            chapter(6)
            wait(r,lambda:r.byte('chapter_state')==13 and r.byte('run_state')==CHASING)
            report['final_run']=drive(r,True,capture=out)
            snap('real-opening-landed')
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
            r.restart();assert r.g.memory[syms['saves']+1]==6
            assert r.g.memory[syms['saves']+13]==0
            print('Both exact credit cards observed. All six clears persisted across a cold restart.',flush=True)
        finally:r.g.stop(save=False)
    (out/'campaign.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--wing',choices=('art','trophy'),default='trophy')
    a=p.parse_args();campaign(a.rom.resolve(),a.out,a.wing)

"""Drive the linked Chapter 2 using D-pad input, including the optional return loops."""
import argparse
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from openingplay import Run
from field_cards import replay_bar, directions
from holly_boards_play import assert_panel
from course_puzzles import check_door_hint, move, old_tape, resume, wait

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'art'))
from maze_map import rooms
sys.path.pop(0)

def maze(run,capture=lambda name:None,detours=False,cold=None,replay=False):
    wait(run,lambda:run.byte('chapter_state')==9)
    run.intro(2,capture)
    run.step(50)
    def walk(x):
        if run.byte('mind_room')==14 and not run.word('mind_flags')&2 and max(run.word('mind_x'),x)>=58:
            if run.word('mind_x')<58:move(run,'mind_x',58,wide=True)
            wait(run,lambda:run.word('mind_flags')&2);run.step(5);run.press('a')
        elif run.byte('mind_room')==14:
            run.press('a')
        move(run,'mind_x',x,wide=True)
    def take(x,target,key='up'):
        source=run.byte('mind_room')
        walk(x);facing=run.byte('mind_face')
        run.press(key);wait(run,lambda:run.byte('mind_room')==target)
        assert run.byte('mind_room')==target,(source,x,key,target,run.byte('mind_room'))
        run.step(8)
        # Edge arrivals face inward, including the short balcony spans.
        # At interior thresholds, keep the direction brought into the door.
        landing=run.word('mind_x')
        span=rooms[target]
        if landing-span.left<=24:
            facing=0
        elif span.right-landing<=24:
            facing=1
        assert run.byte('mind_face')==facing,(source,target,landing,facing)
    def blocked(x):
        room=run.byte('mind_room')
        if room==22:check_door_hint(run,'mind_x',x,'DOOR LOCKED',wide=True)
        walk(x);run.press('up');assert run.byte('mind_room')==room
        assert not run.byte('field_pending') and run.g.memory[0xff40]&0x20
    walk(48);capture('cemetery-thought')
    run.check_prompt()
    assert run.word('mind_x')==48
    run.press('a')
    def hint_at(x,label=None):
        check_door_hint(run,'mind_x',x,label,wide=True)

    # The wide porch frame is at 200..232. Both sides include three extra pixels.
    hint_at(196)
    run.press('up');assert run.byte('mind_room')==0
    hint_at(197,'CREEL HOUSE')
    run.step(300);hint_at(197,'CREEL HOUSE')
    hint_at(196)
    hint_at(197,'CREEL HOUSE')
    hint_at(235,'CREEL HOUSE')
    hint_at(236)
    hint_at(235,'CREEL HOUSE')
    take(235,1)
    capture('creel-foyer')
    hint_at(32,'PORCH')
    hint_at(33)
    hint_at(46)
    hint_at(47,'GRAND STAIRS')
    run.step(80);hint_at(47,'GRAND STAIRS')
    if detours:
        take(18,0);take(224,1)
        take(65,9);take(225,12);capture('library-arrival');walk(24);capture('library-stairwell')
        def balcony_leaves():
            walk(12)
            run.step(6)
            return tuple(run.g.screen.image.crop(box).tobytes() for box in
                         ((29,50,44,74),(54,53,67,74)))
        take(24,4,'down')
        nursery,parlor=balcony_leaves()
        take(61,11);walk(112);capture('parlor-window')
        take(218,3,'down');assert run.word('mind_x')==193
        capture('parlor-return')
        take(16,2);take(16,1)
    take(141,2);take(219,3);walk(136);capture('kitchen-stairs')
    take(224,4);capture('creel-west-balcony')
    if detours:
        same,ajar=balcony_leaves()
        assert same==nursery and ajar!=parlor
    for x,label in ((22,'BACK STAIRS'),(23,'NURSERY'),(47,'NURSERY'),(48,'PARLOR'),(61,'PARLOR'),
                    (48,'PARLOR'),(47,'NURSERY'),(23,'NURSERY'),(22,'BACK STAIRS')):
        hint_at(x,label)
    for direction,stops in (('right',((28,'NURSERY'),(54,'PARLOR'))),
                            ('left',((42,'NURSERY'),(16,'BACK STAIRS')))):
        for x,label in stops:
            wait(run,lambda:run.word('mind_x')==x,(direction,))
            assert_panel(run, directions("UP", label))
    if detours:
        run.step(80,'right');assert run.word('mind_x')==62
    take(36,5);take(21,6)
    if detours:
        take(133,13);take(202,6,'down');assert run.word('mind_x')==58
        walk(98);capture('chute-return')
    take(225,7);capture('creel-rafters')
    if detours:
        hint_at(48,'WEST OPENING');take(63,4,'down')
        assert run.word('mind_x')==48
        take(36,5);take(21,6);take(225,7)
        walk(116);run.press('up');assert run.byte('mind_room')==7
    hint_at(116,'EAST OPENING');capture('east-opening')
    take(116,8,'down');assert run.byte('mind_y')==75
    capture('creel-east-balcony')
    if cold:cold(run,8)
    take(142,14)
    if detours:
        take(76,23);capture('school-library');take(223,15);take(112,14)
        hint_at(127);hint_at(128,'GYM DOORS JAMMED')
        hint_at(175,'GYM DOORS JAMMED');hint_at(176)
        blocked(152);capture('school-jammed-doors')
    take(228,15);take(22,16);capture('school-art-room')
    if detours:
        take(20,22);blocked(145);capture('locker-bay');take(219,18);take(20,17);take(20,16)
    take(228,17);walk(131);capture('school-courtyard')
    if detours:
        take(85,24);take(20,25);take(118,22);blocked(145);take(219,18)
        take(121,19);take(25,20);take(114,25);take(20,20);take(20,19)
    else:
        take(226,18);walk(121);capture('music-wing');take(121,19)
    take(25,20);take(223,21);walk(65);capture('snow-ball-playable')
    wait(run,lambda:run.byte('mind_room')==10,('right',))
    wait(run,lambda:run.byte('story_active')==2 and run.word('story_elapsed')>=40)
    capture('snow-ball-film')
    wait(run,lambda:run.byte('story_holding')==1);run.step(120);run.press('a')
    wait(run,lambda:run.byte('story_active')==2 and run.byte('story_caption_state')==3,limit=750)
    run.step(2)
    capture('snow-ball-pinned')
    # The next track opens with the corridor film before loading its playable room.
    if replay or run.byte('dev_mode'):
        import numpy as np
        last=run.g.screen.ndarray[:128,:,:3].copy()
        run.step(50, 'a')
        assert run.byte('story_holding')
        assert np.array_equal(last,run.g.screen.ndarray[:128,:,:3])
        bar=run.g.screen.ndarray[128:,:,:3]
        expected=np.asarray(replay_bar())
        shades=[np.unique(bar[expected==shade],axis=0) for shade in range(4)]
        assert all(len(colors)==1 for colors in shades)
        assert np.all(np.diff(np.array(shades,dtype=int).sum(axis=(1,2)))>0)
        capture('snow-ball-return')
        run.press('a')
    wait(run,lambda:run.byte('campaign_track')==3 or run.byte('chapter_state')!=9,limit=1800)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom',type=Path);parser.add_argument('--detours',action='store_true')
    source=parser.add_mutually_exclusive_group()
    source.add_argument('--developer',action='store_true')
    source.add_argument('--replay',action='store_true',help="Select Track 02 on a fully unlocked tape")
    parser.add_argument('--cold',action='store_true')
    parser.add_argument('--shots',type=Path)
    args=parser.parse_args()
    symbols={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',args.rom.with_suffix('.noi').read_text(),re.M)}
    def capture(name):
        if args.shots:
            args.shots.mkdir(exist_ok=True,parents=True)
            run.g.screen.image.save(args.shots/(name+'.png'))
    def cold(run,room):
        run.restart();resume(run)
        assert run.byte('mind_room')==room
    with TemporaryDirectory() as temp:
        run=Run(temp,symbols,None if args.developer else old_tape(6 if args.replay else 1),rom=args.rom)
        try:
            run.title()
            if args.developer:
                run.step(6,'start','select');run.step(12);run.press('down');run.press('a');run.step(75)
            elif args.replay:
                before=run.journal(0)
                run.track_list(0);run.page(5,5)
                for _ in range(4):run.press('up')
                run.press('a');run.step(75)
            else:resume(run)
            maze(run,capture,args.detours,cold if args.cold and not (args.developer or args.replay) else None,args.replay)
            if args.replay:
                run.step(40);run.page(5,5)
                run.restart()
                assert run.journal(0)==before
            elif args.developer:
                run.step(40);run.page(1)
            print('Maze controller replay passed. Ended in state',run.byte('chapter_state'),'frame',run.g.frame_count)
        finally:run.g.stop(save=False)

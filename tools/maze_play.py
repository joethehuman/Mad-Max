"""Drive the linked Chapter 2 using D-pad input, including the optional return loops."""
import argparse
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from openingplay import Run
from holly_boards_play import caption
from course_puzzles import check_door_hint, move, old_tape, resume, wait

def maze(run,capture=lambda name:None,detours=False,cold=None):
    wait(run,lambda:run.byte('chapter_state')==9)
    run.step(50)
    def walk(x):
        if run.byte('mind_room')==14 and not run.word('mind_flags')&2 and max(run.word('mind_x'),x)>=98:
            if run.word('mind_x')<98:move(run,'mind_x',98,wide=True)
            wait(run,lambda:run.word('mind_flags')&2);run.step(5);run.press('a')
        elif run.byte('mind_room')==14:
            run.press('a')
        move(run,'mind_x',x,wide=True)
    def take(x,target,key='up'):
        source=run.byte('mind_room')
        walk(x);run.press(key);wait(run,lambda:run.byte('mind_room')==target)
        assert run.byte('mind_room')==target,(source,x,key,target,run.byte('mind_room'))
        run.step(8)
    def blocked(x):
        room=run.byte('mind_room')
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
        take(65,9);take(225,11);walk(112);capture('parlor-window')
        take(218,1,'down')
    take(141,2);take(219,3);walk(136);capture('kitchen-stairs')
    take(224,4);capture('creel-west-balcony')
    # The same pixel selects the same balcony door from either direction.
    for x,label in ((22,'BACK STAIRS'),(23,'LIBRARY'),(47,'LIBRARY'),(48,'NURSERY'),(61,'NURSERY'),
                    (48,'NURSERY'),(47,'LIBRARY'),(23,'LIBRARY'),(22,'BACK STAIRS')):
        hint_at(x,label)
    # Keep the D-pad held the whole way past the close doors, then reverse.
    for direction,stops in (('right',((28,'LIBRARY'),(54,'NURSERY'))),
                            ('left',((42,'LIBRARY'),(16,'BACK STAIRS')))):
        for x,label in stops:
            wait(run,lambda:run.word('mind_x')==x,(direction,))
            assert run.g.memory[0xff40]&0x20 and caption(run,1).endswith(label)
    if detours:
        run.step(80,'right');assert run.word('mind_x')==62
        take(36,12);take(24,2,'down');take(219,3);take(224,4)
    take(48,5);take(222,6)  # Up uses the Nursery door at its leftmost pixel.
    if detours:
        take(133,13);take(202,5,'down');take(222,6)
    take(225,7);capture('creel-rafters')
    if detours:
        take(48,4,'down');take(61,5);take(222,6);take(225,7)
        walk(116);run.press('up');assert run.byte('mind_room')==7
    take(116,8,'down');assert run.byte('mind_y')==75
    capture('creel-east-balcony')
    if cold:cold(run,8)
    take(142,14)
    if detours:
        take(76,22);blocked(145);capture('locker-bay');take(219,15);take(22,14)
        walk(120)  # Acknowledge Max's one-time thought before testing the door.
        hint_at(127);hint_at(128,'GYM DOORS JAMMED')
        hint_at(175,'GYM DOORS JAMMED');hint_at(176)
        blocked(152);capture('school-jammed-doors')
    take(228,15);take(223,16);capture('school-art-room')
    if detours:
        take(124,23);take(223,17);take(20,16)
    take(228,17);walk(131);capture('school-courtyard')
    take(226,18)
    if detours:
        take(121,24);take(222,25);take(118,22);take(219,15)
        take(223,16);take(228,17);take(226,18)
        take(121,24);take(222,25);take(223,20);take(20,19)
    else:take(228,19)
    take(219,20);take(223,21);walk(65);capture('snow-ball-playable')
    wait(run,lambda:run.byte('mind_room')==10,('right',))
    wait(run,lambda:run.byte('story_active')==2 and run.word('story_elapsed')>=40)
    capture('snow-ball-film')
    wait(run,lambda:run.byte('story_holding')==1);run.step(120);run.press('a')
    wait(run,lambda:run.byte('story_active')==2 and run.word('story_next')==0,limit=750)
    run.step(2)
    capture('snow-ball-pinned')
    # The next track opens with the corridor film before loading its playable room.
    if run.byte('dev_mode'):
        wait(run,lambda:run.g.memory[0xff40]&0x20)
        assert caption(run,2).endswith('BACK TO TITLE')
        run.press('a')
    wait(run,lambda:run.byte('campaign_track')==3 or run.byte('chapter_state')!=9,limit=1800)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom',type=Path);parser.add_argument('--detours',action='store_true')
    parser.add_argument('--developer',action='store_true');parser.add_argument('--cold',action='store_true')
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
        run=Run(temp,symbols,None if args.developer else old_tape(1),rom=args.rom)
        try:
            run.title()
            if args.developer:
                run.step(6,'start','select');run.step(12);run.press('down');run.press('a');run.step(75)
            else:resume(run)
            maze(run,capture,args.detours,cold if args.cold and not args.developer else None)
            print('Maze controller replay passed. Ended in state',run.byte('chapter_state'),'frame',run.g.frame_count)
        finally:run.g.stop(save=False)

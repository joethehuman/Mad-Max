"""Walk Chapter 5 and exercise the three boards with actual controller input."""
from course_puzzles import check_door_hint, move, wait
from field_cards import reply
from holly_boards_play import assert_panel, clock, scope, rocks

SHELTER, WOODS, CREEK, HOUSE, SHELF, BARRENS, CAVE, BOTTOM = range(8)

def journey(run, capture=lambda label:None):
    room=lambda:run.byte('vecna_room')
    progress=lambda:run.byte('vecna_progress')
    board=lambda:run.byte('holly_board')
    def settled(target):
        wait(run,lambda: room()==target and run.byte('journey_ready')==1)
        run.step(5)
    def at(x):
        move(run,'vecna_x',x)
    def hint_at(x,label=None):
        check_door_hint(run,'vecna_x',x,label)
    def cross(target,direction):
        wait(run,lambda: room()==target,(direction,))
        settled(target)
    def tap(button):
        run.step(5)
        run.step(4, button)
        run.step(5)
    def door(target):
        tap('up');settled(target)
    def board_open(number):
        tap('up')
        wait(run,lambda:board()==number)
        run.step(3)
    def board_closed():
        wait(run,lambda:board()==0)
        wait(run,lambda: bool(run.byte('journey_ready')) and room() in (HOUSE,SHELF,CAVE))
        run.step(32)

    wait(run,lambda: run.byte('chapter_state')==12)
    run.intro(5,capture)
    settled(SHELTER);capture('holly-shelter')
    at(16);tap('select');assert not run.byte('field_pending')
    run.step(100,'right');run.step(4)
    assert run.byte('vecna_x')==34 and run.byte('vecna_holly_x')==56
    tap('up');run.step(120);tap('b');tap('up')
    assert progress()==0
    run.step(60,'a');assert progress()==0  # One press cannot dismiss both pages.
    tap('a')
    wait(run,lambda:progress()==1);run.step(48)
    hint_at(111)
    hint_at(112,'WOODLAND PATH')
    run.step(320);hint_at(112,'WOODLAND PATH')
    hint_at(111)
    tap('up');assert room()==SHELTER
    hint_at(112,'WOODLAND PATH')
    hint_at(147,'WOODLAND PATH');hint_at(148);hint_at(147,'WOODLAND PATH')
    door(WOODS)
    hint_at(91);hint_at(92,'RIDGE PATH');hint_at(133,'RIDGE PATH');hint_at(134)
    at(102);capture('forked-pine')
    door(SHELF)
    tap('select');assert not run.byte('field_pending')
    tap('up')
    assert_panel(run, reply("MAX", "TOO BLURRY.", "I NEED A TELESCOPE."))
    assert run.byte('field_pending')
    tap('a');tap('up');assert not run.byte('field_pending')
    cross(WOODS,'left')
    cross(CREEK,'right')
    hint_at(172);hint_at(173,'ENTER HOUSE');hint_at(203,'ENTER HOUSE');hint_at(204)
    at(188);capture('creel-porch');door(HOUSE)
    at(154);capture('clock-in-the-house');board_open(1)
    clock(run,capture)
    board_closed();assert progress()==3
    assert not run.byte('field_pending')
    tap('up');assert not run.byte('field_pending') and not board()
    cross(CREEK,'left');cross(WOODS,'left');at(102);door(SHELF)
    hint_at(46,'USE TELESCOPE');board_open(2);scope(run,False,capture);board_closed();assert progress()==3
    hint_at(119,'USE TELESCOPE');capture('pine-and-peak');board_open(2)
    scope(run,True,capture)
    board_closed();assert progress()==7
    cross(BARRENS,'right')
    hint_at(197);hint_at(198,'ENTER CAVE');hint_at(222,'ENTER CAVE');hint_at(223)
    at(206);capture('white-ledge')
    door(CAVE);at(153);capture('covered-shaft');board_open(3)
    rocks(run,capture)
    board_closed();assert progress()==15
    hint_at(127);hint_at(128,'CLIMB DOWN');hint_at(168,'CLIMB DOWN');hint_at(169)
    # At the right wall both actors clear the shaft and the camera is at its stop.
    # Keep its bare pixels as a reference for the descent on the same LCD.
    at(200)
    mouth=(88,78,118,116)
    floor=(78,116,145,128)
    def pixels(box):
        return run.g.screen.image.crop(box).tobytes()
    bare_mouth, bare_floor = pixels(mouth), pixels(floor)
    at(153);capture('open-shaft')
    assert pixels(mouth)!=bare_mouth
    tap('down')
    empty_frames=0
    for _ in range(300):
        if room()==BOTTOM:break
        assert pixels(floor)==bare_floor, "actor pixels drawn over the cave floor"
        empty_frames=empty_frames+1 if pixels(mouth)==bare_mouth else 0
        run.step(1)
    assert room()==BOTTOM and empty_frames>=8, "shaft must be empty before the handoff"
    for _ in range(2):
        wait(run,lambda:run.byte('story_holding'));run.press('a')
    wait(run,lambda:run.byte('campaign_track')==6,limit=1600)

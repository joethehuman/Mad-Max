"""Walk Chapter 5 and exercise the three boards with actual controller input."""
from course_puzzles import move, wait
from holly_boards_play import clock, scope, rocks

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
    settled(SHELTER);capture('holly-shelter')
    at(16);tap('select');run.check_prompt();tap('a')
    at(50);tap('up');run.step(120);tap('b');tap('up')
    assert progress()==0
    run.step(60,'a');assert progress()==0  # One press cannot dismiss both pages.
    tap('a')
    wait(run,lambda:progress()==1);run.step(48)
    at(130);run.step(320)
    assert run.g.memory[0xff40]&0x20 and not run.byte('field_pending')
    at(107);run.step(40);at(112);run.step(80)
    assert run.g.memory[0xff40]&0x20  # Stepping back in cancels the pending hide.
    at(107);run.step(48)
    assert run.g.memory[0xff40]&0x20
    run.step(16)
    assert not run.g.memory[0xff40]&0x20
    at(130)
    assert run.g.memory[0xff40]&0x20
    door(WOODS);at(102);capture('forked-pine')
    cross(CREEK,'right');at(188);capture('creel-porch');door(HOUSE)
    at(154);capture('clock-in-the-house');board_open(1)
    clock(run,capture)
    board_closed();assert progress()==3
    tap('a');tap('a');run.step(6)
    cross(CREEK,'left');cross(WOODS,'left');at(102);door(SHELF)
    at(46);board_open(2);scope(run,False,capture);board_closed();assert progress()==3
    at(119);capture('pine-and-peak');board_open(2)
    scope(run,True,capture)
    board_closed();assert progress()==7
    cross(BARRENS,'right');at(206);capture('white-ledge')
    door(CAVE);at(153);capture('covered-shaft');board_open(3)
    rocks(run,capture)
    board_closed();assert progress()==15
    capture('open-shaft');tap('down')
    wait(run,lambda:room()==BOTTOM)
    for _ in range(2):
        wait(run,lambda:run.byte('story_holding'));run.press('a')
    wait(run,lambda:run.byte('campaign_track')==6,limit=1600)

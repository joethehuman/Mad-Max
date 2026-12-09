"""Button-driven play through both puzzle chapters. Run on a disposable cartridge."""
import argparse
from binascii import crc_hqx
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from openingplay import Run


def wait(run, test, buttons=(), limit=1000):
    for _ in range(limit):
        if test():
            return
        run.step(1, *buttons)
    raise AssertionError(("input timeout",buttons,run.byte("chapter_state"),run.byte("mind_room"),
                          run.word("mind_x"),run.byte("mind_y"),run.byte("vecna_room"),
                          run.byte("vecna_x"),run.byte("vecna_y")))


def move(run, symbol, target, *, wide=False):
    get = run.word if wide else run.byte
    x=get(symbol)
    if x!=target:
        delta=1 if target>x else -1
        wait(run,lambda:(get(symbol)-target)*delta>=0,("right" if delta==1 else "left",))
    run.step(3)


def change(run, field, target, key):
    wait(run,lambda:run.byte(field)==target,(key,))
    run.step(65)


def school(run, wing="trophy", capture=lambda name:None, cold=None):
    """From chapter 2 first control through the Snow Ball handoff. Optional cold restart hook."""
    wait(run,lambda:run.byte("chapter_state")==9)
    run.step(60)
    def room(r, direction="right"):
        change(run,"mind_room",r,direction)
    def level(y):
        if run.byte("mind_y")==y:
            return
        move(run,"mind_x",28,wide=True)
        while run.byte("mind_y")!=y:
            previous=run.byte("mind_y")
            target=previous+(24 if y>previous else -24)
            wait(run,lambda:run.byte("mind_y")==target,("down" if y>previous else "up",))
            run.step(3)
    def mirror(col,row,button="a"):
        level(row*8+16)
        move(run,"mind_x",col*8+4,wide=True)
        r=run.byte("mind_room");addr=run.symbols["school_faces"]+r-1
        before=run.g.memory[addr]
        run.press(button)
        assert run.g.memory[addr]!=before,("mirror did not turn",r,col,row)
    def exit_board(r,y=104):
        level(y);room(r)
    room(1);capture("school-foyer")
    # Walk into the shut shutter; turning away from the stand cannot open it.
    run.step(170,"right");run.step(3)
    assert run.word("mind_x")==134 and run.byte("mind_room")==1
    run.press("a");assert not run.g.memory[run.symbols["school_latches"]]&4
    mirror(10,11)
    if cold: cold(run,1)
    exit_board(2)
    if wing=="art":
        mirror(8,11)
        exit_board(4)
        mirror(12,8);mirror(12,5);mirror(12,8)
        exit_board(5)
    else:
        mirror(8,8,"up")
        mirror(8,8)
        assert run.g.memory[run.symbols["school_latches"]+1]&1
        exit_board(3,56)
        # The lower grille stops Max until its matching square is lit.
        run.step(142,"right");run.step(3)
        assert run.word("mind_x")==105 and run.byte("mind_room")==3
        run.press("a");assert not run.g.memory[run.symbols["school_latches"]+2]&1
        capture("school-locked-grille")
        mirror(8,8);capture("school-open-grille")
        mirror(8,11);mirror(15,11);mirror(8,8)
        exit_board(5)
    mirror(8,5);mirror(15,11);mirror(8,11);mirror(8,5)
    exit_board(6)
    mirror(12,8);mirror(6,5);mirror(12,5);mirror(6,11);mirror(12,8)
    exit_board(7);capture("school-gym")
    for col,row in [(8,8),(8,5),(15,5),(8,5),(15,11),(8,8)]:
        mirror(col,row)
    assert run.g.memory[run.symbols["school_latches"]+6]&7==7
    capture("school-solved")
    exit_board(10)
    wait(run,lambda:run.byte("chapter_state")!=9,limit=1600)


def mine(run,capture=lambda name:None,cold=None,route="lower"):
    """Exercise either side of the mine loop and reach the real hospital tape."""
    wait(run,lambda:run.byte("chapter_state")==12,limit=1800);run.step(60)
    def room(r,k):change(run,"vecna_room",r,k)
    def walk(x):move(run,"vecna_x",x)
    def climb(y):
        walk(60);key="up" if y==64 else "down"
        wait(run,lambda:run.byte("vecna_y")==y,(key,));run.step(3)
    def turn(x):
        walk(x);before=run.byte("vecna_progress");run.press("a");run.step(48)
        assert run.byte("vecna_progress")!=before,("wheel",run.byte("vecna_room"),x)
    # The introductory deck has no upper exit. Its state uses the entrance
    # checkpoint; the four real mine positions must survive independently.
    assert run.byte("vecna_room")==0 and run.byte("vecna_y")==64
    walk(60)
    run.step(16,"down")
    assert run.byte("vecna_y")==64
    walk(100)
    run.step(16,"right")
    assert run.byte("vecna_x")==101
    walk(43)
    run.press("a");run.step(48)
    assert run.byte("vecna_progress")==0 and run.byte("vecna_stop")==2
    capture("mine-entrance-lowered")
    if cold:cold(run,0)
    climb(112)
    room(1,"right");capture("mine-trestle")
    run.press("select")
    wait(run,lambda:run.g.memory[0xff4a]==0)
    capture("mine-map")
    x=run.byte("vecna_x")
    run.step(20,"right")
    assert run.byte("vecna_x")==x
    run.press("b")
    wait(run,lambda:run.g.memory[0xff4a]==128)
    if route=="upper":
        room(2,"right");room(4,"right");room(6,"right")
        climb(64);walk(61);run.step(18,"right");assert run.byte("vecna_x")==62
        climb(112);turn(84);room(4,"right");turn(43)
        climb(112);room(5,"right");climb(112);turn(84);capture("mine-raised")
        if cold:cold(run,5)
        room(3,"right");room(1,"left")
        walk(60);run.step(30,"up");assert run.byte("vecna_y")==112
        room(3,"right");room(5,"right");turn(84);climb(64)
        room(4,"left");climb(64);room(2,"left");room(1,"left");turn(43)
        climb(112);room(3,"right");room(5,"right");turn(84)
        room(3,"right");room(1,"left");climb(64);turn(43)
        room(2,"right");room(4,"right")
    else:
        turn(43);walk(61);run.step(18,"right");assert run.byte("vecna_x")==62
        climb(112);room(3,"right");room(5,"right");turn(84);capture("mine-raised")
        if cold:cold(run,5)
        room(3,"right");room(1,"left");climb(64);turn(43)
        room(2,"right");room(4,"right");room(6,"right");turn(84)
        room(4,"right");turn(43)
    climb(112);room(5,"right")
    room(6,"right");room(7,"right");climb(112)
    wait(run,lambda:run.byte("tape_shot")==1,("right",));capture("mine-wall")
    wait(run,lambda:run.byte("tape_shot")==2);run.step(105);capture("hospital-play")
    wait(run,lambda:run.byte("tape_shot")==3)


def old_tape(cleared):
    data=bytearray(8192)
    row=bytearray((77,88,9,6,0,5,45,1,21,0,116,0,cleared,39,1,3,23,2,0,
                   0,0,0,0,0,0,0,0))
    row+=crc_hqx(row[1:],0xffff).to_bytes(2,"little")
    data[0x40:0x40+len(row)]=row
    return data


def resume(run):
    # On current builds Continue is preselected when a valid tape exists.
    assert run.byte("opening_page")==1
    if run.byte("opening_cursor")==0:run.press("down")
    run.press("a");run.press("a");run.press("a")
    run.step(75)


def reboot(run,room):
    field="mind_room" if run.byte("chapter_state")==9 else "vecna_room"
    faces=run.byte("school_faces") if field=="mind_room" else run.byte("vecna_progress")
    run.restart();resume(run)
    assert run.byte(field)==room
    assert faces==(run.byte("school_faces") if field=="mind_room" else run.byte("vecna_progress"))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom",type=Path)
    parser.add_argument("--chapter",type=int,choices=(2,5),required=True)
    parser.add_argument("--wing",choices=("art","trophy"),default="trophy")
    parser.add_argument("--shots",type=Path)
    parser.add_argument("--mine-route",choices=("lower","upper"),default="lower")
    args=parser.parse_args()
    syms={s:int(a,16) for s,a in re.findall(r"DEF _(\w+) 0x(\w+)",args.rom.with_suffix(".noi").read_text())}
    with TemporaryDirectory() as folder:
        run=Run(folder,syms,old_tape(args.chapter-1),rom=args.rom)
        def capture(name):
            if args.shots:
                args.shots.mkdir(exist_ok=True,parents=True);run.g.screen.image.save(args.shots/(name+".png"))
        try:
            run.title();resume(run)
            if args.chapter==2:school(run,args.wing,capture,reboot)
            else:mine(run,capture,reboot,args.mine_route)
            print("passed chapter",args.chapter,args.wing if args.chapter==2 else args.mine_route,"cold resume and controller route")
        finally:run.g.stop(save=False)

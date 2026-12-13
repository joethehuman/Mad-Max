"""Button-driven play through both puzzle chapters. Run on a disposable cartridge."""
import argparse
from binascii import crc_hqx
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from field_cards import directions
from holly_boards_play import assert_panel
from openingplay import Run


def wait(run, test, buttons=(), limit=1000):
    for _ in range(limit):
        if test():
            return
        run.step(1, *buttons)
    raise AssertionError(("input timeout",buttons,run.byte("chapter_state"),run.byte("mind_room"),
                          run.word("mind_x"),run.byte("mind_y"),run.byte("vecna_room"),
                          run.byte("vecna_x"),run.byte("vecna_y")))


def move(run, symbol, target, *, wide=False, settle=3):
    get = run.word if wide else run.byte
    x=get(symbol)
    if x!=target:
        delta=1 if target>x else -1
        wait(run,lambda:(get(symbol)-target)*delta>=0,("right" if delta==1 else "left",))
    if settle:
        run.step(settle)


def check_door_hint(run, symbol, x, label=None, *, wide=False):
    move(run, symbol, x, wide=wide, settle=0)
    # Movement updates world X before the sprite and its camera scroll reach the LCD.
    wait(run, lambda: run.byte("shown_x") + run.g.memory[0xff43] == x, limit=4)
    visible = bool(run.g.memory[0xff40] & 0x20)
    assert not run.byte("field_pending")
    assert visible == (label is not None), (symbol, x, label, visible)
    if visible:
        direction = "UP"
        if label in ("GYM DOORS JAMMED", "NO DOOR HANDLE"):
            direction = "LOCK"
        if label in ("EAST OPENING", "WEST OPENING", "LAUNDRY CHUTE", "WEST STAIRWELL", "WINDOW SILL", "CLIMB DOWN"):
            direction = "DOWN"
        assert_panel(run, directions(direction, label))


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
    run.press("a")
    run.step(75)


if __name__=="__main__":
    from maze_play import maze
    from holly_journey_play import journey

    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom",type=Path)
    parser.add_argument("--chapter",type=int,choices=(2,5),required=True)
    parser.add_argument("--shots",type=Path)
    args=parser.parse_args()
    syms={s:int(a,16) for s,a in re.findall(r"DEF _(\w+) 0x(\w+)",args.rom.with_suffix(".noi").read_text())}
    with TemporaryDirectory() as folder:
        run=Run(folder,syms,old_tape(args.chapter-1),rom=args.rom)
        def capture(name):
            if args.shots:
                args.shots.mkdir(exist_ok=True,parents=True);run.g.screen.image.save(args.shots/(name+".png"))
        try:
            run.title();resume(run)
            play = maze if args.chapter == 2 else journey
            play(run, capture=capture)
            print("Passed controller route for chapter", args.chapter)
        finally:run.g.stop(save=False)

"""Replay Chapter 5 against the exact cartridge and its linker symbols."""
from argparse import ArgumentParser
from binascii import crc_hqx
from hashlib import sha256
from pathlib import Path
import json
import re
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw
import openingplay
from openingplay import Run

CAVE, SCHOOL, PLAYGROUND, RIM, LADDER, MINE = range(6)
SCOPE, DOOR_VIEW, WHEEL_VIEW, RIM_VIEW = range(6, 10)
CAVE_OPEN, SCHOOL_OPEN, WHEEL_OPEN, SHAFT_OPEN, DOOR_HELD, WHEEL_HELD = (1 << i for i in range(6))
GLYPHS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/-:.'!+>#*?"


def check_text(run, row, expected):
    actual = "".join(GLYPHS[run.g.memory[0x9c00 + row*32+x]-208] for x in range(20))
    assert actual.rstrip() == expected, (expected, actual)


def save_record(run, slot=0):
    battery = run.ram.read_bytes()
    records = []
    for offset in (0x40+slot*64, 0x60+slot*64):
        record = battery[offset:offset+21]
        if record[:3] != b"MX\x06":
            continue
        if crc_hqx(record[1:19], 0xffff) == int.from_bytes(record[19:21],"little"):
            records.append(record)
    return max(records, key=lambda record: int.from_bytes(record[3:5],"little"))


def review_tape():
    # A real Chapter 4 review cartridge wrote this v5 field independently of
    # Chapter 2's progress. Continue must enter the cave after migration.
    data = bytearray(b"\xff"*8192)
    record = bytearray(b"MX\x05\x05\x00\x09\x27\x00\x00\x04\x74\x00\x02\x00\x01\x01")
    record += crc_hqx(record[1:],0xffff).to_bytes(2,"little")
    data[0x40:0x40+len(record)] = record
    return bytes(data)


def resume(run):
    run.page(openingplay.MAIN, 1)
    run.press("a")
    run.page(openingplay.CONTINUE, 0)
    run.press("a")
    run.page(openingplay.SLOT, 0)
    run.press("a")
    run.step(8)


def exit_to_title(run):
    run.press("start")
    check_text(run,0,"START  RESUME")
    run.press("b")
    run.page(openingplay.MAIN,1)
    run.restart()


def v(run, name):
    return run.byte("vecna_"+name)


def room(run, expected):
    assert run.byte("chapter_state") == 12
    assert v(run,"room") == expected, (v(run,"room"),expected)
    assert not v(run,"view"), v(run,"view")


def walk(run, x):
    for _ in range(4):
        old_x=v(run,"x")
        if old_x == x:
            return
        run.step(abs(x-old_x), "left" if old_x > x else "right")
        run.step(3)
    assert v(run,"x") == x, (v(run,"x"),x)


def exercise(run, shot, finish):
    room(run,CAVE)
    shot("Cave checkpoint")
    walk(run,56)
    run.press("b")
    check_text(run,0,"HOLLY: LET'S GET OUT")
    check_text(run,1,"SEE THAT ROCK TOOTH?")
    walk(run,75)
    run.press("a")
    assert v(run,"view") == SCOPE
    run.press("a")
    check_text(run,1,"AIM A LITTLE RIGHT")
    shot("Spyglass miss")
    for _ in range(3):
        run.press("right")
    # An adjacent aim position snaps to the silhouette.
    run.press("a")
    check_text(run,0,"THE EDGES MATCH")
    assert v(run,"cel") == 4
    shot("Spyglass match")
    run.step(55)
    room(run,CAVE)
    assert v(run,"progress") == CAVE_OPEN
    shot("Cave doorway revealed")
    walk(run,133)
    run.press("a")
    room(run,SCHOOL)
    shot("Hawkins High, 1959")
    walk(run,59)
    run.press("b")
    assert v(run,"progress") & DOOR_HELD
    run.step(32)
    assert v(run,"holly_x") == 32
    walk(run,99)
    run.press("a")
    assert v(run,"view") == DOOR_VIEW and not v(run,"cel")
    run.press("a")
    check_text(run,0,"THE LINTEL IS LEFT")
    check_text(run,1,"TRY ACROSS THE HALL")
    assert not v(run,"progress") & SCHOOL_OPEN
    shot("Hallway miss")
    run.press("b")
    walk(run,51)
    shot("Holly holds the classroom door")
    run.press("b")
    check_text(run,0,"THE LINTEL IS CUT")
    run.press("b")
    check_text(run,0,"TRY THE CLASSROOM.")
    walk(run,19)
    run.press("a")
    assert v(run,"view") == DOOR_VIEW and v(run,"cel") == 1
    run.press("a")
    shot("Classroom match")
    run.step(50)
    room(run,SCHOOL)
    assert v(run,"progress") & SCHOOL_OPEN
    walk(run,138)
    shot("School passage revealed")
    run.press("a")
    room(run,PLAYGROUND)
    walk(run,36)
    run.press("b")
    assert v(run,"progress") & WHEEL_HELD
    walk(run,77)
    run.press("a")
    assert v(run,"stop") == 1
    walk(run,131)
    run.press("a")
    assert v(run,"view") == WHEEL_VIEW
    run.press("a")
    check_text(run,0,"RAIL LEFT OF GATE")
    check_text(run,1,"TURN THE WHEEL")
    shot("Wheel miss at stop two")
    run.press("b")
    exit_to_title(run)
    record = save_record(run)
    assert record[12] == 4 and record[16] == PLAYGROUND and record[18] == 1
    resume(run)
    room(run,PLAYGROUND)
    assert v(run,"stop") == 1 and v(run,"progress") == record[17]
    assert v(run,"holly_x") == 45
    shot("Cold Continue restores the brake and stop")
    walk(run,8)
    run.press("a")
    room(run,SCHOOL)
    assert v(run,"cel") == 2  # Revisit a solved school, then leave without solving again.
    run.press("a")
    room(run,PLAYGROUND)
    assert v(run,"stop") == 1
    walk(run,77)
    run.press("a")
    assert v(run,"stop") == 2
    walk(run,131)
    run.press("a")
    run.press("a")
    assert v(run,"progress") & WHEEL_OPEN
    shot("Wheel aligned")
    run.step(50)
    walk(run,77)
    shot("Wheel passage revealed")
    run.press("a")
    room(run,RIM)
    walk(run,29)
    run.press("a")
    assert v(run,"view") == RIM_VIEW
    run.press("a")
    check_text(run,0,"THE TOOTH SITS LOW")
    check_text(run,1,"TRY HIGHER GROUND")
    shot("Low overlook miss")
    run.press("b")
    walk(run,130)
    run.press("a")
    run.press("a")
    check_text(run,0,"SHOULDER OUT OF VIEW")
    check_text(run,1,"TRY THE LOWER SHELF")
    assert not v(run,"progress") & SHAFT_OPEN
    shot("High overlook miss")
    run.press("b")
    walk(run,77)
    run.press("a")
    run.press("a")
    shot("Cave silhouette match")
    run.step(50)
    shot("Ground shifting")
    run.step(30)
    assert v(run,"cel") == 3
    shot("Shaft revealed")
    walk(run,99)
    run.press("a")
    room(run,LADDER)
    run.step(36,"down")
    run.step(2)
    assert 58 <= v(run,"y") <= 68
    shot("Both girls on the ladder")
    run.step(60,"down")
    run.step(4)
    room(run,MINE)
    walk(run,122)
    shot("Wall at the end of the shaft")
    assert run.byte("mind_vblank_overrun") == 0
    run.press("a")
    finish(run,shot)
    run.restart()
    record = save_record(run)
    assert record[12] >= 5 and record[16:19] == bytes((MINE,63,2)), list(record)
    return record


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("rom",type=Path)
    parser.add_argument("--symbols",type=Path)
    parser.add_argument("--review",action="store_true",help="Use New Game in the chapter review build")
    parser.add_argument("--integrated",action="store_true",help="Use the First Run controller replay and closing film")
    parser.add_argument("--evidence",type=Path,default=Path("build/vecna-replay"))
    args=parser.parse_args()
    symbols = {name:int(address,16) for name,address in re.findall(
        r"DEF _(\w+) 0x(\w+)", (args.symbols or args.rom.with_suffix(".noi")).read_text())}
    shots={}
    def shot(label):
        shots[label]=run.g.screen.image.convert("RGB").copy()

    with TemporaryDirectory() as folder:
        if args.integrated:
            from first_run_play import controls, UPPER
            tape = bytearray(b"\xff"*8192)
            slot = bytearray(b"MX\x04\x07\x00\x09\x27\x00\x00\x04\x74\x00\x03\x00\x01")
            slot += crc_hqx(slot[1:],0xffff).to_bytes(2,"little")
            tape[0x40:0x40+len(slot)] = slot
            run=Run(folder,symbols,bytes(tape),rom=args.rom.resolve())
            assert run.cart.read_bytes()==args.rom.read_bytes()
            run.title()
            run.track_list(0)
            run.page(openingplay.LIST,3)
            run.press("a")
            for _ in range(8500):
                if run.byte("chapter_state")==12:
                    break
                inp=controls(run.word("run_x"),run.byte("run_hazard"),UPPER) if run.byte("run_state")==2 else []
                run.step(1,*inp)
                if run.byte("chapter_state")==11 and run.byte("cave_state")==2:
                    image = run.g.screen.image.convert("RGB")
                    if len(image.getcolors(256) or ()) > 8:
                        shots.setdefault("Chapter 4 capture",image.copy())
            assert run.byte("chapter_state")==12, ("no Chapter 5 handoff", run.word("run_x"))
            assert "Chapter 4 capture" in shots
            run.step(8)
        else:
            run=Run(folder,symbols,None if args.review else review_tape(),rom=args.rom.resolve())
            assert run.cart.read_bytes()==args.rom.read_bytes()
            run.title()
            if args.review:
                run.press("a")
                run.page(openingplay.NEW,0)
                run.press("a")
                run.step(8)
            else:
                resume(run)

        def finish(run,shot):
            if "tape_shot" in symbols:
                assert run.byte("tape_shot") == 1
                shot("Separate closing film started at the wall")
                run.step(235)
                assert run.byte("tape_shot") == 2
                shot("Lucas at Max's bedside")
                run.step(410)
                assert run.byte("tape_shot") == 3
                raw = symbols["holly_tiles"]
                start = (raw>>16)*0x4000+(raw&0x3fff)
                cart = args.rom.read_bytes()
                count = symbols["holly_tile_count"]
                size = 16 * cart[(count>>16)*0x4000+(count&0x3fff)]
                expected = cart[start:start+size]
                assert bytes(run.g.memory[1,0x8000:0x8000+size]) == expected, "Holly's cutscene OBJ graphics were corrupted"
                shot("Opening toward the final run")
                run.step(115)
                run.page(openingplay.END,0)
            else:
                run.page(openingplay.END,0)
                shot("Chapter 5 completion recorded")

        clear=exercise(run,shot,finish)
        run.g.stop()
    args.evidence.mkdir(parents=True,exist_ok=True)
    for i,(label,photo) in enumerate(shots.items(),1):
        photo.save(args.evidence/f"{i:02d} {label}.png")
    contact=Image.new("RGB",(4*322, ((len(shots)+3)//4)*318),"#1b1f2e")
    for i,(label,photo) in enumerate(shots.items()):
        x,y=i%4*322,i//4*318
        contact.paste(photo.resize((320,288),Image.Resampling.NEAREST),(x,y))
        ImageDraw.Draw(contact).text((x+6,y+295),label,fill="#fff0ba")
    contact.save(args.evidence/"Chapter 5.png")
    report=dict(rom_sha256=sha256(args.rom.read_bytes()).hexdigest(), shots=list(shots),
                chapter_four_played=args.integrated, final_cutscene_triggered="tape_shot" in symbols,
                final_progress=list(clear[12:19]))
    (args.evidence/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()

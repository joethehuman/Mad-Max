"""Controller probes for the clock, optical sighting and cave floor in Chapter 5."""
import numpy as np

from field_cards import dials, dialogue, guess, notice, reply, sights, stones
from palette import tilebytes


def assert_panel(run, expected):
    """Check every shade of the live window, including icons and the plate's position.

    Read the map and both VRAM banks directly. This also works at a threshold
    crossing before the emulator has scanned out a full frame in the new room.
    """
    m = run.g.memory
    assert m[0xff40] & 0x20 and m[0xff4b] == 7 and m[0xff4a] == 144 - expected.height
    patterns = bytes(m[1, 0x8d00:0x9000])
    pixels = np.asarray(expected)
    for y in range(0, expected.height, 8):
        row = 0x9c00 + (y // 8) * 32
        assert bytes(m[1, row:row+20]) == bytes([15])*20
        for i, tile in enumerate(m[0, row:row+20]):
            x = 8*i
            ofs = (tile - 208)*16
            assert ofs >= 0 and patterns[ofs:ofs+16] == tilebytes(pixels[y:y+8, x:x+8]), (x, y, tile)


def ready(run, board):
    for _ in range(240):
        if run.byte("holly_board") == board:
            run.step(5)
            return
        run.step(1)
    raise AssertionError(("puzzle did not open", board, run.byte("holly_board")))


def finish(run, board):
    for _ in range(240):
        if run.byte("holly_board") != board:
            return
        run.step(1)
    raise AssertionError(("puzzle did not close", board))


def clock(run, capture=lambda label: None):
    ready(run, 1)
    capture("clock-drawer")
    run.press("select")
    capture("clock-help")
    assert_panel(run, reply("HELP", "IN: RIGHT SPOT.", "OUT: MOVE IT."))
    run.check_prompt()
    run.step(80,"a")
    assert_panel(run, reply("HINT", "CHANGE ONE SIGN.", "COMPARE TOTALS."))
    capture("clock-hint")
    run.press("a")
    assert_panel(run, dials())

    def record():
        return run.g.screen.image.crop((32,32,152,80)).tobytes()

    def test(keys,exact,misplaced,label):
        saved=record()
        for key in keys.split():
            run.press(key)
            assert record()==saved
        run.press("a")
        assert_panel(run, guess(exact,misplaced))
        assert not run.byte("field_pending")
        capture(label)
        run.step(35)

    # One sign at a time. When all three are present, try a rotation.
    test("",0,1,"clock-first")
    test("down",0,2,"clock-key")
    test("down right down down",0,3,"clock-wrong-guess")
    # Holding or pressing A again should not evict the preceding two tries.
    saved=record()
    run.press("a")
    run.step(130)
    assert_panel(run, dials())
    assert record()==saved
    capture("clock-history")
    test("up up up right up up left left up",0,3,"clock-next-try")
    test("up up up right right down down",1,0,"clock-repeat-sign")
    for key in ("left","up","up","right","down","down","down"):
        run.press(key)
    run.press("a")
    assert_panel(run, dialogue("FOUND", "A BRASS TELESCOPE!"))
    assert run.byte("field_pending")
    capture("clock-telescope")
    run.step(10);run.step(90,"a")
    assert_panel(run, reply("HOLLY", "TRY THE RIDGE BY", "THE OLD PINE."))
    assert run.byte("field_pending")
    assert run.byte("holly_board")==1 and not run.byte("journey_ready")
    capture("holly-ridge-clue")
    run.press("a");finish(run, 1)


def scope(run, aligned=True, capture=lambda label: None):
    ready(run, 2)
    if not aligned:
        assert_panel(run, notice("BRANCHES BLOCK IT."))
        capture("telescope-branches")
        assert not run.byte("field_pending")
        finish(run, 2)
        return
    # A single finish on all three rings. Partial settings must not reveal the answer.
    def sight(zoom=1, locked=False):
        assert_panel(run, sights(zoom, locked))
        oam = run.g.memory[0xFE00:0xFEA0]
        palettes = {oam[i+3] & 7 for i in range(0, len(oam), 4)
                    if 0 < oam[i] < 136 and 0 < oam[i+1] < 168}
        assert palettes == {int(locked)}, palettes

    sight()
    run.press("select")
    assert_panel(run, sights(1, False))
    assert not run.byte("field_pending")
    for _ in range(4):
        run.press("right")
    sight()
    capture("telescope-1x")
    run.press("up")
    assert_panel(run, sights(2, False))
    run.step(36)
    assert run.byte("holly_board") == 2  # Right zoom, wrong cap orientation.
    sight(2)
    capture("telescope-cap")
    run.press("up")
    assert_panel(run, sights(3, False))
    run.press("a")
    run.step(36)
    assert run.byte("holly_board") == 2  # Right cap, wrong zoom.
    sight(3)
    # Land on the correct zoom, then rotate all the way around to the right
    # angle again. The last A stays down through the confirmation.
    run.press("a"); run.press("down")
    run.press("a"); run.press("a")
    run.step(12, "a")
    sight(2, True)
    capture("telescope-focus")
    view=run.g.screen.image.crop((0,0,160,120)).tobytes()
    for elapsed in range(12,60):
        if run.byte("field_pending"):break
        run.step(1,"a")
    assert 44<=elapsed<=52,elapsed
    run.step(90,"a")
    assert_panel(run, dialogue("READY", "ALL THREE IN FOCUS!"))
    assert run.g.screen.image.crop((0,0,160,120)).tobytes()==view
    capture("telescope-matched")
    run.step(10)
    run.step(90,"a")
    assert_panel(run, reply("HOLLY", "A CAVE BELOW", "THE WHITE LEDGE!"))
    capture("telescope-holly")
    run.step(8)
    for _ in range(100):
        run.step(1,"a")
        if run.g.memory[0xff42]==244:break
    else:raise AssertionError("missing cave close-up")
    run.step(30,"a")
    capture("telescope-cave")
    run.step(110,"a")
    assert run.byte("holly_board")==2
    finish(run,2)


def rocks(run, capture=lambda label: None):
    ready(run, 3)
    capture("cave-board")
    assert_panel(run, stones("UNCOVER THE SHAFT"))
    assert not run.byte("field_pending")
    key_for = {"L":"left", "R":"right", "U":"up", "D":"down"}

    def follow(steps):
        for key in steps:
            run.press(key_for[key])

    def board():
        return run.g.screen.image.crop((0, 0, 160, 120)).tobytes()

    start = board()
    run.press("b")
    assert_panel(run, stones("NOTHING TO UNDO"))
    # Try the rock at the left wall, walk away and undo the push.
    follow("LLDDR")
    run.press("b")
    assert_panel(run, stones("PUSH UNDONE"))
    assert board() != start
    capture("cave-undo")
    run.press("select")
    assert_panel(run, stones("HOLD SELECT TO RESET"))
    assert board() != start
    run.step(42,"select")
    run.step(6)
    assert board() == start
    assert_panel(run, stones("STARTING OVER"))
    capture("cave-reset")
    # Go round the left stone instead. Run two rocks together at the bend.
    follow("LDDLDRR")
    blocked = board()
    run.press("right")
    assert_panel(run, stones("ROCK IN THE WAY"))
    assert board() == blocked
    assert not run.byte("field_pending")
    capture("cave-blocked")
    follow("DRURRRUUL")
    assert_panel(run, notice("SHAFT OPEN"))
    run.step(18)
    capture("cave-uncovered")
    assert not run.byte("field_pending")
    finish(run, 3)

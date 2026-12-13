"""Controller probes for the clock, optical sighting and cave floor in Chapter 5."""
GLYPHS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/-:.'!+>#*?"


def caption(run, row):
    tiles = run.g.memory[0, 0x9C00 + row*32:0x9C00 + row*32 + 20]
    return "".join(GLYPHS[t - 208] if 208 <= t < 208+len(GLYPHS) else "?" for t in tiles).rstrip()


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
    raise AssertionError(("puzzle did not close", board, caption(run, 2)))


def clock(run, capture=lambda label: None):
    ready(run, 1)
    capture("clock-drawer")
    run.press("select")
    capture("clock-help")
    assert caption(run, 1) == "ROW 1 HAS ALL THREE"
    assert caption(run, 2) == "IN THE WRONG SPOTS."
    run.check_prompt();run.press("a")
    assert caption(run, 2).endswith("BACK")
    run.press("a")  # One / one / one, only the middle copy counts.
    assert caption(run, 1) == "1 IN PLACE" and caption(run, 2) == "0 OUT OF PLACE"
    assert not run.byte("field_pending")
    for key in ("up", "right", "up", "up"):  # Spider / clock face / one.
        run.press(key)
    run.press("a")
    assert caption(run, 1) == "0 IN PLACE" and caption(run, 2) == "3 OUT OF PLACE"
    capture("clock-wrong-guess")
    run.step(130)
    assert caption(run, 2).endswith("BACK")
    def last_try():
        return [run.g.memory[0, 0x9800 + row*32:0x9814 + row*32] for row in (8,9)]
    recorded = last_try()
    for key in ("down", "down", "left", "up", "right", "right", "up"):
        run.press(key)
        assert last_try() == recorded
    capture("clock-next-try")
    run.press("a")
    assert caption(run, 1)=="A BRASS TELESCOPE!" and run.byte("field_pending")
    capture("clock-telescope")
    run.step(10);run.step(90,"a")
    assert caption(run, 2)=="THE OLD PINE." and run.byte("field_pending")
    assert run.byte("holly_board")==1 and not run.byte("journey_ready")
    capture("holly-ridge-clue")
    run.press("a");finish(run, 1)


def scope(run, aligned=True, capture=lambda label: None):
    ready(run, 2)
    if not aligned:
        assert "BRANCHES" in caption(run, 1)
        capture("telescope-branches")
        assert not run.byte("field_pending")
        finish(run, 2)
        return
    # A single finish on all three rings. Partial settings must not reveal the answer.
    def sight(locked=False):
        label = "IN FOCUS" if locked else "LINE UP SIGHTS"
        assert caption(run, 0).endswith(label)
        oam = run.g.memory[0xFE00:0xFEA0]
        palettes = {oam[i+3] & 7 for i in range(0, len(oam), 4)
                    if 0 < oam[i] < 136 and 0 < oam[i+1] < 168}
        assert palettes == {int(locked)}, palettes

    sight()
    run.press("select")
    assert caption(run, 2).endswith("LOWER") and not run.byte("field_pending")
    for _ in range(4):
        run.press("right")
    sight()
    capture("telescope-1x")
    run.press("up")
    assert caption(run, 1).endswith("2X"), caption(run, 1)
    run.step(36)
    assert run.byte("holly_board") == 2  # Right zoom, wrong cap orientation.
    sight()
    capture("telescope-cap")
    run.press("up")
    assert caption(run, 1).endswith("3X"), caption(run, 1)
    run.press("a")
    run.step(36)
    assert run.byte("holly_board") == 2  # Right cap, wrong zoom.
    sight()
    # Land on the correct zoom, then rotate all the way around to the right
    # angle again. The last A stays down through the confirmation.
    run.press("a"); run.press("down")
    run.press("a"); run.press("a")
    run.step(12, "a")
    sight(True)
    capture("telescope-focus")
    run.step(42, "a")
    assert run.byte("field_pending")
    assert "WHITE LEDGE" in caption(run, 2), caption(run, 2)
    capture("telescope-matched")
    run.step(38)
    run.press("a");run.step(30);capture("telescope-cave")
    finish(run, 2)


def rocks(run, capture=lambda label: None):
    ready(run, 3)
    capture("cave-board")
    assert caption(run, 1)=="UNCOVER THE SHAFT" and not run.byte("field_pending")
    key_for = {"L":"left", "R":"right", "U":"up", "D":"down"}

    def follow(steps):
        for key in steps:
            run.press(key_for[key])

    def board():
        return run.g.screen.image.crop((0, 0, 160, 120)).tobytes()

    start = board()
    run.press("b")
    assert caption(run, 1) == "NOTHING TO UNDO"
    # Try the rock at the left wall, walk away and undo the push.
    follow("LLDDR")
    run.press("b")
    assert caption(run, 1) == "PUSH UNDONE"
    assert board() != start
    capture("cave-undo")
    run.press("select")
    assert caption(run, 1).endswith("TO RESET") and board() != start
    run.step(42,"select")
    run.step(6)
    assert board() == start and caption(run, 1) == "STARTING OVER"
    capture("cave-reset")
    # Go round the left stone instead. Run two rocks together at the bend.
    follow("LDDLDRR")
    blocked = board()
    run.press("right")
    assert caption(run, 1) == "ROCK IN THE WAY" and board() == blocked
    assert not run.byte("field_pending")
    capture("cave-blocked")
    follow("DRURRRUUL")
    assert caption(run, 1) == "SHAFT OPEN", caption(run, 1)
    run.step(18)
    capture("cave-uncovered")
    assert not run.byte("field_pending")
    finish(run, 3)

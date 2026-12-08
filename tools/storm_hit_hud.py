"""Emit bank-111 window writes within the fixed storm-rendering budget.

Part of the first_run.c renderer, not game logic. Source positions come from the
authored courses. The masks are for *recoverable* active stumbles only; when
the game presents a route, collapse, pause, defeat, etc., the writer is idle.
"""
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "art"))
import first_run
import final_run

GLYPHS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/-:.'!+>#*?"
ROWS = ("FOLLOW THE MUSIC >", "DEBRIS HIT: A JUMP", "SWEEP HIT: DOWN DUCK",
        "DOWN  DUCK THE SWEEP", "WATCH THE SHADOW")
assert all(len(row) <= 20 for row in ROWS)


def padding(ticks, name):
    """SM83 T-cycles. DEC C / JR NZ is 16 T except the last (12 T)."""
    assert ticks >= 0 and ticks % 4 == 0
    n = (ticks - 4) // 16
    if n < 2:
        return ["nop"] * (ticks // 4)
    return [f"ld c,#{n}", f"{name}:", "dec c", f"jr nz,{name}"] + ["nop"] * ((ticks - 4 - 16*n) // 4)


def literal_run(seq, regs):
    result, ticks, previous = [], 0, None
    for tile in seq:
        if tile != previous:
            register = regs.get(tile)
            result.append(f"ld a,{register or '#'+str(tile)}")
            ticks += 4 if register else 8
        result.append("ld (hl+),a")
        ticks += 8
        previous = tile
    return result, ticks


def write_routines():
    # src/storm_hit_hud.h has spent these T-cycles by the indexed dispatch.
    dispatch = 288 + 12 + sum((4, 8, 4, 8, 8, 4, 4))
    target = 1460  # the shorter early-fork return budget; Track 06 pays its extra 548 separately
    end = ["ld bc,#0", "ret"]
    code = []
    for index, row in enumerate(ROWS):
        tiles = [208 + GLYPHS.index(c) for c in row.ljust(20)]
        regs = dict(zip((t for t, _ in Counter(tiles).most_common(3)), "bcd"))
        code += [f"; {row}", f"row{index}$:", "ld hl,#0x9c00"]
        code += [f"ld {reg},#{tile}" for tile, reg in regs.items()]
        clock, waiting = dispatch + 12 + 8*len(regs), []
        sink = ["ld a,#31" if index in (1,2) else "ld a,#0", "ld HUD_SINK,a"]
        clock += 24
        code += sink

        # If entry happens during an already-open HBlank, do not assume that
        # all of it remains: check before each short burst. Eight tiles always
        # fit across the next mode-2 window. A fresh HBlank can take the rest.
        for start, count in ((0, 8), (8, 8), (16, 4)):
            wait = f"wait_{index}_{start}$"
            code += ["ldh a,(_STAT_REG)", "and #2", f"jp nz,{wait}"]
            waiting.append((start, clock+36, wait))
            part, ticks = literal_run(tiles[start:start+count], regs)
            code.extend(part)
            clock += 32 + ticks
        code += padding(target-clock-28, f"fast_{index}$") + end

        for start, clock, wait in waiting:
            poll, delay = f"w_{index}_{start}$", f"wd_{index}_{start}$"
            glyph_code, glyph_ticks = literal_run(tiles[start:], regs)
            assert glyph_ticks <= 292  # <=146 PPU dots for the whole remaining row
            # Each closed polling pass and each remaining delay iteration cost
            # 36 T. Subtract actual VRAM wait from the same fixed time budget.
            fixed = clock + 8 + 32 + glyph_ticks + 28
            n, slack = divmod(target-fixed, 36)
            code += [f"{wait}:", f"ld e,#{n}", f"{poll}:", "dec e",
                     "ldh a,(_STAT_REG)", "and #2", f"jr nz,{poll}"]
            # Signed end condition saturates if a future, denser scene exhausts
            # the wait allowance: never turn a late scanline into 256 waits.
            code += glyph_code + ["nop", f"{delay}:", "dec e", "bit 7,e"] + ["nop"]*3
            code += [f"jr z,{delay}"] + padding(slack, f"slack_{index}_{start}$") + end
    return code


def data(values):
    return [".db " + ", ".join(map(str, values[n:n+16])) for n in range(0, len(values), 16)]


def course_zones():
    zones = [0]*256
    for base, hazards, fork in ((0, first_run.HAZARDS, first_run.FORK_START),
                                (128, sorted(final_run.HAZARDS), final_run.FORKS[0][0])):
        assert 1023 + 55 < fork, "Re-evaluate the early null-fork scan window"
        seen = set()
        for x, width, kind, lane in hazards:
            if kind not in ("SWEEP", "DEBRIS"):
                continue
            marker = 1 if kind == "DEBRIS" else 2
            # Covers the last legal point of contact and the short recovery.
            # In 36 simulation ticks the runner cannot advance 48 world pixels.
            band = range(x//128, (x+width+48)//128 + 1)
            if kind not in seen:
                assert lane == 0 and x+width+48 < 1024
                for j in band:
                    assert not zones[base+j]
                    zones[base+j] = marker
                seen.add(kind)
            else:
                assert all(not zones[base+j] for j in band if j<8), "A later contact shares a teaching band"
        assert seen == {"SWEEP", "DEBRIS"}
    return zones


def write_tables():
    # 0 = no feedback, 0x10 = active, 0x20 = reprint the base row on expiry.
    timers = [0]*36 + [32]*5 + [16]*32 + [0]*183
    cues = [12]*32
    cues[0], cues[2], cues[3] = 0, 4, 8  # KEEP_MOVING, DUCK, SHADOW
    actions = [255]*64
    for phase in (16,32):
        for tip, restore in ((0,0), (4,3), (8,4)):
            for zone in (1,2):
                actions[phase|tip|zone] = zone if phase==16 else restore
    return ([".bndry 256", "_hud_zones::"] + data(course_zones()) +
            ["_hud_times::"] + data(timers) + ["_hud_cues::"] +
            data(cues+[0]*32+actions) +
            [".dw " + ", ".join(f"row{i}$" for i in range(len(ROWS)))])


if __name__ == "__main__":
    out = ROOT / "build/gen/storm_hud_rows.inc"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join("        "+s for s in write_routines()+write_tables()) + "\n")

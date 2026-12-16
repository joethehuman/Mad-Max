"""Check Start, Back and carried inputs at each Track List replay entrance."""

import argparse
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import numpy as np

from course_puzzles import old_tape
from openingplay import LIST, Run


def select(run, track):
    run.page(LIST, 5)
    for _ in range(6 - track):
        run.press('up')
    # Keep A down through any lead-in film. It must not start the level.
    for _ in range(1200):
        run.step(1, 'a')
        if run.byte('intro_active') == track:
            break
    run.step(30, 'a')
    assert run.byte('intro_active') == track, ('carried A', track)
    view = run.g.screen.ndarray.copy()
    # The road uses its daylight colors. The other entrances must match
    # the tape's gold on both the map and the instruction window.
    gold = (232, 184, 80) if track == 1 else (240, 176, 96)
    for label, glyphs in (('track', view[16:23, 13:42, :3]),
                          ('number', view[16:23, 47:58, :3]),
                          ('slashes', view[16:23, 60:70, :3]),
                          ('play', view[121:128, 121:150, :3])):
        ink = glyphs[np.any(glyphs != view[15, 14, :3], axis=2)]
        assert len(ink) and np.all(ink == gold), ('intro accent', track, label)
    run.step(30, 'a', 'right')
    assert np.array_equal(view, run.g.screen.ndarray), ('moving entrance', track)
    run.step(3)


def check(rom):
    symbols = {key: int(addr, 16) for key, addr in re.findall(
        r'^DEF _(\w+) 0x(\w+)', rom.with_suffix('.noi').read_text(), re.M)}
    for track in range(1, 7):
        with TemporaryDirectory() as temp:
            run = Run(temp, symbols, old_tape(6), rom=rom)
            try:
                run.title()
                before = run.journal(0)
                run.track_list(0)
                select(run, track)
                run.press('b')
                run.step(40)
                run.page(LIST, 5)
                run.restart()
                assert run.journal(0) == before, ('replay changed checkpoint', track)
                run.track_list(0)
                select(run, track)
                run.step(18, 'start')
                assert not run.byte('intro_active') and not run.byte('mind_vblank_overrun')
                assert run.byte('campaign_track') == track and run.byte('chapter_state')
                assert not run.g.memory[0xff40] & 0x20 or track in (3, 5)
                print(f'{track} held A, Back, cold replay and Start passed')
            finally:
                run.g.stop(save=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    check(parser.parse_args().rom)

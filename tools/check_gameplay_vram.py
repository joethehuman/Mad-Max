"""Verify room and runner backdrops against VRAM and BG palette RAM during play.

Usage: check_gameplay_vram.py ROM OUT [--detours]. OUT receives native captures.
The detour route visits every maze location. The campaign route checks the seven
walking panoramas, their state variants, and the skies during both storm courses.
"""

from pathlib import Path
import sys, re, tempfile
import numpy as np
from PIL import Image

w = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(w / "tools"), str(w / "art")]
from export_ase import frames
from maze_play import maze
from openingplay import Run
from course_puzzles import resume, old_tape
from pack_journey import SOURCES
import maze_map
import maze_rooms
from full_course_campaign import campaign
from storm_courses import boundaries
from check_gameplay_art import open_rom, storm_reference, maze_backdrop


def colors(im):
    a = np.asarray(im.convert("RGB"), dtype=np.uint16) >> 3
    return a[:, :, 0] + (a[:, :, 1] << 5) + (a[:, :, 2] << 10)


def bg(g, width, height=128):
    rows = height // 8
    m = g.memory
    v = [np.array(m[b, 0x8000:0x9800], dtype=np.uint8) for b in (0, 1)]
    ids, attrs = [
        np.array(m[b, 0x9800:0x9800 + 32*rows], dtype=np.uint8).reshape(rows, 32)[:, : width // 8].ravel()
        for b in (0, 1)
    ]
    slots = ids.astype(np.int16)
    slots[slots >= 128] -= 256
    slots += 256
    patterns = np.stack(v).reshape(2, 384, 8, 2)[(attrs & 8) >> 3, slots]
    bits = np.unpackbits(patterns[:, :, :, None], axis=3)
    indices = bits[:, :, 0] + 2 * bits[:, :, 1]
    h = attrs & 32 != 0
    v = attrs & 64 != 0
    indices[h] = indices[h, :, ::-1]
    indices[v] = indices[v, ::-1, :]
    reg = m[0xFF68]
    hw = []
    for k in range(64):
        m[0xFF68] = k
        hw.append(m[0xFF69])
    m[0xFF68] = reg
    pal = np.frombuffer(bytes(hw), "<u2").reshape(8, 4)
    return (
        pal[(attrs & 7)[:, None, None], indices]
        .reshape(rows, width // 8, 8, 8)
        .transpose(0, 2, 1, 3)
        .reshape(height, width)
    )


class Checked(Run):
    def __init__(self, *args, **kw):
        self.prior = None
        self.since = 0
        self.seen = set()
        self.maze_cels = {}
        self.journey_cels = {}
        for n, (im, _), (overlay, _) in zip(
            maze_rooms.ROOM_IDS, frames(maze_rooms.MASTER), frames(maze_rooms.USED), strict=True
        ):
            used = Image.alpha_composite(im, overlay)
            regions = [
                (hinge, np.s_[8*y:8*y1, 8*x:8*x1])
                for hinge, x, y, x1, y1 in maze_rooms.patches(n, im, used)
            ]
            self.maze_cels[n] = maze_backdrop(n, im), maze_backdrop(n, used), regions
        for n in (maze_map.WEST, maze_map.EAST, maze_map.RAFTERS):
            self.maze_cels[n] = self.maze_cels[maze_map.FOYER]
        for n, name in enumerate(SOURCES):
            self.journey_cels[n] = [
                colors(im)[:128] for im, _ in frames(w / "art/vecna" / (name + ".aseprite"))
            ]
        self.weather = {}
        self.runner_samples = 0
        self.matched_journey = set()
        self.tape_handoff = False
        for final in (False, True):
            sky, _ = storm_reference(final)
            self.weather[6 if final else 4] = sky, boundaries(final)[:-1]
        super().__init__(*args, **kw)

    def maze_view(self, room):
        # Match the doors in the loaded plate. The two drops from the
        # rafters keep the existing plate until the next room upload.
        if self.prior and self.prior[:2] == (2, maze_map.RAFTERS) and room in (
            maze_map.WEST, maze_map.EAST
        ):
            return self.maze_image, self.open_hinges
        closed, used, regions = self.maze_cels[room]
        image = closed.copy()
        hinges = []
        for hinge, region in regions:
            if self.variable_byte(self.symbols["maze_ajar"] + hinge):
                image[region] = used[region]
                hinges.append(hinge)
        return image, tuple(hinges)

    def restart(self):
        print("live runner pixels compared", self.runner_samples, flush=True)
        if self.runner_samples:
            expected = {(i, v) for i, views in self.journey_cels.items() for v in range(len(views))}
            # The illustrated Tape film takes over after the descent. The
            # eighth panorama is the unplayed fallback beneath this film.
            if self.tape_handoff:
                expected = {item for item in expected if item[0] != 7}
            assert expected == self.matched_journey, expected - self.matched_journey
            print("Shaft to illustrated tape", self.tape_handoff, flush=True)
        return super().restart()

    def step(self, n, *keys):
        super().step(n, *keys)
        if self.byte("story_active") == 5 and self.byte("vecna_room") == 7:
            self.tape_handoff = True
        if self.byte("story_active") or self.byte("intro_active") or not self.g.memory[0xFF40] & 128:
            return
        t = self.byte("campaign_track")
        if (
            t in (4, 6)
            and self.byte("run_state") == 2
            and self.g.frame_count % 31 == 0
            and self.word("run_gap") >= 400
        ):
            sky, starts = self.weather[t]
            cam = self.word("view_x")
            sx = self.g.memory[0xFF43]
            cam += (sx - cam + 128) % 256 - 128
            mat = bg(self.g, 256)
            if cam < 0 or cam > 16000:
                return
            for column in range(cam // 8 + 8, cam // 8 + 19):
                x = column * 8
                s = max(i for i, v in enumerate(starts) if column >= v)
                ix = x % 256
                model = sky[:, x : x + 8]
                observed = mat[:80, ix : ix + 8]
                if not np.array_equal(model, observed):
                    if self.word("run_x") < 44:
                        return
                    raise AssertionError(
                        ("runner VRAM", t, cam, column, s, int(np.sum(model != observed)))
                    )
            self.runner_samples += 11 * 80 * 8
            file = out / f"{t}-sector-{s}.png"
            if not file.exists():
                self.g.screen.image.save(file)
                print("runner native skyline", t, s, self.runner_samples, flush=True)
            return
        if t == 2 and self.byte("chapter_state") == 9:
            r = self.byte("mind_room")
            if r not in self.maze_cels:
                return
            if self.prior is None or self.prior[:2] != (t, r):
                self.maze_image, self.open_hinges = self.maze_view(r)
            imgs = [self.maze_image]
            key = (t, r, self.open_hinges)
        elif t == 5 and self.byte("journey_ready") and not self.byte("holly_board"):
            r = self.byte("vecna_room")
            if r not in self.journey_cels:
                return
            imgs = self.journey_cels[r]
            key = (t, r, self.byte("vecna_progress"), self.byte("vecna_x") // 7 if r == 4 else 0)
        else:
            return
        if key != self.prior:
            self.prior = key
            self.since = self.g.frame_count
            return
        if key in self.seen or self.g.frame_count - self.since < 5:
            return
        height, width = imgs[0].shape
        got = bg(self.g, width, height)
        errors = [np.count_nonzero(got != im) for im in imgs]
        if min(errors):
            # During room loads the camera and palette may still be handing off.
            if self.g.frame_count - self.since < 30:
                return
            raise AssertionError((key, errors, self.g.frame_count))
        self.seen.add(key)
        index = errors.index(0)
        file = out / f"{t}-{r:02}-{index:02}.png"
        if t == 5:
            self.matched_journey.add((r, index))
        if not file.exists():
            self.g.screen.image.save(file)
            print("exact live backdrop", t, r, index, got.size, flush=True)


if __name__ == "__main__":
    rom = Path(sys.argv[1]).resolve()
    open_rom(rom)
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if sys.argv[3:] == ["--detours"]:
        syms = {
            k: int(v, 16)
            for k, v in re.findall(
                r"^DEF _(\w+) 0x(\w+)", rom.with_suffix(".noi").read_text(), re.M
            )
        }
        with tempfile.TemporaryDirectory() as folder:
            r = Checked(folder, syms, old_tape(1), rom=rom)
            try:
                r.title()
                resume(r)
                maze(r, detours=True)
                assert {key[1] for key in r.seen if key[0] == 2} == set(r.maze_cels)

            finally:
                r.g.stop(save=False)
    else:
        campaign(rom, out / "campaign", Checked)

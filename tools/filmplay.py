"""Check every illustrated film refresh against its encoded RGB555 reference."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from openingplay import Run


FILMS = [f"chapter-{number:02}" for number in range(1, 7)] + ["school-arrival"]
CAMPAIGN_ORDER = [1, 2, 7, 3, 4, 5, 6]


def native_digest(rgb):
    # Cores use different expansions of the same 5-bit channels to 8-bit RGB.
    return sha256((rgb & 248).tobytes()).digest()


class FilmCheckRun(Run):
    def __init__(self, *args, rom, **kwargs):
        super().__init__(*args, rom=rom, sound=True, **kwargs)
        self.reference = Path(rom).parent / "films"
        self.fields = {}
        self.scene = 0
        self.tail = 0

    def step(self, count, *buttons):
        for _ in range(count):
            super().step(1, *buttons)
            active = self.byte("story_active")
            if active:
                self.scene = active
                # The LCD can finish a field after the CPU returns to the caller.
                self.tail = 3
            elif self.tail:
                self.tail -= 1
            else:
                self.scene = 0
            if self.scene:
                self.fields.setdefault(self.scene, []).append(native_digest(self.g.screen.ndarray[:, :, :3]))

    def verify_films(self, out):
        assert list(self.fields) == CAMPAIGN_ORDER, list(self.fields)
        results = {}
        for scene, actual in self.fields.items():
            name = FILMS[scene - 1]
            with np.load(self.reference / f"{name}-reference.npz") as reference:
                frames, ticks, captions = reference["frames"], reference["ticks"], reference["captions"]
                runs = []
                for frame, count, caption in zip(frames, ticks, captions, strict=True):
                    key = native_digest(frame)
                    if runs and runs[-1][0] == key:
                        previous = runs.pop()
                        runs.append((key, previous[1] + int(count), previous[2] or caption == 2))
                    else:
                        runs.append((key, int(count), caption == 2))

            def check_timeline(start):
                pos = start
                for key, count, waits_for_a in runs:
                    if actual[pos:pos + count] != [key] * count:
                        return False
                    pos += count
                    if waits_for_a:
                        while pos < len(actual) and actual[pos] == key:
                            pos += 1
                return True

            starts = (i for i, key in enumerate(actual) if key == runs[0][0])
            if not any(check_timeline(i) for i in starts):
                raise AssertionError(f"{name}: unexpected native LCD field or hold")
            results[name] = {"encoded_cels": len(frames), "verified_fields": int(sum(map(int, ticks)))}
        (out / "films.json").write_text(json.dumps(results, indent=2) + "\n")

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
                frames, ticks = reference["frames"], reference["ticks"]
                expected = []
                for frame, count in zip(frames, ticks, strict=True):
                    expected.extend([native_digest(frame)] * int(count))
            # Initialization and teardown are outside the timeline. Every field
            # from the first complete drawing to the final hold must be consecutive.
            starts = (i for i in range(len(actual) - len(expected) + 1) if actual[i] == expected[0])
            if not any(actual[i:i + len(expected)] == expected for i in starts):
                raise AssertionError(f"{name} did not present all {len(expected)} consecutive reference fields")
            results[name] = {"encoded_cels": len(frames), "verified_fields": len(expected)}
        (out / "films.json").write_text(json.dumps(results, indent=2) + "\n")

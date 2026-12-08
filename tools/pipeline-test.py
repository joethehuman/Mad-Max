"""Reproduce subtle pipeline failures without mutating an accepted build."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from palette import classify
from review_evidence import exact_credits


class PipelineTest(unittest.TestCase):
    def test_palette_source_ids_do_not_wrap(self):
        # The final 2bpp palette still has four inks; the source IDs must not
        # alias before the fitter can choose which inks to preserve.
        source = Image.new('RGB', (8, 40))
        for n in range(257):
            source.putpixel((n % 8, n // 8), (n // 256, n % 256, 255 if n == 256 else 0))
        seen = []
        bincount = np.bincount
        def record(values, *args, **kwargs):
            seen.append(int(values.max()))
            return bincount(values, *args, **kwargs)
        with patch('palette.np.bincount', side_effect=record):
            tiles, _ = classify([source])
        self.assertEqual(max(seen), 256)
        self.assertEqual(len(tiles), 5)

    def test_validate_same_build_credit_art(self):
        with tempfile.TemporaryDirectory(prefix='mad-max-evidence-') as directory:
            root = Path(directory)
            build = root/'build'
            build.mkdir()
            rom = root/'review.gbc'
            symbols = root/'review.noi'
            rom.write_bytes(b'fixture ROM')
            symbols.write_bytes(b'fixture symbols')
            (build/'Mad Max.gbc').write_bytes(rom.read_bytes())
            (build/'Mad Max.noi').write_bytes(symbols.read_bytes())
            plate = build/'reunion-lcd.npz'
            with self.assertRaisesRegex(SystemExit, 'reunion-lcd[.]npz'):
                exact_credits(build, rom, symbols)
            np.savez(plate, frames=np.zeros((2,144,160,3),dtype=np.uint8))
            with self.assertRaisesRegex(SystemExit, 'native RGB555'):
                exact_credits(build, rom, symbols)
            frames = np.zeros((4,144,160,3),dtype=np.uint8)
            frames[-1,:,40:100,0] = 248
            np.savez(plate, frames=frames)
            proof = exact_credits(build, rom, symbols)
            self.assertEqual(proof.frames, {frame.tobytes() for frame in frames[-2:]})
            symbols.write_bytes(b'different symbols')
            with self.assertRaisesRegex(SystemExit, 'differs from.*symbols'):
                exact_credits(build, rom, symbols)
            rom.write_bytes(b'different ROM')
            with self.assertRaisesRegex(SystemExit, 'differs from.*evidence tree ROM'):
                exact_credits(build, rom, symbols)


if __name__ == '__main__':
    unittest.main()

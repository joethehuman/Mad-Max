"""Check the build evidence paired with the exact ROM used by acceptance."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class CreditReference:
    path: Path
    sha256: str
    frames: frozenset[bytes]


def exact_credits(build, rom, symbols):
    """Require paired build output, then supply exact native LCD credit frames."""
    paired = build/'Mad Max.gbc'
    paired_symbols = paired.with_suffix('.noi')
    path = build/'reunion-lcd.npz'
    try:
        if rom.read_bytes() != paired.read_bytes():
            raise ValueError(f"{rom} differs from the generated evidence tree ROM at {paired}")
        if symbols.read_bytes() != paired_symbols.read_bytes():
            raise ValueError(f"{symbols} differs from that build's symbols at {paired_symbols}")
        data = path.read_bytes()
        with np.load(BytesIO(data), allow_pickle=False) as archive:
            frames = archive['frames']
        if (frames.dtype != np.uint8 or frames.ndim != 4
                or frames.shape[1:] != (144,160,3) or len(frames) < 3):
            raise ValueError(f"{path} lacks native RGB555 LCD credit frames")
        credits = frozenset(frame.tobytes() for frame in frames[-2:])
        if len(credits) != 2:
            raise ValueError(f"{path} must contain two distinct credit cards")
        return CreditReference(path, sha256(data).hexdigest(), credits)
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(
            f"Full campaign acceptance needs the matching build ROM, linker symbols and LCD references: {error}"
        ) from error

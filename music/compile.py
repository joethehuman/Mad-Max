"""Build the gameplay score or check the notes and cue table in a packed ROM."""
import argparse
from pathlib import Path
import re
import struct

from tracker import write_score
import ride
import mind
import school
import journey
import puzzles

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {m.__name__: m.songs for m in (ride, mind, school, journey, puzzles)}


def check(rom):
    data = rom.read_bytes()
    symbols = {key: int(value, 16) for key, value in re.findall(
        r"^DEF _(\w+) 0x([\da-fA-F]+)$", rom.with_suffix(".noi").read_text(), re.M)}
    index = bytearray()
    rows = 0
    for group, songs in GROUPS.items():
        bank = symbols[f"__bank_{group}_score"]
        for song in songs:
            address = symbols["notes_" + song.name]
            start = address & 0xffff
            raw = b"".join(struct.pack("<HHHBB", *row) for row in song.rows())
            if address >> 16 != bank or not 0x4000 <= start <= 0x8000 - len(raw):
                raise ValueError(f"{song.name} crosses a bank boundary")
            pos = (bank - 1) * 0x4000 + start
            if data[pos:pos + len(raw)] != raw:
                raise ValueError(f"{song.name} differs from the written score")
            index.extend(struct.pack("<H6B", start, bank, song.meter, len(song.bars),
                                     song.loop, *song.speed))
            rows += len(raw) // 8
    bank = symbols["music_tick"] >> 16
    # SDCC can place a constant table beside a fixed-bank helper or
    # in the sequencer bank. Both are mapped while selecting a cue.
    if index not in data[:0x4000] and index not in data[bank * 0x4000:(bank + 1) * 0x4000]:
        raise ValueError("The linked cue addresses, tempos or loop points have changed")
    print(f"Verified {rows} music rows and {len(index) // 8} cue entries in the packed ROM.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, metavar="CARTRIDGE")
    args = parser.parse_args()
    if args.check:
        check(args.check)
    else:
        gen = ROOT / "build/gen"
        gen.mkdir(parents=True, exist_ok=True)
        write_score(GROUPS, gen)

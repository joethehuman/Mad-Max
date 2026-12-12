"""Verify the actual linked Max descriptors, bank addresses and pixel payloads."""
import re
import struct
import sys
from pathlib import Path

rom = Path(sys.argv[1])
data = rom.read_bytes()
gen = rom.parent / "gen"
symbols = {key: int(value, 16) for key, value in re.findall(
    r"^DEF _(\w+) 0x([\da-fA-F]+)$", rom.with_suffix(".noi").read_text(), re.M)}

# The two chases now use the same fixed-bank renderer as every other chapter.
# A second, address-dependent assembly entry would invalidate this contract.
assert symbols["draw_max"] < 0x4000
assert not any(key.startswith(("storm_bank_", "storm_draw_max", "storm_masks"))
               for key in symbols), "legacy sprite mirrors linked"
entries = re.findall(r"\{(\d+),(\d+),(\d+),(\d+),(j?p\d+),(j?t\d+)\}",
                     (gen / "sheet.c").read_text())
assert len(entries) >= 50
arrays = {}
for source in gen.glob("pose[0-9].c"):
    for name, body in re.findall(r"\b(j?[pt]\d+)\[\]\s*=\s*\{([^}]+)\}", source.read_text()):
        arrays[name] = bytes(int(n) & 255 for n in body.split(","))
assert len(arrays) == len(entries) * 2

for index, (bank, count, ax, ay, parts, tiles) in enumerate(entries):
    bank, count, ax, ay = map(int, (bank, count, ax, ay))
    header = symbols["poses"] + 8 * index
    assert header + 8 <= 0x4000
    if index < 50:
        assert (parts, tiles) == (f"p{index}", f"t{index}")
        assert symbols[tiles] % 16 == 0, f"Unaligned DMA source for pose {index}"
    assert 0 < count <= 32
    assert len(arrays[parts]) == count * 3 and len(arrays[tiles]) == count * 16
    descriptor = struct.unpack_from("<BBBBHH", data, header)
    assert descriptor == (bank, count, ax, ay, symbols[parts] & 0xffff, symbols[tiles] & 0xffff)
    for name in (parts, tiles):
        symbol = symbols[name]
        address = symbol & 0xffff
        assert symbol >> 16 == bank and 0x4000 <= address <= 0x8000 - len(arrays[name]), name
        offset = (bank - 1) * 0x4000 + address
        assert data[offset:offset + len(arrays[name])] == arrays[name], name
print(f"Verified {len(entries)} linked Max poses, including alternate chapter layouts.")

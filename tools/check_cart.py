#!/usr/bin/env python3
"""Reject GBDK builds which nominally linked but overflow/alias a ROM section."""
import hashlib
import re
import sys
import struct
from pathlib import Path

rom_path = Path(sys.argv[1])
rom = rom_path.read_bytes()
symbols = {name: int(value, 16) for name, value in re.findall(
    r"^DEF (\S+) 0x([\da-fA-F]+)$", rom_path.with_suffix(".noi").read_text(), re.M)}
def require(ok, detail):
    if not ok:
        raise SystemExit("Invalid cartridge: " + detail)
require(len(rom) in (4*1024*1024, 8*1024*1024), "unexpected MBC5 image size")
require(rom[0x143] in (0x80,0xc0) and rom[0x147:0x14a]==bytes([0x1b,7 if len(rom)==4*1024*1024 else 8,2]), "CGB/MBC5+RAM+battery header mismatch")
require(rom[0x14d]==(-sum(rom[0x134:0x14d])-25)&255, "header checksum")
require(int.from_bytes(rom[0x14e:0x150],"big")==((sum(rom)-sum(rom[0x14e:0x150]))&0xffff), "global checksum")
for sect in ("CODE", "HOME", "INITIALIZER", "GSINIT", "GSFINAL"):
    start, size=symbols["s__"+sect],symbols["l__"+sect]
    require(start+size<=0x4000, f"fixed {sect} ends at {start+size:#x}")
used={}
for name, size in symbols.items():
    if not re.fullmatch(r"l__CODE_\d+",name) or not size: continue
    bank=int(name[8:]); base=symbols["s"+name[1:]]
    require(0<bank<256 and base==bank*65536+0x4000, f"bank {bank} maps at {base:#x}")
    require(size<=0x4000, f"bank {bank} overflows by {size-0x4000} bytes")
    used[bank]=size
# Direct CGB DMA ignores the low nibble of the source. Do not let a
# later linker change silently shift a whole sky, doorway or body cel.
def linked(bank, name):
    addr = symbols["_" + name]
    require(addr >> 16 == bank, f"{name} not in bank {bank}")
    return (addr & 0xffff)
require(linked(150,"rolling") % 16 == 0,"unaligned storm animation")
require(symbols["_shadow_OAM"] % 256 == 0,"OAM page alignment")
for n in range(10):
    bank=184+n
    addr = linked(bank, f"storm_sector_{n}")
    base = (bank-1)*0x4000
    tiles, cells, door, start = struct.unpack_from("<4H", rom, base+addr)
    # Six columns of overlap precede the initial cell of each district.
    end = cells - 6*10*2
    require(tiles == 0x4000 and tiles < end < cells < addr <= 0x7ff8 and end%16 == 0,
            f"sky {n} misaligned atlas or map")
    require(door == (addr-11*3*2 if n%5 == 4 else 0), f"sky {n} opening address")
    length, extra = divmod((door or addr)-cells, 10*2)
    require(length > 0 and not extra, f"sky {n} partial column")
    require(start == (0 if n%5 == 0 else stop), f"sky {n} world position")
    stop = start+length
    for value, in struct.iter_unpack("<H", rom[base+end:base+addr]):
        require(tiles <= value < end and value%16 < 7, f"sky {n} invalid tile {value:#x}")
free=0xe000-symbols["s__HEAP_END"]
require(free>=1024, f"less than 1 KiB stack budget ({free} bytes between static work RAM and stack top)")
print(f"Verified CGB MBC5 cartridge: {len(rom)} bytes, {len(used)} data/code banks, {free} bytes WRAM headroom. SHA-256 {hashlib.sha256(rom).hexdigest()}")

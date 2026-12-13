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
for bank, name in enumerate(("title0", "liner0", "tracks0"), 24):
    require(linked(bank, name) % 16 == 0, f"unaligned cassette atlas {name}")
require(linked(119,"end_art") % 16 == 0, "unaligned end card atlas")
for bank, name in ((27, "field"), (95, "hint"), (127, "board")):
    require(linked(bank, name+"_patterns") % 16 == 0, f"unaligned {name} lettering")
require(linked(150,"rolling") % 16 == 0,"unaligned storm animation")
require(symbols["_shadow_OAM"] % 256 == 0,"OAM page alignment")
# The two skies share a pattern catalog. Tiles start at the beginning
# of each bank so DMA can use the 10-bit page offsets without relocation.
for n in range(7):
    bank = 184+n
    require(linked(bank, f"storm_tiles_{n}") == 0x4000, f"sky atlas {n} misaligned")
    require(used[bank] % 16 == 0, f"sky atlas {n} partial tile")
for n in range(4):
    bank=176+n
    addr = linked(bank, f"storm_sector_{n}")
    base = (bank-1)*0x4000
    cells, door, start = struct.unpack_from("<3H", rom, base+addr)
    require(cells == 0x4000 + 6*10*2 and cells < addr <= 0x7ffa,
            f"sky {n} invalid map")
    require(door == (addr-11*3*2 if n & 1 else 0), f"sky {n} opening address")
    length, extra = divmod((door or addr)-cells, 10*2)
    require(0 < length and not extra, f"sky {n} partial column")
    require(start == (512 if n & 1 else 0), f"sky {n} world position")
    require(n & 1 or length == 512, f"sky {n} wrong page break")
    for value, in struct.iter_unpack("<H", rom[base+0x4000:base+addr]):
        page = (value >> 14) | ((value & 8) >> 1)
        require(page < 7 and (value & 0x3ff0) < used[184+page] and (value & 7) < 7,
                f"sky {n} invalid tile {value:#x}")
# Only the seven illustrated cuts ship. Unpacked link output has an empty
# table and would otherwise silently skip a film.
for i in range(7):
    bank=rom[symbols['_story_catalog']+i]
    addr=struct.unpack_from('<H',rom,symbols['_story_addresses']+2*i)[0]
    length=struct.unpack_from('<H',rom,symbols['_story_lengths']+2*i)[0]
    require(bank and 0x4000+used.get(bank,0)<=addr<=0x7ff1 and length,
            f"missing or overlapping film {i+1}")
free=0xe000-symbols["s__HEAP_END"]
require(free>=1024, f"less than 1 KiB stack budget ({free} bytes between static work RAM and stack top)")
print(f"Verified CGB MBC5 cartridge: {len(rom)} bytes, {len(used)} data/code banks, {free} bytes WRAM headroom. SHA-256 {hashlib.sha256(rom).hexdigest()}")

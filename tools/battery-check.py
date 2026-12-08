"""Verify migration and damaged-write recovery in isolated, synthetic cartridges."""
import argparse
from binascii import crc_hqx
import io
from pathlib import Path
import re
import tempfile
from pyboy import PyBoy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('rom', type=Path)
args=parser.parse_args()
sym={k:int(v,16) for k,v in re.findall(r'^DEF _(\w+) 0x(\w+)',args.rom.with_suffix('.noi').read_text(),re.M)}

def row(version,cleared,tail,seq=1,mark=0,occupied=1):
    buf=bytearray((77,88,version,seq,0,0,39,0,0,0,116,0,cleared,mark,occupied,*tail))
    return buf+crc_hqx(buf[1:],0xffff).to_bytes(2,'little')

def check(name,a,b,expect,legacy=False):
    image=bytearray(8192)
    for address,record in [(0 if legacy else 0x40,a),(0x20 if legacy else 0x60,b)]: image[address:address+len(record)]=record
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'check.gbc'
        path.write_bytes(args.rom.read_bytes())
        sram=io.BytesIO(image)
        gb=PyBoy(str(path), ram_file=sram,window='null',sound_emulated=False)
        gb.set_emulation_speed(0); gb.tick(260,False)
        base=sym['saves']
        actual=tuple(gb.memory[base+n] for n in (0,1,2,9,10,11,12))
        gb.stop(save=False)
    assert actual==expect,(name,actual,expect)
    print('PASS',name,actual)

v2=bytearray((77,88,2,1,0,0,39,0,0,0,116,0))
v2+=crc_hqx(v2[1:],0xffff).to_bytes(2,'little')
check('v2 original Slot 1 migration',v2,b'',(1,1,0,0,0,0,0),legacy=True)
check('v3 ride mark table',row(3,0,[],mark=2),b'',(1,0,3,0,0,0,0))
check('v4 ride mark table',row(4,0,[],mark=6),b'',(1,0,7,0,0,0,0))
check('v5 refined ride',row(5,0,[],mark=39),b'',(1,0,39,0,0,0,0))
check('v5 separate storm-clear marker',row(5,2,[1]),b'',(1,4,0,0,0,0,1))
check('v5 alternate memory-room record',row(5,4,[3,19,2]),b'',(1,4,0,3,19,2,0))
check('v6 Ch5/6 flag-first',row(6,4,[1,2,39,3]),b'',(1,4,0,2,39,3,1))
check('v6 reunion flag-last',row(6,4,[3,39,2,1]),b'',(1,4,0,3,39,2,1))
check('v7 current',row(7,4,[1,4,1,1]),b'',(1,4,0,1,4,1,1))
bad=row(7,5,[3,2,1,1],seq=8);bad[-1]^=1
check('damaged newest retains earlier slot',row(7,4,[1,4,1,1],seq=7),bad,(1,4,0,1,4,1,1))

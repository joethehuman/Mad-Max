"""Compare both cold-start storm palettes and real retry on the exact selected ROM."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import re
from openingplay import Run

p=ArgumentParser(description=__doc__)
p.add_argument('rom',type=Path)
args=p.parse_args()
source=args.rom.resolve()
payload=source.read_bytes()
symbols={k:int(v,16) for k,v in re.findall(
    r'^DEF _(\w+) 0x(\w+)',source.with_suffix('.noi').read_text(),re.M)}

def palette(name):
    ptr=symbols[name]
    bank=(ptr>>16)
    idx=bank*16384+(ptr&16383)
    return payload[idx:idx+64]

def native_palette(run):
    # Read-only scene diagnostics. FF68 is just the palette read-address
    # latch; retain its old value. Do not write any palette/color or game RAM.
    mem=run.g.memory
    previous=mem[0xff68]
    mem[0xff68]=0x80
    color=bytearray()
    for index in range(64):
        mem[0xff68]=index
        color.append(mem[0xff69])
    mem[0xff68]=previous & 0xbf
    return bytes(color)

def wait(run,predicate,limit,*buttons):
    for _ in range(limit):
        if predicate(): return
        run.step(1,*buttons)
    raise AssertionError((run.word('run_x'),run.byte('run_state')))

bad=[]
for track,key in ((4,'run_palettes'),(6,'final_palettes')):
    with TemporaryDirectory(prefix='max-native-palette-') as d:
        run=Run(d,symbols,rom=source)
        assert run.cart.read_bytes()==payload
        run.title();run.step(4,'start','select');run.step(10)
        for _ in range(track-1):run.press('down')
        run.press('a')
        wait(run,lambda:run.byte('run_state')==2 and run.word('run_x')>=110,800)
        initial=native_palette(run)
        wait(run,lambda:run.byte('run_state')==3,360,'left')
        wait(run,lambda:run.byte('run_state')==2,60)
        run.step(7)
        retry=native_palette(run)
        # Block 5 pulses with the weather; comparison concerns the reserved
        # Block 4 rim and its authored portal hues.
        expected=palette(key)[32:40]; actual=(initial[32:40],retry[32:40])
        if actual!=(expected,expected):bad.append(track)
        print(track,'initial',actual[0].hex(),'retry',actual[1].hex(),'expected',expected.hex())
        run.g.stop(save=False)
print('ROM SHA-256',sha256(payload).hexdigest())
assert not bad,('wrong initial/retry portal palette',bad)

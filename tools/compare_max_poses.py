"""Compare all Max object pixels, tile placements, anchors and inks in two linked ROMs."""
import argparse
import hashlib
import re
import struct
from pathlib import Path

def pose_data(rom, symbols):
    data=rom.read_bytes()
    addresses={key:int(value,16) for key,value in re.findall(r'^DEF _(\w+) 0x(\w+)',symbols.read_text(),re.M)}
    def read(address,length):
        bank=address>>16
        offset=bank*0x4000+(address&0x3fff)
        return data[offset:offset+length]
    sprites=[]
    for i in range(50):
        bank,count,ax,ay,parts,tiles=struct.unpack('<4B2H',read(addresses['poses']+i*8,8))
        sprites.append(bytes((count,ax,ay))+read(bank<<16|parts,count*3)+read(bank<<16|tiles,count*16))
    return sprites,read(addresses['pal'],64)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('original','original_symbols','candidate','candidate_symbols'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    before,inks=pose_data(args.original,args.original_symbols)
    after,new_inks=pose_data(args.candidate,args.candidate_symbols)
    if inks!=new_inks:raise SystemExit('Max object palette changed')
    for i,(a,b) in enumerate(zip(before,after)):
        if a!=b:raise SystemExit(f'Max pose {i+1} changed')
    print('50/50 original Max pose descriptors, object placements, tile bytes and eight palettes match.')
    print('Sprite payload SHA-256',hashlib.sha256(inks+b''.join(after)).hexdigest())

if __name__=='__main__':
    main()

"""Compare the whole flight band of the emulated LCD to independently composited cartridge art."""
from collections import Counter
import numpy as np
from PIL import Image

TOP,BOTTOM=24,56
PARTS=((0,0),(16,0),(4,8),(12,8),(4,16),(12,16))

class FlightCheck:
    def __init__(self,root):
        self.art={room:np.load(root/f'build/mind/{room}-lcd.npz')['frames'] for room in ('gym','clock')}
        self.frames=[np.asarray(f).copy() for f in np.split(np.asarray(Image.open(root/'build/mind/listener.png').convert('RGBA')),5)]
        self.rooms={}
        self.previous=None
        self.counts=Counter()
        self.tested_poses=set()
        self.seen=set()
        rooms={}
        for line in (root/'art/mind/fixtures.tbl').read_text().splitlines():
            key,*args=line.split()
            if key.isalpha():room=key;rooms[room]=[]
            else:rooms[room].append((int(key),*[int(v)//8 for v in args]))
        self.patches=rooms
    def background(self,room,mask):
        name,width=('gym',512) if room==2 else ('clock',480)
        mask=0 if room==2 else mask&7
        key=room,mask
        if key in self.rooms:return self.rooms[key]
        source=self.art[name];out=source[0,TOP:BOTTOM].copy()
        for bit,x,y,w,h in self.patches[name]:
            t,b=max(TOP,y*8),min(BOTTOM,(y+h)*8)
            if t<b and mask&(1<<bit):
                out[t-TOP:b-TOP,x*8:(x+w)*8]=source[1,t:b,x*8:(x+w)*8]
        self.rooms[key]=out
        return out
    def verify(self,g,room,camera,mask,player,atlas):
        obj=bytes(g.memory[0xfe80:0xfe98])
        parts=[obj[i:i+4] for i in range(0,24,4)]
        visible=[i for i,o in enumerate(parts) if o[0]]
        actor=None
        if visible:
            i=visible[0];oy,ox,t,p=parts[i];pose=(t-72-i)//6;flip=bool(p&32)
            x=ox-8-(16-PARTS[i][0] if flip else PARTS[i][0]);y=oy-16-PARTS[i][1]
            assert 0<=pose<5 and 29<=y<=32,(pose,y)
            for i,(dx,dy) in enumerate(PARTS):
                left=x+(16-dx if flip else dx)
                if -8<left<160:
                    assert tuple(parts[i])==(y+16+dy,left+8,72+pose*6+i,(6 if i==3 else 0)|(32 if flip else 0)),('partial creature',g.frame_count,parts)
                else:assert parts[i][0]==0,'hidden tile uses a scanline slot'
            actor=(x,y,pose,flip)
        scroll=camera+(g.memory[0xff43]-camera+128)%256-128
        current=(scroll,mask,player,actor)
        previous=self.previous;self.previous=(room,current)
        if previous is None or previous[0]!=room:return
        actual=g.screen.ndarray[TOP:BOTTOM,:,:3]
        for cam,flags,maxpose,beast in (previous[1],current):
            expected=self.background(room,flags)[:,cam:cam+160].copy()
            if expected.shape[1]!=160:continue
            on_actor=np.zeros(expected.shape[:2],bool)
            if beast:
                x,y,pose,flip=beast;pic=self.frames[pose]
                if flip:pic=pic[:,::-1]
                yy,xx=np.where(pic[:,:,3]!=0);location=(xx+x>=0)&(xx+x<160)
                yy,xx=yy[location],xx[location]
                expected[y+yy-TOP,x+xx]=pic[yy,xx,:3]&248
                on_actor[y+yy-TOP,x+xx]=True
            i,x,y,f=maxpose;dx,dy,colors=atlas[i]
            xx=x-dx-1 if f else x+dx;yy=y+dy-TOP
            v=(xx>=0)&(xx<160)&(yy>=0)&(yy<BOTTOM-TOP)
            overlap=on_actor[yy[v],xx[v]].any()
            expected[yy[v],xx[v]]=colors[v]
            if np.array_equal(expected,actual):
                self.counts['band_frames']+=1
                if beast:
                    self.counts['creature_visible']+=1;self.tested_poses.add(beast[2]);self.seen.add(room)
                    if overlap:self.counts['Max_in_front']+=1
                    if room==5 and flags&3:self.counts['creature_and_pipe_pulse']+=1
                    if previous[1][0]!=current[0]:self.counts['scrolling']+=1
                return
        bad=np.any(actual!=expected,axis=2);yy,xx=np.where(bad)
        raise AssertionError(('flight layer mismatch',room,g.frame_count,previous,current,(int(xx.min()),int(yy.min()+TOP),int(xx.max()),int(yy.max()+TOP)),int(bad.sum())))

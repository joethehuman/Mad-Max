"""V2 pose regression plus an independent comparison with the approved atlas in the rendered LCD image."""
from collections import Counter
from pathlib import Path
import json
import numpy as np
from PIL import Image
from prepare import rise_at

class Coherence:
    def __init__(self,root,rom,sym):
        self.signatures={}
        self.pixels=[]
        atlas=Image.open(root/'build/final-atlas.png').convert('RGBA')
        frames=json.loads((root/'art/animation-map.json').read_text())['frames']
        offset=lambda a:(a>>16)*0x4000+(a&0x3fff)
        for i,f in enumerate(frames):
            a,b=offset(sym[f'p{i}']),offset(sym[f't{i}'])
            parts=list(zip(*(iter(rom[a:b]),)*3));n=len(parts);bits=rom[b:b+16*n]
            self.signatures[bits]=(i,parts,*f['anchor'])
            x,y,w,h=f['rect'];rgba=np.array(atlas.crop((x,y,x+w,y+h)))
            yy,xx=np.where(rgba[:,:,3]>0)
            self.pixels.append((xx-f['anchor'][0],yy-f['anchor'][1],rgba[yy,xx,:3]&248))
        self.frames=0;self.poses=Counter();self.max_scanline=0;self.camera_step=0
        self.previous=None;self.previous_camera=None;self.framebuffer_frames=0;self.anchor_step=0
    def frame(self,g,world,camera,ground=True):
        o=bytes(g.memory[0xfe00:0xfea0]);items=[o[k:k+4] for k in range(0,160,4) if o[k]]
        all_items=items
        items=[v for v in all_items if v[2]<64]
        assert items,'all Max objects disappeared'
        base=items[0][2]
        assert base in (0,32)
        data=bytes(g.memory[0,0x8000+base*16:0x8000+(base+len(items))*16])
        assert data in self.signatures,('mixed tile pixels or missing object',g.frame_count)
        pose,parts,ax,ay=self.signatures[data]
        sx=items[0][1]-8-parts[0][0]+ax;sy=items[0][0]-16-parts[0][1]+ay
        for j,((px,py,p),(y,x,t,flags)) in enumerate(zip(parts,items,strict=True)):
            assert (y,x,t,flags)==(sy+16+py-ay,sx+8+px-ax,base+j,p),('mixed object placement',g.frame_count,j)
        # world_x can already be advanced while the queued camera still belongs
        # to the previous frame. The actual on-screen follow anchor stays at 54.
        assert abs(camera-max(0,world-54))<=3,(g.frame_count,world,camera)
        assert abs(sx-min(world,54))<=2 and (not ground or 64<=sy<=132),(g.frame_count,pose,sx,sy,world,camera)
        if ground and pose not in (47,48):
            # Only the signed downtown fork has a second ground plane.
            feet=120-rise_at(world)
            maximum=feet+12 if 3520<=world<=3658 else feet
            assert feet-1<=sy<=maximum+1,('ground contact',pose,sy,world)
        if self.previous is not None:self.anchor_step=max(self.anchor_step,abs(sx-self.previous[1]))
        regs=g.memory[0xff43]
        if self.previous_camera is not None:
            delta=((regs-self.previous_camera+128)&255)-128
            self.camera_step=max(self.camera_step,abs(delta))
            assert abs(delta)<=3,('scroll snap',g.frame_count,delta)
        self.previous_camera=regs
        lines=Counter(yy for y,x,t,pr in all_items for yy in range(y,y+8))
        self.max_scanline=max(self.max_scanline,max(lines.values()))
        assert self.max_scanline<=10
        # PyBoy stops at a frame boundary. The OAM DMA at that boundary can
        # describe the incoming frame while the LCD still contains the outgoing one.
        current=(pose,sx,sy);screen=g.screen.ndarray
        for p,x,y in (current,self.previous or current):
            dx,dy,color=self.pixels[p]
            if np.array_equal(screen[y+dy,x+dx,:3],color):break
        else:raise AssertionError(('visible Max pixels disagree with source',g.frame_count,current,self.previous))
        self.previous=current;self.frames+=1;self.poses[pose+1]+=1;self.framebuffer_frames+=1

class MindCoherence(Coherence):
    """Match the indivisible live pose, its anchor, and visible LCD pixels in either direction."""
    def __init__(self,root,rom,sym):
        super().__init__(root,rom,sym)
        self.flips=Counter()
    def reset_frame_pair(self):
        self.previous=self.previous_camera=None
    def frame(self,g,world,camera,feet):
        objs=[bytes(g.memory[0xfe00+i:0xfe04+i]) for i in range(0,160,4) if g.memory[0xfe00+i]]
        items=[v for v in objs if v[2]<64]
        assert items,('missing Max',g.frame_count)
        base=items[0][2]
        assert base in (0,32),('unstaged Max',base)
        bits=bytes(g.memory[0,0x8000+base*16:0x8000+(base+len(items))*16])
        assert bits in self.signatures,('mixed or incomplete Max tiles',g.frame_count)
        pose,parts,ax,ay=self.signatures[bits];flip=bool(items[0][3]&32)
        px,py,_=parts[0]
        sx=items[0][1]+px-ax if flip else items[0][1]-8-px+ax
        sx=(sx+32)%256-32;sy=items[0][0]-16-py+ay
        for i,((x,y,p),(oy,ox,t,flags)) in enumerate(zip(parts,items,strict=True)):
            ex=sx+ax-x if flip else sx+8+x-ax
            assert (oy,ox,t,flags)==((sy+16+y-ay)&255,ex&255,base+i,p|(32 if flip else 0)),('mixed OAM',pose,i)
        assert abs(sx-(world-camera))<=3 and abs(sy-feet)<=5,('anchor',world,camera,feet,sx,sy,g.frame_count)
        cam=g.memory[0xff43]
        if self.previous_camera is not None:
            d=(cam-self.previous_camera+128)%256-128
            assert abs(d)<=3,('scroll jump',d)
            self.camera_step=max(self.camera_step,abs(d))
        self.previous_camera=cam
        lines=Counter(yy for y,x,t,p in objs for yy in range(max(0,y-16),min(144,y-8)))
        self.max_scanline=max(self.max_scanline,max(lines.values(),default=0));assert self.max_scanline<=10
        current=(pose,sx,sy,flip)
        if self.previous:
            self.anchor_step=max(self.anchor_step,abs(sx-self.previous[1]))
            for pp,x,y,f in (current,self.previous):
                dx,dy,colors=self.pixels[pp]
                xx=x-dx-1 if f else x+dx;yy=y+dy
                visible=(xx>=0)&(xx<160)&(yy>=0)&(yy<min(128,g.memory[0xff4a]))
                if visible.any() and np.array_equal(g.screen.ndarray[yy[visible],xx[visible],:3],colors[visible]):break
            else:raise AssertionError(('LCD pose differs from atlas',g.frame_count,current,self.previous))
            self.framebuffer_frames+=1
        self.previous=current;self.frames+=1;self.poses[pose+1]+=1;self.flips[int(flip)]+=1

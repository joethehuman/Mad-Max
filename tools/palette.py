"""Palette fitting and 2bpp encoding shared by the cartridge art packers."""
import json
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
from lettering import GLYPHS
from prepare import ROOT

BUILD=ROOT/'build'
GEN=BUILD/'gen'
GEN.mkdir(exist_ok=True)
def array(name, data, kind='uint8_t'):
    return f'const {kind} {name}[]={{'+','.join(str(int(v)) for v in data)+'};\n'
def file(bank,name,body):
    (GEN/(name+'.c')).write_text(f'#pragma bank {bank}\n#include "game.h"\n'+body)
def rgb555(c):
    return (int(c[0])>>3)|((int(c[1])>>3)<<5)|((int(c[2])>>3)<<10)
def tilebytes(indices):
    lines=np.asarray(indices,dtype=np.uint8).reshape(8,8)
    return np.stack([np.packbits((lines>>b)&1,axis=1).ravel() for b in (0,1)],axis=1).tobytes()
def tileviews(image):
    a=np.asarray(image.convert('RGB'))
    h,w,_=a.shape
    return a.reshape(h//8,8,w//8,8,3).transpose(0,2,1,3,4).reshape(-1,64,3)
def rgbrows(a):
    a=a.astype(np.uint32)
    return (a[...,0]<<16)|(a[...,1]<<8)|a[...,2]
def color_table(ids):
    return np.array([[(int(i)>>shift)&255 for shift in (16,8,0)] for i in ids])
def map_to_palettes(frames, palettes):
    """Encode each tile with the authored four-color palette that fits it best."""
    inks = np.asarray(palettes, dtype=np.int32)
    mapped = []
    for frame in frames:
        for tile in tileviews(frame):
            error = ((tile[:, None, None, :] - inks) ** 2) @ np.array([2, 3, 2])
            group = int(error.min(axis=2).sum(axis=0).argmin())
            mapped.append((tilebytes(error[:, group, :].argmin(axis=1)), group))
    return mapped

def classify(frames,reserve_ui=False,palette_count=8):
    # Learn palettes from entire tiles, weighting repeated colours and tile frequency.
    alltiles=np.concatenate([rgbrows(tileviews(im)) for im in frames])
    values=np.unique(alltiles)
    colors=color_table(values)
    # Index the source colors, not the final 2bpp palette. A rich source can
    # have >256 distinct inks; uint8 aliases its later colors before fitting.
    ids=np.searchsorted(values,alltiles)
    unique,rev,mult=np.unique(ids,axis=0,return_inverse=True,return_counts=True)
    hist=np.array([np.bincount(t,minlength=len(values)) for t in unique])
    dist=((colors[:,None,:]-colors[None,:,:])**2)@np.array([2,3,2])
    def fit(count):
        chosen=[]
        for _ in range(4):
            errors=dist if not chosen else np.minimum(dist,dist[:,chosen].min(axis=1)[:,None])
            k=int(np.argmin(count@errors));chosen.append(k)
        for _ in range(2):
            owner=np.argmin(dist[:,chosen],axis=1)
            for j in range(4):
                w=count*(owner==j)
                if w.sum():chosen[j]=int(np.argmin(w@dist))
        return chosen
    sets=[fit(mult@hist)]
    for _ in range(1,7 if reserve_ui else palette_count):
        err=np.min(np.stack([hist@dist[:,s].min(axis=1) for s in sets]),axis=0)
        sets.append(fit(hist[np.argmax(err*np.sqrt(mult))]))
    for _ in range(9):
        cost=np.stack([hist@dist[:,s].min(axis=1) for s in sets])
        owner=np.argmin(cost,axis=0)
        new=[fit((mult*(owner==j))@hist) if (owner==j).any() else s for j,s in enumerate(sets)]
        if new==sets:break
        sets=new
    if reserve_ui:
        screen=[(34,37,55),(114,125,135),(240,177,103),(252,229,186)]
        colors=np.concatenate([colors,np.array(screen)])
        new=np.arange(len(values),len(values)+4)
        extra=((colors[:len(values),None,:]-colors[None,new,:])**2)@np.array([2,3,2]);ds=np.hstack([dist,extra])
        sets.append(list(new))
    else:ds=dist
    cost=np.stack([hist@ds[:,s].min(axis=1) for s in sets])
    owner=np.argmin(cost,axis=0)
    mapped=[]
    for t,p in zip(unique,owner):
        indices=ds[:,sets[p]].argmin(axis=1)[t]
        mapped.append((tilebytes(indices),int(p)))
    return [mapped[i] for i in rev], [colors[s] for s in sets]

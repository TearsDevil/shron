#!/usr/bin/env python3
"""Offline deterministic ART710-R1 derivation; the private master is an input
argument only, never written or copied into the checkout. Requires Pillow,
numpy and scipy; runtime build guards require Node only."""
from pathlib import Path
import argparse,hashlib
import numpy as np
from PIL import Image
from scipy import ndimage
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def largest(a):
    labels,n=ndimage.label(a>0,structure=np.ones((3,3)));counts=np.bincount(labels.ravel())
    return labels==counts[1:].argmax()+1,n
def run(src,dest):
    assert sha(src)=='7dd966f4fb737e130d68b26afde677fb3df27f96ec6e064727ef95d88ab974b3'
    source=Image.open(src);assert source.size==(1024,1024) and source.mode=='RGBA'
    original=np.asarray(source);data=original.copy();a=data[:,:,3].copy();main,n=largest(a);removed=(a>0)&(~main)
    assert n==1841 and removed.sum()==2761 and a[removed].max()==4 and main.sum()==60533
    data[~main,3]=0;data[data[:,:,3]==0,:3]=0
    assert np.array_equal(data[main],original[main])
    clean=Image.fromarray(data,'RGBA');assert clean.getchannel('A').getbbox()==(54,51,972,973)
    small=clean.resize((512,512),Image.Resampling.LANCZOS);s=np.array(small);sa=s[:,:,3].copy();sm,sn=largest(sa)
    assert sn==2 and np.count_nonzero(sa[~sm])==1 and sa[~sm].max()==1
    s[~sm,3]=0;s[s[:,:,3]==0,:3]=0
    Image.fromarray(s,'RGBA').save(dest,'WEBP',quality=90,method=6,exact=True)
    ri=Image.open(dest);r=np.array(ri)
    assert ri.size==(512,512) and ri.mode=='RGBA' and np.array_equal(r[:,:,3],s[:,:,3])
    assert sha(dest)=='c3d6912922d01565af6bc6a0c4c66cdaeb54fcb94fd2633d3135215397450f35'
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    if a.source.resolve()==a.output.resolve() or a.output.suffix.lower()!='.webp':p.error('separate WebP output required')
    run(a.source,a.output)

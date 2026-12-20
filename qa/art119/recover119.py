"""Invert the neutral JPEG matte in SHR-ART-052 without repainting opaque art."""
import argparse,json,re
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, label, binary_fill_holes

def recover(path:Path):
    with Image.open(path) as im:
        if im.format!="JPEG" or im.mode!="RGB": raise ValueError(f"Unexpected input format: {path.name}")
        rgb=np.array(im,dtype=np.float32)
    border=np.concatenate([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]],axis=0)
    matte=np.median(border,axis=0)
    if matte.min()<245 or np.ptp(matte)>4 or np.quantile(np.max(np.abs(border-matte),axis=-1),.98)>8:
        raise ValueError(f"{path.name}: not a clean near-white matte")
    ink=np.maximum(0,matte-rgb)
    d=ink.max(-1)
    num=int(path.name[:2])
    if num==18:
        # An emissive plate, not an opaque face. Green cast supports a soft
        # alpha signal; a white hole is kept only inside the luminous rims.
        tint=np.maximum(0,(rgb[:,:,1]+rgb[:,:,2])*.5-rgb[:,:,0])
        soft=np.maximum(0,tint-2.6)
        rings=soft>18
        core=binary_fill_holes(rings)&~rings
        glow=np.clip(soft/72.,0.,1.)
        alpha=np.maximum(glow,core*.87)
        hue=np.stack([174-33*glow,241+10*glow,211+27*glow],axis=-1)
        hue[core]=[231,255,245]
        new=hue
    else:
        hard=d>34
        if num in (11,12): hard=d>29
        inner=distance_transform_edt(hard)>=2.5
        if not inner.any():raise ValueError(f"{path.name}: no stable foregound")
        _,nearest=distance_transform_edt(~inner,return_indices=True)
        dark=d[tuple(nearest)]
        # Unmix only the narrow fringe. Preserve every RGB byte of the core.
        alpha=np.clip((d-2.5)/np.maximum(29.,dark-2.5),0,1)
        alpha[inner]=1
        alpha[d<=3.8]=0
        comp,n=label(alpha>.035,structure=np.ones((3,3),int))
        amount=np.bincount(comp.ravel(),minlength=n+1);keep=amount>=9;keep[0]=False
        alpha[~keep[comp]]=0
        new=np.clip(matte-ink/np.maximum(.008,alpha[:,:,None]),0,255)
        new[inner]=rgb[inner]
    arr=np.uint8(np.rint(np.clip(np.dstack((new,alpha*255)),0,255)))
    arr[arr[:,:,3]==0,:3]=0
    im=Image.fromarray(arr)
    if not im.getbbox() or arr[:,:,3].min()!=0 or arr[:,:,3].max()<210:
        raise ValueError(f"{path.name}: extracted alpha is empty")
    # Compare opaque-pixel changes against the true input, not against JPEG
    # headers. This does not claim access to the lost original alpha.
    fixed=(alpha==1)
    residual=np.abs(new[fixed]-rgb[fixed]).max() if fixed.any() else 0
    if num!=18 and residual!=0:raise ValueError("Opaque content changed")
    return im,dict(source=path.name,size=im.size,matte=list(map(int,matte)),alpha=im.getchannel('A').getextrema(),bounds=im.getchannel('A').point(lambda a:255 if a>12 else 0).getbbox(),opaque_pixel_delta=float(residual) if num!=18 else None,soft_pixels=int(((alpha>.025)&(alpha<.99)).sum()))

def cli():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('dest',type=Path);a=p.parse_args()
 a.dest.mkdir(exist_ok=True,parents=True);out={}
 for f in sorted(a.source.glob('*.png')):
  if not re.match(r'^1[1-8]_',f.name):continue
  im,stats=recover(f);im.save(a.dest/f.name,format='PNG');out[f.name[:2]]=stats
 if sorted(out)!=[str(n) for n in range(11,19)]:raise ValueError("Expected precisely JPEG 11–18")
 print(json.dumps(out,indent=2))
if __name__=='__main__':cli()

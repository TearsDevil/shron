"""Offline closed source gate. Read only; never generates or publishes images."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SPECS = json.loads((HERE / 'contract.json').read_text())
MAX_FILE = 8 * 1024 * 1024


def require(value, message):
    if not value:
        raise ValueError(message)


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def load_image(data, *, kind, optimized=False):
    require(isinstance(data, bytes) and 0 < len(data) <= (512 * 1024 if optimized else MAX_FILE), 'invalid compressed size')
    try:
        with Image.open(io.BytesIO(data)) as opened:
            require(opened.format == ('WEBP' if optimized else 'PNG'), 'incorrect codec')
            require(opened.mode == 'RGBA' and getattr(opened, 'n_frames', 1) == 1, 'expected single frame true RGBA')
            w,h = opened.size
            require((w,h)==(256,256) if kind=='ICON' else (512<=max(w,h)<=768 if not optimized else 1<=max(w,h)<=512), 'invalid dimensions')
            require(min(w,h)>24, 'degenerate canvas')
            opened.verify()
        with Image.open(io.BytesIO(data)) as opened:
            opened.load()
            return opened.copy()
    except (OSError, SyntaxError) as e:
        raise ValueError('invalid/corrupt image') from e


def alpha_check(im):
    alpha = im.getchannel('A')
    w,h=im.size
    pixels=alpha.tobytes()
    strong=sum(a>=128 for a in pixels)
    require(max(pixels)>=240 and .015 < strong/(w*h) < .80 and 0 in pixels, 'empty/opaque or unreasonable silhouette')
    # Near-transparent antialias fringe is allowed; detached opaque pieces or
    # isolated speckles aren't. 8-connected flood fill of alpha>8.
    todo={i for i,v in enumerate(pixels) if v>8}
    components=[]
    while todo:
        stack=[todo.pop()];count=0
        while stack:
            i=stack.pop();count+=1
            x,y=i%w,i//w
            for yy in range(max(y-1,0),min(y+2,h)):
                for xx in range(max(x-1,0),min(x+2,w)):
                    j=yy*w+xx
                    if j in todo: todo.remove(j);stack.append(j)
        components.append(count)
    require(len(components)==1, 'detached alpha pixels/components over alpha=8')
    # A faint detached pixel also fails when >3 px from robust silhouette.
    # Pillow MaxFilter avoids per-pixel neighborhood work on blank canvas.
    from PIL import ImageFilter
    near=alpha.point(lambda x:255 if x>8 else 0).filter(ImageFilter.MaxFilter(7)).tobytes()
    require(not any(a and not b for a,b in zip(pixels,near)), 'detached faint alpha residue')
    bbox=alpha.point(lambda x:255 if x>=128 else 0).getbbox()
    require(bbox and (bbox[2]-bbox[0])>3 and (bbox[3]-bbox[1])>3, 'empty strong bounds')
    require(bbox[0]>=1 and bbox[1]>=1 and bbox[2]<=w-1 and bbox[3]<=h-1, 'silhouette touches canvas edge; possible clipped object')
    return list(bbox), strong


def pair(value, size):
    require(isinstance(value,list) and len(value)==2 and all(type(x) in (int,float) and math.isfinite(x) and 0<=x<d for x,d in zip(value,size)), 'invalid finite landmark pixels')
    return tuple(value)


def check_prop(im, metadata, spec):
    w,h=im.size
    bw,bh=spec['size']
    if metadata['version']==1: require(abs(w/h-bw/bh)<=1/h+0.001, 'canvas aspect differs from canonical prop; align without stretching or reject')
    grip=pair(metadata.get('grip'),im.size);tip=pair(metadata.get('tip'),im.size)
    a=im.getchannel('A')
    for key,point in [('grip',grip),('tip',tip)]:
        ideal=[v*d for v,d in zip(spec[key],im.size)]
        if metadata['version']==1: require(math.dist(point,ideal)<=max(2, max(w,h)*.006), f'{key}: canonical anchor mismatch')
        require(a.getpixel(tuple(round(x) for x in point))>=128, f'{key}: no opaque actual contact pixel')
        if metadata['version']==1: require(a.getpixel(tuple(round(x) for x in ideal))>=128, f'{key}: canonical exact pixel not supported')
    angle=math.atan2(tip[0]-grip[0],grip[1]-tip[1])
    canonical=math.atan2((spec['tip'][0]-spec['grip'][0])*bw,(spec['grip'][1]-spec['tip'][1])*bh)
    require(abs(angle-canonical)<=math.radians(1.5 if metadata['version']==1 else 18) and tip[1]<grip[1], 'orientation/axis mismatch')
    scale=(math.hypot(w,h) if spec['angleDivisor']==4 else max(w,h))
    base_scale=(math.hypot(bw,bh) if spec['angleDivisor']==4 else max(bw,bh))
    actual=math.dist(grip,tip)/scale
    intended=math.hypot((spec['tip'][0]-spec['grip'][0])*bw,(spec['tip'][1]-spec['grip'][1])*bh)/base_scale
    if metadata['version']==1: require(abs(actual-intended)<=.01, 'contact length differs from base geometry')
    else: require(.35<=actual<=.90 and .4<=grip[1]/h<=.95 and tip[1]/h<=.25, 'measured grip/tip do not fit approved weapon silhouette')
    return {'size':[w,h],'grip':list(grip),'tip':list(tip),'axisRadians':angle,'contactRatio':actual}


def validate_pair(prop,icon,meta,item_id,*,optimized=False):
    spec=SPECS[item_id]
    require(isinstance(meta,dict) and set(meta)=={'version','id','base','propSha256','iconSha256','grip','tip'}, 'metadata keys mismatch')
    require(type(meta['version']) is int and meta['version'] in (1,2) and meta['id']==item_id and meta['base']==spec['base'], 'metadata identity mismatch')
    require(meta['propSha256']==checksum(prop) and meta['iconSha256']==checksum(icon) and prop!=icon, 'asset checksum mismatch or duplicate pair')
    p=load_image(prop,kind='PROP',optimized=optimized);i=load_image(icon,kind='ICON',optimized=optimized)
    pbox,_=alpha_check(p);ibox,_=alpha_check(i)
    info=check_prop(p,meta,spec)
    return dict(info,id=item_id,base=spec['base'],propSha256=checksum(prop),iconSha256=checksum(icon),propBounds=pbox,iconBounds=ibox,propBytes=len(prop),iconBytes=len(icon),decodedPropBytes=p.width*p.height*4,decodedIconBytes=i.width*i.height*4)


def read_regular(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=MAX_FILE, f'missing/unsafe {path.name}')
    return path.read_bytes()


def unique_object(pairs):
    result={}
    for key,value in pairs:
        require(key not in result, 'duplicate JSON key')
        result[key]=value
    return result


def check_package(root, optimized=False):
    ext='webp' if optimized else 'png'
    expected={f'{c}_{suffix}.{ext}' for c in SPECS for suffix in ('PROP','ICON')}|{f'{c}.json' for c in SPECS}
    require(root.is_dir() and {p.name for p in root.iterdir()}==expected, 'expected exactly 4 PROP + 4 ICON + 4 landmark JSON; no extras')
    rows=[]
    for code in SPECS:
        m=read_regular(root/f'{code}.json');require(len(m)<=4096,'oversized landmark metadata')
        rows.append(validate_pair(read_regular(root/f'{code}_PROP.{ext}'),read_regular(root/f'{code}_ICON.{ext}'),json.loads(m,object_pairs_hook=unique_object),code,optimized=optimized))
    require(len({x[k] for x in rows for k in ('propSha256','iconSha256')})==8,'duplicate files')
    return {'version':1,'stage':'optimized' if optimized else 'source','items':rows,'status':'machine-gate-only; visual review still mandatory'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('folder',type=Path);parser.add_argument('--optimized',action='store_true');args=parser.parse_args()
    try: print(json.dumps(check_package(args.folder,args.optimized),ensure_ascii=False,indent=2))
    except (ValueError,OSError) as exc: parser.exit(1,f'REJECT: {exc}\n')


if __name__=='__main__': main()

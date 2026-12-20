"""Partial SHR-ART-052 fitting. No source pixels are shipped by this program."""
import argparse, importlib.util, json, re, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image,ImageDraw

ROOT=Path(__file__).parent
CONTRACT=json.loads((ROOT/'rig119.json').read_text())

def inspect_art(source):
    images={}; info={}
    for path in sorted(source.glob('*')):
        m=re.match(r'^(0[1-9]|1[0-8])[_ -].*\.png$',path.name,re.I)
        if not m:continue
        n=m[1]
        if n in images:raise ValueError(f'duplicate part {n}')
        with Image.open(path) as im:
            if im.format!='PNG' or im.mode!='RGBA':raise ValueError(f'invalid PNG or no RGBA: {path.name}')
            a=im.getchannel('A'); extremes=a.getextrema()
            box=a.point(lambda n:255 if n>16 else 0).getbbox()
            if not box or extremes[0]!=0 or extremes[1]<220:raise ValueError(f'invalid alpha: {path.name}')
            images[n]=im.copy()
            info[n]={'role':CONTRACT['parts'][n],'size':list(im.size),'bounds':list(box)}
    missing=[n for n in CONTRACT['parts'] if n not in images]
    return images,{'ready':not missing,'present':info,'missing':{n:CONTRACT['parts'][n] for n in missing}}

def primitives(path):
    spec=importlib.util.spec_from_file_location('validated_mesh_115',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def pose119(m, values):
    dx,dy,tilt,look,far,near,far_foot,near_foot=values
    rest=np.array(CONTRACT["joints"]["hip"])
    root=rest+[dx,dy]
    core=lambda v:root+m.rot(np.asarray(v)-rest,tilt)
    arm,leg={},{}
    for side,hand,foot in (("near",near,near_foot),("far",far,far_foot)):
        for bone,dst,table,key in (("_a",hand,arm,True),("_l",foot,leg,False)):
            a,b,c=np.array(CONTRACT["joints"][side+bone])
            ac=c-a;ab=b-a
            bend=1 if ac[0]*ab[1]-ac[1]*ab[0]>=0 else -1
            goal=core(c)+dst if key else c+dst
            table[side]=m.ik(core(a),goal,(a,b,c),bend)
    return root,core,arm,leg,look

def make_fit(source,mesh115):
    all_images,status=inspect_art(source)
    if any(f'{n:02d}' not in all_images for n in range(1,11)):
        raise ValueError('fit requires real source parts 01–10')
    m=primitives(mesh115)
    m.J=CONTRACT["joints"]; m.LAYERS={**CONTRACT["placementsFromExistingLayers"]}
    # Share the tested continuous mesh from 115. Supply only the actual 119 plates.
    art=m.BeastArt.__new__(m.BeastArt); art.img={};art.meshes={}
    for no,role in CONTRACT['parts'].items():
        if role not in m.LAYERS or no not in all_images:continue
        box=status['present'][no]['bounds']
        _,_,w,h=m.LAYERS[role]
        im=all_images[no].crop(box).resize((w*2,h*2),Image.Resampling.LANCZOS)
        guide=CONTRACT["registerXByRow"].get(role)
        if guide:
            # Pixel-calibrated lateral registration; keep original texture
            # and continue to deform one sheet around each hinge.
            pad=30
            x,y,*_=m.LAYERS[role];m.LAYERS[role]=(x-pad,y,w+2*pad,h)
            canvas=Image.new("RGBA",((w+2*pad)*2,h*2));canvas.alpha_composite(im,(pad*2,0))
            grid=np.asarray(canvas,dtype=np.float32);grid[:,:,:3]*=grid[:,:,3:4]/255.
            yy,xx=np.mgrid[:grid.shape[0],:grid.shape[1]].astype(float)
            control=np.array(guide)
            dx=np.interp(yy[:,0]/max(1,h*2-1),control[:,0],control[:,1])*2
            out=np.stack([map_coordinates(grid[:,:,n],[yy,xx-dx[:,None]],order=1,mode="constant",cval=0,prefilter=False) for n in range(4)],axis=-1)
            out[:,:,:3]*=255/np.maximum(1,out[:,:,3:4])
            im=Image.fromarray(np.uint8(np.clip(out,0,255)))
        art.img[role]=im
    for k in ('arm_near','arm_far','leg_near','leg_far'):
        art.meshes[k]=art.make_mesh(k)
    return art,m,all_images,status

def fit(source,mesh115,preview):
    art,m,all_images,status=make_fit(source,mesh115)
    w,h=CONTRACT['reference']['masterSize']
    # Three cells, reference and real subset in two fitting poses. Missing
    # feet, hair, cloth, wreath and emission are deliberately not drawn.
    board=Image.new('RGBA',(3*(w+24),h+42),'#303733'); d=ImageDraw.Draw(board)
    label=('Reference / 01','Registered parts 02–10','Joint inspection / 02–10')
    for i,txt in enumerate(label):d.text((12+i*(w+24),h+17),txt,fill='white')
    ref=all_images['01'].crop(CONTRACT['reference']['sourceAlphaCrop']).resize((w,h),Image.Resampling.LANCZOS)
    board.alpha_composite(ref,(12,10))
    for sample_idx,values in enumerate([(0,0,0,0,[0,0],[0,0],[0,0],[0,0]),(-7,12,-.12,.10,[-7,-18],[-18,-35],[0,0],[0,0])],1):
        layer=Image.new('RGBA',(w+24,h+20))
        root,core,arms,legs,look=pose119(m,values)
        shift=np.array([12,10])
        place=lambda xy:np.asarray(xy)+shift
        def rigid(name,pivot,goal,angle):
            x,y,*_=m.LAYERS[name]
            im,delta=m.transform(art.img[name],(np.asarray(pivot)-[x,y])*2,.5,angle)
            layer.alpha_composite(im,tuple(np.rint(place(goal)+delta).astype(int)))
        for key in CONTRACT['drawOrder']:
            if key not in art.img:continue
            if key.startswith(("arm_","leg_")):
                obj,side=key.split('_')
                limb=(arms if obj=='arm' else legs)[side]
                im,xy=art.deform(key,limb,place)
                layer.alpha_composite(im,xy)
            elif key.startswith("hand_"):
                side=key.split('_')[1]
                limb=arms[side]; ref=np.array(m.J[side+'_a'])
                a=m.angle(limb[2]-limb[1])-m.angle(ref[2]-ref[1])
                rigid(key,ref[2],limb[2],a)
            elif key=="head":rigid(key,m.J["neck"],core(m.J["neck"]),values[2]+look)
            else:rigid(key,m.J["hip"],root,values[2])
        board.alpha_composite(layer,(sample_idx*(w+24),0))
        if sample_idx==2:
            q=np.array([sample_idx*(w+24),0])+shift
            for limb in (*arms.values(),*legs.values()):
                pos=[tuple(t+q) for t in limb]
                d.line(pos,fill=(229,189,102),width=1)
                for x,y in pos:d.ellipse((x-2,y-2,x+2,y+2),outline=(241,208,127))
            # Both ankle targets remain fixed in these initial fitting poses.
            for s in ("near","far"):
                assert np.linalg.norm(legs[s][2]-m.J[s+"_l"][2])<0.01
    board.save(preview)
    return status

def cli():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('--mesh115',type=Path);p.add_argument('--preview',type=Path);p.add_argument('--require-complete',action='store_true')
    a=p.parse_args()
    state=fit(a.source,a.mesh115,a.preview) if a.mesh115 and a.preview else inspect_art(a.source)[1]
    print(json.dumps(state,ensure_ascii=False,indent=2))
    if a.require_complete and not state['ready']:sys.exit(2)
if __name__=='__main__':cli()

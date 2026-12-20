"""Measured stone-guard rig and compressed atlas bake for the in-game actor."""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
sys.path.insert(0,str(HERE.parent/"art133"))
from quadruped import between, ik, mix, polar, pulse, rotate, walk_paw

R = json.loads((HERE/"rig.json").read_text())
SIZE = tuple(R["canvas"])
G = np.array(R["ground"],float)
ROOT=np.array(R["root"],float)
NECK=np.array(R["neck"],float)
P={k:np.asarray(p,float) for k,p in R["anchors"].items()}
L=Image.Resampling.LANCZOS
spec=importlib.util.spec_from_file_location("mesh126",HERE.parent/"art126"/"bake.py")
mesh=importlib.util.module_from_spec(spec);spec.loader.exec_module(mesh)
mesh.RUNTIME=SIZE
CLIPS={"idle":1.65,"approach":.90,"ready":.95,"roar":.70,"incoming":.80,"heavy":1.10,"hurt":.50,"fall":.94}
IMPACT={"incoming":.34,"heavy":.56}
NAMES=("reference head torso pelvis arm_near arm_far hand_near_grip hand_far leg_near leg_far "
       "foot_near foot_far stake pauldron_near pauldron_far chainmail eyes_glow runes_glow stone_shards impact_vfx").split()
J={k:np.asarray(v["joint"],float) for k,v in R["chains"].items()}


def load(sources):
    loose,layers,audit={},{},{}
    fs=sorted(sources.glob("*.png"))
    assert [f.name for f in fs]==[f"{i:02}_border_guard_{k}.png" for i,k in enumerate(NAMES,1)]
    for key,f in zip(NAMES,fs):
        with Image.open(f) as im:
            assert im.format=="PNG" and im.mode=="RGBA" and im.size in {(864,1152),(1024,1024)},f.name
            dimensions=im.size
            a=im.getchannel("A")
            assert a.getextrema()==(0,255) and a.histogram()[0] > im.width*im.height*.07
            a=a.point(lambda n:0 if n<12 else n);box=a.getbbox();assert box
            im.putalpha(a)
            loose[key]=im.crop(box)
        if key in R["parts"]:
            x,y,w,h=R["parts"][key]
            layer=Image.new("RGBA",SIZE)
            layer.alpha_composite(loose[key].resize((w,h),L),(x,y))
            layers[key]=layer
        audit[key]={"dimensions":dimensions,"bounds":box,"source_bytes":f.stat().st_size,"source_sha256":hashlib.sha256(f.read_bytes()).hexdigest()}
    return loose,layers,audit


def alpha(im,amount):
    out=im.copy()
    out.putalpha(out.getchannel("A").point(lambda x:round(x*max(0.,min(1.,amount)))))
    return out


def paste(out, im, origin, point, angle=0, opacity=1.):
    if opacity<=.006:return
    if opacity<.999:im=alpha(im,opacity)
    corners=rotate(np.asarray([[0,0],[im.width,0],[0,im.height],[im.width,im.height]])-origin,angle)+point
    lo=np.floor(corners.min(0)).astype(int)
    hi=np.ceil(corners.max(0)).astype(int)
    delta=rotate(lo-point,-angle)+origin
    co,si=math.cos(angle),math.sin(angle)
    warped=im.transform(tuple(hi-lo),Image.Transform.AFFINE,
        (co,si,delta[0],-si,co,delta[1]),Image.Resampling.BICUBIC)
    out.alpha_composite(warped,tuple(lo))


class Guard:
    def __init__(self,src):
        self.raw,self.art,self.audit=load(src)
        stake=self.raw["stake"].rotate(-45,Image.Resampling.BICUBIC,expand=True)
        stake=stake.crop(stake.getchannel("A").point(lambda x:x if x>20 else 0).getbbox())
        self.stake=stake.resize((156,round(stake.height*156/stake.width)),L)
        self.stake_pin=np.asarray(R["stakeGrip"])*np.array(self.stake.size)
        ey,ex=np.where(np.asarray(self.stake.getchannel("A"))>110)
        self.tip=np.asarray([ex.min(),float(np.median(ey[ex<ex.min()+4]))])
        self.impact_points={}
        self.ground=self.raw["impact_vfx"].resize((111,55),L)
        glyph=self.raw["runes_glow"]
        glyph=glyph.crop((round(glyph.width*.49),0,glyph.width,round(glyph.height*.46)))
        self.runes=glyph.resize((30,34),L)
        im=self.raw["eyes_glow"]
        self.eye=im.crop((im.width//2,0,im.width,im.height)).resize((10,7),L)
        chips=np.asarray(self.raw["stone_shards"])
        # Sample individual chunks by opacity, never overlay the whole collage.
        from scipy.ndimage import label,find_objects
        mask=chips[:,:,3]>90
        lab,nn=label(mask)
        boxes=[]
        for i,b in enumerate(find_objects(lab),1):
            if not b:continue
            y,x=b;area=(y.stop-y.start)*(x.stop-x.start)
            if area<1000:continue
            boxes.append((area,b,i))
        self.chips=[]
        for i,(area,(y,x),idx) in enumerate(sorted(boxes,key=lambda z:z[0],reverse=True)[:11]):
            q=chips[y,x].copy()
            q[:,:,3]*=(lab[y,x]==idx)
            d=Image.fromarray(q)
            d.thumbnail((24-i//3,26-i//3),L)
            self.chips.append(d)
        if not self.chips:
            for i,factor in enumerate((.20,.35,.68)):
                im=self.raw["stone_shards"]
                x=round(im.width*factor);y=round(im.height*.55)
                r=im.crop((max(0,x-110),max(0,y-110),min(im.width,x+110),min(im.height,y+110)))
                r.thumbnail((23,24),L)
                self.chips.append(r)

    def frame(self,kind,t,mark_only=False):
        a=t/CLIPS[kind]
        breath=math.sin(2*math.pi*a)
        steady=kind in ("idle","ready")
        br=pulse(a,0,.47,1) if kind=="ready" else 0
        roar=pulse(a,.04,.47,.95) if kind=="roar" else 0
        hurt=pulse(a,0,.27,1) if kind=="hurt" else 0
        fall=between(a,.10,.95) if kind=="fall" else 0
        stamp=IMPACT[kind]/CLIPS[kind] if kind in IMPACT else 0.
        wind=pulse(a,0,stamp*.49,stamp) if stamp else 0.
        blow=pulse(a,stamp*.52,stamp,min(.89,stamp+.34)) if stamp else 0.
        effect=pulse(a,stamp,min(.90,stamp+.13),min(1,stamp+.42)) if stamp else 0.
        hit=kind=="heavy"
        approach=kind=="approach"
        mileage=62*(1-a) if approach else 0.
        camel=2*breath if steady else math.sin(4*math.pi*a)*(1-a)*.8
        pos=ROOT+np.asarray([mileage+14*wind-(63 if hit else 57)*blow+17*hurt+27*fall,
                            camel+12*br+8*wind+15*blow+6*hurt+62*fall])
        tilt=.02*breath+.12*br+.12*wind-.22*blow+.21*hurt+.72*fall
        core=lambda x:pos+rotate(np.asarray(x)-ROOT,tilt-.06*roar)
        out=Image.new("RGBA",SIZE)
        def part(name,pivot,to,angle=0.,opacity=1.):
            im=self.art[name] if opacity>.999 else alpha(self.art[name],opacity)
            out.alpha_composite(mesh.affine(im,np.asarray(pivot),np.asarray(to),angle))
        def bend(name, dst, opacity=1.):
            item=mesh.skin(self.art[R["chains"][name]["layer"]],J[name],dst)
            out.alpha_composite(item if opacity>.999 else alpha(item,opacity))

        for side in ("far","near"):
            name=side+"Leg";leg=R["chains"][name];j=J[name]
            ank=np.asarray(leg["ankle"],float);plant=np.asarray(leg["foot"],float)
            target=plant.copy();toe=0.
            if approach:
                phase=.12 if side=="far" else .48
                target,swing=walk_paw(plant+[62,0],a,(phase,),.32,62.,12 if side=="near" else 8)
                if swing is not None:toe=-.26*math.sin(math.pi*swing)
                puff=pulse(a,phase+.32,phase+.39,phase+.57)
                paste(out,self.ground,(55,45),target,0,puff*.20)
            elif fall:
                target=mix(plant,core(j[0])+[(-23 if side=="far" else 12),25],fall)
                toe=-.52*fall
            elif stamp and side=="far":
                # One committed step and reset; near foot takes the weight.
                a0=stamp*.55;a1=min(.85,stamp+.09)
                advance=between(a,a0,a1)*(1-between(a,a1+.055,1))
                target=plant+np.asarray([-34*advance,-9*pulse(a,a0,(a0+a1)*.5,a1)])
            start=core(j[0])
            dst=ik(j,start,target+ank-plant)
            if not fall:
                shift=target+ank-plant-dst[2]
                # Plant at the exact position; blend only through the lower leg.
                if np.linalg.norm(shift)<15:
                    dst[2]+=shift;dst[1]+=.15*shift
            part("foot_"+side,ank,dst[2],toe,1-between(fall,.48,.87))
            bend(name,dst,1-between(fall,.49,.87))

        opacity=1-between(fall,.35,.88)
        swing=math.sin(a*2*math.pi-.55)*1.6
        mail=np.asarray([core(x) for x in J["mail"]])
        mail[1]+=[swing+6*blow,-2*br];mail[2]+=[2*swing+11*blow-5*hurt,0]
        bend("mail",mail,opacity)
        far=J["farArm"];near=J["nearArm"]
        p_far=core(far[2])+[-14*br-17*blow,-3*roar-18*wind-5*hurt]
        if hit:
            near_delta=np.asarray([13*wind-45*blow,-70*wind+32*blow-12*br])
        else:
            near_delta=np.asarray([6*wind-57*blow-16*roar,-39*wind-21*blow-24*roar-13*br])
        if approach:
            near_delta += [5*math.sin(4*math.pi*a),0]
            p_far += [-6*math.sin(4*math.pi*a),0]
        if fall:
            near_delta += [28*fall,10*fall]
            p_far += [-14*fall,11*fall]
        p_near=core(near[2])+near_delta
        u,v=ik(far,core(far[0]),p_far),ik(near,core(near[0]),p_near)
        bend("farArm",u,opacity)
        part("hand_far",P["farWrist"],u[2],(polar(u[2]-u[1])-polar(far[2]-far[1]))*.7,opacity)
        part("pauldron_far",P["farShoulder"],core(P["farShoulder"]),tilt-.078*breath+.15*wind,opacity)
        part("pelvis",ROOT,pos,tilt,opacity)
        part("torso",ROOT,pos,tilt,opacity)
        bend("nearArm",v,opacity)
        part("pauldron_near",P["nearShoulder"],core(P["nearShoulder"]),tilt-.12*wind+.11*blow+.06*breath,opacity)
        near_angle=(polar(v[2]-v[1])-polar(near[2]-near[1]))*.60
        wrist=v[2]+[0,8]
        grip=wrist+rotate(P["grip"]-P["closeWrist"],near_angle)
        stake_angle=(-.3-.30*br+.82*wind+(-1.03 if hit else .24)*blow-.19*roar+.88*fall)
        tip_vector=self.tip-self.stake_pin
        if hit and blow>0:
            drop=min(.99,max(-.99,(G[1]-grip[1])/np.linalg.norm(tip_vector)))
            planted=math.pi-math.asin(drop)-polar(tip_vector)
            planted=math.atan2(math.sin(planted),math.cos(planted))
            stake_angle=mix(stake_angle,planted,blow)
        if mark_only:
            return grip+rotate(tip_vector,stake_angle)
        if fall<.78:
            paste(out,self.stake,self.stake_pin,grip,stake_angle,1-between(fall,.30,.78))
        part("hand_near_grip",P["closeWrist"],wrist,near_angle,opacity)

        face=core(NECK)+[-5*roar,3*hurt]
        head_turn=tilt*.52+.06*wind-.06*roar-.09*blow
        part("head",NECK,face,head_turn,opacity)
        h=max(.14,.20+.25*br+.47*wind+.37*blow+.69*roar)*(1-fall)
        for anchor in R["eyes"]:
            point=face+rotate(np.asarray(anchor)-NECK,head_turn)
            paste(out,self.eye,(5,3),point,head_turn,h*.52)
        paste(out,self.runes,(15,17),core(R["runes"]),tilt,h*.68)
        if stamp:
            # Impact marker follows the drawn head of the stake, near the ground plane.
            if kind not in self.impact_points:
                self.impact_points[kind]=self.frame(kind,IMPACT[kind],mark_only=True)
            x=float(self.impact_points[kind][0])
            if hit:
                paste(out,self.ground,(52,47),(x,258),0,effect*.91)
            for i,ch in enumerate(self.chips[:7]):
                e=max(0.,a-stamp)
                sign=-1 if i%2 else 1
                paste(out,ch,(ch.width/2,ch.height/2),(x+sign*e*(64+i*16),252-e*(84+10*i)+96*e*e),
                      sign*e*(4+i*.15),effect*(.93 if hit else .48))
        if hurt:
            for i,ch in enumerate(self.chips[:4]):
                p=core([292+i*11,105+i*14])+[(-1)**i*hurt*(14+i*6),12*hurt*hurt]
                paste(out,ch,(ch.width/2,ch.height/2),p,hurt*3,hurt*.79)
        if fall:
            weight=between(fall,.12,.87)
            for i,ch in enumerate(self.chips):
                d=(i/len(self.chips)-.5)
                e=pulse(fall,.13,.43,.98)
                x=307+d*144*weight;y=mix(147+(i%5)*15,251-(i%3)*4,weight)-27*e
                paste(out,ch,(ch.width/2,ch.height/2),(x,y),d*weight*9,min(.96,4*weight))
            paste(out,self.ground,(55,48),(310,258),0,pulse(fall,.35,.67,1)*.72)
        return out


def run(src,out,proof):
    guard=Guard(src)
    proof.mkdir(parents=True,exist_ok=True)
    (proof/"alpha-audit.json").write_text(json.dumps(guard.audit,indent=2))
    board=Image.new("RGB",(230*5,167*len(CLIPS)),"#454b53")
    pen=ImageDraw.Draw(board)
    m={"version":1,"profile":"boundary_guard","sourceCount":20,"complete":True,"pages":[],"clips":{}}
    size=2048
    page=Image.new("RGBA",(size,size))
    x=y=2;row=0
    def seal(height):
        nonlocal page,x,y,row
        if height>2:
            dst=out/f"foe-{len(m['pages'])}.webp"
            page.crop((0,0,size,height)).save(dst,"WEBP",quality=75,method=4)
            m["pages"].append(dict(src=dst.name,sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
        page=Image.new("RGBA",(size,size));x=y=2;row=0
    for j,(kind,total) in enumerate(CLIPS.items()):
        ts=(np.linspace(0,total,max(5,round(total*14)+1)).round(5).tolist() if out else [0,total*.25,total*.5,total*.75,total])
        times=sorted(set(ts+([IMPACT[kind]] if kind in IMPACT else [])))
        previews=[0,len(times)//4,min(range(len(times)),key=lambda i:abs(times[i]-IMPACT.get(kind,total*.5))),
                  len(times)*3//4,len(times)-1]
        frames=[]
        for i,t in enumerate(times):
            result=guard.frame(kind,t)
            if i in previews:
                xx=previews.index(i)*230;yy=j*167
                pic=result.crop((100,5,480,280)).resize((218,155),L)
                board.paste(pic,(xx,yy),pic)
                pen.text((xx+4,yy+153),f"{kind} {t:.2f}",fill="white")
            if not out:continue
            box=result.getchannel("A").point(lambda n:n if n>=8 else 0).getbbox()
            card=result.crop(box);w,h=card.size
            if x+w+3>size:
                y+=row+2;x=2;row=0
            if y+max(row,h)+3>size:
                seal(y+row+2)
            page.alpha_composite(card,(x,y))
            dx,dy=(np.asarray(box[:2])-G).astype(int).tolist()
            frames.append([float(t),len(m["pages"]),x,y,w,h,dx,dy])
            x+=w+2;row=max(row,h)
        m["clips"][kind]=dict(duration=total,impact=IMPACT.get(kind),frames=frames)
    board.save(proof/"proof.jpg",quality=91)
    if out:
        seal(y+row+2)
        assert 0<len(m["pages"])<=3
        (out/"foe.json").write_text(json.dumps(m,separators=(",",":"))+"\n")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("sources",type=Path);ap.add_argument("proof",type=Path);ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    if args.out:args.out.mkdir(parents=True,exist_ok=True)
    run(args.sources,args.out,args.proof)

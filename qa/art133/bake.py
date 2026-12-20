"""Build only optimized atlas frames; paths/hashes of source PNG stay private."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from quadruped import between, ik, mix, pulse, rotate, walk_paw

HERE = Path(__file__).parent
R = json.loads((HERE / "rig.json").read_text())
SIZE = tuple(R["canvas"])
G = np.array(R["ground"], float)
F, B, N, H, T = (np.array(R[k], float) for k in ("front", "rear", "neck", "head", "tail"))
PLATES = R["plates"]
SPEC = importlib.util.spec_from_file_location("mesh126", HERE.parent / "art126" / "bake.py")
mesh = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mesh)
mesh.RUNTIME = SIZE
L = Image.Resampling.LANCZOS
CLIPS = {"idle":1.6,"approach":.82,"ready":.9,"roar":.72,"incoming":.73,"heavy":1.02,"hurt":.50,"fall":.92}
IMPACT = {"incoming":.30,"heavy":.47}
NAMES = ("reference head_closed head_open neck_ruff torso_front torso_rear_pelvis leg_front_near "
         "leg_front_far leg_hind_near leg_hind_far paw_front_near paw_front_far paw_hind_near "
         "paw_hind_far tail ear_near ear_far ruff_fur eyes_glow dust_vfx").split()
ORDER = ("hind_far","front_far","hind_near","front_near")


def load(sources):
    layers, loose, audit = {}, {}, {}
    paths=sorted(sources.glob("*.png"))
    assert [p.name for p in paths] == [f"{i:02}_ridge_wolf_{k}.png" for i,k in enumerate(NAMES,1)]
    for key,path in zip(NAMES,paths):
        with Image.open(path) as im:
            assert im.format == "PNG" and im.size == (1024,1024) and im.mode == "RGBA", path
            a=im.getchannel("A")
            assert a.getextrema() == (0,255) and a.histogram()[0] > im.width*im.height*.15, path
            a=a.point(lambda n:0 if n<12 else n)
            box=a.getbbox()
            im.putalpha(a)
            loose[key]=im.crop(box)
        if key in PLATES:
            x,y,w,h=PLATES[key]
            layer=Image.new("RGBA",SIZE)
            layer.alpha_composite(loose[key].resize((w,h),L),(x,y))
            layers[key]=layer
        audit[key]={"bounds":box,"source_bytes":path.stat().st_size,"source_sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    return layers, loose, audit


def alpha(im, amount):
    t = im.copy()
    t.putalpha(t.getchannel("A").point(lambda x: round(x*max(0.,min(1.,amount)))))
    return t


class Wolf:
    def __init__(self, src):
        self.layers, self.loose, self.audit=load(src)
        self.dust=self.loose["dust_vfx"].resize((83,34), L)
        glow=self.loose["eyes_glow"]
        self.eye=glow.crop((glow.width//2,0,glow.width,glow.height)).resize((12,10),L)

    def motion(self, kind, t):
        a=t/CLIPS[kind]
        breath=math.sin(2*math.pi*a)
        prep=pulse(a,0,.47,1) if kind=="ready" else 0
        roar=pulse(a,.04,.48,.94) if kind=="roar" else 0
        hurt=pulse(a,0,.32,1) if kind=="hurt" else 0
        fall=between(a,.10,.95) if kind=="fall" else 0
        strike=kind in IMPACT
        contact=IMPACT[kind]/CLIPS[kind] if strike else 0
        crouch=pulse(a,0,.21,contact-.07) if strike else 0
        thrust=pulse(a,max(.15,contact-.21),contact,min(.83,contact+.30)) if strike else 0
        leap=pulse(a,max(.19,contact-.19),contact-.06,min(.74,contact+.13)) if strike else 0
        mileage=(78*(1-a) if kind=="approach" else 0)
        if kind=="approach":
            walk_blend=between(a,0,.10)*(1-between(a,.66,1))
            lift=(-3.+2.5*math.sin(2*math.pi*a*4))*walk_blend
        else: lift=0
        dx=mileage-(123 if kind=="heavy" else 91)*thrust+15*prep+18*hurt+27*fall
        dy=2*breath+lift+14*prep+11*crouch-(43 if kind=="heavy" else 30)*leap+15*hurt+76*fall
        angle=-.045*breath-.14*prep+.10*thrust-.14*hurt-.36*fall
        fp=F+np.array([dx,dy])+[-3*roar,3*crouch]
        bp=B+np.array([dx,dy])+[3*leap,-5*crouch]
        mouth=max(roar,pulse(a,contact-.13,contact,contact+.17) if strike else 0)
        return a, fp,bp, angle,mouth,prep,thrust,leap,hurt,fall,contact

    def frame(self, kind, t):
        a, fp,bp, angle,mouth,prep,thrust,leap,hurt,fall,contact=self.motion(kind,t)
        body=Image.new("RGBA",SIZE)
        front=lambda x:fp+rotate(np.asarray(x)-F,angle)
        rear=lambda x:bp+rotate(np.asarray(x)-B,angle*.76)
        parents={"front":front,"rear":rear}
        def part(name,pivot,to,turn=0.,opacity=1.):
            im=self.layers[name]
            if opacity<.999:im=alpha(im,opacity)
            body.alpha_composite(mesh.affine(im,np.asarray(pivot),np.asarray(to),turn))
        def dust(at,power):
            if power>.017:
                im=alpha(self.dust,power)
                body.alpha_composite(im,(round(at[0]-37),round(at[1]-26)))

        paths={}
        targets={}
        swing_start={"hind_far":.02,"front_far":.133,"hind_near":.246,"front_near":.359}
        for name in ORDER:
            leg=R["legs"][name]
            chain=np.asarray(leg["joints"],float)
            plant=np.array(leg["ground"],float)
            parent=parents[leg["parent"]]
            ankle=np.array(leg["ankle"],float)
            foot=plant.copy()
            toe=0.
            puff=0.
            if kind=="approach":
                start=swing_start[name]
                foot,swing=walk_paw(plant+[78,0],a,(start,start+.475),.15,39.,16. if "near" in name else 13.)
                if swing is not None:
                    toe=-.32*math.sin(math.pi*swing)
                for landing in (start+.15,start+.625):
                    puff=max(puff,pulse(a,landing,landing+.034,landing+.122)*.42)
            elif kind in IMPACT:
                # Rear toes push into the ground while the shoulders load.
                # Feet tuck in *air*, then touch down on a fixed world point.
                lead=-101 if kind=="heavy" else -75
                if "hind" in name: lead*=.83
                takeoff=contact-(.18 if "front" in name else .12)
                landing=contact+(.055 if "front" in name else .095)
                if takeoff<a<landing:
                    k=(a-takeoff)/(landing-takeoff)
                    foot=plant+[between(a,takeoff,landing)*lead,-math.sin(math.pi*k)*(64 if "front" in name else 48)]
                    toe=-.43*math.sin(math.pi*k)
                elif landing<=a<landing+.08:
                    foot=plant+[lead,0.]
                elif a>=landing+.08:
                    ret=between(a,landing+.08,1.0)
                    foot=plant+[lead*(1-ret),-17*math.sin(math.pi*ret)]
                    toe=.27*math.sin(math.pi*ret)
                puff=pulse(a,landing,landing+.065,landing+.25)*.69
                # A shallow crouch at the launch key contributes visible dust.
                if "hind" in name:puff=max(puff,pulse(a,takeoff-.05,takeoff+.015,takeoff+.13)*.30)
            elif fall:
                # Opposite side folds underneath; palm/paw stays level before impact.
                hinge=parent(chain[0])
                folded=hinge+[(-46 if "front" in name else 32),21 if "near" in name else 12]
                foot=mix(plant,folded,fall)
                toe=(.82 if "front" in name else -.64)*fall
            targets[name]=(chain, ankle, toe, foot, puff, plant)
        if kind in ("idle","approach","ready","roar","hurt"):
            # Lower shoulders/hips if a planted foot would exceed the limb
            # length. Keeping a world-space toe is more important than bob.
            lowering=[0.]
            for name,(chain,ankle,_,foot,_,plant) in targets.items():
                dest=foot+ankle-plant
                hip=parents[R["legs"][name]["parent"]](chain[0])
                reach=np.linalg.norm(chain[1]-chain[0])+np.linalg.norm(chain[2]-chain[1])-.15
                dx=abs(dest[0]-hip[0]);dy=dest[1]-hip[1]
                if dx<reach:
                    lowering.append(dy-math.sqrt(reach*reach-dx*dx))
            y=max(lowering)
            fp=fp+[0,y];bp=bp+[0,y]
        for name,(chain,ankle,toe,foot,puff,plant) in targets.items():
            parent=parents[R["legs"][name]["parent"]]
            desired=foot+(ankle-plant)
            joints=ik(chain,parent(chain[0]),desired)
            foot_actual=foot+(joints[2]-desired)
            paths[name]=(chain,joints,ankle,toe,foot_actual,puff)

        part("tail",T,rear(T),angle+.13*math.sin(2*math.pi*a-.4)+.48*fall+.1*thrust)
        for side in ORDER:
            chain,joints,pivot,toe,foot,puff=paths[side]
            if "far" in side:
                dust(foot,puff)
                part("paw_"+side,pivot,joints[2],toe)
                body.alpha_composite(mesh.skin(self.layers["leg_"+side],chain,joints))
        for side in ORDER:
            chain,joints,pivot,toe,foot,puff=paths[side]
            if "near" in side:
                dust(foot,puff)
                part("paw_"+side,pivot,joints[2],toe)
                body.alpha_composite(mesh.skin(self.layers["leg_"+side],chain,joints))
        part("torso_rear_pelvis",B,bp,angle*.76)
        part("torso_front",F,fp,angle)
        part("neck_ruff",N,front(N),angle+.06*prep-.05*thrust)
        part("ruff_fur",F,fp+[math.sin(a*2*math.pi-.4)*1.3,0],angle+.043*math.sin(a*2*math.pi-.8)+.065*thrust)
        neck=front(H)+[-12*thrust,-7*mouth]
        head_turn=angle+.13*prep+.21*mouth-.11*hurt+.08*math.sin(2*math.pi*a)
        head=lambda x:neck+rotate(np.asarray(x)-H,head_turn)
        far=np.array(R["earFar"]);near=np.array(R["earNear"])
        part("ear_far",far,head(far),head_turn+.14*math.sin(2*math.pi*a-.7)-.19*prep)
        if mouth>.42:
            part("head_open",H,neck,head_turn)
        else:
            part("head_closed",H,neck,head_turn)
        part("ear_near",near,head(near),head_turn-.12*math.sin(2*math.pi*a-.25)+.30*prep)
        if mouth>.18 and fall<.4:
            for x,y,z in [(183,140,.13),(204,141,.30)]:
                q=head([x,y]);body.alpha_composite(alpha(self.eye,z*mouth),(round(q[0]-6),round(q[1]-5)))
        if fall>.35:
            # At the settled pose the authored body silhouette touches the same plane.
            box=body.getchannel("A").point(lambda n:n if n>52 else 0).getbbox()
            flat=Image.new("RGBA",SIZE)
            drop=between(fall,.35,.93)
            b=body.crop(box)
            # Side roll foreshortens height as the flanks contact the ground.
            b=b.resize((round(b.width*(1+.07*drop)),round(b.height*(1-.37*drop))),L)
            x=box[0]-round((b.width-(box[2]-box[0]))*.4)
            y=round(mix(box[1],G[1]-b.height,drop))
            flat.alpha_composite(b,(x,y))
            if .56<fall<.96:
                im=alpha(self.dust,pulse(fall,.56,.69,.96)*.48)
                flat.alpha_composite(im,(round(x+b.width*.28),int(G[1])-23))
            body=flat
        return body


def render(src,out,proof):
    beast=Wolf(src)
    proof.mkdir(parents=True,exist_ok=True)
    (proof/"alpha-audit.json").write_text(json.dumps(beast.audit,indent=2))
    board=Image.new("RGB",(250*5,146*len(CLIPS)),"#454b53")
    pen=ImageDraw.Draw(board)
    m={"version":1,"profile":"slope_wolf","sourceCount":20,"complete":True,"pages":[],"clips":{}}
    size=2048
    page=Image.new("RGBA",(size,size))
    x=y=2;row=0
    def seal():
        nonlocal page,x,y,row
        if row:
            dst=out/f"foe-{len(m['pages'])}.webp"
            page.crop((0,0,size,y+row+2)).save(dst,"WEBP",quality=75,method=4)
            m["pages"].append(dict(src=dst.name,sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
        page=Image.new("RGBA",(size,size))
        x=y=2;row=0
    for j,(kind,total) in enumerate(CLIPS.items()):
        if not out:
            times=sorted(set([0.,total/4,IMPACT.get(kind,total/2),total*.75,total]))
        else:
            times=sorted(set(np.linspace(0,total,max(5,round(total*14)+1)).round(5).tolist()
                         + ([IMPACT[kind]] if kind in IMPACT else [])))
        previews=[0,len(times)//4,min(range(len(times)),key=lambda i:abs(times[i]-IMPACT.get(kind,total*.5))),
                  len(times)*3//4,len(times)-1]
        frames=[]
        for i,t in enumerate(times):
            result=beast.frame(kind,t)
            if i in previews:
                xx=previews.index(i)*250;yy=j*146
                pic=result.crop((70,83,495,279)).resize((242,112),L)
                board.paste(pic,(xx,yy+9),pic)
                pen.text((xx+5,yy+126),f"{kind} {t:.2f}",fill="white")
            if not out:continue
            box=result.getchannel("A").point(lambda n:n if n>=8 else 0).getbbox()
            card=result.crop(box)
            w,h=card.size
            if x+w+3>size:
                y+=row+2;x=2;row=0
            if y+max(row,h)+3>size:
                # Include rows that were completed just before overflow.
                if not row:
                    row=-2
                seal()
            page.alpha_composite(card,(x,y))
            dx,dy=(np.asarray(box[:2])-G).astype(int).tolist()
            frames.append([float(t),len(m["pages"]),x,y,w,h,dx,dy])
            x+=w+2;row=max(row,h)
        m["clips"][kind]=dict(duration=total,impact=IMPACT.get(kind),frames=frames)
    board.save(proof/"proof.jpg",quality=92)
    if out:
        seal()
        assert 0<len(m["pages"])<=3
        (out/"foe.json").write_text(json.dumps(m,separators=(",",":"))+"\n")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("sources",type=Path)
    ap.add_argument("proof",type=Path)
    ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    if args.out:args.out.mkdir(parents=True,exist_ok=True)
    render(args.sources,args.out,args.proof)

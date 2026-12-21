"""Bake the 26 private Bellringer sources into the optimized SHR-140 v1 atlas."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "art133"))
from quadruped import between, ik, polar, pulse, rotate

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "art140"))
from bake import draw, trimmed

NAMES = """head jaw eyes_glow neck torso pelvis upper_arm_far forearm_far hand_far
upper_arm_near forearm_near hand_near thigh_far shin_far foot_far thigh_near shin_near
foot_near weapon cloth_front cloth_back hanging_elements decor phase2_overlay phase3_overlay impact_vfx""".split()
L = Image.Resampling.LANCZOS
CANVAS = (455, 430)
GROUND = np.array((225., 370.))
CORE = np.array((250., 213.))
COORD_SCALE = .8
# Frame space; attachments below are authored against the cropped, real pixels.
BOX = {
    "head": (194,31,104,121), "neck": (207,102,81,69), "torso": (177,114,142,125),
    "pelvis": (200,206,113,78), "cloth_back": (243,204,86,111),
    "cloth_front": (204,226,74,96), "hanging_elements": (234,224,79,79), "decor": (224,218,49,61),
}
SIZES = {
    "jaw": (40,32), "eyes_glow": (39,15), "foot_far": (66,62), "foot_near": (71,65),
    "hand_far": (53,26), "hand_near": (64,43), "weapon": (138,144),
    "phase2_overlay": (136,140), "impact_vfx": (188,112),
}
CHAINS = {
    "leg_far": ([(225,239),(188,283),(204,330)], ("thigh_far","shin_far"),
                ((.64,.18,.38,.79),(.62,.15,.25,.84)), (51,39)),
    "leg_near": ([(277,236),(251,287),(278,332)], ("thigh_near","shin_near"),
                 ((.67,.17,.38,.77),(.63,.13,.29,.86)), (52,41)),
    "arm_far": ([(205,149),(178,193),(154,234)], ("upper_arm_far","forearm_far"),
                ((.68,.19,.25,.78),(.70,.18,.25,.84)), (49,36)),
    "arm_near": ([(280,146),(310,189),(289,241)], ("upper_arm_near","forearm_near"),
                 ((.65,.18,.34,.82),(.67,.16,.28,.84)), (57,44)),
}
CLIPS = {
    "idle":1.65,"idle2":1.53,"idle3":1.42,
    "ready":.90,"ready2":.92,"ready3":.83,
    "incoming":.89,"incoming2":.96,"incoming3":.92,
    "heavy":1.22,"heavy2":1.24,"heavy3":1.28,
    "guard":.72,"guard2":.73,"guard3":.79,
    "transition2":1.01,"transition3":1.07,"hurt":.54,"stun":.78,"fall":1.30,
}
HITS = {"incoming":.39,"incoming2":.43,"incoming3":.37,"heavy":.64,"heavy2":.67,"heavy3":.69}

class Bell:
    def __init__(self, src: Path):
        self.parts, self.audit, self.segments = {}, {}, {}
        for i, key in enumerate(NAMES, 1):
            self.parts[key], self.audit[key] = trimmed(src / f"{i:02}_{key}.png")
        for key, (*_, w, h) in BOX.items():
            self.parts[key] = self.parts[key].resize((w, h), L)
        for key, size in SIZES.items():
            self.parts[key] = self.parts[key].resize(size, L)
        # 25 contains an entire alternate boss. Only its disconnected edge
        # sparks are eligible for a transition; do not composite the figure.
        edge = self.parts["phase3_overlay"]
        self.parts["phase3_left"] = edge.crop((0, int(edge.height*.27), int(edge.width*.17), int(edge.height*.81))).resize((31,94),L)
        self.parts["phase3_right"] = edge.crop((int(edge.width*.89), int(edge.height*.25), edge.width, int(edge.height*.80))).resize((27,89),L)
        for bones,names,axes,widths in CHAINS.values():
            for n,axis,w in zip(names,axes,widths):
                img = self.parts[n].copy()
                img.thumbnail((115,115), L)
                q = np.array(img.size)*axis[:2]
                r = np.array(img.size)*axis[2:]
                canvas = Image.new("RGBA",(237,237))
                anchor = np.array((67,116))
                draw(canvas,img,q,anchor,-polar(r-q))
                extent = canvas.getchannel("A").getbbox()
                assert extent
                self.segments[n] = (canvas.crop(extent),anchor-extent[:2],math.hypot(*(r-q)),w)

    def frame(self, clip, t):
        a = t / CLIPS[clip]
        phase = int(clip[-1]) if clip[-1].isdigit() else 1
        stem = clip.rstrip("23")
        power = phase-1
        br = math.sin(2*math.pi*a)*(1 if stem in {"idle","ready"} else .28)
        sway = math.sin(2*math.pi*a+.57)
        stamp = HITS.get(clip, 0) / CLIPS[clip]
        heavy = stem == "heavy"
        wind = pulse(a,0,stamp*.50,stamp) if stamp else 0
        blow = pulse(a,stamp*.44,stamp,min(.96,stamp+.34)) if stamp else 0
        trail = pulse(a,stamp,stamp+.14,min(1,stamp+.42)) if stamp else 0
        brace = pulse(a,0,.33,1) if stem=="guard" else 0
        ready = pulse(a,0,.47,1) if stem=="ready" else 0
        hurt = pulse(a,0,.19,1) if stem=="hurt" else 0
        stun = pulse(a,0,.24,.98) if stem=="stun" else 0
        rise = pulse(a,0,.39,.99) if stem=="transition" else 0
        fall = between(a,.13,.91) if stem=="fall" else 0
        stumble = pulse(a,0,.14,.56) if stem=="fall" else 0

        sweep=(pulse(a,stamp*.26,stamp,min(.99,stamp+.25))
               if phase==2 and stem=="incoming" else 0)
        overhead=wind if phase==3 and heavy else 0
        root_shift = np.array((
            14*wind-(21+6*power+12*heavy)*blow-14*sweep+17*hurt+8*stun+9*stumble-54*fall,
            br*(3+power)+8*brace+5*ready+12*wind+17*blow-12*rise+13*stun+12*stumble+89*fall,
        ))
        turn = .020*br+.16*wind+.06*overhead-(.15+.04*power)*blow-.12*sweep+.13*hurt+.15*stun-.10*brace+.08*rise+.06*stumble-1.42*fall
        root = lambda p: CORE + root_shift + rotate(np.asarray(p)-CORE,turn)
        out = Image.new("RGBA",CANVAS)

        def place(key, pin, p, angle=0, opacity=1, sx=1, sy=1):
            draw(out,self.parts[key],pin,p,angle,opacity,sx,sy)

        def part(key, swivel=0, delta=(0,0), alpha=1, pivot=None, scale_y=1):
            x,y,w,h=BOX[key]
            pin=pivot if pivot else (w*.5,h*.45)
            place(key,pin,root(np.array([x,y])+pin)+delta,turn+swivel,alpha,1,scale_y)

        def path(key,end):
            joints = np.array(CHAINS[key][0])
            return ik(joints,root(joints[0]),np.asarray(end))

        def limb(key, points):
            _,names,_,_=CHAINS[key]
            # Draw distal then proximal: wrapped cloth conceals the overlaps.
            for j in (1,0):
                img,pin,natural,w=self.segments[names[j]]
                vector=points[j+1]-points[j]
                longitudinal=math.hypot(*vector)/natural
                draw(out,img,pin,points[j],polar(vector),1,max(.60,longitudinal*1.07),w/img.height)

        # A late phase-III stomp lifts only the near boot; both soles are
        # locked to the authored floor after contact, except the collapse.
        part("cloth_back",.085*sway+.24*wind-.25*trail,pivot=(38,8))
        for side in ("far","near"):
            name="leg_"+side
            lift = (13*wind+7*rise) if side=="near" and phase==3 else 0
            knee_fall = (10 if side=="near" else -15)*fall
            target = np.array(CHAINS[name][0][-1])+[knee_fall,-lift+1*fall]
            joints = path(name,target)
            # Extend within the folded boot cuff during the fall, never leave
            # a sprite hanging at the unattainable target of a clamped IK.
            boot = self.parts["foot_"+side]
            place("foot_"+side,(boot.width*.70,boot.height*.29),joints[-1],(.28 if side=="near" else -.18)*fall)
            limb(name,joints)

        far = path("arm_far",root(CHAINS["arm_far"][0][-1])+[-22*brace-14*blow-49*fall,-20*wind-23*ready-18*rise-87*fall])
        limb("arm_far",far)
        place("hand_far",(46,12),far[-1],turn+.3*brace-.17*wind)
        part("pelvis")
        part("torso",scale_y=1+.022*br)
        part("cloth_front",.065*sway+.21*wind-.19*trail,pivot=(36,8))
        part("hanging_elements",.135*sway+.32*wind-.39*trail,pivot=(36,7),alpha=.88)
        part("decor",-.12*sway-.25*wind+.40*trail,pivot=(27,7),alpha=.96)

        near_delta = np.array((
            (21+8*power)*wind-(35+8*power)*blow-18*brace,
            -(43+14*heavy+8*power)*wind-12*overhead+(15+14*heavy)*blow-12*sweep-29*brace-22*rise,
        ))
        near = path("arm_near",root(CHAINS["arm_near"][0][-1])+near_delta)
        limb("arm_near",near)
        hand_angle = turn+.30*wind-.31*blow+.15*stun
        wrist_pin=np.array((53,15))
        grip=near[-1]+rotate(np.array([24,24])-wrist_pin,hand_angle)
        weapon=self.parts["weapon"]
        weapon_pin=np.array([33.,109.])
        head_vector=np.array([121.,24.])-weapon_pin
        hit_y=GROUND[1]-16
        hit_angle=-math.pi-math.asin(max(-.25,min(.91,(hit_y-grip[1])/math.hypot(*head_vector))))
        target=-2.45 + .14*power + .08*br + .98*wind + .28*overhead + .56*brace + .40*rise - .42*fall
        if stamp:
            contact=hit_angle if heavy else -2.96+.49*sweep+.10*power
            target += (contact-target)*blow
        weapon_angle=target-polar(head_vector)
        place("weapon",weapon_pin,grip,weapon_angle)
        # The same wrist transform moves the actual closed knuckles over the
        # shaft. No loose/floating weapon or secondary mirrored hand.
        place("hand_near",wrist_pin,near[-1],hand_angle)

        part("neck",.035*br)
        pin=np.array((47,103))
        head= root(np.array(BOX["head"][:2])+pin)
        angle=turn*.75+.050*wind-.14*blow+.13*stun-.05*rise
        # An independently moving lower chin behind the integrated hood.
        place("jaw",(25,17),head+rotate(np.array([-16.,-15.+max(0.,2*br+5*rise+4*blow)]),angle),angle,0.64)
        place("head",pin,head,angle)
        place("eyes_glow",(19,7),head+rotate(np.array([-13.,-52.]),angle),angle,
              (.23+.12*power+.16*wind+.29*rise-.18*stun)*(1-fall))
        if phase>=2 and fall<.95:
            place("phase2_overlay",(68,70),root((248,182)),turn*.52,.14+.11*power+.19*rise+.10*wind)
        if phase==3 and rise>.02:
            place("phase3_left",(16,43),root((166-16*rise,191)),turn,.80*rise)
            place("phase3_right",(14,43),root((318+13*rise,176)),turn,.75*rise)
        if stun>.02:
            place("phase2_overlay",(68,70),head+[1,-64],angle+.4*a,.45*stun,.29,.26)

        if heavy and stamp and (trail>.01 or abs(a-stamp)<.00001):
            weapon_hit=grip+rotate(head_vector,weapon_angle)
            age=max(0.,(a-stamp)/(1-stamp))
            place("impact_vfx",(94,67),(weapon_hit[0],GROUND[1]+1),0,
                  (1-between(age,.01,.75))*(.74+.11*power),min(.48+age*(1.55 if heavy else 1.07), max(.35,(weapon_hit[0]-1)/94)),.45+age*.51)
        elif fall>.7:
            dust=pulse(a,.62,.83,1)
            place("impact_vfx",(94,67),(GROUND[0]-34,GROUND[1]+9),0,.41*dust,1.08+.5*dust,.54)
        return out

def bake(src, out, proof):
    rig=Bell(src)
    out.mkdir(parents=True,exist_ok=True)
    proof.mkdir(parents=True,exist_ok=True)
    (proof/"alpha-audit.json").write_text(json.dumps(rig.audit,indent=2))
    sheet=Image.new("RGB",(900,len(CLIPS)*153),"#393733")
    d=ImageDraw.Draw(sheet)
    m={"version":1,"profile":"bellringer","sourceCount":26,"complete":True,"pages":[],"clips":{}}
    n=2048
    page=Image.new("RGBA",(n,n))
    x=y=2;row=0
    def seal():
        nonlocal page,x,y,row
        dest=out / f"foe-{len(m['pages'])}.webp"
        page.crop((0,0,n,y+row+2)).save(dest,"WEBP",quality=81,method=4)
        m["pages"].append({"src":dest.name,"sha256":hashlib.sha256(dest.read_bytes()).hexdigest()})
        page=Image.new("RGBA",(n,n));x=y=2;row=0
    for i,(name,duration) in enumerate(CLIPS.items()):
        mark=HITS.get(name)
        for j,t in enumerate((0,duration*.23,mark or duration*.50,duration*.75,duration)):
            im=rig.frame(name,t);im.thumbnail((175,134),L)
            sheet.paste(im,(j*180,i*153),im)
            d.text((j*180+4,i*153+135),f"{name} {t:.2f}",fill="#fff9e7")
        times=sorted(set(np.linspace(0,duration,max(6,round(duration*8)+1)).round(5).tolist()+([mark] if mark else [])))
        frames=[]
        for t in times:
            im=rig.frame(name,t)
            bbox=im.getchannel("A").getbbox()
            assert bbox
            im=im.crop(bbox).resize(tuple(max(1,round(z*COORD_SCALE)) for z in (bbox[2]-bbox[0],bbox[3]-bbox[1])),L)
            w,h=im.size
            if x+w+2>n:x=2;y+=row+2;row=0
            if y+max(row,h)+2>n:seal()
            page.alpha_composite(im,(x,y))
            frames.append([float(t),len(m["pages"]),x,y,w,h,int(608-GROUND[0]+bbox[0]),int(579-GROUND[1]+bbox[1])])
            x+=w+2;row=max(row,h)
        m["clips"][name]={"duration":duration,"impact":mark,"frames":frames}
    seal();assert len(m["pages"])<=6
    (out/"foe.json").write_text(json.dumps(m,separators=(",",":"))+"\n")
    sheet.save(proof/"bell-compositions.jpg",quality=92)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("sources",type=Path);p.add_argument("out",type=Path);p.add_argument("proof",type=Path)
    a=p.parse_args();bake(a.sources,a.out,a.proof)

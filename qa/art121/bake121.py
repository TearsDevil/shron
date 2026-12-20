"""Compose real SHR-ART-053 plates using 115's continuous mesh. Do not copy source art to runtime."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy.ndimage import map_coordinates

CONTRACT = json.loads(Path(__file__).with_name("rig121.json").read_text())
J = {k: np.array(v, dtype=float) for k,v in CONTRACT["joints"].items()}
P = CONTRACT["plates"]
IMPACT = {"incoming": .73, "heavy": 1.04}
DURATION = {"idle": 1.65, "incoming": 1.42, "heavy": 1.85, "hurt": .84, "fall": 2.12}
# time, movement, counter-rotation of the neck, and separate arm targets.
KEYS = {
 "incoming": [(0,0,0,0,0, 0,0,0,0),(.28,6,9,.11,-.10, 4,-22,-9,-39),
              (.50,0,14,.22,-.13, 9,-45,-27,-51),(.73,-29,14,-.27,.12, -65,-34,-54,-42),
              (.93,-23,14,-.18,.06, -45,-16,-30,-16),(1.42,0,0,0,0, 0,0,0,0)],
 "heavy": [(0,0,0,0,0, 0,0,0,0),(.31,10,9,.10,-.18, 18,-34,5,-29),
           (.61,9,13,.13,-.25, 16,-46,3,-50),(.88,-9,16,-.16,.19, -7,-28,-8,-39),
           (1.04,-27,13,-.31,.28, -35,-17,-26,-39),(1.25,-22,14,-.20,.12, -19,-7,-13,-19),
           (1.54,-8,8,-.08,.04, -9,-7,-6,-10),(1.85,0,0,0,0, 0,0,0,0)],
 "hurt": [(0,0,0,0,0, 0,0,0,0),(.16,14,9,.25,.13, 20,-18,1,-29),
          (.32,13,16,.20,.08, 20,-11,0,-13),(.57,5,5,.06,-.02, 6,-6,0,-4),(.84,0,0,0,0, 0,0,0,0)],
 "fall": [(0,0,0,0,0, 0,0,0,0),(.24,14,12,.23,.13, 20,-23,5,-21),
          (.53,24,44,.41,.13, 18,-19,20,-21),(.89,34,81,.69,.11, 12,-7,31,-12),
          (1.23,31,124,1.26,.09, 14,12,16,16),(1.63,30,143,1.53,.08, 15,21,6,23),
          (1.93,31,145,1.53,.00, 13,24,8,24),(2.12,31,145,1.53,.00,13,24,8,24)],
}

def smooth(v):
 v=max(0.,min(1.,v)); return v*v*(3.-2.*v)

def phase(t,a,b):return smooth((t-a)/(b-a))

def wave(t,a,b,c):return phase(t,a,b)*(1-phase(t,b,c))

def pose(k,t):
 if k=="idle":
  w=math.sin(t/DURATION[k]*math.tau)
  return [w*.55,w*1.35,w*.015,-w*.027,w*.24,w*.62,-w*.43,w*.71]
 rows=KEYS[k]
 for a,b in zip(rows,rows[1:]):
  if t<=b[0]:
   v=phase(t,a[0],b[0]); return np.array(a[1:])*(1-v)+np.array(b[1:])*v
 return rows[-1][1:]

def inspect(src):
 images={}; info={}
 for path in sorted(src.glob("*.png")):
  m=re.fullmatch(r"(0[1-9]|1[0-8])_piyavochnik_.*\.png",path.name,re.I)
  if not m:continue
  n=m[1]; role=CONTRACT["parts"][n]
  if role in images:raise ValueError(f"Duplicate source role {role}")
  with Image.open(path) as im:
   if im.format!="PNG" or im.mode!="RGBA" or im.size!=(1024,1024):
    raise ValueError(f"Unexpected format: {path.name}")
   im.load(); a=im.getchannel("A")
   box=a.point(lambda n:255 if n>16 else 0).getbbox()
   if not box or a.getextrema()!=(0,255) or sum(a.histogram()[:17])<im.width*im.height*.10:
    raise ValueError(f"Missing usable alpha: {path.name}")
   images[role]=im.crop(box)
   info[n]={"name":path.name,"role":role,"size":[1024,1024],"bounds":list(box),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
 if len(images)!=18:raise ValueError(f"Missing real layers: {set(CONTRACT['parts'].values())-images.keys()}")
 return images,info

def sheetwarp(im,x_shift):
 ar=np.asarray(im,dtype=np.float32); ar[:,:,:3]*=ar[:,:,3:4]/255.
 yy,xx=np.mgrid[:im.height,:im.width].astype(np.float32)
 out=np.stack([map_coordinates(ar[:,:,n],[yy,xx-x_shift[:,None]],order=1,mode="constant",cval=0,prefilter=False) for n in range(4)],-1)
 out[:,:,:3]*=255/np.maximum(1,out[:,:,3:4])
 return Image.fromarray(np.uint8(np.clip(out,0,255)))

class Rig:
 def __init__(self,src,mesh):
  spec=importlib.util.spec_from_file_location("mesh115",mesh)
  self.m=importlib.util.module_from_spec(spec); spec.loader.exec_module(self.m)
  self.m.J=J; self.m.LAYERS={**P}
  sources,self.audit=inspect(src)
  self.reference=sources["assembled"].resize((352,480),Image.Resampling.LANCZOS)
  art=self.m.BeastArt.__new__(self.m.BeastArt); art.img={};art.meshes={}
  self.art=art
  # The left-facing inserted fingers and foot are each independently registered.
  # Mesh layers are aligned laterally before the continuous deformation pass.
  sources["leeches_near"]=sources["leeches_arms"].crop((0,160,301,506))
  sources["leeches_far"]=sources["leeches_arms"].crop((301,0,652,506))
  self.proboscis=sources["proboscis"]
  for k,(_,_,w,h) in P.items():
   source=sources[k]
   if k=="foot_far":source=source.rotate(14,Image.Resampling.BICUBIC,expand=True); source=source.crop(source.getbbox())
   if k=="hand_near":source=source.rotate(29,Image.Resampling.BICUBIC,expand=True);source=source.crop(source.getbbox())
   fit=CONTRACT["registrations"].get(k)
   if fit:
    pad=24;x,y,*_=P[k]; w+=pad*2;self.m.LAYERS[k]=(x-pad,y,w,h)
    plate=Image.new("RGBA",(w*2,h*2));plate.alpha_composite(source.resize((2*fit["w"],2*h),Image.Resampling.LANCZOS),(pad*2,0))
    c=np.array(fit["x"])
    art.img[k]=sheetwarp(plate,2*np.interp(np.linspace(0,1,h*2),c[:,0],c[:,1]))
    art.meshes[k]=art.make_mesh(k)
   else:art.img[k]=source.resize((2*w,2*h),Image.Resampling.LANCZOS)

 def frame(self,k,t,preview=False):
  m=self.m; dx,dy,tilt,look,nx,ny,fx,fy=pose(k,t)
  root=J["hip"]+[dx,dy]
  core=lambda v:root+m.rot(np.asarray(v)-J["hip"],tilt)
  fall=phase(t,.58,1.63) if k=="fall" else 0
  open_=phase(t,.34,.81)*(1-phase(t,1.13,1.47)) if k=="heavy" else wave(t,.28,.67,1.09)*.70 if k=="incoming" else 0
  offset=np.array([385,260]); s=CONTRACT["reference"]["sceneScale"]
  world=np.array(CONTRACT["reference"]["sceneOrigin"])-offset
  canvas=Image.new("RGBA",(450,365))
  if preview:
   s=1.; world=np.array([116,22]);offset=np.zeros(2,dtype=int);canvas=Image.new("RGBA",(667,590))
  p=lambda xy:world+np.asarray(xy)*s
  def rigid(key,pivot,target,a,im=None,xdelta=0):
   x,y,*_=m.LAYERS[key]
   sp,delta=m.transform(self.art.img[key] if im is None else im,(np.asarray(pivot)-[x+xdelta,y])*2,s*.5,a)
   canvas.alpha_composite(sp,tuple(np.rint(p(target)+delta).astype(int)))
  def limb(key,pts):
   im,xy=self.art.deform(key,pts,p);canvas.alpha_composite(im,xy)
  def solve(key,delta,anchored):
   a,b,c=J[key]; ac=c-a;ab=b-a; bend=1 if ac[0]*ab[1]-ac[1]*ab[0]>0 else -1
   pts=m.ik(core(a),(c if anchored else core(c))+delta,(a,b,c),bend)
   if anchored and fall:
    kn,ft=(.7,.45) if key=="near_l" else (.24,.22)
    d=[]; org=[b-a,c-b]
    for v0,theta in zip(np.diff(pts,axis=0),(kn,ft)):
     ang=m.angle(v0)
     ang+=fall*math.atan2(math.sin(theta-ang),math.cos(theta-ang))
     d.append(m.rot([np.linalg.norm(org[len(d)]),0],ang))
    pts=np.array([pts[0],pts[0]+d[0],pts[0]+d[0]+d[1]])
   return pts
  step=0
  if k in IMPACT:
   a=IMPACT[k];step=phase(t,a-.24,a-.05)*(1-phase(t,a+.24,DURATION[k]-.12))
  arms={"near":solve("near_a",[nx,ny],False),"far":solve("far_a",[fx,fy],False)}
  legs={"near":solve("near_l",[-21*step,-5*step],True),"far":solve("far_l",[0,0],True)}
  cycle=math.tau*t/DURATION["idle"] if k=="idle" else t*10.4
  flutter=(1-fall*.94)*math.sin(cycle)
  def arm(side):
   key="arm_"+side; limb(key,arms[side])
   a,b,c=arms[side];rest=J[side+"_a"]
   angle=m.angle(c-b)-m.angle(rest[2]-rest[1])
   rigid("hand_"+side,rest[2],c,angle*.83)
   mid=(rest[1]+rest[2])*.5;goal=(b+c)*.5
   f=.022*math.sin(cycle*1.28+(.25 if side=="far" else .70))*(1-fall)
   rigid("leeches_"+side,mid,goal,angle+f)
  def leg(side):
   limb("leg_"+side,legs[side])
   rigid("foot_"+side,J[side+"_l"][2],legs[side][2],-.3*fall+.08*step*(side=="near"))
  arm("near"); leg("near"); leg("far")
  rigid("pelvis",J["hip"],root,tilt)
  rigid("torso",J["hip"],root,tilt)
  # The net is independent of the body and bends with a soft phase lag.
  raw=self.art.img["net"].copy(); pad=9
  ar=np.asarray(raw,dtype=np.float32).copy(); ar[:,:,3]*=(.56+.38*np.linspace(0,1,raw.height))[:,None]
  raw=Image.fromarray(np.uint8(ar))
  net=Image.new("RGBA",(raw.width+2*pad,raw.height));net.alpha_composite(raw,(pad,0))
  drag=flutter*2.9+math.sin(cycle-.45)*step*2.3
  net=sheetwarp(net,drag*np.linspace(0,1,net.height)**1.4)
  rigid("net",J["hip"],root,tilt,net,-pad/2)
  rigid("leeches_torso",J["hip"],root+[flutter*.78,math.sin(cycle-.73)*.92],tilt+flutter*.017)
  arm("far")
  # Swap two matched original heads; open head has its own highlights, teeth and silhouette.
  head="head_open" if open_>.49 else "head_closed"
  headtilt=tilt+look
  rigid(head,J["neck"],core(J["neck"]),headtilt)
  if k=="heavy":
   strike=wave(t,.81,1.04,1.29)
   if strike>.025:
    mouth=core(J["neck"])+m.rot(np.array(CONTRACT["mouth"])-J["neck"],headtilt)
    src=self.proboscis; length=36.+strike*100
    width=max(4,round(length*s)); height=max(4,round((36+strike*29)*s))
    im=src.resize((width,height),Image.Resampling.LANCZOS)
    im.putalpha(im.getchannel("A").point(lambda a:round(a*min(1,strike*5))))
    pos=p(mouth)-[width*.91,height*.49]
    canvas.alpha_composite(im,tuple(np.rint(pos).astype(int)))
  if fall:
   b=canvas.getchannel("A").point(lambda n:255 if n>55 else 0).getbbox()
   if b:
    target=(CONTRACT["reference"]["groundY"]-offset[1]) if not preview else 501
    offset[1]+=round((target-b[3])*(1 if b[3]>target else fall))
    if not preview:offset[0]-=round(max(0,offset[0]+b[2]-786)*fall)
    else:
     shifted=Image.new("RGBA",canvas.size);shifted.alpha_composite(canvas,tuple(offset));canvas=shifted
  return canvas,offset,legs

def bake(rig,dest):
 dest.mkdir(exist_ok=True,parents=True)
 size=1536; x=y=2;row=0;page=Image.new("RGBA",(size,size))
 out={"version":1,"profile":"pilot_leech","complete":True,"sourceCount":18,"pages":[],"clips":{}}
 def seal():
  nonlocal x,y,row,page
  if row:
   name=f"foe-{len(out['pages'])}.webp";path=dest/name
   page.crop((0,0,size,y+row+2)).save(path,"WEBP",quality=76,method=4,exact=False)
   out["pages"].append({"src":name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
  x=y=2;row=0;page=Image.new("RGBA",(size,size))
 for k,duration in DURATION.items():
  n=math.ceil(duration*12)
  tlist=sorted(set([round(i*duration/n,6) for i in range(n+1)]+([IMPACT[k]] if k in IMPACT else [])))
  frames=[]
  for t in tlist:
   im,xy,legs=rig.frame(k,t)
   box=im.getchannel("A").point(lambda a:255 if a>=6 else 0).getbbox()
   if not box:raise ValueError(f"Empty frame {k} at {t}")
   x0,y0,x1,y1=box
   im=im.crop(box).resize((max(1,round((x1-x0)*.8)),max(1,round((y1-y0)*.8))),Image.Resampling.LANCZOS)
   w,h=im.size
   if x+w+2>size:
    if y+row+h+5>size:seal()
    else:y+=row+2;x=2;row=0
   if y+max(row,h)+2>size:seal()
   page.alpha_composite(im,(x,y))
   frames.append([t,len(out["pages"]),x,y,w,h,int(xy[0]+x0),int(xy[1]+y0)])
   x+=w+2;row=max(row,h)
  out["clips"][k]={"duration":duration,"impact":IMPACT.get(k),"frames":frames}
  print(k,len(frames),flush=True)
 seal()
 if len(out["pages"])>6:raise ValueError("Exceeded runtime atlas limit")
 (dest/"foe.json").write_text(json.dumps(out,separators=(",",":"))+"\n")

def proof(rig,fp):
 keys=[("idle",.05),("incoming",.73),("heavy",1.04),("hurt",.16),("fall",1.96)]
 w,h=350,430;sheet=Image.new("RGB",(w*(len(keys)+1),h+30),"#303a32"); d=ImageDraw.Draw(sheet)
 ref=rig.reference.copy();ref.thumbnail((w-10,h-10));sheet.paste(ref,((w-ref.width)//2,(h-ref.height)//2),ref);d.text((12,h+7),"source reference",fill="white")
 for i,(k,t) in enumerate(keys,1):
  im,_,_=rig.frame(k,t,preview=True);im=im.crop((0,0,667,569))
  im.thumbnail((w,h));sheet.paste(im,(i*w+(w-im.width)//2,0),im)
  d.text((i*w+12,h+7),f"{k} {t:.2f}",fill="white")
 sheet.save(fp,quality=91)

def cli():
 p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("mesh115",type=Path)
 p.add_argument("--dest",type=Path);p.add_argument("--preview",type=Path);p.add_argument("--audit",type=Path);a=p.parse_args()
 rig=Rig(a.source,a.mesh115)
 if a.audit:a.audit.write_text(json.dumps({"input":rig.audit,"reserve":"18 drain; not shipped","proof":"independently registered plates"},indent=2)+"\n")
 if a.preview:proof(rig,a.preview)
 if a.dest:bake(rig,a.dest)

if __name__=="__main__":cli()

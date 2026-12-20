"""Bake the fictional Hunter's measured puppet, using the established fabric mesh."""
import argparse,hashlib,importlib.util,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageEnhance

ROOT=Path(__file__).parent
R=json.loads((ROOT/"rig.json").read_text())
spec=importlib.util.spec_from_file_location("mesh126",ROOT.parent/"art126"/"bake.py")
mesh=importlib.util.module_from_spec(spec);spec.loader.exec_module(mesh)
mesh.SIZE=tuple(R["canvas"]);mesh.RUNTIME=tuple(R["runtime"])
SIZE=mesh.SIZE;FULL=mesh.RUNTIME; L=Image.Resampling.LANCZOS
P=R["parts"]; A={k:np.asarray(p,float) for k,p in R["anchors"].items()}
J={k:np.asarray(val["bind"],float) for k,val in R["chains"].items()}
SRC={k:np.asarray(val["source"],float) for k,val in R["chains"].items()}
PAD=np.asarray(R["offset"]);G=np.asarray(R["ground"])+PAD
ORIGIN=np.asarray(R["sceneGround"]);S=R["scale"]
ROOTPOINT=np.asarray(R["root"]);NECK=np.asarray(R["neck"])
CLIPS={"idle":1.55,"ready":1.35,"incoming":1.43,"heavy":1.93,"evade":1.12,"hurt":.90,"fall":1.82}
IMPACT={"incoming":.73,"heavy":1.04}
NAMES=["reference","head_masked","torso","pelvis_belt","arm_near","arm_far","hand_near_grip","hand_far","leg_near",
       "leg_far","foot_near","foot_far","bone_hook","rope_coiled","rope_segment","cloak_back","reeds_front","belt_traps","eyes_glow","net_open"]
def wave(t,a,b,c):return float(mesh.curve((t-a)/(b-a))*(1-mesh.curve((t-b)/(c-b))))
def step(t,a,b):return float(mesh.curve((t-a)/(b-a)))
def ik(rest,root,wanted):
 x,z=rest[1]-rest[0],rest[2]-rest[1]
 a,b=np.linalg.norm(x),np.linalg.norm(z)
 d=mesh.normalize(wanted-root); length=np.clip(np.linalg.norm(wanted-root),abs(a-b)+.2,a+b-.3)
 q=(a*a-b*b+length*length)/(2*length)
 v=rest[2]-rest[0];det=v[0]*x[1]-v[1]*x[0]
 rotate=np.array([-d[1],d[0]])*(1 if det>0 else -1)
 return np.array([root,root+d*q+rotate*math.sqrt(max(0,a*a-q*q)),root+d*length])
def cropped(path):
 im=Image.open(path);im.load()
 assert im.format=="PNG" and im.mode=="RGBA" and im.size==(1024,1024),path.name
 old=im.getchannel("A");assert old.getextrema()==(0,255)
 a=old.point(lambda v:0 if v<16 else v)
 bbox=a.getbbox();assert bbox and sum(a.histogram()[:16])>im.width*im.height*.15
 im.putalpha(a)
 return im.crop(bbox),bbox
def load(folder,audit):
 files=sorted(folder.glob("*.png"));assert len(files)==20
 source={};images={};results={}
 for i,(name,path) in enumerate(zip(NAMES,files),1):
  assert path.name==f"{i:02}_swamp_hunter_{name}.png"
  im,box=cropped(path);source[name]=im
  if name in P:
   x,y,w,h=P[name]
   if name in ("hand_near_grip","hand_far"):
    im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
   im=im.resize((w,h),L);layer=Image.new("RGBA",SIZE);layer.alpha_composite(im,(x,y));images[name]=layer
  results[name]={"dimensions":[1024,1024],"bounds":box,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
 audit.write_text(json.dumps(results,indent=2))
 return images,source

def paste(canvas,image,origin,target,deg=0):
 # The only transformations here are for rendered sprites.
 rad=math.radians(deg);c,s=math.cos(rad),math.sin(rad)
 corners=np.array([[0,0],[image.width,0],[image.width,image.height],[0,image.height]])
 dst=mesh.rot(corners-np.asarray(origin),rad)+target
 pos=np.floor(dst.min(0)).astype(int);end=np.ceil(dst.max(0)).astype(int)
 dx,dy=pos-np.asarray(target);x,y=origin
 out=image.transform(tuple(end-pos),Image.Transform.AFFINE,
                     (c,s,x+c*dx+s*dy,-s,c,y-s*dx+c*dy),Image.Resampling.BICUBIC)
 canvas.alpha_composite(out,tuple(pos))

class Hunter:
 def __init__(self,src,audit):
  self.img,self.raw=load(src,audit)
  self.hook=self.raw["bone_hook"].resize((66,139),L)
  self.net=ImageEnhance.Brightness(self.raw["net_open"].resize((165,155),L)).enhance(1.32)
  self.net.putalpha(self.net.getchannel("A").point(lambda x:min(255,round(x*1.35))))
  self.coil=self.raw["rope_coiled"].resize((44,66),L)
  self.rope=self.raw["rope_segment"].resize((40,5),L)
 def frame(self,kind,t):
  a=t/CLIPS[kind]; rise=wave(a,0,.36,1); cast=wave(t,.30,.73,1.30) if kind=="incoming" else 0
  ready=wave(a,0,.43,1) if kind=="ready" else 0
  net=wave(t,.57,1.04,1.64) if kind=="heavy" else 0
  evade=rise if kind=="evade" else 0
  wounded=rise if kind=="hurt" else 0
  fall=step(a,.07,.87) if kind=="fall" else 0
  cycle=2*math.pi*a if kind in ("idle","ready") else 8.5*t
  breath=(1-fall)*math.sin(cycle)
  q=ROOTPOINT+[-28*cast-22*net+24*wounded+46*evade+43*fall,2.1*breath+6*cast+14*net+19*evade+158*fall]+PAD
  tilt=.07*ready+.13*cast+.21*net-.22*wounded-.24*evade-1.42*fall
  core=lambda p:q+mesh.rot(np.asarray(p)-ROOTPOINT,tilt)
  body=Image.new("RGBA",FULL)
  def rigid(key,pivot,to,angle):
   body.alpha_composite(mesh.affine(self.img[key],np.asarray(pivot),np.asarray(to),angle))
  def bend(key, d):
   body.alpha_composite(mesh.skin(self.img[key],SRC[key],d))
  cc=J["cloak_back"]
  cloak=np.array([core(p) for p in cc]);cloak[1]+=[2*breath,0];cloak[2]+=[6*math.sin(cycle-.8)+19*cast+11*net,-6*cast]
  bend("cloak_back",cloak)
  for side in ("far","near"):
   key="leg_"+side
   leg=J[key]
   if fall>.19:
    target=np.array([core(p) for p in leg])
    target[1]+=mesh.rot([19,-9],tilt)*fall
    target[2]+=mesh.rot([20,-5],tilt)*fall
   else:
    # Feet remain grounded; only the weight shifts at the hips.
    target=ik(leg,core(leg[0]),leg[2]+PAD)
   kk=A[side+"Boot"]
   rigid("foot_"+side,kk,target[2],tilt*.62 if fall>.19 else 0)
   bend(key,target)
  left=J["arm_far"];right=J["arm_near"]
  if kind=="incoming":
   wind=wave(t,0,.27,.54)
   dL=[-54*cast+20*wind,-28*cast-42*wind];dR=[-42*cast,-21*cast]
  elif kind=="heavy":
   wind=wave(t,.08,.51,.91)
   dL=[-26*net,-40*wind-23*net];dR=[-62*net+16*wind,-39*wind-52*net]
  else:
   dL=[-12*ready+8*evade,-22*ready-8*wounded];dR=[-15*ready, -13*ready-23*evade]
  lp=ik(left,core(left[0]),core(left[2])+dL)
  rp=ik(right,core(right[0]),core(right[2])+dR)
  bend("arm_far",lp)
  handturn=mesh.angle(lp[2]-lp[1])-mesh.angle(left[2]-left[1])
  wrist=lp[2];grip=wrist+mesh.rot(A["grip"]-A["castingWrist"],handturn)
  # Throw, follow-through and reel-in all belong to one confirmed fast strike.
  hook_at=grip.copy()
  hook_tip=np.asarray([50,119])
  if cast>.001:
   hook_at=np.array([*mesh.rot([-178*cast,-61*math.sin(math.pi*cast*.82)],tilt*.14)])+grip
   hook_tip=np.asarray([51,121])
   tie=hook_at+mesh.rot([0,24],-.81*cast)
   anchor=wrist+mesh.rot([5,12],handturn)
   for i in range(10):
    def line(s):return anchor*(1-s)+tie*s+[0,math.sin(math.pi*s)*(20+45*(1-cast))*cast]
    u,v=line(i/10),line((i+1)/10)
    r=self.rope.resize((max(2,round(np.linalg.norm(v-u)+1)),4),L)
    paste(body,r,(0,2),u,math.degrees(mesh.angle(v-u)))
  elif fall<.72:
   paste(body,self.coil,(20,8),grip+[7,13],math.degrees(handturn)*.45)
  if fall<.72:
   paste(body,self.hook,hook_tip,hook_at,math.degrees(handturn)*.14-52*cast-16*ready)
  rigid("hand_near_grip",A["castingWrist"],wrist,handturn)
  rigid("pelvis_belt",ROOTPOINT,q,tilt)
  rigid("torso",ROOTPOINT,q,tilt)
  bend("arm_near",rp)
  handturn2=mesh.angle(rp[2]-rp[1])-mesh.angle(right[2]-right[1])
  rigid("hand_far",A["freeWrist"],rp[2],handturn2)
  swing=math.sin(cycle-.5)*.043*(1-fall)+.19*cast-.16*net
  rigid("belt_traps",A["trap"],core(A["trap"]),tilt+swing)
  rigid("reeds_front",A["reeds"],core(A["reeds"]),tilt+breath*.039+.08*cast-.08*net)
  tilt_head=tilt*.58-.045*ready+.055*wounded
  rigid("head_masked",NECK,core(NECK),tilt_head)
  if fall<.64:
   # Position on the mask plane, not a generic glow at body center.
   a0=self.img["eyes_glow"]
   lum=a0.copy();lum.putalpha(lum.getchannel("A").point(lambda x:round(x*max(0,min(.88,.31+.11*breath+.25*ready+.25*net))*(1-fall))))
   body.alpha_composite(mesh.affine(lum,NECK,core(NECK),tilt_head))
  if net>.04:
   w=max(8,round((.44+net*.65)*self.net.width));h=max(8,round((.46+net*.55)*self.net.height))
   thrown=self.net.resize((w,h),L)
   opacity=min(1.,net*4)
   thrown.putalpha(thrown.getchannel("A").point(lambda x:round(x*opacity)))
   paste(body,thrown,(w*.70,h*.48),rp[2]+[-315*net,-87*net],-14-42*net)
  if fall>.34:
   bbox=body.getchannel("A").point(lambda x:x if x>35 else 0).getbbox()
   corrected=Image.new("RGBA",FULL)
   corrected.alpha_composite(body,(0,round((G[1]-bbox[3])*step(fall,.35,.92))))
   body=corrected
  return body

def run(root,out,preview):
 rig=Hunter(root,preview/"alpha-audit.json")
 from PIL import ImageDraw
 thumb=Image.new("RGB",(5*180,len(CLIPS)*153),"#353637")
 pen=ImageDraw.Draw(thumb)
 m={"version":1,"profile":R["id"],"complete":True,"sourceCount":20,"pages":[],"clips":{}}
 page=None;size=1536
 def new():return Image.new("RGBA",(size,size))
 page=new();x=y=2;row=0
 def seal():
  nonlocal page,x,y,row
  if row:
   name=f"foe-{len(m['pages'])}.webp"; dst=out/name
   page.crop((0,0,size,y+row+2)).save(dst,"WEBP",quality=76,method=4)
   m["pages"].append(dict(src=name,sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
  page=new();x=y=2;row=0
 for n,(k,total) in enumerate(CLIPS.items()):
  points=np.linspace(0,total,round(total*11)+1).round(5).tolist()
  if k in IMPACT:points=sorted(set(points+[IMPACT[k]]))
  if not out:
   points=sorted(set([0,total*.25,IMPACT.get(k,total*.5),total*.75,total]))
  indices={0,len(points)//4, min(range(len(points)),key=lambda i:abs(points[i]-IMPACT.get(k,total*.5))),3*len(points)//4,len(points)-1}
  frames=[]
  for i,t in enumerate(points):
   img=rig.frame(k,t)
   if i in indices:
    contact=img.crop((50,85,660,640)).resize((156,141),L)
    xx=sorted(indices).index(i)*180; yy=n*153
    thumb.paste(contact,(xx+12,yy),contact)
    pen.text((xx+4,yy+138),f"{k} {t:.2f}",fill="white")
   if not out:continue
   b=img.getchannel("A").point(lambda p:p if p>=8 else 0).getbbox();assert b
   cell=img.crop(b).resize(tuple(max(1,round(z*S*.8)) for z in (b[2]-b[0],b[3]-b[1])),L)
   w,h=cell.size
   if x+w+3>size:
    if y+row+h+5>size:seal()
    else:x=2;y+=row+2;row=0
   if y+max(row,h)+3>size:seal()
   page.alpha_composite(cell,(x,y))
   v=np.rint(ORIGIN+(np.array(b[:2])-G)*S).astype(int).tolist()
   frames.append([float(t),len(m["pages"]),x,y,w,h,*v]);x+=w+2;row=max(row,h)
  m["clips"][k]=dict(duration=total,impact=IMPACT.get(k),frames=frames)
 thumb.save(preview/"proof.jpg",quality=94)
 if out:
  seal();assert 0<len(m["pages"])<=6
  (out/"foe.json").write_text(json.dumps(m,separators=(",",":"))+"\n")

if __name__=="__main__":
 p=argparse.ArgumentParser()
 p.add_argument("sources",type=Path);p.add_argument("proof",type=Path);p.add_argument("--out",type=Path)
 a=p.parse_args();a.proof.mkdir(parents=True,exist_ok=True)
 if a.out:a.out.mkdir(parents=True,exist_ok=True)
 run(a.sources,a.out,a.proof)

"""Bake Mavka's own rig choreography from all 18 accepted parts."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps,ImageFilter,ImageChops
from scipy.ndimage import map_coordinates
from rig119 import make_fit,pose119,CONTRACT

J=CONTRACT["joints"]
O=np.array(CONTRACT["reference"]["sceneOrigin"],float)
S=CONTRACT["reference"]["sceneScale"]
OFFSET=np.array([367,145])
PLACEMENT={
 "foot_near":(87,470,58,61),"foot_far":(145,456,52,56),
 "hair_back":(48,16,155,232),"hair_front":(72,21,126,219),"wreath":(57,10,133,58),
 "skirt_front":(64,207,179,262),"skirt_back":(65,218,181,255),"eye_emission":(94,58,34,14),
}
ORDER=("hair_back","arm_far","hand_far","skirt_back","leg_far","foot_far","leg_near","foot_near",
       "head","torso","skirt_front","pelvis","arm_near","hand_near","eye_emission","hair_front","wreath")
KEY={
 "incoming": [(0,0,0,0,0,0,0,0,0),(.20,7,6,.08,.04,23,-35,-16,-14),
  (.47,3,10,.14,-.08,1,-100,-18,-44),(.73,-37,15,-.31,.20,-56,-41,-18,-21),
  (.91,-31,21,-.27,.16,-42,-15,-3,-8),(1.16,-11,10,-.10,.09,-14,-15,-7,-8),(1.50,0,0,0,0,0,0,0,0)],
 "heavy": [(0,0,0,0,0,0,0,0,0),(.34,3,12,.10,-.08,20,-43,15,-62),
  (.68,4,19,.14,-.11,37,-109,26,-86),(.89,-5,21,.02,-.05,11,-107,5,-91),
  (1.04,-26,22,-.21,.12,-62,-53,-89,-79),(1.21,-21,23,-.15,.11,-28,-20,-65,-32),
  (1.54,-8,14,-.08,.05,-13,-9,-29,-14),(1.92,0,0,0,0,0,0,0,0)],
 "hurt": [(0,0,0,0,0,0,0,0,0),(.14,13,12,.22,-.21,8,-21,17,-16),
  (.32,12,14,.17,-.16,7,-9,12,-8),(.55,7,8,.06,-.04,3,-2,8,3),(.91,0,0,0,0,0,0,0,0)],
 "fall": [(0,0,0,0,0,0,0,0,0),(.20,13,11,.23,-.16,18,-27,19,-43),
  (.54,17,40,.37,-.22,24,-17,31,-15),(.91,8,69,.65,-.21,8,22,42,6),
  (1.26,20,123,1.34,-.09,-20,19,-12,28),(1.60,26,153,1.53,-.06,-37,10,-24,12),
  (1.91,26,155,1.52,-.08,-29,16,-23,15),(2.15,26,155,1.52,-.08,-29,16,-23,15)],
}
DUR={"idle":1.70,**{k:v[-1][0] for k,v in KEY.items()}}
CONTACT={"incoming":.73,"heavy":1.04}
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def phase(t,a,b):return smooth((t-a)/(b-a))
def impulse(t,a,b,c):return phase(t,a,b)*(1-phase(t,b,c))
def interp(k,t):
 rows=KEY[k]
 i=next((i for i in range(1,len(rows)) if rows[i][0]>=t),len(rows)-1)
 a,b=rows[i-1],rows[i]
 u=phase(t,a[0],b[0])
 return np.array(a[1:])*(1-u)+np.array(b[1:])*u
def pose(k,t):
 if k=="idle":
  q=math.sin(t/DUR[k]*math.tau)
  return [q*.55,q*1.26,q*.018,-q*.014,[0,q*.66],[0,-q*1.05],[0,0],[0,0]]
 x,y,tilt,head,fx,fy,nx,ny=interp(k,t)
 near=np.zeros(2);far=np.zeros(2)
 if k in ("incoming","heavy"):
  a,b,c,d=(.31,.68,.96,1.38) if k=="incoming" else (.69,.98,1.25,1.79)
  gone=phase(t,a,b);back=phase(t,c,d)
  lift=lambda x,a,b: math.sin(math.pi*max(0,min(1,(x-a)/(b-a))))**2
  far[:]=(-(21 if k=="incoming" else 16)*(gone-back),-14*max(lift(t,a,b),lift(t,c,d)))
 return [x,y,tilt,head,[fx,fy],[nx,ny],far,near]
def bend_sheet(im,amount):
 if abs(amount)<.05:return im
 pad=16
 src=Image.new("RGBA",(im.width+pad*2,im.height));src.alpha_composite(im,(pad,0))
 ar=np.asarray(src,dtype=np.float32);ar[:,:,:3]*=ar[:,:,3:4]/255.
 yy,xx=np.mgrid[:ar.shape[0],:ar.shape[1]].astype(np.float32)
 dx=amount*(yy[:,0]/max(1,im.height-1))**1.60
 dst=np.stack([map_coordinates(ar[:,:,n],[yy,xx-dx[:,None]],order=1,mode="constant",cval=0,prefilter=False) for n in range(4)],-1)
 dst[:,:,:3]*=255/np.maximum(1,dst[:,:,3:4])
 return Image.fromarray(np.uint8(np.clip(dst,0,255)))

class Rig:
 def __init__(self,source,mesh):
  a,m,images,status=make_fit(source,mesh)
  if not status["ready"]:raise ValueError(f"Incomplete Mavka: {status['missing']}")
  self.art=a;self.m=m;self.status=status;self.extra={}
  for num,role in CONTRACT["parts"].items():
   if role not in PLACEMENT:continue
   box=status["present"][num]["bounds"];im=images[num].crop(box)
   if role=="foot_far":im=ImageOps.mirror(im)
   _,_,w,h=PLACEMENT[role]
   self.extra[role]=im.resize((w*2,h*2),Image.Resampling.LANCZOS)
  # 06 has a bare wrist already painted on the sleeve. The separate
  # 08 hand supplies that wrist. Remove only the duplicate pale extension,
  # not the frayed cuff, using coordinates measured on the registered plate.
  arm=a.img["arm_far"]
  fx,fy,*_=m.LAYERS["arm_far"]
  mask=Image.new("L",arm.size,255)
  points=[(0,189),(39,189),(56,194),(61,202),(57,214),(44,232),(0,237)]
  ImageDraw.Draw(mask).polygon([((x-fx)*2,(y-fy)*2) for x,y in points],fill=0)
  arm.putalpha(ImageChops.multiply(arm.getchannel("A"),mask.filter(ImageFilter.GaussianBlur(1))))
  a.meshes["arm_far"]=a.make_mesh("arm_far")
  skirt=self.extra["skirt_front"].copy()
  ar0=np.asarray(skirt,dtype=np.float32).copy()
  ar0[:,:,3]*=np.clip((np.linspace(0,1,skirt.height)-.008)/.10,0,1)[:,None]
  self.extra["skirt_front"]=Image.fromarray(np.uint8(ar0))
  # Retain the moss belt in front; taper the duplicate short skirt before
  # the woven hems of the two actual free skirt plates.
  q=a.img["pelvis"]
  ar=np.asarray(q,dtype=np.float32).copy()
  t=np.linspace(0,1,q.height)
  ar[:,:,3]*=np.clip((.68-t)/.23,0,1)[:,None]
  a.img["pelvis"]=Image.fromarray(np.uint8(ar))
 def frame(self,k,t,preview=False):
  m=self.m; art=self.art; v=pose(k,t)
  root,core,arms,legs,look=pose119(m,v)
  fall=phase(t,.62,1.68) if k=="fall" else 0
  if fall:
   for side in ("near","far"):
    rest=np.array(J[side+"_l"]); a,b,c=legs[side]
    ab=rest[1]-rest[0];bc=rest[2]-rest[1]
    def align(vec,base,goal):
     a=m.angle(vec);d=m.angle(goal)-a
     return m.rot(base,a+m.angle([math.cos(d),math.sin(d)])*fall-m.angle(base))
    kn=a+align(b-a,ab,[-1,.29 if side=="near" else .50])
    ft=kn+align(c-b,bc,[-1,.17 if side=="near" else .0])
    legs[side]=np.array([a,kn,ft])
  canvas=Image.new("RGBA",(615,574))
  scale=1 if preview else S
  world=np.array([77,14]) if preview else O-OFFSET
  p=lambda xy:world+np.asarray(xy)*scale
  def rigid(im,x,y,joint,target,angle):
   sp,delta=m.transform(im,(np.asarray(joint)-[x,y])*2,scale*.5,angle)
   canvas.alpha_composite(sp,tuple(np.rint(p(target)+delta).astype(int)))
  def limb(key,path):
   im,xy=art.deform(key,path,p);canvas.alpha_composite(im,xy)
  # Different gains and a short phase lag for the back/front layers.
  cyc=(t/DUR[k])*math.tau if k=="idle" else t*10.2
  wind=math.sin(cyc)*(.8 if k=="idle" else 2.6)* (1-fall*.91)
  thrown=0 if k=="idle" else impulse(t,.25,CONTACT.get(k,.16)+.15,DUR[k])
  glow=.41+.08*math.sin(cyc+.7)
  if k=="heavy": glow=.42+.58*impulse(t,.16,1.04,1.58)
  if k=="fall":glow*=1-phase(t,.16,1.64)
  for key in ORDER:
   if key.startswith(("arm_","leg_")):
    kind,side=key.split('_');limb(key,(arms if kind=="arm" else legs)[side]);continue
   if key.startswith("hand_"):
    side=key.split('_')[1]; a,b,c=arms[side];orig=np.array(J[side+"_a"])
    angle=m.angle(c-b)-m.angle(orig[2]-orig[1]);x,y,*_=m.LAYERS[key]
    rigid(art.img[key],x,y,orig[2],c,angle*.83);continue
   if key in self.extra:
    x,y,*_=PLACEMENT[key];im=self.extra[key]
    if key.startswith("foot_"):
     side=key.split('_')[1];pivot=J[side+"_l"][2];goal=legs[side][2]
     rigid(im,x,y,pivot,goal,fall*(.87 if side=="near" else 1.06))
    elif key.startswith("skirt_"):
     whip=wind*(1.25 if key=="skirt_front" else -.88)+thrown*(4.1 if key=="skirt_front" else -3.0)
     rigid(bend_sheet(im,whip),x-8,y,J["hip"],root,v[2]+.014*wind)
    elif key=="eye_emission":
     im=im.copy();im.putalpha(im.getchannel('A').point(lambda a:round(a*glow)))
     rigid(im,x,y,J["neck"],core(J["neck"]),v[2]+look)
    else:
     gain=1.65 if key=="hair_back" else .12 if key=="wreath" else -1.12
     rigid(bend_sheet(im,wind*gain+thrown*gain*1.68),x-8,y,J["neck"],core(J["neck"]),v[2]+look+.012*wind*gain)
    continue
   x,y,*_=m.LAYERS[key]
   if key=="head":rigid(art.img[key],x,y,J["neck"],core(J["neck"]),v[2]+look)
   else:rigid(art.img[key],x,y,J["hip"],root,v[2])
  xy=OFFSET.copy()
  if not preview and fall:
   box=canvas.getchannel("A").point(lambda n:255 if n>55 else 0).getbbox()
   if box:
    projected=xy[1]+box[3];target=581
    xy[1]+=round((target-projected)*(1 if projected>target else fall))
    xy[0]-=round(max(0,xy[0]+box[2]-775)*fall)
  return canvas,xy,legs

def bake(rig,dest):
 dest.mkdir(exist_ok=True,parents=True);SIZE=1536
 out={"version":1,"profile":"mavka","complete":True,"sourceCount":18,"pages":[],"clips":{}}
 x=y=2;row=0;page=Image.new("RGBA",(SIZE,SIZE))
 def seal():
  nonlocal x,y,row,page
  if row:
   name=f"foe-{len(out['pages'])}.webp";path=dest/name
   page.crop((0,0,SIZE,y+row+2)).save(path,"WEBP",quality=79,method=4,exact=False)
   out["pages"].append({"src":name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
  x=y=2;row=0;page=Image.new("RGBA",(SIZE,SIZE))
 for k,duration in DUR.items():
  num=math.ceil(duration*12); times=sorted(set([round(i*duration/num,6) for i in range(num+1)]+([CONTACT[k]] if k in CONTACT else [])))
  frames=[]
  for t in times:
   im,xy,_=rig.frame(k,t)
   box=im.getchannel("A").point(lambda n:255 if n>=5 else 0).getbbox()
   if not box:raise ValueError(f"Empty clip {k} at {t}")
   x0,y0,x1,y1=box
   im=im.crop(box).resize((round((x1-x0)*.8),round((y1-y0)*.8)),Image.Resampling.LANCZOS)
   w,h=im.size
   if x+w+2>SIZE:
    if y+row+h+5>SIZE:seal()
    else:y+=row+2;x=2;row=0
   if y+max(row,h)+2>SIZE:seal()
   page.alpha_composite(im,(x,y))
   frames.append([t,len(out['pages']),x,y,w,h,int(xy[0]+x0),int(xy[1]+y0)])
   x+=w+2;row=max(row,h)
  out["clips"][k]={"duration":duration,"impact":CONTACT.get(k),"frames":frames}
  print(k,len(frames),flush=True)
 seal();(dest/"foe.json").write_text(json.dumps(out,separators=(",",":"))+"\n")
def proof(rig,p):
 cols=[("idle",.1),("incoming",.73),("heavy",1.04),("hurt",.17),("fall",1.6)]
 o=Image.new("RGB",(390*len(cols),574),"#343c36");d=ImageDraw.Draw(o)
 for i,(k,t) in enumerate(cols):
  im,_,_=rig.frame(k,t,preview=True)
  o.paste(im.crop((48,0,438,554)),(i*390,1),im.crop((48,0,438,554)))
  d.text((i*390+9,558),f"{k} {t:.02f}",fill="#fff")
 o.save(p)
def cli():
 p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("mesh115",type=Path)
 p.add_argument("--dest",type=Path);p.add_argument("--preview",type=Path);a=p.parse_args()
 rig=Rig(a.source,a.mesh115)
 if a.preview:proof(rig,a.preview)
 if a.dest:bake(rig,a.dest)
if __name__=="__main__":cli()

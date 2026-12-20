"""Bake the exact-preset Scout, not the original private source artwork.
Motion curves are sampled by the existing art118 pose tool; geometry is female-specific.
Requires Pillow, numpy, scipy. Output master sheets remain private.
"""
import argparse,json,math,hashlib,subprocess,tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageChops,ImageDraw
from scipy.ndimage import map_coordinates

R=json.loads(Path(__file__).with_name("rig.json").read_text())
N={k:np.asarray(p,dtype=float) for k,p in R["bone"].items()}
SIZE=tuple(R["canvas"]); G=np.asarray(R["ground"])
RUNTIME=(624,736); PAD=np.array([136,54]); GP=G+PAD
L=Image.Resampling.LANCZOS
P=Path(__file__).parent
LAYERS=["foot_far","trouser_far","foot_near","trouser_near","hand_far","sleeve_far","pelvis",
        "torso","head","hand_near","sleeve_near"]
families=("blunt","slash","pierce","fist")
motions={"idle":(13.39,.57),"attack":(3.24,1.32),"heavy":(5.04,2.28),
         "guard":(7.72,1.35),"dodge":(9.76,1.30),"hurt":(12.25,1.12),"fall":(14.01,1.85),
         "consume":(13.39,1.15),"heal":(13.39,1.10)}
sceneScale=.421
basex,basey=450,591
def rot(x,a):
 c,s=math.cos(a),math.sin(a);return np.asarray(x)@np.array([[c,s],[-s,c]])
def angle(x):return math.atan2(x[1],x[0])
def normalize(x):return x/max(1e-8,np.linalg.norm(x))
def delta(a,b):
 return math.atan2(math.sin(a-b),math.cos(a-b))
def curve(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def fit(src,dst,points):
 A=np.asarray(src,dtype=float);B=np.asarray(dst,dtype=float)
 return np.c_[points,np.ones(len(points))]@np.linalg.solve(np.c_[A,np.ones(3)],B)
def strip(A):
 # Sample evenly on both bone spans; the bend blends across the joint.
 a,b,c=A; d=normalize(b-a); e=normalize(c-b); out=[]
 for t in np.linspace(-.19,2.19,26):
  center=a+t*(b-a) if t<=1 else b+(t-1)*(c-b)
  weight=curve((t-.72)/.56); v=normalize((1-weight)*d+weight*e)
  out.append([center+np.array([-v[1],v[0]])*u for u in (-52,0,52)])
 return np.array(out).reshape(-1,2)
TRI=[]
for y in range(25):
 for x in range(2):
  a=y*3+x;b=a+3;TRI.extend(((a,a+1,b+1),(a,b+1,b)))
def affine(im,org,target,r):
 return im.transform(RUNTIME,Image.Transform.AFFINE,
  (math.cos(r),math.sin(r),org[0]-target[0]*math.cos(r)-target[1]*math.sin(r),
   -math.sin(r),math.cos(r),org[1]+target[0]*math.sin(r)-target[1]*math.cos(r)),
  Image.Resampling.BICUBIC)
def skin(im,A,B):
 # Skin the continuous sleeve/trouser as one mesh, using premultiplied samples
 # so transparent edges cannot bleed white into the silhouette.
 src,dst=strip(A),strip(B);lo=np.maximum(0,np.floor(dst.min(0))).astype(int)
 hi=np.minimum(RUNTIME,np.ceil(dst.max(0)+1)).astype(int)
 if np.any(hi<=lo):return Image.new("RGBA",RUNTIME)
 width,height=hi-lo
 U=np.full((height,width),-1.,dtype=np.float32);V=U.copy()
 for indices in TRI:
  D=dst[list(indices)]-lo; S=src[list(indices)]
  lo1=np.maximum(0,np.floor(D.min(0))).astype(int);hi1=np.minimum([width,height],np.ceil(D.max(0)+1)).astype(int)
  if np.any(hi1<=lo1):continue
  x,y=np.meshgrid(np.arange(lo1[0],hi1[0]),np.arange(lo1[1],hi1[1]))
  try:weights=np.c_[x.ravel(),y.ravel(),np.ones(x.size)]@np.linalg.inv(np.c_[D,np.ones(3)])
  except np.linalg.LinAlgError:continue
  ok=(weights>=-1e-5).all(1); xy=weights[ok]@S
  U[y.ravel()[ok],x.ravel()[ok]]=xy[:,0]; V[y.ravel()[ok],x.ravel()[ok]]=xy[:,1]
 arr=np.array(im,dtype=np.float32);arr[:,:,:3]*=arr[:,:,3:4]/255
 Q=np.stack([map_coordinates(arr[:,:,i],[V,U],order=1,mode="constant",cval=0,prefilter=False) for i in range(4)],-1)
 Q[:,:,:3]*=255/np.maximum(1,Q[:,:,3:4])
 out=Image.new("RGBA",RUNTIME)
 out.alpha_composite(Image.fromarray(np.uint8(np.clip(Q,0,255))),tuple(lo));return out

def load(d,master):
 images={}; info={}
 source=sorted(d.glob("*.png")); keys=["reference",*R["plates"]]
 if len(source)!=14:raise ValueError("Expected 14 distinct PNG")
 for i,f in enumerate(source,1):
  key=f.stem[3:]
  assert f.name.startswith(f"{i:02} ") and key in keys
  img=Image.open(f);img.load()
  assert img.format=="PNG" and img.mode=="RGBA" and img.size==(832,1248)
  a=img.getchannel("A")
  assert a.getextrema()==(0,255)
  mask=a.point(lambda n:0 if n<16 else n)
  box=mask.getbbox();assert box
  img.putalpha(mask); img=img.crop(box)
  target=R["plates"][key][0] if key!="reference" else [105,35,173,541]
  x,y,w,h=target
  img=img.resize((w,h),L); i=Image.new("RGBA",SIZE)
  i.alpha_composite(img,(x,y));i.save(master/(key+".png"));images[key]=i
  info[key]={"src_size":[832,1248],"bounds":box,"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"target":target}
 (master/"audit.json").write_text(json.dumps(info,indent=2))
 return images

def clipdata(ref,source):
 req={}
 for family in families:
  for name,(offset,duration) in motions.items():
   if name not in ("attack","heavy") and family not in ("blunt","pierce"):continue
   if name in ("consume","heal") and family=="pierce":continue
   t=np.linspace(0,duration,max(3,round(duration*10)+1)).round(5).tolist()
   req[family+"-"+name]={"offset":offset,"duration":duration,"stamps":t}
 with tempfile.TemporaryDirectory() as td:
  s=Path(td)/"want.json";s.write_text(json.dumps(req))
  raw=subprocess.check_output(["node",str(P.parent/"art118/poses.mjs"),str(ref),str(s),source.resolve().as_uri()])
 return req,json.loads(raw)

def compose(arts, frame, zero, f, kind, u):
 # Retarget joint rotations to each measured female bone vector. Feet use IK
 # against the imported foot motion (standing feet remain fixed).
 m=frame["m"]; base=zero["m"]
 a={k:delta(m[k]["a"],base[k]["a"]) for k in N}
 J={"pelvis":N["pelvis"]+(np.asarray(m["pelvis"]["p"])-base["pelvis"]["p"])*1.03}
 parents={"torso":"pelvis","head":"torso","nearShoulder":"torso","farShoulder":"torso",
   "nearElbow":"nearShoulder","farElbow":"farShoulder","nearHand":"nearElbow","farHand":"farElbow",
   "nearThigh":"pelvis","farThigh":"pelvis","nearShin":"nearThigh","farShin":"farThigh",
   "nearFoot":"nearShin","farFoot":"farShin"}
 if kind in ("heal","consume"):
  s=math.sin(math.pi*u)**2
  a.update(torso=.10*s,head=.13*s,nearShoulder=-.32*s,nearElbow=-.71*s,nearHand=-.58*s)
 for k,p in parents.items():J[k]=J[p]+rot(N[k]-N[p],a[p])
 if kind!="fall" or u<.42:
  for side in ("near","far"):
   h,k,l=[side+x for x in ("Thigh","Shin","Foot")]
   dest=N[l]+(np.asarray(m[l]["p"])-base[l]["p"])*1.03
   v=dest-J[h]; A=np.linalg.norm(N[k]-N[h]);B=np.linalg.norm(N[l]-N[k])
   d=np.clip(np.linalg.norm(v),abs(A-B)+.1,A+B-.1); v=normalize(v)
   x=(A*A-B*B+d*d)/(2*d); y=math.sqrt(max(0,A*A-x*x))
   J[k]=J[h]+x*v+y*np.array([v[1],-v[0]])
   J[l]=J[h]+v*d
 shift=G-J["nearFoot"]-(G-N["nearFoot"])
 if kind=="fall" and u>=.42:
  shift=np.array([0,0])
 else:
  # Only remove unreachable vertical drift, not the planted swing step.
  shift=np.array([0,shift[1]])
 for k in J:J[k]+=shift+PAD
 body=Image.new("RGBA",RUNTIME); front=None
 handKind="forehand_shaft" if f=="pierce" else "forehand_short"
 grab=f!="fist" and not frame.get("drop") and kind not in ("heal","consume")
 # Fists also use the closed short-hand art, without a front weapon layer.
 shut=grab or f=="fist" and kind in ("idle","attack","heavy","guard")
 hrot=a["nearHand"]+(.15 if f=="pierce" else 0)
 for k0 in LAYERS:
  k=handKind if k0=="hand_near" and shut else k0
  _,src,bones=R["plates"][k]
  if isinstance(bones,list):
   D=np.array([J[b] for b in bones]); layer=skin(arts[k],np.array(src),D)
  else:
   layer=affine(arts[k],src,J[bones],hrot if k0=="hand_near" else a[bones])
  body.alpha_composite(layer)
  if k0=="hand_near" and grab:
   # Front plate contains fingers only; the rear and sleeve stay behind prop.
   finger=arts[k].copy(); target=R["plates"][k][0];x,y,w,h=target
   mask=Image.new("L",SIZE); d=ImageDraw.Draw(mask)
   poly=[(.50,.05),(.91,.03),(.99,.31),(.97,.55),(.78,.68),(.62,.54),(.65,.39),(.49,.26)]
   d.polygon([(x+px*w,y+py*h) for px,py in poly],fill=255)
   finger.putalpha(ImageChops.multiply(finger.getchannel("A"),mask))
   front=affine(finger,src,J["nearHand"],hrot)
 g=J["nearHand"]+rot(np.asarray(R["gripContacts"][handKind])-np.asarray(R["plates"][handKind][1]),hrot)
 off=J["farHand"]+rot(np.asarray(R["gripContacts"]["off"])-np.asarray(R["plates"]["hand_far"][1]),a["farHand"])
 if kind=="fall" and u>.55:
  # Lower onto the same ground baseline, without cropping head or hands.
  settle=curve((u-.55)/.30)
  dy=round((GP[1]-body.getbbox()[3])*settle)
  if dy:
   grounded=Image.new("RGBA",RUNTIME);grounded.alpha_composite(body,(0,dy));body=grounded
   if front:
    grounded=Image.new("RGBA",RUNTIME);grounded.alpha_composite(front,(0,dy));front=grounded
   g[1]+=dy;off[1]+=dy
 theta=frame["theta"]
 return body, front, g,off,theta,frame["offAngle"],bool(frame["drop"])

class Atlas:
 def __init__(self,out):
  self.out=out
  self.index={"version":1,"model":"female","preset":R["preset"],"pages":[],"clips":{}}
  self.size=1536;self.reset()
 def reset(self):
  self.x=self.y=2;self.row=0;self.page=Image.new("RGBA",(self.size,self.size))
 def seal(self):
  if self.row==0:return
  name=f"hero-{len(self.index['pages'])}.webp"; file=self.out/name
  self.page.crop((0,0,self.size,self.y+self.row+2)).save(file,"WEBP",quality=77,method=4)
  self.index["pages"].append({"src":name,"sha256":hashlib.sha256(file.read_bytes()).hexdigest()}); self.reset()
 def pack(self,im):
  if im is None:return None
  box=im.getchannel("A").point(lambda n:255 if n>5 else 0).getbbox()
  if not box:return None
  x,y,r,b=box; w,h=round((r-x)*sceneScale*.8),round((b-y)*sceneScale*.8)
  if self.x+w+3>self.size:self.x=2;self.y+=self.row+2;self.row=0
  if self.y+h+3>self.size:
   # seal the completed prior rows, if there is no space on the next row.
   if not self.row:self.row=1
   self.seal()
  self.page.alpha_composite(im.crop(box).resize((max(1,w),max(1,h)),L),(self.x,self.y))
  result=[len(self.index["pages"]),self.x,self.y,max(1,w),max(1,h),round(basex+(x-GP[0])*sceneScale),round(basey+(y-GP[1])*sceneScale)]
  self.x+=w+2;self.row=max(self.row,h);return result
 def finish(self):
  self.seal()
  assert 0<len(self.index["pages"])<=5
  (self.out/"hero.json").write_text(json.dumps(self.index,separators=(",",":"))+"\n")

def main():
 p=argparse.ArgumentParser()
 for k in ("sources","reference","choreography","masters","runtime"):p.add_argument(k,type=Path)
 p.add_argument("--preview",action="store_true")
 v=p.parse_args()
 for dir in (v.masters,v.runtime):dir.mkdir(parents=True,exist_ok=True)
 art=load(v.sources,v.masters)
 req,poses=clipdata(v.reference,v.choreography)
 atlas=Atlas(v.runtime)
 base=poses["blunt-idle"][0]
 proof=[]
 for key,frames in poses.items():
  family,kind=key.split("-")
  if v.preview and key not in ("blunt-idle","blunt-attack","pierce-heavy","blunt-guard","blunt-fall","fist-heavy"):continue
  rows=[]
  for i,(t,frame) in enumerate(zip(req[key]["stamps"],frames)):
   if v.preview and i not in (0,len(frames)//3,len(frames)//2,2*len(frames)//3,len(frames)-1):continue
   if kind in ("consume","heal"):
    # Do not let a synthetic local pose run into the source demonstration's
    # defeat clip. Reuse its calm baseline during the authored hand gesture.
    frame=base
   body,hand,g,off,theta,theta2,drop=compose(art,frame,base,family,kind,t/req[key]["duration"])
   a=body.getchannel("A").getbbox(); assert a
   if i in (0,len(frames)//3,len(frames)//2,2*len(frames)//3,len(frames)-1):
    proof.append((key+f" {t:.2f}",body.copy()))
   if not v.preview:
    socket=[basex+(g[0]-GP[0])*sceneScale,basey+(g[1]-GP[1])*sceneScale,theta,
            basex+(off[0]-GP[0])*sceneScale,basey+(off[1]-GP[1])*sceneScale,theta2]
    rows.append([t,*atlas.pack(body),atlas.pack(hand),[round(x,3) for x in socket],drop])
  if not v.preview:atlas.index["clips"][key]={"duration":req[key]["duration"],"frames":rows}
 if not v.preview:atlas.finish()
 C=Image.new("RGB",(5*150,math.ceil(len(proof)/5)*210),"#38383a");draw=ImageDraw.Draw(C)
 for n,(name,im) in enumerate(proof):
  x=n%5*150;y=n//5*210;i=im.resize((142,177),L)
  C.paste(i,(x+11,y),i);draw.text((x+4,y+194),name,fill="white")
 C.save(v.masters/"proof.jpg",quality=95)
if __name__=="__main__":main()

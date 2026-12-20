"""Bolotnik layered rig. Master coordinates follow the 371x541 reference crop."""
from pathlib import Path
import math
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image,ImageDraw,ImageFilter,ImageEnhance
from functools import lru_cache

# destination rectangles (x,y,w,h), paths on the assembled reference. 
LAYERS={
'head':(46,8,186,231),'torso':(116,96,189,207),'pelvis':(117,252,159,161),
'arm_near':(236,135,118,214),'arm_far':(24,151,154,199),
'hand_near':(302,293,59,114),'hand_far':(8,312,51,90),
'leg_near':(218,300,121,196),'leg_far':(91,310,78,182),
'foot_near':(259,449,104,83),'foot_far':(35,451,139,75),
}
# head/neck; shoulders, elbows and wrists; hips, knees and ankles.
J={'hip':(196,302),'spine':(196,275),'neck':(155,162),
   'near_a':((255,158),(306,225),(330,316)),
   'far_a':((128,175),(84,241),(39,332)),
   'near_l':((248,317),(270,399),(312,478)),
   'far_l':((148,317),(111,390),(122,476))}
SCALE=.54
def smooth(q):
 q=max(0.,min(1.,q));return q*q*(3-2*q)
def mix(a,b,u):return np.array(a)*(1-u)+np.array(b)*u
def unit(a):
 return np.array(a)/max(1e-8,np.linalg.norm(a))
def rot(v,a):
 return np.asarray(v)@np.array(((math.cos(a),math.sin(a)),(-math.sin(a),math.cos(a))))
def angle(v):return math.atan2(v[1],v[0])
def ik(a,end,rest,bend):
 A,B,C=np.asarray(rest); l=np.linalg.norm(B-A); m=np.linalg.norm(C-B)
 v=unit(np.asarray(end)-a); d=np.clip(np.linalg.norm(np.asarray(end)-a),abs(l-m)+.01,l+m-.01)
 u=(l*l-m*m+d*d)/(2*d); perp=np.array([-v[1],v[0]])
 return np.array([a,a+v*u+perp*bend*math.sqrt(max(0,l*l-u*u)),a+v*d])

class BeastArt:
 def __init__(self, path):
  self.path=Path(path)
  self.src={p.stem.split('_bolotnik_')[1]:Image.open(p).convert('RGBA') for p in sorted(self.path.glob('*.png'))}
  assert len(self.src)==14,'Expected all 14 original PNGs'
  self.img={}
  for k,(_,_,w,h) in LAYERS.items():
   im=self.src[k]
   bbox=im.getchannel('A').point(lambda n:255 if n>16 else 0).getbbox()
   im=im.crop(bbox)
   if k in ('arm_far','leg_near'):
    # Register only these mismatched layers; resample the source once and
    # keep the shift continuous. Do not bend the original into segments.
    iw=99 if k=='arm_far' else 88
    tex=np.asarray(im.resize((iw*2,h*2),Image.Resampling.LANCZOS),np.float32)
    tex[:,:,:3]*=tex[:,:,3:4]/255.
    Y,X=np.mgrid[:h*2,:w*2].astype(float)
    if k=='arm_far':
     delta=np.interp(Y[:,0]/2,[0,15,37,93,145,194,199],[75,72,61,23,1,-1,-1])
    else:
     delta=np.interp(Y[:,0]/2,[0,46,87,139,185,196],[19,10,5,21,32,31])
    img=np.stack([map_coordinates(tex[:,:,q],[Y,X-2*delta[:,None]],order=1,mode='constant',cval=0,prefilter=False) for q in range(4)],-1)
    img[:,:,:3]*=255/np.maximum(1,img[:,:,3:4])
    self.img[k]=Image.fromarray(np.uint8(np.clip(img,0,255)))
   else:self.img[k]=im.resize((w*2,h*2),Image.Resampling.LANCZOS)
  for key,layer,box,wh in (
    ('root_left','roots',(31,28,193,708),(29,132)),
    ('root_right','roots',(781,36,965,489),(44,114)),
    ('root_hem','roots',(480,500,715,991),(47,97)),
    ('moss_left','moss',(330,22,650,332),(56,62)),
    ('moss_right','moss',(711,30,960,373),(57,70)),
  ):
   p=self.src[layer].crop(box)
   self.img[key]=p.resize((wh[0]*2,wh[1]*2),Image.Resampling.LANCZOS)
  self.meshes={}
  for k in ('arm_near','arm_far','leg_near','leg_far'):
   self.meshes[k]=self.make_mesh(k)
 def make_mesh(self,k):
  x,y,w,h=LAYERS[k]
  side=k.split('_')[1]; A,B,C=np.array(J[side+('_a' if k.startswith('arm') else '_l')])
  # Rest mesh registered to the fitted layer; transition over the whole elbow/knee.
  u,v=np.meshgrid(np.linspace(0,1,7),np.linspace(0,1,19))
  uv=np.column_stack((u.ravel(),v.ravel()))
  coords=uv*[w,h]+[x,y]
  axis=unit(C-A); s=(coords-B)@axis
  q=np.clip((s+28)/56,0,1); q=q*q*(3-2*q)
  h0,w0=np.asarray(self.img[k]).shape[:2]
  src=np.asarray(self.img[k],dtype=np.float32); src[:,:,:3]*=src[:,:,3:4]/255.
  tris=[]
  for row in range(18):
   for col in range(6):
    i=row*7+col; tris.extend(((i,i+1,i+8),(i,i+8,i+7)))
  return coords,uv*[w0-1,h0-1],q[:,None],np.array(tris),src,np.array([A,B,C])
 def deform(self,k,p,to):
  v,uv,q,tris,src,o=self.meshes[k]
  a0=angle(p[1]-p[0])-angle(o[1]-o[0]);a1=angle(p[2]-p[1])-angle(o[2]-o[1])
  d=(rot(v-o[1],a0)+p[1])*(1-q)+(rot(v-o[1],a1)+p[1])*q
  d=to(d); mn=np.floor(d.min(0)).astype(int); mx=np.ceil(d.max(0)).astype(int)+1
  w,h=mx-mn
  X=np.full((h,w),-10.,np.float32);Y=X.copy()
  for i,j,l in tris:
   a,b,c=d[[i,j,l]]-mn
   x0,y0=np.maximum(np.floor(np.min([a,b,c],axis=0)).astype(int),0)
   x1,y1=np.minimum(np.ceil(np.max([a,b,c],axis=0)).astype(int)+1,[w,h])
   ba=b-a;ca=c-a; den=ba[0]*ca[1]-ba[1]*ca[0]
   if abs(den)<.001 or x1<=x0 or y1<=y0:continue
   yy,xx=np.ogrid[y0:y1,x0:x1]; xx=xx+.5-a[0];yy=yy+.5-a[1]
   U=(xx*ca[1]-yy*ca[0])/den; V=(ba[0]*yy-ba[1]*xx)/den
   mask=(U>=-1e-5)&(V>=-1e-5)&(U+V<=1+1e-5)
   pp=uv[i]+U[mask,None]*(uv[j]-uv[i])+V[mask,None]*(uv[l]-uv[i])
   X[y0:y1,x0:x1][mask]=pp[:,0];Y[y0:y1,x0:x1][mask]=pp[:,1]
  rgba=np.stack([map_coordinates(src[:,:,z],[Y,X],order=1,mode='constant',cval=0,prefilter=False) for z in range(4)],-1)
  rgba[:,:,:3]*=255/np.maximum(1,rgba[:,:,3:4])
  return Image.fromarray(np.uint8(np.clip(rgba,0,255))),tuple(mn)

def transform(im,pivot,scale,a):
 x,y=pivot; corners=rot(np.array([[0,0],[im.width,0],[0,im.height],[im.width,im.height]])-pivot,a)*scale
 lo=np.floor(corners.min(0));hi=np.ceil(corners.max(0))
 M=rot(np.eye(2),-a).T/scale;b=M@lo+[x,y]
 return im.transform(tuple((hi-lo).astype(int)),Image.Transform.AFFINE,(M[0,0],M[0,1],b[0],M[1,0],M[1,1],b[1]),Image.Resampling.BICUBIC),lo

def sample(j,collapse=0.):
 shift,drop,tilt,look,fa,na,farfoot,nearfoot=j
 hp=np.array(J['hip'])+[shift,drop]; O=np.array(J['hip'])
 core=lambda p:hp+rot(np.asarray(p)-O,tilt)
 arms={}; legs={}
 for side,hand,foot,benda,bendl in [('far',fa,farfoot,1,1),('near',na,nearfoot,-1,1)]:
  A,B,C=np.array(J[side+'_a'])
  arms[side]=ik(core(A),core(C)+hand,(A,B,C),benda)
  A,B,C=np.array(J[side+'_l'])
  # Foot targets are in scene coordinates, independent of breathing/root.
  legs[side]=ik(core(A),C+foot,(A,B,C),bendl)
  if collapse:
   # The final support gives way. Knees remain flexed as weight leaves the
   # feet; blend angles rather than scales or independent cutouts.
   P=core(A)
   va=B-A;vb=C-B
   a=angle(legs[side][1]-P);b=angle(legs[side][2]-legs[side][1])
   ta=2.48 if side=='near' else 2.80
   tb=3.22 if side=='near' else 2.77
   def around(x,y):return x+math.atan2(math.sin(y-x),math.cos(y-x))*collapse
   av=around(a,ta); bv=around(b,tb)
   kn=P+np.linalg.norm(va)*np.array([math.cos(av),math.sin(av)])
   ft=kn+np.linalg.norm(vb)*np.array([math.cos(bv),math.sin(bv)])
   legs[side]=np.array([P,kn,ft])
 return hp,core,arms,legs,look

def render(art,canvas,pose,origin=(492,294),scale=SCALE,t=0,air=0):
 hp,core,arms,legs,look=sample(pose,air)
 tilt=pose[2]; O=np.asarray(origin); to=lambda p:np.asarray(p)*scale+O
 def rigid(key,p,p2,a,rect=None):
  x,y,*_=rect or LAYERS[key]; sp,delta=transform(art.img[key],(np.asarray(p)-[x,y])*2,scale*.5,a)
  canvas.alpha_composite(sp,tuple(np.rint(to(p2)+delta).astype(int)))
 def limb(key,p):
  sp,xy=art.deform(key,p,to);canvas.alpha_composite(sp,xy)
 def arm(side):
  p=arms[side]; ref=np.array(J[side+'_a']); a=angle(p[2]-p[1])-angle(ref[2]-ref[1])
  limb('arm_'+side,p)
  rigid('hand_'+side,ref[2],p[2],a*.78)
 def leg(side):
  p=legs[side]; ref=J[side+'_l']; limb('leg_'+side,p)
  rigid('foot_'+side,ref[2],p[2],(1.05 if side=='near' else .78)*air)
 def dangler(key,anchor,a):
  rigid(key,(0,0),core(anchor),tilt+a,(0,0))
 wind=math.sin(t*5.15)*.055*(1.-air)+math.sin(t*9.5)*.11*air*(1.-air)
 dangler('root_right',(267,138),-wind*.65)
 arm('far');leg('far');leg('near')
 rigid('pelvis',J['hip'],hp,tilt)
 rigid('torso',J['hip'],hp,tilt)
 dangler('root_hem',(181,272),wind*.85)
 rigid('head',J['neck'],core(J['neck']),tilt+look)
 dangler('moss_left',(120,128),wind*.46)
 arm('near')
 dangler('moss_right',(240,143),-wind*.52)
 dangler('root_left',(228,166),wind)
 return [to(legs[s][2]) for s in ('far','near')]

if __name__=='__main__':
 import sys
 art=BeastArt(sys.argv[1]);o=Image.new('RGBA',(820,580),'#303632')
 im=art.src['assembled'].crop((65,40,807,1122)).resize((371,541),Image.Resampling.LANCZOS);o.alpha_composite(im,(10,10))
 render(art,o,[0,0,0,0,[0,0],[0,0],[0,0],[0,0]],(405,10),1)
 o.save(sys.argv[2])

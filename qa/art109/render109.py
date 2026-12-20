from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys,math,subprocess
import numpy as np
from scipy.ndimage import map_coordinates, distance_transform_edt, gaussian_filter, label, gaussian_filter1d
ROOT=Path(__file__).parent
ART=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT.parent/'delivery104/private'
RIG=json.loads((ART/'d6-104.json').read_text())
ref={k:np.array(v,float) for k,v in RIG['joints'].items()}
POSES=json.loads(Path(sys.argv[4]).read_text() if len(sys.argv)>4 else (ROOT/'poses.json').read_text())
PACK=Path(sys.argv[3]) if len(sys.argv)>3 else ROOT
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans'
def ft(n,b=False):return ImageFont.truetype(FONT+('-Bold' if b else '')+'.ttf',n)
def smooth(a,b,x):
 q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def rot(d,a):
 c,s=math.cos(a),math.sin(a);return np.asarray(d)@np.array([[c,s],[-s,c]])
def norm(d):return d / np.linalg.norm(d,axis=-1,keepdims=True)
def right(d):return np.array([d[1],-d[0]])
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
L={l['file']:l for l in RIG['layers']}
ARTS={f:Image.open(ART/f).convert('RGBA') for f in L}
# Reproduce the local fabric patch on the baseline, keeping its unchanged alpha / silhouette.
CAP={
 'wear-near-shoulder.png':((10,50,24,31),(47,23,24,23),.90),
 'wear-far-shoulder.png':((31,42,24,30),(19,25,20,19),.78),
 'wear-near-elbow.png':((9,49,15,20),(19,24,14,15),.75),
 'wear-far-elbow.png':((16,48,13,22),(16,23,14,15),.65),
 'wear-near-shin.png':((14,40,28,21),(34,28,26,22),.84),
 'wear-far-shin.png':((15,42,28,21),(30,29,25,22),.82)}
def cap(im,setting):
 (sx,sy,sw,sh),(x,y,rx,ry),opacity=setting
 sample=im.crop((sx,sy,sx+sw,sy+sh)).resize((2*rx,2*ry),Image.Resampling.BILINEAR)
 yy,xx=np.mgrid[0:2*ry,0:2*rx]
 rr=np.hypot((xx+.5-rx)/rx,(yy+.5-ry)/ry)
 a=np.asarray(sample.getchannel('A'))*opacity*np.interp(rr,[0,.4,.68,1],[1,1,.82,0])
 sample.putalpha(Image.fromarray(a.astype('uint8')))
 out=im.copy();out.alpha_composite(sample,(x-rx,y-ry));out.putalpha(im.getchannel('A'));return out
BASE={f:cap(im,CAP[f]) if f in CAP else im for f,im in ARTS.items()}
def opaque_sample(f,x,y):
 src=np.asarray(ARTS[f]); xo,yo=L[f]['origin']
 indices=distance_transform_edt(src[:,:,3]<240,return_distances=False,return_indices=True)
 pix=src[indices[0],indices[1],:3]
 return np.stack([map_coordinates(pix[:,:,c].astype(float),[y-yo,x-xo],order=1,mode='nearest') for c in range(3)],-1)
# A single UV strip sampled from actual D6 linen, omitting the painted hard cap/rim zones.
# One transparent silhouette with edges of the original textile palette, not a disk over each joint.
TH,TW=240,73
yy,xx=np.mgrid[0:TH,0:TW]; u=xx/(TW-1)*2-1; s=yy/(TH-1)
sample_y=np.interp(s,[0,.12,.33,.51,.73,1],[194,199,210,226,233,238])
upper=opaque_sample('wear-near-shoulder.png',np.interp(s,[0,.28,.53,.70,1],[134,130,124,122,118])+np.interp(s,[0,.3,.7,1],[9,9,10,9])*u,sample_y)
torso=opaque_sample('wear-torso.png',176+u*16,213+s*69)
lower=opaque_sample('wear-near-elbow.png',np.interp(s,[0,.58,.82,1],[119,116,118,120])+u*10,np.interp(s,[0,.51,.64,.76,1],[283,274,284,297,321]))
top=(1-smooth(.04,.40,s))*.83
tex=upper*(1-top[...,None])+torso*top[...,None]
mix=smooth(.43,.75,s)
tex=tex*(1-mix[...,None])+lower*mix[...,None]
# broad value continuity; use real texture, add no hard line across a seam
grain=opaque_sample('wear-torso.png',173+u*18,192+s*111); tex=np.clip(tex+.55*(grain-gaussian_filter(grain,(2,1.3,0))),0,255)
edge=.24*smooth(.79,.99,np.abs(u)); inward=.08*smooth(.0,.85,u)
tex=tex*(1-edge[...,None]-inward[...,None])
a=255*(1-smooth(.955,1,np.abs(u)))
a*=smooth(0,.026,s)*(1-smooth(.983,1,s))
atlas=np.dstack((tex,a))

NY,NX=37,7
TS=np.linspace(0,1,NY); US=np.linspace(-1,1,NX)
UV=np.stack(np.meshgrid((US+1)*(TW-1)/2,TS*(TH-1)),axis=-1)
faces=[]
for y0 in range(NY-1):
 for x0 in range(NX-1):
  a0=y0*NX+x0;b0=a0+NX
  faces.extend([(a0,a0+1,b0+1),(a0,b0+1,b0)])
faces=np.array(faces)
UV=UV.reshape(-1,2)
SH,EL,WR='nearShoulder','nearElbow','nearHand'
upperLen=np.linalg.norm(ref[EL]-ref[SH]);foreLen=np.linalg.norm(ref[WR]-ref[EL])
def mesh(p,new=False):
 S=np.array(p[SH]['p']);E=np.array(p[EL]['p']);W=np.array(p[WR]['p'])
 d=norm(E-S); e=norm(W-E)
 turn=math.atan2(cross(d,e),float(d@e))
 half=abs(turn)/2; sign=1 if turn>=0 else -1
 # Use a volume-preserving elbow fillet constrained to the existing bone tangents.
 # The transition weights parameterize rotation (shoulder→elbow), not bone lengths.
 trim=22+16*smooth(.35,2.1,abs(turn))
 rad=trim/max(1e-5,math.tan(half))
 p0=E-d*trim;p2=E+e*trim
 cen=p0+rot(d,sign*math.pi/2)*rad
 out=[]
 for t in TS:
  q=t*(upperLen+foreLen+24+4)-24
  q0=upperLen-trim;q1=upperLen+trim
  if q<q0 or abs(turn)<.0001:
   C=S+q*d; U=d
  elif q>q1:
   C=W+(q-upperLen-foreLen)*e; U=e
  else:
   we=(q-q0)/(q1-q0)
   U=rot(d,we*turn); C=cen-rot(U,sign*math.pi/2)*rad
  # uneven sleeve silhouette and compressed inner cloth at deep flex
  left=np.interp(q,[-24,-16,-7,7,24,52,75,90,105,125,147,161],[2,13,21,23,22,18,19,17,15,14,13,11])
  rgt=np.interp(q,[-24,-15,-5,9,24,53,76,92,109,128,148,161],[10,21,25,28,23,17,18,17,16,15,13,12])
  if new:
   # The supplied contour provides the taper; retain the guide envelope only to
   # keep a little material at the prойма and a correctly seated cuff.
   hw=np.interp(t, profile_t, fitted_width)*.50
   left=hw*.96
   rgt=hw*(1.12+.05*(1-smooth(.03,.24,t)))
  R=right(U)
  # Maintain positive inner spacing on the curve, never squash the outer elbow.
  if q0<=q<=q1:
   if sign<0:rgt=min(rgt,rad*.83 if new else rad*.81)
   else:left=min(left,rad*.83 if new else rad*.81)
  for u in US:
   V=C+R*u*(rgt if u>=0 else left)
   if q<25:
    # Top rows weight to torso at and inside the transition; preserve arm pivot.
    w=(1-smooth(-22,25,q))*(.70+.30*smooth(-.7,.65,u))
    M=ref[SH]+norm(ref[EL]-ref[SH])*q+right(norm(ref[EL]-ref[SH]))*u*(rgt if u>=0 else left)
    t0=p['torso']; on_body=np.array(t0['p'])+rot(M-ref['torso'],t0['a'])
    V=(1-w)*V+w*on_body
   out.append(V)
 return np.asarray(out)
# Software local triangle rasterizer. Vertices carry continuous UVs and are shared
# across edges. Rasterize the strip into one texture once, not as overlapping sprites.
SCALE=2
BOX=(52,42,306,354)
FW,FH=(BOX[2]-BOX[0])*SCALE,(BOX[3]-BOX[1])*SCALE
offset=np.array(BOX[:2])
def raster(p,new):
 ds=(mesh(p,new)-offset)*SCALE
 mn=np.maximum(np.floor(ds.min(0)).astype(int),[0,0]); mx=np.minimum(np.ceil(ds.max(0)).astype(int)+1,[FW,FH])
 assert np.all(mx>mn)
 w,h=mx-mn
 X=np.full((h,w),-10.);Y=np.full_like(X,-10.)
 for face in faces:
  a,b,c=ds[face]-mn
  lo=np.maximum(np.floor(np.min([a,b,c],axis=0)).astype(int),[0,0]);hi=np.minimum(np.ceil(np.max([a,b,c],axis=0)).astype(int)+1,[w,h])
  if np.any(hi<=lo):continue
  x0,y0=lo; x1,y1=hi; gy,gx=np.mgrid[y0:y1,x0:x1];pc=np.stack((gx+.5-a[0],gy+.5-a[1]),-1)
  denom=cross(b-a,c-a)
  if abs(denom)<1e-7:continue
  ca=(pc[:,:,0]*(c-a)[1]-pc[:,:,1]*(c-a)[0])/denom
  cb=((b-a)[0]*pc[:,:,1]-(b-a)[1]*pc[:,:,0])/denom
  inside=(ca>=-1e-6)&(cb>=-1e-6)&(ca+cb<=1+1e-6)
  ua,ub,uc=UV[face]; tex=ua+ca[...,None]*(ub-ua)+cb[...,None]*(uc-ua)
  X[y0:y1,x0:x1][inside]=tex[:,:,0][inside];Y[y0:y1,x0:x1][inside]=tex[:,:,1][inside]
 src=atlas109 if new else atlas
 rgba=np.stack([map_coordinates(src[:,:,c],[Y,X],order=1,mode='constant',cval=0,prefilter=False) for c in range(4)],-1)
 if new:
  bend=abs(math.degrees(p[EL]['a']-p[SH]['a']))
  rgba[:,:,:3]+=smooth(73,110,bend)*map_coordinates(foldUV,[Y,X],order=1,mode='constant',cval=0,prefilter=False)[:,:,None]
 q=np.clip(rgba,0,255).astype('uint8')
 return Image.fromarray(q,'RGBA'),tuple(mn)
cloth={l['bone'] for l in RIG['layers'] if l.get('variant')=='cloth'}
stack=sorted([l for l in RIG['layers'] if l.get('variant')=='cloth' or (not l.get('variant') and l['bone'] not in cloth)],key=lambda l:l['z'])
def render(p,new,armed=False, *, background=None, override=None, keep_alpha=False):
 canvas=Image.new('RGBA',(FW,FH),(28,41,34,255)) if background is None else background.copy()
 for l in stack:
  b=l['bone']
  if override is not None and override(canvas,l,p):continue
  if b==EL:continue
  if b==SH:
   img,at=raster(p,new);canvas.alpha_composite(img,at);continue
  if b=='nearHand' and armed:
   paste_sprite(canvas,held['origin'],'nearHand',held['image'],p)
   continue
  use_shirt=new and b=='torso'
  A=p[b]['a'];J=ref[b]-(shirt_origin if use_shirt else l['origin']);F=offset-np.asarray(p[b]['p'])
  ci,si=math.cos(A),math.sin(A)
  v=rot(F,-A)+J
  mat=(ci/SCALE,si/SCALE,v[0],-si/SCALE,ci/SCALE,v[1])
  if use_shirt:
   paste_sprite(canvas,L['wear-torso.png']['origin'],'torso',shirt_under,p)
   mat=tuple(v*2 for v in mat)
  im=(shirt if use_shirt else BASE[l['file']]).transform((FW,FH),Image.Transform.AFFINE,mat,Image.Resampling.BICUBIC)
  canvas.alpha_composite(im)
 return canvas if keep_alpha else canvas.convert('RGB')
def _image(mode,name):
 return Image.open(PACK/mode/name).convert('RGBA')
def isolate(im):
 # Discard detached faint backdrop pixels and defensively retain a two-pixel soft edge.
 rgba=np.asarray(im).copy()
 source=rgba[:,:,3]
 labels,_=label(source>=24)
 sizes=np.bincount(labels.flatten());sizes[0]=0
 main=labels==sizes.argmax()
 near=distance_transform_edt(~main)<=2
 rgba[:,:,3]=np.where(near,source,0)
 y,x=np.where(near)
 return Image.fromarray(rgba,'RGBA'),(x.min(),y.min(),x.max()+1,y.max()+1)
def premul_sample(arr,x,y):
 def sample(z):return map_coordinates(z,[y,x],order=1,mode='constant',cval=0,prefilter=False)
 a=arr[:,:,3]/255
 a1=sample(a)
 rgb=np.stack([sample(arr[:,:,c]*a)/np.maximum(a1,1e-4) for c in range(3)],-1)
 return np.dstack((rgb,255*a1))
def new_assets():
 src,box=isolate(_image('processed','sleeve-near.png'))
 arr=np.asarray(src).astype(float); mask=arr[:,:,3]>=20
 y0,y1=box[1],box[3]-1
 hidx=np.arange(y0,y1+1)
 valid=[i for i in hidx if mask[i].any()]
 lo=np.interp(hidx,valid,[np.flatnonzero(mask[i])[0] for i in valid])
 hi=np.interp(hidx,valid,[np.flatnonzero(mask[i])[-1] for i in valid])
 # Relate the drawn landmarks to the current shoulder, elbow and cuff. No new bones.
 T=np.linspace(0,1,TH)
 q=T*(upperLen+foreLen+28)-24
 y=np.interp(q,[-24,0,upperLen,upperLen+foreLen,upperLen+foreLen+4],[y0,321,700,1271,y1])
 a=gaussian_filter1d(lo,5);b=gaussian_filter1d(hi,5)
 left=np.interp(y,hidx,a)-2;right=np.interp(y,hidx,b)+2
 X=left[:,None]+(right-left)[:,None]*np.linspace(0,1,TW)[None,:]
 Y=np.broadcast_to(y[:,None],X.shape)
 sleeve=premul_sample(arr,X,Y)
 # Widen shoulder's inside transition slightly, but preserve the drawn arm taper.
 w0=(right-left)*.157
 width=np.clip(w0,1.1,45)
 shirt_raw,shirt_box=isolate(_image('original','torso-natural-armholes.png'))
 shirt_size=(141*2,185*2); shirt=shirt_raw.crop(shirt_box).resize(shirt_size,Image.Resampling.LANCZOS)
 # Turn the pre-bent drawing into a localized change in linen luminosity only:
 # do not paint another sleeve or alpha over the outline of the animated mesh.
 patch,bb=isolate(_image('processed','elbow-near-fold-90-120.png'))
 fold=np.asarray(patch).astype(float)
 ac=(bb[0]+bb[2])*.5; ar=bb[1]+(bb[3]-bb[1])*.53
 V,U=np.mgrid[0:TH,0:TW]; vt=V/(TH-1); uu=U/(TW-1)*2-1
 sy=ar+(vt-.60)*1250; sx=ac+(uu-.30)*180
 levels=premul_sample(fold,sx,sy); grey=levels[:,:,:3]@np.array([.25,.60,.15])
 local=(grey-gaussian_filter(grey,(3,4)))*.8
 envelope=np.exp(-((vt-.60)/.112)**2-((uu-.42)/.43)**2)
 delta=np.clip(local,-18,18)*envelope*(levels[:,:,3]/255)
 return sleeve, T, width, shirt, delta
atlas109,profile_t,fitted_width,shirt,foldUV=new_assets()
shirt_origin=(116,147)
# Preserve only the inboard collar lining and undershirt from the original rig.
# The armhole silhouette and main cloth are still the registered Gemini artwork.
shirt_under=ARTS['wear-torso.png'].copy()
yy0,xx0=np.mgrid[0:shirt_under.height,0:shirt_under.width]
xx0=xx0+118; yy0=yy0+149
inside=smooth(148,158,xx0)*(1-smooth(213,226,xx0))
collar=inside*(1-smooth(188,202,yy0))
waist=smooth(134,148,xx0)*(1-smooth(218,234,xx0))*smooth(283,302,yy0)
shirt_under.putalpha(Image.fromarray((np.asarray(shirt_under.getchannel('A'))*np.maximum(collar,waist)).astype('uint8')))
# Render the original D6 prop in the 105 hand transform for both sides.
def weapon():
 origin=(55,188); w,h=235,238
 hand=ARTS['near-hand.png']; hx,hy=np.array(L['near-hand.png']['origin'])-origin
 palm=Image.new('RGBA',(w,h));palm.alpha_composite(hand,(int(hx),int(hy)))
 im=ARTS['club.png']; c,s=math.cos(.26),math.sin(.26)
 a=np.array(origin)-[121,346]; back=rot(a,-.26)+np.array([121,339])-L['club.png']['origin']
 prop=im.transform((w,h),Image.Transform.AFFINE,(c,s,back[0],-s,c,back[1]),Image.Resampling.BICUBIC)
 palm.alpha_composite(prop)
 from PIL import ImageChops
 cut=Image.new('L',hand.size);d=ImageDraw.Draw(cut)
 d.polygon([(5,19),(12,21),(14,32),(12,42),(7,40),(4,32)],fill=255)
 d.polygon([(11,26),(13,28),(16,30),(18,34),(16,37),(12,33)],fill=255)
 mask=hand.copy();mask.putalpha(ImageChops.multiply(cut,hand.getchannel('A')))
 palm.alpha_composite(mask,(int(hx),int(hy)))
 return {'origin':origin,'image':palm}
held=weapon()
def paste_sprite(canvas,origin,b,im,p):
 A=p[b]['a'];F=offset-np.asarray(p[b]['p']);v=rot(F,-A)+ref[b]-origin
 ci,si=math.cos(A),math.sin(A)
 canvas.alpha_composite(im.transform((FW,FH),Image.Transform.AFFINE,(ci/SCALE,si/SCALE,v[0],-si/SCALE,ci/SCALE,v[1]),Image.Resampling.BICUBIC))
def banner(c,xy,s,n,col,b=False):ImageDraw.Draw(c).text(xy,s,fill=col,font=ft(n,b))
def frame(i):
 global SCALE,BOX,FW,FH,offset
 p=POSES[i]
 if p['close']:BOX=(22,36,342,385);SCALE=1.65
 else:BOX=(-39,30,401,591);SCALE=1.15
 FW,FH=round((BOX[2]-BOX[0])*SCALE),round((BOX[3]-BOX[1])*SCALE)
 offset=np.array(BOX[:2])
 # Shirt is prepared at 2x; use explicit sprite scale to sample it once below.
 left=render(p['p'],False,p['armed']); right=render(p['p'],True,p['armed'])
 c=Image.new('RGB',(1120,798),'#121e18')
 banner(c,(21,12),'«Схрон» / D6: естественная рука',30,'#f1d197',True)
 banner(c,(22,57),'107: исходная ткань D6',21,'#eee9d5',True)
 banner(c,(567,57),'109: графика SHR-ART-049',21,'#eee9d5',True)
 c.paste(left,(21+(532-FW)//2,91+(654-FH)//2));c.paste(right,(563+(532-FW)//2,91+(654-FH)//2))
 banner(c,(22,761),p['label'],20,'#9bdbca',True)
 banner(c,(567,761),'Те же кости, движение и масштаб',19,'#d4d7bf')
 return c
if __name__ == '__main__':
 if sys.argv[1]=='preview':
  for i in [0,20,40,60,90,120,143,169]:
   frame(i).save('/tmp/109-frame-%s.jpg'%i,quality=92)
 else:
  with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1120x798','-r','20','-i','-','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(ROOT/'shron-109-arm-comparison.mp4')],stdin=subprocess.PIPE) as en:
   cache={}
   for i,p in enumerate(POSES):
    if p.get('still',False):
     if p['label'] not in cache:cache[p['label']]=frame(i).tobytes()
     f=cache[p['label']]
    else:f=frame(i).tobytes()
    en.stdin.write(f)
   en.stdin.close()
   if en.wait():raise SystemExit('ffmpeg failed')

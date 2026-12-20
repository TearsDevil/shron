"""Private-art offline benchmark. No build or game integration."""
from pathlib import Path
import math, json, subprocess, sys
import importlib.util
from PIL import Image,ImageDraw,ImageOps,ImageFilter
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter, gaussian_filter1d

ROOT=Path(__file__).parent
mode, base, pack109, pack110, pose_path, world_path=sys.argv[1:7]
# Share the complete 109 renderer (arm, shirt, old legs and original prop).
spec=importlib.util.spec_from_file_location('d6_shirt109',ROOT.parent/'art109'/'render109.py')
arm=importlib.util.module_from_spec(spec)
saved=sys.argv
try:
 sys.argv=[str(spec.origin),'stand',base,pack109,pose_path]
 spec.loader.exec_module(arm)
finally:sys.argv=saved
poses=json.loads(Path(pose_path).read_text())
ref=arm.ref
smooth,rot,norm,right,cross=arm.smooth,arm.rot,arm.norm,arm.right,arm.cross

def texture(filename):
 return arm.isolate(Image.open(Path(pack110)/filename).convert('RGBA'))

TH,TW=240,73
v,u=np.mgrid[0:TH,0:TW]; fixv=v/(TH-1); fixu=2*u/(TW-1)-1
def cloth(side):
 img,box=texture('trouser-'+side+'.png')
 arr=np.asarray(img).astype(float); mask=arr[:,:,3]>=20
 y0,y1=box[1],box[3]-1
 hidx=np.arange(y0,y1+1)
 valid=[i for i in hidx if mask[i].any()]
 lo=np.interp(hidx,valid,[np.flatnonzero(mask[i])[0] for i in valid])
 hi=np.interp(hidx,valid,[np.flatnonzero(mask[i])[-1] for i in valid])
 hp,kn,ft=(ref[side+n] for n in ('Thigh','Shin','Foot'))
 L0=np.linalg.norm(kn-hp);L1=np.linalg.norm(ft-kn)
 T=np.linspace(0,1,TH)
 q=T*(L0+L1+30)-24
 # Waist band is deliberately hidden under the pelvis shell. Register the source
 # bends to existing hip, knee and ankle. The source legs keep different widths.
 landmarks=([y0,y0+95,635,y1-44,y1] if side=='near' else [y0,y0+113,629,y1-47,y1])
 Y=np.interp(q,[-24,0,L0,L0+L1,L0+L1+6],landmarks)
 l=np.interp(Y,hidx,gaussian_filter1d(lo,5))-2
 r=np.interp(Y,hidx,gaussian_filter1d(hi,5))+2
 X=l[:,None]+(r-l)[:,None]*np.linspace(0,1,TW)[None,:]
 source=arm.premul_sample(arr,X,np.broadcast_to(Y[:,None],X.shape))
 # Size in master pixels, with narrow ends from actual alpha, not capsules.
 f=.192 if side=='near' else .184
 widths=np.clip((r-l)*f,2,60 if side=='near' else 54)
 return source,T,widths
clothes={side:cloth(side) for side in ('far','near')}
def fold():
 img,bb=texture('knee-near-fold.png')
 src=np.asarray(img).astype(float)
 xc=(bb[0]+bb[2])*.5; yc=bb[1]+(bb[3]-bb[1])*.48
 sy=yc+(fixv-.46)*1360; sx=xc+(fixu-.32)*180
 rgba=arm.premul_sample(src,sx,sy); grey=rgba[:,:,:3]@np.array([.25,.60,.15])
 local=(grey-gaussian_filter(grey,(3,4)))*.75
 return np.clip(local,-18,18)*np.exp(-((fixv-.46)/.095)**2-((fixu-.30)/.54)**2)*(rgba[:,:,3]/255)
crease=fold()
def sprite(file,size):
 im,b=texture(file)
 return im.crop(b).resize(tuple(int(x*2) for x in size),Image.Resampling.LANCZOS)
hips_origin=(130,300)
hips=sprite('pelvis-natural.png',(120,86))
# Preserve the belt and saddle/crotch seam from the new pelvis, not its baked
# lower thigh outlines. Let the moving cloth transition under a soft boundary.
py,px=np.mgrid[0:hips.height,0:hips.width]; x=px*.5+hips_origin[0]; y=py*.5+hips_origin[1]
# Upper thighs begin to appear sooner at the sides; maintain the darker saddle.
end=353+13*np.exp(-((x-190)/23)**2)
hips.putalpha(Image.fromarray((np.asarray(hips.getchannel('A'))*(1-smooth(end-15,end,y))).astype('uint8')))
boots={
 'nearFoot': ((134,529),sprite('shoe-near.png',(52,48))),
 'farFoot': ((224,529),sprite('shoe-far.png',(51,48))),
}
# A fixed shoe rotates around the existing ankle only. Correct the drawn heel
# slope lightly, bounded to 3px in the registered asset, not per animation frame.
def boot_contact(img,side):
 data=np.asarray(img).astype(float)
 yy,xx=np.mgrid[0:img.height,0:img.width]
 tail=1-smooth(.09,.65,xx/(img.width-1))
 ramp=smooth(.56,.96,yy/(img.height-1))
 return Image.fromarray(arm.premul_sample(data,xx,yy-(4 if side=='near' else 5)*ramp*tail).clip(0,255).astype('uint8'))
for key,(origin,im) in list(boots.items()):boots[key]=(origin,boot_contact(im,key[:-4]))

ROWS,COLS=37,7
TS=np.linspace(0,1,ROWS); US=np.linspace(-1,1,COLS)
coords=np.stack(np.meshgrid((US+1)*(TW-1)/2,TS*(TH-1)),axis=-1).reshape(-1,2)
faces=[]
for y0 in range(ROWS-1):
 for x0 in range(COLS-1):
  a=y0*COLS+x0;b=a+COLS
  faces.extend([(a,a+1,b+1),(a,b+1,b)])
def mesh(p,side):
 hip,kn,ank=[side+x for x in ('Thigh','Shin','Foot')]
 H,K,A=[np.array(p[b]['p'],float) for b in (hip,kn,ank)]
 d=norm(K-H);e=norm(A-K)
 turn=math.atan2(cross(d,e),float(d@e));sign=1 if turn>=0 else -1
 L0=np.linalg.norm(ref[kn]-ref[hip]);L1=np.linalg.norm(ref[ank]-ref[kn])
 trim=25+13*smooth(.28,1.8,abs(turn))
 rad=trim/max(1e-5,math.tan(abs(turn)*.5))
 start=K-d*trim;mid=start+rot(d,sign*math.pi/2)*rad
 out=[]
 for t in TS:
  q=t*(L0+L1+30)-24
  q0=L0-trim;q1=L0+trim
  if q<q0 or abs(turn)<.0001:C=H+q*d;D=d
  elif q>q1:C=A+(q-L0-L1)*e;D=e
  else:
   n=(q-q0)/(q1-q0)
   D=rot(d,n*turn);C=mid-rot(D,sign*math.pi/2)*rad
  w=np.interp(t,clothes[side][1],clothes[side][2])*.50
  l,r=w*.95,w*1.05
  if q0<=q<=q1:
   if sign<0:r=min(r,rad*.81)
   else:l=min(l,rad*.81)
  for u in US:
   V=C+right(D)*u*(r if u>=0 else l)
   if q<20:
    # Hidden rows in the waistband follow pelvis strongly; thigh takes over
    # gradually after the fixed hip pivot.
    weight=(1-smooth(-20,20,q))*(.8+.15*(1-abs(u)))
    hd=norm(ref[kn]-ref[hip])
    resting=ref[hip]+hd*q+right(hd)*u*(r if u>=0 else l)
    P=np.array(p['pelvis']['p'])+rot(resting-ref['pelvis'],p['pelvis']['a'])
    V=(1-weight)*V+weight*P
   out.append(V)
 return np.asarray(out),abs(turn)
def raster(p,side):
 dest,turn=mesh(p,side)
 ds=(dest-arm.offset)*arm.SCALE
 mn=np.maximum(np.floor(ds.min(0)).astype(int),[0,0]); mx=np.minimum(np.ceil(ds.max(0)).astype(int)+1,[arm.FW,arm.FH])
 w,h=mx-mn
 if w<=0 or h<=0:return None
 X=np.full((h,w),-10.);Y=np.full_like(X,-10.)
 for face in faces:
  a,b,c=ds[list(face)]-mn
  lo=np.maximum(np.floor(np.min([a,b,c],axis=0)).astype(int),[0,0]);hi=np.minimum(np.ceil(np.max([a,b,c],axis=0)).astype(int)+1,[w,h])
  if np.any(hi<=lo):continue
  x0,y0=lo; x1,y1=hi; gy,gx=np.mgrid[y0:y1,x0:x1];pc=np.stack((gx+.5-a[0],gy+.5-a[1]),-1)
  denom=cross(b-a,c-a)
  if abs(denom)<1e-6:continue
  ca=(pc[:,:,0]*(c-a)[1]-pc[:,:,1]*(c-a)[0])/denom
  cb=((b-a)[0]*pc[:,:,1]-(b-a)[1]*pc[:,:,0])/denom
  inside=(ca>=-1e-6)&(cb>=-1e-6)&(ca+cb<=1+1e-6)
  ua,ub,uc=coords[list(face)]; tex=ua+ca[...,None]*(ub-ua)+cb[...,None]*(uc-ua)
  X[y0:y1,x0:x1][inside]=tex[:,:,0][inside];Y[y0:y1,x0:x1][inside]=tex[:,:,1][inside]
 src=clothes[side][0]
 rgba=np.stack([map_coordinates(src[:,:,c],[Y,X],order=1,mode='constant',cval=0,prefilter=False) for c in range(4)],-1)
 if side=='near':
  rgba[:,:,:3]+=smooth(.61,1.36,turn)*map_coordinates(crease,[Y,X],order=1,mode='constant',cval=0,prefilter=False)[:,:,None]
 return Image.fromarray(np.clip(rgba,0,255).astype('uint8'),'RGBA'),tuple(mn)
def put2(canvas,p,b,origin,im):
 A=p[b]['a'];F=arm.offset-np.asarray(p[b]['p']);v=rot(F,-A)+ref[b]-origin
 ci,si=math.cos(A),math.sin(A)
 mat=tuple(x*2 for x in (ci/arm.SCALE,si/arm.SCALE,v[0],-si/arm.SCALE,ci/arm.SCALE,v[1]))
 canvas.alpha_composite(im.transform((arm.FW,arm.FH),Image.Transform.AFFINE,mat,Image.Resampling.BICUBIC))
def override(canvas,l,p):
 b=l['bone']
 if b in ('nearThigh','farThigh'):
  side=b[:-5]
  shoe=side+'Foot'; origin,im=boots[shoe]
  put2(canvas,p,shoe,origin,im)
  item=raster(p,side)
  if item is not None: img,at=item;canvas.alpha_composite(img,at)
  return True
 if b in ('nearShin','farShin','nearFoot','farFoot'):return True
 if b=='pelvis':
  put2(canvas,p,b,hips_origin,hips)
  return True
 return False
def viewport(game):
 if game:
  box=(-790,-1187,1173,787); scale=296/510
 else:
  box=(-69,23,439,608); scale=1.02
 arm.SCALE=scale;arm.offset=np.array(box[:2]);arm.FW=round((box[2]-box[0])*scale);arm.FH=round((box[3]-box[1])*scale)
def back(game):
 if game:
  out=ImageOps.fit(Image.open(world_path).convert('RGBA'),(arm.FW,arm.FH),Image.Resampling.LANCZOS)
  out.alpha_composite(Image.new('RGBA',out.size,(12,20,16,42)))
 else:
  out=Image.new('RGBA',(arm.FW,arm.FH),'#202d25')
  d=ImageDraw.Draw(out);d.rectangle((0,int((577-arm.offset[1])*arm.SCALE),arm.FW,arm.FH),fill='#293a2d')
  d.line((0,int((577-arm.offset[1])*arm.SCALE),arm.FW,int((577-arm.offset[1])*arm.SCALE)),fill='#4e5e43')
  for x in range(-32,450,32):
   a=int((x-arm.offset[0])*arm.SCALE); y=int((577-arm.offset[1])*arm.SCALE)
   d.line((a,y,a,y+5),fill='#74836c',width=1)
 return out
viewport(False); BG=back(False)
viewport(True); GAME=back(True)
def shadowed(bg,pose):
 out=bg.copy()
 if not pose:return out
 shade=Image.new('RGBA',out.size)
 d=ImageDraw.Draw(shade)
 for side in ('far','near'):
  x,y=pose[side+'Foot']['p'];yg=577
  L=max(0,550-y);a=int(75*(1-min(1,L/40)))
  cx=(x+12-arm.offset[0])*arm.SCALE
  cy=(yg-arm.offset[1])*arm.SCALE
  d.ellipse((cx-17*arm.SCALE,cy-4*arm.SCALE,cx+17*arm.SCALE,cy+4*arm.SCALE),fill=(5,8,7,a))
 out.alpha_composite(shade.filter(ImageFilter.GaussianBlur(2.4)))
 return out
def frame(i):
 p=poses[i];game=p['game'];viewport(game)
 out=Image.new('RGB',(1160,748),'#121e18')
 arm.banner(out,(22,11),'«Схрон» / D6: естественная нижняя часть',31,'#f1d197',True)
 arm.banner(out,(27,58),'109: отдельные детали ног',21,'#eee9d5',True)
 arm.banner(out,(607,58),'110: непрерывные брючины',21,'#eee9d5',True)
 bg=GAME if game else BG
 l=arm.render(p['before'],True,p['armed'],background=shadowed(bg,p['before']) if game else bg)
 r=arm.render(p['after'],True,p['armed'],background=shadowed(bg,p['after']) if game else bg,override=override)
 if game:
  l=l.resize((arm.FW//2,arm.FH//2),Image.Resampling.LANCZOS)
  r=r.resize((arm.FW//2,arm.FH//2),Image.Resampling.LANCZOS)
 out.paste(l,(5+(568-l.width)//2,92+(603-l.height)//2));out.paste(r,(586+(568-r.width)//2,92+(603-r.height)//2))
 arm.banner(out,(27,712),p['label'],19,'#9bdbca',True)
 arm.banner(out,(607,712),'Скелет и графика руки из 109 сохранены',16,'#d4d7bf')
 return out
if __name__=='__main__':
 if mode=='preview':
  for i in (0,44,75,116,143,176,220):frame(i).save('/tmp/110-frame-%s.jpg'%i,quality=92)
 else:
  outpath=Path(sys.argv[7]) if len(sys.argv)>7 else ROOT/'shron-110-legs-comparison.mp4'
  with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1160x748','-r','20','-i','-','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(outpath)],stdin=subprocess.PIPE) as en:
   for i in range(len(poses)):en.stdin.write(frame(i).tobytes())
   en.stdin.close()
   if en.wait():raise SystemExit('ffmpeg failed')

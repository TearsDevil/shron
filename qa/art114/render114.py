"""One visual, offline battle using the existing D6 and Gatekeeper art."""
from pathlib import Path
import math, json, subprocess, sys, importlib.util
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
ROOT=Path(__file__).parent.parent
selected,*args=sys.argv[1:]
base,pack109,pack110,scenepath,world,foedir=args[:6]
spec=importlib.util.spec_from_file_location('d6_lower110',ROOT/'art110'/'render110.py')
model=importlib.util.module_from_spec(spec);saved=sys.argv
try:
 # 110 imports an array. This scene's dictionary is merely read, not rendered there.
 sys.argv=[str(spec.origin),'stand',base,pack109,pack110,scenepath,world]
 spec.loader.exec_module(model)
finally:sys.argv=saved
arm=model.arm
scene=json.loads(Path(scenepath).read_text());frames=scene['frames'];events=scene['events']
w,h=1280,720; S=.447; X0=415.; Y0=590.; GROUND=576.
bg=Image.open(world).convert('RGBA').resize((w,h),Image.Resampling.LANCZOS)
bg.alpha_composite(Image.new('RGBA',(w,h),(10,16,12,32)))
shade0=Image.new('RGBA',(w,h)); sd=ImageDraw.Draw(shade0)
for y in range(90):sd.line((0,y,w,y),fill=(14,21,17,int(111*(1-y/90)**2)))
for y in range(h-114,h):sd.line((0,y,w,y),fill=(10,18,14,int(184*((y-(h-114))/114)**1.4)))
bg.alpha_composite(shade0)
foe={k:Image.open(Path(foedir)/(k+'.webp')).convert('RGBA') for k in ('idle','warning','attack','hurt','defend')}
foePivot={'idle':(269,506),'warning':(281,503),'attack':(279,497),'hurt':(250,500),'defend':(248,501)}
club=Image.open(Path(base)/'club.png').convert('RGBA')

def screen(p):return (X0+(p[0]-190)*S,Y0+(p[1]-GROUND)*S)
def smooth(q):
 a=max(0.,min(1.,q));return a*a*(3.-2.*a)
def sprite_transform(im,pivot,scale,ang):
 x,y=pivot; a=math.cos(ang);b=math.sin(ang)
 corners=[(scale*((u-x)*a-(v-y)*b),scale*((u-x)*b+(v-y)*a)) for u in (0,im.width) for v in (0,im.height)]
 left,top=math.floor(min(p[0] for p in corners)),math.floor(min(p[1] for p in corners))
 right,bottom=math.ceil(max(p[0] for p in corners)),math.ceil(max(p[1] for p in corners))
 ini=(x+(a*left+b*top)/scale,y+(-b*left+a*top)/scale)
 m=(a/scale,b/scale,ini[0],-b/scale,a/scale,ini[1])
 return im.transform((max(1,right-left),max(1,bottom-top)),Image.Transform.AFFINE,m,Image.Resampling.BICUBIC),(left,top)

def foe_timeline(t):
 x,y=612.,574.
 key='idle'; width=.555+math.sin(t*3)*.0009; ang=.009*math.sin(t*3.1)
 for e in events:
  z=t-e['t']
  if e['kind'] in ('quick','heavy'):
   heavy=e['kind']=='heavy'
   if (-.76 if heavy else -.28)<=z<=1e-6:
    return e['pose'],e['at'][0],e['at'][1],e['scale'],0.
   if 0<z<.68:
    blast=math.sin(math.pi*smooth(z/(.64 if heavy else .45))) if z<(.64 if heavy else .45) else 0
    pulse=math.exp(-max(0,z-.075)*7)*smooth(z/.075)
    recoil=blast*.38+pulse*.62
    key='hurt' if z<(.40 if heavy else .29) else 'defend'
    return key,x+(30 if heavy else 16)*recoil,y-3*recoil,width,(.16 if heavy else .09)*recoil
  else:
   if -.74<=z<-.10:key='warning'
   if -.10<=z<e['on']:key='attack'
   if e['on']<=z<e['on']+.17:key='defend'
   if -.18<=z<.43:
    drive=smooth((z+.18)/.18)*(1-smooth(z/.43));x-=23*drive;ang=(.39 if e['kind']=='block' else .30)*drive
 return key,x,y,width,ang

def d_shadow(im,points):
 layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer)
 for x,y,a,rx,ry in points:d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=(5,10,7,a))
 im.alpha_composite(layer.filter(ImageFilter.GaussianBlur(7)))
 layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer)
 for x,y,a,rx,ry in points:d.ellipse((x-rx*.63,y-ry*.59,x+rx*.63,y+ry*.59),fill=(4,9,7,int(a*.82)))
 im.alpha_composite(layer.filter(ImageFilter.GaussianBlur(2.5)))

def actor(f):
 p=f['m'];core=p['pelvis']['p']
 # Dynamic raster box (same fixed camera transform) wide enough for a horizontal fall.
 left=math.floor(X0+(core[0]-190-325)*S); y0=-36.
 arm.offset=np.array((190+(left-X0)/S,y0));arm.SCALE=S*1.65
 arm.FW=round(650*arm.SCALE);arm.FH=round(668*arm.SCALE)
 neutral=Image.new('RGBA',(arm.FW,arm.FH)); sprite=arm.render(p,True,f['held'],background=neutral,override=model.override,keep_alpha=True)
 sprite=sprite.resize((round(arm.FW/1.65),round(arm.FH/1.65)),Image.Resampling.LANCZOS)
 top=round(Y0+(y0-GROUND)*S)
 if f.get('fall'):
  alpha=sprite.getchannel('A').point(lambda val: 255 if val>64 else 0)
  box=alpha.getbbox()
  if box:
   projected=top+box[3]
   # Do not let the sprite pass through the floor; catch its actual painted
   # silhouette rather than letting an airborne leg set the final height.
   if projected>Y0:top-=round(projected-Y0)
   elif f['groundBlend']:top+=round((Y0-projected)*f['groundBlend'])
 return sprite,(left,top)

def prop_sprite(f):
 D=f['drop']
 if not D:return None
 u=min(D['t'],.64);q=smooth(u/.64)
 xx=D['p'][0]+53*(1-math.exp(-4.3*u))
 yy=D['p'][1]+(562-D['p'][1])*(u/.64)**1.7
 a=D['a']+.26+(.86-(D['a']+.26))*q
 sprite,(l,t)=sprite_transform(club,(18.16,86.29),S,a)
 sx,sy=screen((xx,yy)); left=round(sx+l);top=round(sy+t)
 cb=sprite.getchannel('A').point(lambda n:255 if n>64 else 0).getbbox()
 if cb and (top+cb[3]>Y0 or D['t']>=.64):top=round(Y0-cb[3]+3)
 return sprite,(left,top)

def effects(c,f):
 r=f['r']
 for e in events:
  if not e.get('fx'):continue
  dt=r-e['physical']; heav=e['kind']=='heavy'
  max_t=.41 if heav else .32
  if not 0<=dt<max_t:continue
  k=e['fx']
  if k=='strike':x,y=e['screen']
  elif k=='block':x,y=screen(f['tip']);x-=14;y+=15
  else:
   x,y=screen(f['m']['torso']['p']);x+=13;y-=25
  L=Image.new('RGBA',c.size);d=ImageDraw.Draw(L)
  p=dt/max_t; alpha=(1-p)**1.85
  ink=(244,210,149) if k!='hurt' else (190,135,105)
  if dt<.105:
   q=1-dt/.105; bolt=8+(7 if heav else 1)*(1-q)
   d.ellipse((x-bolt,y-bolt,x+bolt,y+bolt),fill=(*ink,int(211*q)))
   c.alpha_composite(L.filter(ImageFilter.GaussianBlur(4.0 if heav else 3.0)))
   L=Image.new('RGBA',c.size);d=ImageDraw.Draw(L)
   b=3.0*q
   d.ellipse((x-b,y-b,x+b,y+b),fill=(255,237,196,int(238*q)))
  n=12 if heav else 8
  for i in range(n):
   a=i*math.tau/n+.37
   speed=(42 if heav else 29)*(1+((i*37)%11)/10)
   sx=math.cos(a);sy=math.sin(a)
   dx=x+sx*(4+speed*dt)+dt*(18 if k=='strike' else 0)
   dy=y+sy*(4+speed*dt)+dt*dt*105
   tail=2+5*alpha
   d.line([(dx-tail*sx,dy-tail*sy),(dx,dy)],fill=(*ink,int(222*alpha)),width=2 if i%3==0 else 1)
  c.alpha_composite(L)

def camera(c,r):
 dx=dy=0.
 for e in events:
  if not e.get('fx'):continue
  d=r-e['physical']
  if not 0<=d<.235:continue
  size={'quick':2.8,'heavy':5.0,'block':3.0,'hurt':3.0,'fall':3.8}.get(e['kind'],0.)
  damp=math.exp(-d*15)*min(1,d/.014)*(1-smooth((d-.15)/.085))
  dx+=size*damp*math.sin(48*d);dy+=size*.45*damp*math.sin(63*d+.4)
 # 1.4% overscan permits a small whole-scene impulse without exposed edges.
 k=.986
 return c.transform((w,h),Image.Transform.AFFINE,(k,0,w*(1-k)*.5-dx,0,k,h*(1-k)*.5-dy),Image.Resampling.BICUBIC)

def frame(i):
 f=frames[i];t=f['t'];c=bg.copy()
 k,x,y,sc,a=foe_timeline(t); hero=f['m']
 points=[(x,y,128,45,9),(x-25,y-1,70,17,5),(x+18,y+2,71,16,5)]
 if f.get('fall'):
  xx,_=screen(hero['pelvis']['p']); hx,_=screen(hero['head']['p'])
  m=f['groundBlend']
  points.append((xx-10,Y0,130,38+20*m,6));points.append(((hx+xx)*.5,Y0,int(122*m),40,6))
 else:
  for side in ('near','far'):
   xx,yy=screen(hero[side+'Foot']['p']);gx,gy=screen((hero[side+'Foot']['p'][0],GROUND-(10 if side=='far' else 0)))
   q=max(.18,1-abs(gy-yy-26*S)/20)
   points.append((gx+6,gy,int(173*q),15+2*(1-q),4))
 d_shadow(c,points)
 e,v=sprite_transform(foe[k],foePivot[k],sc,a);c.alpha_composite(e,(round(x+v[0]),round(y+v[1])))
 z,p=actor(f);c.alpha_composite(z,p)
 m=prop_sprite(f)
 if m:c.alpha_composite(*m)
 if f.get('fall') and .08<f['groundBlend']<.92:
  L=Image.new('RGBA',c.size); d=ImageDraw.Draw(L); x0,_=screen(hero['pelvis']['p'])
  v=f['groundBlend']
  for n in range(5):
   px=x0+(n-2)*(9+10*v);py=Y0-3-v*(5+n*1.1);r=1.5+2*v
   d.ellipse((px-r,py-r,px+r,py+r),fill=(143,128,92,int(90*(1-v))))
  c.alpha_composite(L.filter(ImageFilter.GaussianBlur(1.7)))
 effects(c,f)
 return camera(c,f['r']).convert('RGB')

if __name__=='__main__':
 if selected=='preview':
  for t in (1,2.85,3.52,3.72,5.77,6.08,6.21,6.50,8.73,10.61,14.6,15.4,15.73,16.3,17.8):
   frame(round(t*scene['fps'])).save('/tmp/114-%04d.jpg'%round(t*scene['fps']),quality=91)
 else:
  outpath=Path(args[6]) if len(args)>6 else Path('shron-114-combat.mp4')
  with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(scene['fps']),'-i','-','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(outpath)],stdin=subprocess.PIPE) as en:
   for i in range(len(frames)):en.stdin.write(frame(i).tobytes())
   en.stdin.close()
   if en.wait():raise SystemExit('ffmpeg failed')

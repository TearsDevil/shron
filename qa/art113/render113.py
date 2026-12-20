"""One visual, offline battle using the existing D6 and Gatekeeper art."""
from pathlib import Path
import math, json, subprocess, sys, importlib.util
from PIL import Image,ImageDraw,ImageFilter,ImageFont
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
 targetCues=[(3.43,'defend',.21),(5.62,'warning',.43)]
 for start,k,len0 in targetCues:
  if start<=t<start+len0:key=k
 for e in events:
  z=t-e['t']
  if e['kind'] in ('quick','heavy'):
   if -.03<=z<.38:key='hurt'
   if 0<=z<.59:
    x+= (18 if e['kind']=='heavy' else 12)*math.sin(math.pi*smooth(z/.59));ang=-.06*math.sin(math.pi*smooth(z/.59))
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
 im.alpha_composite(layer.filter(ImageFilter.GaussianBlur(6)))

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

def spark(c,t,p,event):
 z=t-event['t']
 if not (0<=z<.21):return
 k=event['fx']
 if k=='strike':x,y=screen(p['tip'])
 elif k=='block':x,y=screen(p['tip']);x-=15;y+=14
 else:
  x,y=screen(p['m']['torso']['p']);x+=13;y-=25
 L=Image.new('RGBA',c.size);d=ImageDraw.Draw(L)
 q=z/.21; opacity=(1-q)**1.55
 color=(244,225,172) if k!='hurt' else (207,120,90)
 for i in range(7 if k=='block' else 5):
  a=i*math.tau/7+.24
  r=7+q*(18 if k=='block' else 11)
  i0=(x+math.cos(a)*r,y+math.sin(a)*r);i1=(i0[0]+math.cos(a)*(2+3*opacity),i0[1]+math.sin(a)*(2+3*opacity))
  d.line([i0,i1],fill=(*color,int(190*opacity)),width=2)
 c.alpha_composite(L)

FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans'
F1=ImageFont.truetype(FONT+'-Bold.ttf',19);F2=ImageFont.truetype(FONT+'.ttf',16)
def frame(i):
 f=frames[i];t=f['t'];c=bg.copy()
 k,x,y,sc,a=foe_timeline(t)
 hero=f['m']
 points=[(x,y,125,43,9)]
 if f.get('fall'):
  xx,yy=screen(hero['pelvis']['p']);points.append((xx-14,Y0-1,151,63,7))
 else:
  for side in ('near','far'):
   xx,yy=screen(hero[side+'Foot']['p']);gx,gy=screen((hero[side+'Foot']['p'][0],GROUND-(10 if side=='far' else 0)))
   points.append((gx+6,gy,int(126*max(.18,1-abs(gy-yy-26*S)/20)),13,4))
 d_shadow(c,points)
 e,v=sprite_transform(foe[k],foePivot[k],sc,a);c.alpha_composite(e,(round(x+v[0]),round(y+v[1])))
 z,p=actor(f);c.alpha_composite(z,p)
 m=prop_sprite(f)
 if m:c.alpha_composite(*m)
 for event in events:
  if event.get('fx'):spark(c,t,f,event)
 d=ImageDraw.Draw(c);d.text((31,22),'СХРОН  /  D6',font=F1,fill='#ead09a',stroke_width=1,stroke_fill='#18241b')
 d.text((32,52),'Гнилая Топь · Гатейник',font=F2,fill='#e4ddd0',stroke_width=1,stroke_fill='#18241b')
 if f['label']:
  b=d.textbbox((0,0),f['label'],font=F1);cx=w//2;ww=b[2]+38
  d.rounded_rectangle((cx-ww/2,648,cx+ww/2,685),radius=10,fill=(16,25,19,220),outline='#a5966a')
  d.text((cx,666),f['label'],anchor='mm',font=F1,fill='#ede3c8')
 return c.convert('RGB')
if selected=='preview':
 for t in (1,2.85,3.7,5.75,6.1,8.4,10.3,12.5,14.55,15.2,15.55,17.4):
  frame(round(t*20)).save('/tmp/113-%04d.jpg'%round(t*20),quality=91)
else:
 outpath=Path(args[6]) if len(args)>6 else Path('shron-113-combat.mp4')
 with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','20','-i','-','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(outpath)],stdin=subprocess.PIPE) as en:
  for i in range(len(frames)):en.stdin.write(frame(i).tobytes())
  en.stdin.close()
  if en.wait():raise SystemExit('ffmpeg failed')

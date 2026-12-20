"""20 s offline choreography. No game state, connections, damage or rewards."""
import os, sys, json, math, subprocess
from pathlib import Path
artpath,base,pack109,pack110,world,origfoe,output=sys.argv[1:8]
ROOT=Path(__file__).resolve().parent
FPS=24; N=20*FPS
from beast import BeastArt,render,smooth,mix,J,SCALE,sample,rot,angle,ik
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
O=np.array((493,294),float)
HITS=[dict(t=4.15,kind='quick',fx='strike',freeze=.083),dict(t=6.56,kind='block',fx='block',freeze=.073),
      dict(t=9.19,kind='miss',freeze=0),dict(t=11.46,kind='hurt',fx='hurt',freeze=.083),
      dict(t=14.81,kind='heavy',fx='strike',freeze=.145)]
pad=0
for e in HITS:
 e['physical']=e['t']+pad;pad+=e['freeze']
def slow(r):
 pad=0
 for e in HITS:
  if r<e['physical']:return r-pad
  if r<e['physical']+e['freeze']:return e['t']
  pad+=e['freeze']
 return r-pad
def phase(t,a,b):return smooth((t-a)/(b-a))
def pulse(t,a,b,c):return phase(t,a,b)*(1-phase(t,b,c))
def swing(t,a,b):
 u=max(0,min(1,(t-a)/(b-a)))
 return smooth(u),math.sin(math.pi*u)**2
# [hip-x, hip-y, torso-turn, head turn, fore claw dx/dy, rear claw dx/dy].
KEYS=[
 (0,(33,0,0,0,[0,0],[0,0])),(.72,(31,7,.035,-.03,[3,-6],[2,-10])),
 (1.35,(14,10,-.09,.025,[-6,0],[4,2])),(2.04,(-5,17,-.13,.06,[-12,-2],[6,-8])),
 (2.92,(-26,5,-.025,.01,[0,0],[0,0])),
 (3.64,(-25,7,-.06,.035,[-5,-5],[-40,-32])),(4.15,(-27,8,-.045,.025,[-9,-5],[-48,-41])),
 (4.29,(-10,22,.20,-.16,[13,-26],[37,-47])),(4.62,(-20,17,.11,-.04,[-3,-11],[13,-60])),
 (5.16,(-26,5,0,0,[0,0],[1,-10])),
 (5.88,(-16,11,.17,-.07,[62,-121],[5,-29])),(6.23,(-20,12,.14,-.07,[81,-151],[6,-24])),
 (6.56,(-42,23,-.27,.035,[-63,-46],[-20,-31])),(6.79,(-44,28,-.33,.08,[-28,-11],[17,-17])),
 (7.40,(-28,7,.035,0,[0,0],[0,0])),
 (8.15,(-25,6,.05,-.055,[14,0],[10,5])),(8.76,(-32,21,.28,-.19,[101,-156],[19,-122])),
 (9.04,(-32,21,.32,-.23,[110,-185],[23,-146])),
 (9.19,(-55,37,-.31,-.02,[-86,-83],[-59,-45])),(9.49,(-55,43,-.29,.04,[-94,26],[-62,41])),
 (10.08,(-34,13,.02,-.04,[9,-10],[2,-24])),
 (10.95,(-26,11,.11,-.055,[25,-95],[0,-19])),
 (11.46,(-52,21,-.23,-.03,[-87,-62],[-25,-25])),
 (11.65,(-54,32,-.26,.04,[-32,-32],[-22,8])),(12.32,(-31,11,-.04,.02,[12,-10],[5,1])),
 (13.20,(-26,7,0,-.055,[0,-1],[-3,0])),
 (14.31,(-27,13,-.09,.04,[-16,-24],[-32,-20])),
 (14.81,(-32,12,-.10,.08,[-21,-24],[-45,-32])),
 (14.98,(-7,24,.24,-.14,[47,-31],[43,-80])),
 (15.24,(-1,43,.33,-.18,[46,-46],[83,-85])),
 (15.67,(-5,71,.52,-.22,[25,-34],[67,-50])),
 (16.05,(1,99,.75,-.22,[19,3],[57,-21])),
 (16.47,(8,144,1.10,-.09,[-26,18],[-13,-28])),
 (16.91,(15,168,1.51,-.14,[-55,28],[-50,7])),
 (17.12,(16,170,1.47,-.15,[-44,16],[-36,11])),
 (17.59,(16,169,1.49,-.13,[-37,20],[-44,9])),
]
def beast_pose(t):
 i=next((k for k in range(1,len(KEYS)) if t<=KEYS[k][0]),len(KEYS)-1)
 a,A=KEYS[i-1];b,B=KEYS[i]
 q=phase(t,a,b)
 shift,y,ang,head,fa,na=[mix(A[k],B[k],q) for k in range(6)]
 fb,nb=(-22,-73),(-7,-57)
 f,fl=swing(t,.78,1.36);n,nl=swing(t,1.43,1.98)
 f2,fl2=swing(t,2.01,2.63);n2,nl2=swing(t,2.40,2.94)
 fg=np.array([fb[0]*f+(fb[1]-fb[0])*f2,-fl*21-fl2*28])
 ng=np.array([nb[0]*n+(nb[1]-nb[0])*n2,-nl*25-nl2*22])
 # A single step into each lunge. Both world-space feet rest between swings.
 for a,b,c,d,dist in [(6.27,6.51,6.90,7.37,30),(8.99,9.16,9.72,10.15,35),(11.20,11.43,11.88,12.31,29)]:
  f,up=swing(t,a,b); f2,back=swing(t,c,d)
  fg+=(-dist*(f-f2),-19*(up+back))
 # A backward recovery step after the decisive hit, followed by collapse.
 q2,lift=swing(t,15.00,15.52)
 ng+=[46*q2,-29*lift]
 # Initially the whole approach starts further away; compensate the neutral hip coordinate.
 fg[0]+=33;ng[0]+=33
 quiet=(1-phase(t,15,16.75))
 breath=quiet*(1.8*math.sin(4.35*t)+.6*math.sin(8.7*t))
 return [float(shift),float(y+breath),float(ang+breath*.008),float(head),fa,na,fg,ng]
def raster_target(e):
 _,core,*_=sample(beast_pose(e['t']))
 return list(O+SCALE*core((160,218)))
for e in HITS:
 if e.get('fx')=='strike':e['screen']=raster_target(e)
movie={'fps':FPS,'events':HITS,'frames':[{'t':slow(i/FPS),'r':i/FPS} for i in range(N)]}
p=Path(output);p.parent.mkdir(parents=True,exist_ok=True)
src=p.parent/'timing.json';src.write_text(json.dumps(movie))
scene=p.parent/'scene.json'
hero=ROOT/('hero-local.mjs' if os.getenv('SHRON115_LOCAL') else 'hero.mjs')
with scene.open('wb') as out: subprocess.run(['node',str(hero),str(Path(base)/'d6-104.json'),str(src)],stdout=out,check=True)
# Import the unchanged D6 compositing, effects and camera machinery from 114.
import importlib.util
spec=importlib.util.spec_from_file_location('d6',ROOT.parent/'art114'/'render114.py')
d6=importlib.util.module_from_spec(spec);saved=sys.argv
try:
 sys.argv=[str(spec.origin),'stand',base,pack109,pack110,str(scene),world,origfoe]
 spec.loader.exec_module(d6)
finally: sys.argv=saved
art=BeastArt(artpath)
W,H=d6.w,d6.h
DUST=[(-26,-13),(5,-28),(26,-32),(34,-12),(-40,-39),(12,-41)]
def rendered(i):
 f=d6.frames[i];t,r=f['t'],f['r']; pose=beast_pose(t)
 # Guide claw in the contact window using the existing D6 screen anchor.
 # Touch the club on a block and the hero's upper torso on a hit.
 for e in HITS:
  if e['kind'] not in ('block','hurt'):continue
  strength=pulse(t,e['t']-.19,e['t'],e['t']+.20)
  if strength<=0:continue
  _,core,a,_,_=sample(pose)
  target=np.array(d6.screen(f['tip'] if e['kind']=='block' else f['m']['torso']['p']))
  target+=(-14,15) if e['kind']=='block' else (13,-25)
  # Wrist remains behind the claw tips. Pull smoothly, never snap.
  want=(target-O)/SCALE+[18,-34]
  pose[4]+= (want-a['far'][2])*strength
 # Draw the monster into a cropped buffer to catch the falling silhouette at the floor.
 z=Image.new('RGBA',(580,520))
 local=O-np.array([364,116])
 feet=np.array(render(art,z,pose,local,t=t,air=phase(t,15.8,16.9)))+[364,116]
 top=116
 if t>15.9:
  box=z.getchannel('A').point(lambda a:255 if a>62 else 0).getbbox()
  if box:
   projected=top+box[3]
   target=579
   if projected>target: top-=round(projected-target)
   else:top+=round((target-projected)*phase(t,16.02,16.91))
 c=d6.bg.copy()
 p=f['m']; hpoints=[]
 for side in ('near','far'):
  xx,yy=d6.screen(p[side+'Foot']['p']); gx,gy=d6.screen((p[side+'Foot']['p'][0],576-(10 if side=='far' else 0)))
  q=max(.18,1-abs(gy-yy-26*d6.S)/20)
  hpoints.append((gx+6,gy,int(173*q),15+2*(1-q),4))
 q=phase(t,15.87,16.9)
 for j,(x,y) in enumerate(feet):
  level=O[1]+(521 if j else 520)*SCALE
  hpoints.append((x,level,int((1-q)*max(30,151-abs(level-y-22)*6)),19,5))
 if q>0:hpoints.extend([(620,579,int(q*160),70,10),(673,577,int(q*142),61,7)])
 d6.d_shadow(c,hpoints)
 c.alpha_composite(z,(364,top))
 c.alpha_composite(*d6.actor(f))
 # A low cloud confined to the collapse, plus sparse local marsh motes.
 L=Image.new('RGBA',c.size);draw=ImageDraw.Draw(L)
 v=t-16.57
 if 0<=v<.82:
  for j,(x,y) in enumerate(DUST):
   px=624+x*(1+1.6*v);py=579+y*v;rd=2.1+v*3.1+(j%3)*.65
   draw.ellipse((px-rd,py-rd,px+rd,py+rd),fill=(160,145,111,int(86*math.sin(math.pi*v/.82)**.72)))
 for j in range(11):
  x=388+(j*137)%505+math.sin(t*.61+j)*11
  y=330+(j*73)%216+math.sin(t*.76+j*3)*8
  alpha=int(30+27*math.sin(t*1.9+j*2))
  draw.ellipse((x,y,x+2,y+2),fill=(181,199,124,alpha))
 c.alpha_composite(L.filter(ImageFilter.GaussianBlur(1.05)))
 d6.effects(c,f)
 c=d6.camera(c,r)
 # Stationary, closer camera using the same artwork; fixed scale, no actor-driven pan.
 return c.crop((141,205,901,633)).resize((1280,720),Image.Resampling.BICUBIC).convert('RGB')

if '--preview' in sys.argv:
 for t in (0,1.5,3.3,4.15,6.56,9.19,11.46,14.81,15.67,16.46,17.8,19.5):
  i=min(N-1,round((t+sum(e['freeze'] for e in HITS if e['t']<t))*FPS))
  rendered(i).save(p.parent/f'p{i:03d}.jpg')
else:
 with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),'-i','-','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(p)],stdin=subprocess.PIPE) as en:
  for i in range(N):en.stdin.write(rendered(i).tobytes())
  en.stdin.close()
  if en.wait():raise SystemExit('ffmpeg failed')

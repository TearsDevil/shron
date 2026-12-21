"""Private 24-layer Gatekeeper: affine two-joint rig and sparse, alpha WebP atlas."""
import argparse, hashlib, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'art133'))
from quadruped import ik, pulse, between, rotate, polar

NAMES="head jaw eyes_glow neck torso pelvis upper_arm_far forearm_far hand_far upper_arm_near forearm_near hand_near thigh_far shin_far foot_far thigh_near shin_near foot_near weapon cloth_front cloth_back moss decor swamp_splash".split()
RESAMPLE=Image.Resampling.LANCZOS
CANVAS=(460,430); G=np.array((235.,375.)); CORE=np.array((250.,214.))
RATIO=.8
# Rectangles and local pivots authored after trimming the 24 different source canvases.
BOX={
 'head':(192,24,115,142),'jaw':(201,105,66,34),'neck':(214,102,71,81),
 'torso':(178,124,145,112),'pelvis':(207,195,112,86),
 'foot_far':(169,320,77,52),'foot_near':(249,326,76,57),
 'hand_far':(143,218,58,50),'hand_near':(278,217,58,55),
 'cloth_front':(214,222,70,95),'cloth_back':(267,208,74,114),
 'moss':(205,153,100,70),'decor':(277,232,31,59),
 'weapon':(87,193,153,101)
}
CHAINS={
 'leg_far': ([(237,233),(202,285),(211,340)],['thigh_far','shin_far'],[(.79,.22,.21,.76),(.40,.16,.69,.86)],(51,42)),
 'leg_near': ([(277,237),(271,294),(285,342)],['thigh_near','shin_near'],[(.62,.16,.25,.87),(.35,.15,.65,.83)],(53,46)),
 'arm_far': ([(212,149),(175,198),(178,236)],['upper_arm_far','forearm_far'],[(.75,.22,.26,.81),(.86,.25,.12,.76)],(51,44)),
 'arm_near': ([(284,148),(321,190),(306,230)],['upper_arm_near','forearm_near'],[(.64,.15,.18,.83),(.78,.16,.23,.82)],(61,49))
}
BONES={k:np.array(v[0],float) for k,v in CHAINS.items()}
CLIPS={'idle':1.60,'idle2':1.45,'idle3':1.28,'ready':.94,'ready2':.92,'ready3':.86,'incoming':.76,'incoming2':.83,'incoming3':.71,'heavy':1.06,'heavy2':1.18,'heavy3':.98,'guard':.68,'guard2':.73,'guard3':.65,'hurt':.52,'fall':1.16}
HITS={'incoming':.34,'incoming2':.38,'incoming3':.30,'heavy':.51,'heavy2':.60,'heavy3':.46}

def trimmed(p):
 with Image.open(p) as original:
  assert original.format=='PNG',p
  img=original.convert('RGBA')
  a=img.getchannel('A')
  assert a.getextrema()[0]==0 and a.getextrema()[1]>=224,p
  a=a.point(lambda n:0 if n<9 else n)
  img.putalpha(a)
  return img.crop(a.getbbox()),{'size':img.size,'bounds':a.getbbox(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}

def draw(dst, img, a, p, theta=0, opacity=1, sx=1, sy=1):
 if opacity<.012:return
 a,p=np.asarray(a),np.asarray(p)
 if opacity<.998:
  img=img.copy();img.putalpha(img.getchannel('A').point(lambda k:round(k*opacity)))
 cor=rotate((np.array([[0,0],[img.width,0],[0,img.height],[img.width,img.height]])-a)*[sx,sy],theta)+p
 lo=np.floor(cor.min(0)).astype(int);hi=np.ceil(cor.max(0)).astype(int)
 delta=rotate(lo-p,-theta)/[sx,sy]+a
 co,si=math.cos(theta),math.sin(theta)
 tile=img.transform(tuple(hi-lo),Image.Transform.AFFINE,(co/sx,si/sx,delta[0],-si/sy,co/sy,delta[1]),Image.Resampling.BICUBIC)
 dst.alpha_composite(tile,tuple(lo))

class Gate:
 def __init__(self,src):
  self.parts={};self.audit={}
  for i,key in enumerate(NAMES,1):
   f=src/f'{i:02}_{key}.png';self.parts[key],self.audit[key]=trimmed(f)
  for key,(_,_,w,h) in BOX.items():
   self.parts[key]=self.parts[key].resize((w,h),RESAMPLE)
  for _,names,_,sz in CHAINS.values():
   for name in names:self.parts[name].thumbnail((125,125),RESAMPLE)
  self.parts['eyes_glow']=self.parts['eyes_glow'].resize((33,11),RESAMPLE)
  self.parts['swamp_splash']=self.parts['swamp_splash'].resize((168,77),RESAMPLE)

 def frame(self,kind,t):
  a=t/CLIPS[kind];ph=int(kind[-1]) if kind[-1].isdigit() else 1;name=kind.rstrip('23')
  breathing=math.sin(2*math.pi*a)*(1 if name in ('idle','ready') else .25)
  brace=pulse(a,0,.39,1) if name=='guard' else 0
  ready=pulse(a,0,.52,1) if name=='ready' else 0
  hurt=pulse(a,0,.23,1) if name=='hurt' else 0
  fall=between(a,.17,1) if name=='fall' else 0
  stamp=HITS.get(kind,0)/CLIPS[kind]
  wind=pulse(a,0,stamp*.62,stamp) if stamp else 0
  blows=pulse(a,stamp*.60,stamp,min(.94,stamp+.34)) if stamp else 0
  splash=pulse(a,stamp,min(.94,stamp+.12),min(1,stamp+.37)) if stamp else (.70*pulse(a,.46,.66,.97) if name=='fall' else 0)
  heavy=name=='heavy'; phase=(ph-1)
  shift=np.array([13*wind-(21+phase*6+14*heavy)*blows+14*hurt-46*fall,2.1*breathing+10*brace+11*ready+12*wind+13*blows+145*fall])
  angle=.016*breathing+.18*wind-.21*blows+.14*hurt-.075*brace-1.32*fall
  root=lambda p: CORE+shift+rotate(np.asarray(p)-CORE,angle)
  out=Image.new("RGBA",CANVAS)
  def place(key, pivot, p, theta=0, opacity=1,sx=1,sy=1):
   return draw(out,self.parts[key],pivot,p,theta,opacity,sx,sy)
  def part(key, relax=0., delta=(0,0), alpha=1., pivot=None):
   x,y,w,h=BOX[key];pin=pivot if pivot else (w*.5,h*.42)
   place(key,pin,root(np.array([x,y])+pin)+delta,angle+relax,alpha)
  def chain(key, target, kick=(0,0)):
   bone=BONES[key]
   points=ik(bone,root(bone[0]),np.asarray(target))
   # Planted ankle stays exact: movement is taken by the knee/hip instead.
   points[-1]=target
   points[1]+=kick
   _,names,axes,thickness=CHAINS[key]
   for j in (1,0):
    partName=names[j];image=self.parts[partName];f=axes[j]
    q=np.array(image.size)*f[:2];r=np.array(image.size)*f[2:]
    v=r-q;w=points[j+1]-points[j]
    longitudinal=(math.hypot(*w)+4)/max(1.,math.hypot(*v))
    in_up=polar(v);out_up=polar(w)
    # First rotate the sprite's anatomical axis to X, then fit length and thickness.
    orient=Image.new('RGBA',(232,232))
    origin=(70,115)
    draw(orient,image,q,origin,-in_up)
    trim=orient.getchannel('A').getbbox()
    orient=orient.crop(trim)
    pin=np.array(origin)-trim[:2]
    scale_y=thickness[j]/max(1.,orient.height)
    draw(out,orient,pin,points[j],out_up,1.,longitudinal,scale_y)
   return points
  for side in ('far','near'):
   key='leg_'+side;tip=BONES[key][-1]+np.array([(-19 if side=='far' else 12)*fall,22*fall])
   _,_,w,h=BOX['foot_'+side]
   foot_pin=(w*.60,h*.38)
   place('foot_'+side,foot_pin,tip,(-.22 if side=='far' else .34)*fall)
   chain(key,tip)
  part('cloth_back',.095*breathing+.33*wind-.31*blows,pivot=(29,6))
  far_tip=root(BONES['arm_far'][-1])+[-16*brace-22*blows,-29*brace-21*wind+14*fall]
  f=chain('arm_far',far_tip)
  place('hand_far',(38,22),f[-1],angle+.20*brace)
  part('pelvis');part('torso')
  part('cloth_front',-.08*breathing+.21*wind-.20*blows,pivot=(36,8))
  part('moss',.036*breathing+.095*wind-.08*blows,alpha=.88,pivot=(53,11))
  part('decor',.12*breathing+.26*wind-.34*blows,pivot=(16,8))
  near_delta=[(16+6*phase)*wind-(43+9*phase)*blows-42*brace,
              -(47+16*heavy+9*phase)*wind+(15+31*heavy-7*phase)*blows-44*brace+19*fall]
  n=chain('arm_near',root(BONES['arm_near'][-1])+near_delta)
  grip=n[-1]+[-10,9]
  weapon_turn=.80*wind+(-.78 if heavy else -.26)*blows+.57*brace-.76*fall
  if ph==2:weapon_turn-=.31*blows
  if ph==3:weapon_turn+=.18*wind
  place('weapon',(127,81),grip,weapon_turn)
  place('hand_near',(35,19),n[-1],angle+.30*wind-.27*blows)
  part('neck',.037*breathing-.08*blows)
  pivot=np.array((56,118));head_spot=root(np.array(BOX['head'][:2])+pivot)+[-2*ready,0]
  turn=angle*.66+.06*wind-.12*blows+.07*hurt
  opening=2*breathing+5*ready+7*wind+10*blows+5*fall
  jaw_anchor=head_spot+rotate(np.array([0,-27]),turn)
  place('jaw',(45,8),jaw_anchor+[0,max(0,opening)],turn+max(0,opening)*.017)
  place('head',pivot,head_spot,turn)
  eyes=head_spot+rotate(np.array([-16,-54]),turn)
  place('eyes_glow',(16,5),eyes,turn, min(.84,.24+phase*.10+.19*ready+.20*wind+.14*blows)*(1-fall))
  if splash>.02:
   place('swamp_splash',(84,67),(G[0]-75-11*phase if stamp else G[0]-40,G[1]-1),0,.76*splash,sx=.80+.36*splash,sy=.68+.41*splash)
  return out

def bake(src, proof, out, compact=False):
 rig=Gate(src);proof.mkdir(parents=True,exist_ok=True)
 (proof/'alpha-audit.json').write_text(json.dumps(rig.audit,indent=2))
 sheet=Image.new('RGB',(800,len(CLIPS)*151),'#4a4644');pen=ImageDraw.Draw(sheet)
 m={'version':1,'profile':'gatekeeper','sourceCount':24,'complete':True,'pages':[],'clips':{}}
 size=2048;page=Image.new('RGBA',(size,size));x=y=2;row=0
 def seal():
  nonlocal page,x,y,row
  out.mkdir(parents=True,exist_ok=True)
  d=out/f"foe-{len(m['pages'])}.webp"
  page.crop((0,0,size,y+row+2)).save(d,'WEBP',quality=78,method=4)
  m['pages'].append({'src':d.name,'sha256':hashlib.sha256(d.read_bytes()).hexdigest()})
  page=Image.new('RGBA',(size,size));x=y=2;row=0
 for line,(name,duration) in enumerate(CLIPS.items()):
  mark=HITS.get(name)
  picks=[0,duration*.24,mark if mark else duration*.5,duration*.76,duration]
  for j,at in enumerate(picks):
   im=rig.frame(name,at);im.thumbnail((156,139),RESAMPLE)
   sheet.paste(im,(j*160+2,line*151),im);pen.text((j*160+4,line*151+136),f'{name} {at:.2f}',fill='white')
  if not out:continue
  stem=name.rstrip('23')
  if compact and stem!=name and stem in {'idle','ready','guard'}:
   base=m['clips'][stem]
   frames=[[round(row[0]*duration/base['duration'],5),*row[1:]] for row in base['frames']]
   m['clips'][name]={'duration':duration,'impact':None,'frames':frames}
   continue
  times=sorted(set(np.linspace(0,duration,max(6,round(duration*(8 if compact else 10))+1)).round(5).tolist()+([mark] if mark else [])))
  frames=[]
  for t in times:
   im=rig.frame(name,t);box=im.getchannel('A').getbbox();assert box
   im=im.crop(box);im=im.resize(tuple(max(1,round(n*RATIO)) for n in im.size),RESAMPLE)
   w,h=im.size
   if x+w+2>size:y+=row+2;row=0;x=2
   if y+max(row,h)+2>size:seal()
   page.alpha_composite(im,(x,y))
   frames.append([float(t),len(m['pages']),x,y,w,h,int(608-G[0]+box[0]),int(579-G[1]+box[1])])
   x+=w+2;row=max(row,h)
  m['clips'][name]={'duration':duration,'impact':mark,'frames':frames}
 sheet.save(proof/'gatekeeper-compositions.jpg',quality=90)
 if out:
  seal();assert len(m['pages'])<=6
  (out/'foe.json').write_text(json.dumps(m,separators=(',',':'))+'\n')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('sources',type=Path);p.add_argument('proof',type=Path);p.add_argument('--out',type=Path);p.add_argument('--compact',action='store_true');a=p.parse_args()
 bake(a.sources,a.proof,a.out,a.compact)

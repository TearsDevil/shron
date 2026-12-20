"""Generate only derived runtime D6 body + fore-hand frames and attachment anchors."""
from pathlib import Path
import json,sys,subprocess,math,hashlib,tempfile
from PIL import Image,ImageDraw,ImageChops
import numpy as np

prev,base,p109,p110,scene,world,foe,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
local=prev/'qa/art114/choreo-local.mjs'
module=(local if local.exists() else prev/'qa/art114/choreo114.mjs').as_uri()
dex={
 'idle':(13.39,13.96),'attack':(3.24,4.56),'heavy':(5.04,7.32),
 'guard':(7.72,9.07),'dodge':(9.76,11.06),'hurt':(12.25,13.37),'fall':(14.01,15.86)
}
req={}
for family in ('blunt','slash','pierce','fist'):
 for kind,(a,b) in dex.items():
  if family in ('slash','fist') and kind not in ('attack','heavy'):continue
  if family=='pierce' and kind not in ('idle','attack','heavy','guard'):continue
  n=math.ceil((b-a)*(10 if kind in ('attack','heavy','fall') else 8))
  times=[round((b-a)*i/n,6) for i in range(n+1)]
  req[family+'-'+kind]={'offset':a,'duration':b-a,'stamps':times}
with tempfile.TemporaryDirectory(prefix="shron118-") as tmp:
 wanted=Path(tmp)/'wanted.json';wanted.write_text(json.dumps(req))
 poses=json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('poses.mjs')),str(base/'d6-104.json'),str(wanted),module]))
file=prev/'qa/art114/render114.py';saved=sys.argv
try:
 sys.argv=[str(file),'stand',str(base),str(p109),str(p110),str(scene),str(world),str(foe)]
 g={'__file__':str(file),'__name__':'bake118'}
 exec(compile(file.read_text(),str(file),'exec'),g)
finally:sys.argv=saved
arm=g['arm'];S=g['S'];actor=g['actor'];screen=g['screen']
SIZE=1536; page=None; idx={'version':1,'pages':[],'clips':{}}
x=y=2;line=0
def reset():
 global x,y,line,page
 x=y=2;line=0;page=Image.new('RGBA',(SIZE,SIZE))
def seal():
 if page is not None and line>0:
  n=f'hero-{len(idx["pages"])}.webp';p=out/n
  page.crop((0,0,SIZE,y+line+2)).save(p,'WEBP',quality=73,method=4,exact=False)
  idx['pages'].append({'src':n,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 reset()
def pack(im,xy):
 global x,y,line
 a=im.getchannel('A');box=a.point(lambda n:255 if n>5 else 0).getbbox()
 if not box:return None
 b=(max(0,box[0]-1),max(0,box[1]-1),min(im.width,box[2]+1),min(im.height,box[3]+1))
 im=im.crop(b); nw,nh=max(1,round(im.width*.8)),max(1,round(im.height*.8))
 if x+nw+2>SIZE:
  if y+line+nh+4>SIZE:seal()
  else:x=2;y+=line+2;line=0
 if y+max(line,nh)+2>SIZE:seal()
 page.alpha_composite(im.resize((nw,nh),Image.Resampling.LANCZOS),(x,y))
 result=[len(idx['pages']),x,y,nw,nh,int(xy[0]+b[0]),int(xy[1]+b[1])]
 x+=nw+2;line=max(line,nh)
 return result
reset()
hand=arm.ARTS['near-hand.png'].copy();cut=Image.new('L',hand.size);d=ImageDraw.Draw(cut)
d.polygon([(5,19),(12,21),(14,32),(12,42),(7,40),(4,32)],fill=255)
d.polygon([(11,26),(13,28),(16,30),(18,34),(16,37),(12,33)],fill=255)
hand.putalpha(ImageChops.multiply(cut,hand.getchannel('A')))
origin=arm.L['near-hand.png']['origin']
for key,frames in poses.items():
 rows=[]
 for t,f in zip(req[key]['stamps'],frames):
  im,xy=actor(f)
  frame=pack(im,xy)
  if not frame:raise RuntimeError(key)
  # The existing renderer establishes the same crop origin. The fore-hand
  # fragment is painted a second time so the grip covers the actual prop.
  handcanvas=Image.new('RGBA',(arm.FW,arm.FH))
  arm.paste_sprite(handcanvas,origin,'nearHand',hand,f['m'])
  front=pack(handcanvas.resize(im.size,Image.Resampling.LANCZOS),xy)
  pose=[round(v,4) for v in [*screen(f['grip']),f['theta'],*screen(f['off']),f['offAngle']]]
  rows.append([t,*frame,front,pose,f['drop']])
 idx['clips'][key]={'duration':round(req[key]['duration'],6),'frames':rows}
 print(key,len(rows),flush=True)
seal()
(out/'hero.json').write_text(json.dumps(idx,separators=(',',':'))+'\n')

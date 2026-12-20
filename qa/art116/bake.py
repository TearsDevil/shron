"""Private 115 animations -> optimized, trimmed sprites for live 116 playback."""
import os, sys, json, math
from pathlib import Path
from PIL import Image,ImageFilter
import numpy as np
from bisect import bisect_left

# Arguments: 115 directory, original D6, packs 109 and 110, background,
# legacy 114 foe folder, 114 scene JSON, output directory.
previous,base,p109,p110,world,foo,scene114,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
scratch=out.parent/'bake116';scratch.mkdir(exist_ok=True)
file=previous/'qa/art115/scene.py'
sys.path.insert(0,str(file.parent))
original=sys.argv
try:
 sys.argv=[str(file),str(previous/'art'),str(base),str(p109),str(p110),str(world),str(foo),str(scratch/'unused.mp4')]
 ns={'__file__':str(file),'__name__':'bake_115'}
 exec(compile(file.read_text().split("if '--preview' in sys.argv:")[0],str(file),'exec'),ns)
finally:sys.argv=original
d6=ns['d6']; pose=ns['beast_pose']; render=ns['render']; art=ns['art']
O=ns['O']; phase=ns['phase']; source=json.loads(scene114.read_text())['frames']
times={id(xs):[q['t'] for q in xs] for xs in (source,d6.frames)}
def nearest(xs,t):
 i=bisect_left(times[id(xs)],t)
 return min(xs[max(0,i-1):min(len(xs),i+1)],key=lambda x:abs(x['t']-t))
def hero(t,defeat=False):
 f=nearest(source if defeat else d6.frames,t)
 return d6.actor(f)
def monster(t):
 z=Image.new('RGBA',(480,490)); xy=np.array([385,153]); 
 feet=render(art,z,pose(t),O-xy,t=t,air=phase(t,15.8,16.9))
 if t>15.9:
  box=z.getchannel('A').point(lambda a:255 if a>62 else 0).getbbox()
  if box:
   projected=xy[1]+box[3]
   xy[1]+=round((579-projected)*(1 if projected>=579 else phase(t,16.02,16.91)))
 return z,xy
# Asset timelines expressed on the simulation clock, not the recorded video.
clips=[
 ('hero','idle',12.65,13.50,None),('hero','attack',3.65,5.08,4.15),('hero','heavy',13.62,15.92,14.81),
 ('hero','guard',5.87,7.17,None),('hero','dodge',8.65,10.03,None),('hero','hurt',11.35,12.40,11.46),
 ('hero','fall',14.39,15.94,None),('foe','idle',12.38,13.45,None),
 ('foe','incoming',5.83,7.40,6.56),('foe','heavy',8.15,10.12,9.19),
 ('foe','hurt',4.15,5.16,4.15),('foe','fall',14.81,17.59,14.81)
]
# Keep each row packed with a two-texel transparent extrusion gap.
index={'clips':{},'pages':[],'impact':{e['kind']:e['screen'] for e in ns['HITS'] if e.get('screen')}}
MAX=1536; page=Image.new('RGBA',(MAX,MAX));x=y=1;line=0
def flush():
 global page,x,y,line
 if x==1 and y==1:return
 path=f"actors-{len(index['pages'])}.webp"
 page.crop((0,0,MAX,y+line+2)).save(out/path,quality=80,method=4,exact=False)
 index['pages'].append({'src':path,'w':MAX,'h':y+line+2})
 page=Image.new('RGBA',(MAX,MAX));x=y=1;line=0
def pack(im,p):
 global x,y,line
 b=im.getchannel('A').point(lambda a:255 if a>3 else 0).getbbox()
 if not b:raise ValueError('empty pose')
 b=(max(0,b[0]-1),max(0,b[1]-1),min(im.width,b[2]+1),min(im.height,b[3]+1))
 im=im.crop(b);w,h=im.size
 if x+w+2>=MAX:y+=line+2;x=1;line=0
 if y+h+2>=MAX:flush()
 page.alpha_composite(im,(x,y))
 coords=[len(index['pages']),x,y,w,h,int(p[0]+b[0]),int(p[1]+b[1])]
 x+=w+2;line=max(line,h);return coords
for who,name,a,b,event in clips:
 frames=[];duration=b-a;num=math.ceil(duration*11)
 stamp=sorted(set([round(a+duration*i/num,5) for i in range(num+1)]+([event] if event else [])))
 for t in stamp:
  im,xy=hero(t,name=='fall') if who=='hero' else monster(t)
  frames.append([round(t-a,5),*pack(im,xy)])
 index['clips'][who+'-'+name]={'duration':round(duration,5),'impact':None if event is None else round(event-a,5),'frames':frames}
 print(who,name,len(frames),flush=True)
flush()
(out/'actors.json').write_text(json.dumps(index,separators=(',',':')))

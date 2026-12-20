"""One fixed camera, same art as 110/111. No game installation or code paths."""
from pathlib import Path
import sys, importlib.util, subprocess, json, math
from PIL import Image,ImageDraw,ImageFilter,ImageOps
import numpy as np
REPO=Path(__file__).parent.parent
selected,*args=sys.argv[1:]
base,pack109,pack110,posepath,world=args[:5]
spec=importlib.util.spec_from_file_location('d6_lower110',REPO/'art110'/'render110.py')
model=importlib.util.module_from_spec(spec)
saved=sys.argv
try:
 sys.argv=[str(spec.origin),'stand',base,pack109,pack110,posepath,world]
 spec.loader.exec_module(model)
finally:sys.argv=saved
arm=model.arm
poses=json.loads(Path(posepath).read_text())
WIDTH,HEIGHT=1160,652
# Fixed master→screen transform: feet on the forest foreground at y=563.
# Render only the actor at 2x and composite; do not rescale the entire scenery each frame.
S=.415; X0=295; GROUND=550; Y0=578
back=ImageOps.fit(Image.open(world).convert('RGBA'),(WIDTH,HEIGHT),Image.Resampling.LANCZOS)
back.alpha_composite(Image.new('RGBA',back.size,(10,18,14,22)))
def frame(f):
 p=f['pose']; pl=p['pelvis']['p']
 # Dynamic sprite box is only a raster optimization; screen transform is constant.
 left=math.floor(X0+(pl[0]-170)*S)
 x0=(left-X0)/S;y0=44
 arm.SCALE=2*S
 arm.offset=np.array((x0,y0))
 arm.FW=round(340*arm.SCALE);arm.FH=round(560*arm.SCALE)
 canvas=Image.new('RGBA',(arm.FW,arm.FH),(0,0,0,0))
 sprite=arm.render(p,True,False,background=canvas,override=model.override,keep_alpha=True)
 sprite=sprite.resize((arm.FW//2,arm.FH//2),Image.Resampling.LANCZOS)
 c=back.copy()
 shadow=Image.new('RGBA',(WIDTH,HEIGHT));d=ImageDraw.Draw(shadow)
 for side in ('far','near'):
  px,py=p[side+'Foot']['p']
  footline=GROUND-(10 if f['kind']=='walk' else 12) if side=='far' else GROUND
  sx=X0+(px+12)*S;sy=Y0+(footline-GROUND)*S
  strength=int(123*(1-min(1,max(0,footline-py)/50)))
  d.ellipse((sx-9,sy-2.8,sx+9,sy+2.8),fill=(6,11,8,strength))
 c.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(2.2)))
 c.alpha_composite(sprite,(left,round(Y0+(y0-GROUND-26)*S)))
 d=ImageDraw.Draw(c);d.rounded_rectangle((24,23,200,70),radius=10,fill=(16,25,20,220),outline=(116,121,84,255))
 arm.banner(c,(40,32),'D6  ·  '+f['label'],19,'#ecd49e',True)
 return c.convert('RGB')
if selected=='preview':
 for i in [3,20,31,104,121,135,163]:
  frame(poses[i]).save('/tmp/112-frame-%s.jpg'%i,quality=92)
else:
 outpath=Path(args[5]) if len(args)>5 else Path('shron-112-fixed-camera.mp4')
 with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{WIDTH}x{HEIGHT}','-r','20','-i','-','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(outpath)],stdin=subprocess.PIPE) as en:
  for p in poses:en.stdin.write(frame(p).tobytes())
  en.stdin.close()
  if en.wait():raise SystemExit('ffmpeg failed')

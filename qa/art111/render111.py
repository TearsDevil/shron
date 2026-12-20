"""Offline video only; use the 110 renderer with identical 110 textures on both sides."""
from pathlib import Path
import sys, importlib.util, subprocess, json
from PIL import Image,ImageDraw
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
def scene(p):
 game=p['game']
 if game:
  model.viewport(True); bg=model.GAME
 else:
  arm.SCALE=.97;arm.offset=np.array((-50,13));arm.FW=556;arm.FH=603; bg=model.back(False)
 def draw(k):
  q=p[k]
  b=model.shadowed(bg,q) if game else bg
  im=arm.render(q,True,False,background=b,override=model.override)
  return im.resize((im.width//2,im.height//2),Image.Resampling.LANCZOS) if game else im
 L,R=draw('left'),draw('right')
 out=Image.new('RGB',(1160,748),'#121e18')
 arm.banner(out,(22,10),'«Схрон» / D6: биомеханика шага',30,'#f1d197',True)
 arm.banner(out,(26,52),'110: прежний цикл ходьбы',21,'#eee9d5',True)
 arm.banner(out,(610,52),'111: новый цикл',21,'#eee9d5',True)
 out.paste(L,(5+(568-L.width)//2,82+(609-L.height)//2));out.paste(R,(586+(568-R.width)//2,82+(609-R.height)//2))
 arm.banner(out,(26,710),p['label']+'  /  '+p['tag'],18,'#9bdbca',True)
 d=p['diagnostics']
 line='Ближняя: '+d['near']['state']+'  ·  Дальняя: '+d['far']['state']
 arm.banner(out,(610,710),('ФАЗА ПОЛЁТА' if p['flight'] else line),16,'#d4d7bf')
 return out
if selected=='preview':
 for i in [0,20,36,64,100,140,165,190,228]:
  if i<len(poses):scene(poses[i]).save('/tmp/111-frame-%d.jpg'%i,quality=92)
else:
 outpath=Path(args[5]) if len(args)>5 else Path('shron-111-gait-comparison.mp4')
 with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1160x748','-r','18','-i','-','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(outpath)],stdin=subprocess.PIPE) as en:
  for p in poses:en.stdin.write(scene(p).tobytes())
  en.stdin.close()
  if en.wait():raise SystemExit('ffmpeg failed')

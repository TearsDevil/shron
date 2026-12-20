"""Check only public runtime shapes, clips, and atlas hashes."""
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image

root=Path(sys.argv[1])
m=json.loads((root/"hero.json").read_text())
assert m["model"]=="female" and m["preset"]=="preset_f_scout_0" and m["version"]==1
shapes=[]
assert len(m["pages"]) in range(1,6)
for i,page in enumerate(m["pages"]):
 assert page["src"]==f"hero-{i}.webp"
 path=root/page["src"]
 assert hashlib.sha256(path.read_bytes()).hexdigest()==page["sha256"]
 with Image.open(path) as im:
  im.load()
  assert im.format=="WEBP" and im.mode=="RGBA"
  shapes.append(im.size)
def cell(c):
 page,x,y,w,h,dx,dy=c
 assert 0<=page<len(shapes) and x>=0 and y>=0 and w>=1 and h>=1
 assert x+w<=shapes[page][0] and y+h<=shapes[page][1]
 assert 200<dx<700 and 250<dy<650
for key,clip in m["clips"].items():
 assert clip["duration"]>0 and len(clip["frames"])>=3
 prior=-1
 for t,*row in clip["frames"]:
  assert prior<t<=clip["duration"]+.001
  prior=t
  cell(row[:7])
  if row[7] is not None:cell(row[7])
  assert len(row[8])==6
  assert -3.2<=row[8][2]<=5 and -2<=row[8][5]<=2.6
 if key.endswith("fall"):assert clip["frames"][-1][-1] is True
assert all(m["clips"].get(f"{family}-{kind}") for family in ("fist","slash","pierce","blunt") for kind in ("attack","heavy"))
print(len(m["clips"]),sum(len(clip["frames"]) for clip in m["clips"].values()),"clips/frames; atlas integrity passed")

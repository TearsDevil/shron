from pathlib import Path
import hashlib,json
from PIL import Image,ImageChops
R=Path(__file__).resolve().parents[1]
A=R/'frontend/public/assets';root=A/'189-items'
d=json.loads((root/'manifest.json').read_text())
assert d['pack']=='SHR-DEV-189'
assert {x['id'] for x in d['items']}=={'160_grip_club','160_hunter_buckler'}
for row in d['items']:
 for a in row['assets']:
  f=root/a['file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==a['sha256'] and f.stat().st_size==a['bytes']
  im=Image.open(f);assert im.mode=='RGBA' and im.size==(a['width'],a['height'])
  if a['file'].endswith('-icon.webp'):assert im.size==(256,256)
club=Image.open(root/'160_grip_club-prop.webp')
old=Image.open(A/'043/knotted_cudgel.webp').convert('RGBA').resize(club.size,Image.Resampling.LANCZOS)
assert not ImageChops.difference(club.getchannel('A'),old.getchannel('A')).getbbox()
assert club.size==(96,400)
shield=Image.open(root/'160_hunter_buckler-prop.webp');assert shield.size==(320,320)
# Only authored visual fields and same geometry. One optional exact historical Wanderer grip atlas.
grip=A/'hero189-grip/wanderer.json'
if grip.exists():
 doc=json.loads(grip.read_text());f=grip.with_suffix('.webp');im=Image.open(f)
 assert hashlib.sha256(f.read_bytes()).hexdigest()==doc['atlas']['sha256']
 assert f.stat().st_size==doc['atlas']['bytes'] and im.size==(384,256)
 assert doc['baseSha256']==json.loads((A/'hero179d/male.json').read_text())['atlas']['sha256']
print('189 asset bytes',sum(x.stat().st_size for x in root.glob('*.webp')))

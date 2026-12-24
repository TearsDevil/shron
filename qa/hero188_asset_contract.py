from pathlib import Path
import hashlib,json
from PIL import Image
R=Path(__file__).resolve().parents[1]/'frontend/public/assets';items=['bark_sign','160_bark_ward','160_frost_ward'];models='male female hunter fisher herbalist guardsman fisherman craftsman leatherworker'.split();total=0;decoded=0;fittings=0
for m in models:
 a=json.loads((R/'hero179d'/f'{m}.json').read_text());root=R/'hero179r1-accessories'
 for code in items:
  p=root/f'{m}-{code}.webp';r=json.loads(p.with_suffix('.json').read_text());assert r['baseAtlasSha256']==a['atlas']['sha256'] and r['preset']==a['preset'] and r['item']==code
  assert r['suppress']==[] and len(r['parts'])==3;im=Image.open(p);assert im.mode=='RGBA' and im.size==(r['atlas']['width'],r['atlas']['height']);assert hashlib.sha256(p.read_bytes()).hexdigest()==r['atlas']['sha256']
  pivots={tuple(x['pivot']) for x in r['parts']};assert len(pivots)==1;assert [x['parent'] for x in r['parts']]==['torso']*3;assert r['parts'][2]['secondary']=='strap';assert r['parts'][2]['z']>r['parts'][1]['z']>r['parts'][0]['z'];assert r['parts'][2]['origin'][1]>=r['parts'][2]['pivot'][1]-4
  total+=p.stat().st_size;decoded=max(decoded,im.width*im.height*4);fittings+=1
root=R/'188-items';d=json.loads((root/'manifest.json').read_text());assert d['pack']=='SHR-ART-186-03';assert {x['id'] for x in d['items']}==set(items)
for row in d['items']:
 p=root/row['file'];assert row['bytes']==p.stat().st_size and row['sha256']==hashlib.sha256(p.read_bytes()).hexdigest();im=Image.open(p);assert im.size==(256,256) and im.mode=='RGBA';total+=p.stat().st_size
print(json.dumps(dict(fittings=fittings,webp=30,manifests=28,encoded=total,maxSingleDecoded=decoded)))

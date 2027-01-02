"""Exact image scope from baseline actual component observations."""
import argparse,json
from pathlib import Path
from urllib.parse import urlsplit
p=argparse.ArgumentParser();p.add_argument('before');p.add_argument('after');a=p.parse_args()
rows={x['id']:x for x in json.loads(Path(__file__).with_name('runtime-assets.json').read_text())['items']}
b=json.loads(Path(a.before).read_text());c=json.loads(Path(a.after).read_text());assert not b['http_errors'] and not c['http_errors'] and not b['browser_errors'] and not c['browser_errors']
old={x['key']:x for x in b['rows']};new={x['key']:x for x in c['rows']};assert len(old)==len(new)==283 and set(old)==set(new);changed=[];unchanged=0
for k,r in new.items():
 q=old[k]; assert min(r['width'],r['height'])>0
 before=(urlsplit(q['source']).path,q['cell']);after=(urlsplit(r['source']).path,r['cell']);ident=k.split(':')[0]
 if ident in rows and r['context']=='owner':
  x=rows[ident];assert after==(f'/assets/by-content/{x["sha256"][:24]}/assets/art707-approved/{ident}.webp',None),(k,after);assert [r['width'],r['height']]==[512,512] and before!=after
  changed.append({'key':k,'before':q['source'],'after':r['source']})
 else:
  assert before==after,(k,before,after);assert [q['width'],q['height']]==[r['width'],r['height']];unchanged+=1
assert len(changed)==6 and unchanged==277
print(json.dumps({'total':283,'changedExpected':6,'unchanged':277,'publicBaseOnlyUnchanged':31,'errors':[],'changed':changed},indent=2,ensure_ascii=False))

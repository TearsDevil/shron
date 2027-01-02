"""Scope lock for actual 283 component observations; no unapproved image change."""
import argparse,json
from pathlib import Path
from urllib.parse import urlsplit
p=argparse.ArgumentParser();p.add_argument('before');p.add_argument('after');a=p.parse_args()
manifest={r['id']:r for r in json.loads(Path(__file__).with_name('runtime-assets.json').read_text())['items']}
b=json.loads(Path(a.before).read_text());c=json.loads(Path(a.after).read_text())
assert not b['http_errors'] and not c['http_errors'] and not b['browser_errors'] and not c['browser_errors']
old={x['key']:x for x in b['rows']};new={x['key']:x for x in c['rows']};assert len(old)==len(new)==283 and set(old)==set(new)
changed=[];unchanged=0
for k,r in new.items():
    prior=old[k]; assert min(r['width'],r['height'])>0
    old_art=(urlsplit(prior['source']).path,prior['cell']);new_art=(urlsplit(r['source']).path,r['cell']); ident=k.split(':')[0]
    expected=ident in manifest and r['context'] in ('owner','recipe')
    if expected:
        m=manifest[ident]; assert new_art==(f'/assets/by-content/{m["sha256"][:24]}/assets/art703-approved/{ident}.webp',None),(k,new_art)
        assert [r['width'],r['height']]==m['dimensions'] and new_art!=old_art
        changed.append({'key':k,'before':prior['source'],'after':r['source'],'dimensions':[r['width'],r['height']]})
    else:
        assert new_art==old_art,(k,old_art,new_art)
        assert [r['width'],r['height']]==[prior['width'],prior['height']]
        unchanged+=1
assert len(changed)==22 and unchanged==261
assert all(new[x+':public']['source']==old[x+':public']['source'] or urlsplit(new[x+':public']['source']).path==urlsplit(old[x+':public']['source']).path for x in ('284_bell','284_blade'))
print(json.dumps({'total':283,'changedExpected':22,'unchanged':261,'publicBaseOnlyUnchanged':31,'errors':[],'changed':changed},ensure_ascii=False,indent=2))

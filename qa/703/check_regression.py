#!/usr/bin/env python
"""New audited snapshot must not silently regress exact identities/dedicated
cells into less-specific art, unresolved images, or unapproved alternate IDs.
A changed intentional artwork path must be caller-reviewed, not auto-accepted."""
import argparse,json,sys,pathlib
p=argparse.ArgumentParser();p.add_argument('baseline',type=pathlib.Path);p.add_argument('candidate',type=pathlib.Path)
a=p.parse_args();b=json.loads(a.baseline.read_text());c=json.loads(a.candidate.read_text());errors=[];changes=[]
old={r['id']:r for r in b['rows']};new={r['id']:r for r in c['rows']}
good={'EXACT_RASTER','EXACT_ATLAS_CELL'}
for key,x in old.items():
 y=new.get(key)
 if not y:errors.append(f'missing known identity {key}');continue
 if min(y['naturalDimensions'])<1:errors.append(f'failed final image {key}')
 if x['renderStatus'] in good and y['renderStatus'] not in good:errors.append(f'identity art regression {key}: {x["renderStatus"]} → {y["renderStatus"]}')
 if [x['selectedPath'],x['atlasCell'],x['selectedSha256']]!=[y['selectedPath'],y['atlasCell'],y['selectedSha256']]:changes.append((key,y['selectedPath'],y['atlasCell'],y['selectedSha256']))
 if x['renderStatus']!='WRONG_ASSET_KIND' and y['renderStatus']=='WRONG_ASSET_KIND':errors.append(f'new rig-as-item regression {key}')
prior_context={(r['id'],r['context']):r for r in b.get('secondary',[])};now_context={(r['id'],r['context']):r for r in c.get('secondary',[])};context_changes=[]
for key,x in prior_context.items():
 y=now_context.get(key)
 if not y:errors.append(f'missing art context {key}');continue
 if min(y['dimensions'])<1:errors.append(f'failed context image {key}')
 if [x['path'],x['cell']]!=[y['path'],y['cell']]:
  context_changes.append((key,x['path'],x['cell'],y['path'],y['cell']))
  if key[1]=='recipe' and old[key[0]].get('variant'):errors.append(f'changed variant-specific recipe art {key}')
if c['summary']['httpErrors'] or c['summary']['browserErrors']:errors.append('browser request / runtime errors')
print(json.dumps({'checkedKnown':len(old),'additional':sorted(set(new)-set(old)),'errors':errors,'changedArtRequiresReview':changes,'changedContextRequiresReview':context_changes},ensure_ascii=False,indent=2))
sys.exit(bool(errors))

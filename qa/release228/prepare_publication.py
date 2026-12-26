"""Private proposal only. No publish, staging to Git, or owner-approval mutation."""
from pathlib import Path
import hashlib,json,subprocess,sys,shutil,collections
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'frontend/public/assets'
OUT=Path(sys.argv[1]).resolve();assert not OUT.exists()
# Re-use exact previously reviewed redactions, not the original manifests.
subprocess.run([sys.executable,str(ROOT/'qa/release221/prepare_publication.py'),str(OUT)],check=True)
old=json.loads((OUT/'publication221.json').read_text())
assert old['files']==json.loads((ROOT/'qa/release221/results/publication221.json').read_text())['files']
rows=old['files']
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for group in ('shron225-private','shron226-private','shron227-private'):
 for p in sorted((ART/group).rglob('*')):
  if not p.is_file():continue
  rel=str(p.relative_to(ART));q=OUT/'assets'/rel
  if rel=='shron227-private/atmosphere/chimney_smoke.webp':
   old['reserveExcluded'].append({'file':rel,'bytes':p.stat().st_size,'sha256':digest(p),'kind':'WebP'});continue
  assert p.suffix in ('.webp','.json') or rel=='shron225-private/prologue/breath.mp3',rel
  if p.suffix=='.webp':
   with Image.open(p) as im:
    im.load();assert im.format=='WEBP' and not any(im.info.get(k) for k in ('exif','xmp','icc_profile')),rel
    dims=list(im.size)
   kind='WebP'
  elif p.suffix=='.json':
   data=json.loads(p.read_text());dims=None;kind='manifest'
   # Derivative runtime manifests must not carry original filenames, external
   # URLs, credentials, or personal account information.
   low=p.read_text().lower()
   assert not any(x in low for x in ('https://','http://','drive.google','api_key','bot_token','@gmail.com','/workspace/','sourcepath','googleid')),rel
  else:
   dims=None;kind='originalFoley';assert p.stat().st_size<200000
  q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
  rows.append({'file':rel,'bytes':q.stat().st_size,'sha256':digest(q),'dimensions':dims,'kind':kind})
rows.sort(key=lambda r:r['file'])
assert len({r['file'] for r in rows})==len(rows)
fp=hashlib.sha256(json.dumps([[r['file'],r['bytes'],r['sha256']] for r in rows],separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
counts={'WebP':0,'manifest':0,'originalFoley':0};counts.update(collections.Counter(r['kind'] for r in rows))
catalog={'version':228,'approvedForPublic':False,'ownerApprovalReference':None,'approvedFingerprint':None,'filesFingerprint':fp,'privateOnly':True,'count':len(rows),'bytes':sum(r['bytes'] for r in rows),'fileTypes':counts,'files':rows,'reserveExcluded':old['reserveExcluded']}
(OUT/'publication228.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in catalog.items() if k not in ('files','reserveExcluded')},ensure_ascii=False,indent=2))

"""Verify clean release delta only. Exact owner-authorized release projection."""
import hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]; B='4b2c8a3d62c098d7a26be68e79e42b45643e0cf7'; M='RELEASE_096_MANIFEST.json'
def g(*a):return subprocess.check_output(['git','-C',str(R),*a])
def main():
 m=json.loads((R/M).read_bytes());assert m['approval_for_publication'] is True
 assert m['base']==B and (g('rev-parse',B+'^{tree}').decode().strip()==m['base_tree'])
 assert g('rev-parse','HEAD^').decode().strip()==B
 names=set(g('diff','--name-only','-z',B,'HEAD').decode().strip('\0').split('\0'))
 assert names=={r['path'] for r in m['files']}|{M}
 for r in m['files']:
  p=r['path'];data=(R/p).read_bytes()
  assert len(data)==r['bytes'] and hashlib.sha256(data).hexdigest()==r['sha256'],p
  if p.startswith('frontend/public/assets/'):
   assert p.startswith(('frontend/public/assets/cudgel267-private/','frontend/public/assets/road275-private/')) and p.endswith('.webp'),p
  else:
   assert not any(x in data for x in [b'libfile'+b'_',b'drive.'+b'google.com',b'/workspace'+b'/scratch/',b'potapovalexandr999'+b'@gmail.com',b'completion_'+b'token']),p
   data.decode('utf-8')
 assert not any(p.stem.removeprefix('road_stories_').removesuffix('t').isdigit() for p in (R/'game_data').glob('road_stories_*t.json'))
 assert (R/'game_data/release096_profile.json').exists()
 assert not g('diff','--name-only',B,'HEAD','--','backend/alembic','ops','backend/app/core/campaign228.py','backend/app/api/owner_reset211a.py','backend/app/domains/auth/telegram.py')
 assert not g('status','--porcelain','--untracked-files=no')
 print(json.dumps({'verified':len(m['files']),'new_art':len(m['derivatives']),'manifest_sha256':hashlib.sha256((R/M).read_bytes()).hexdigest(),'approval_for_publication':True}))
if __name__=='__main__':main()

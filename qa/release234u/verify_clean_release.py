"""Check a minimal, reviewed release-source tree. Never deploy/push."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
def digest(b):return hashlib.sha256(b).hexdigest()
def main():
    manifest=json.loads((ROOT/'RELEASE_092_MANIFEST.json').read_text())
    assert manifest['version']=='0.9.2' and manifest['status']=='prepared_not_deployed'
    public=manifest['public_parent']
    assert public=='2716c4c5518a135e53913749d26b3165633438ef'
    subprocess.run(['git','merge-base','--is-ancestor',public,'HEAD'],cwd=ROOT,check=True)
    rows=manifest['changed_files']
    listed={r['path'] for r in rows}
    assert len(listed)==len(rows)
    changed=set(git('diff','--name-only',public,'HEAD').decode().splitlines())
    expected=listed|{'RELEASE_092_MANIFEST.json','.github/workflows/shron092-release.yml'}
    assert changed==expected,('unexpected release delta',sorted(changed-expected),sorted(expected-changed))
    assert not git('diff','--name-only',public,'--','backend/alembic','ops','backend/app/core/campaign228.py','backend/app/core/release_schema086.py','backend/app/api/owner_reset211a.py','backend/app/domains/auth/telegram.py')
    for r in rows:
        p=ROOT/r['path'];assert p.is_file() and not p.is_symlink(),r['path']
        b=p.read_bytes();assert len(b)==r['bytes'] and digest(b)==r['sha256'],r['path']
        assert not r['path'].startswith('docs/')
    manifests=[]
    for path in ('qa/road233/packaging.json','qa/night234t/manifest.json'):
        m=json.loads((ROOT/path).read_text())
        assert all(set(r)<= {'file','id','bytes','sha256'} for r in m['files']),path
        assert digest(json.dumps([[r['file'],r['bytes'],r['sha256']] for r in m['files']],separators=(',',':')).encode())==m['filesFingerprint']
        manifests+=m['files']
    assets={'frontend/public/assets/'+r['file']:r for r in manifests}
    assert len(assets)==61 and sum(r['bytes'] for r in assets.values())==5212056
    image_delta={p for p in listed if p.startswith('frontend/public/assets/')}
    assert image_delta==set(assets)
    for p,r in assets.items():
        b=(ROOT/p).read_bytes()
        assert len(b)==r['bytes'] and digest(b)==r['sha256'] and b[:4]==b'RIFF' and b[8:12]==b'WEBP'
    forbidden={'.png','.jpg','.jpeg','.tif','.tiff','.psd','.xcf','.zip','.bundle','.7z','.rar','.gif','.bmp','.svg','.webp'}
    assert all(Path(p).suffix.lower() not in forbidden or p in assets for p in listed)
    assert not {p for p in listed if 'prepare.py' in p or 'prepare_233' in p or 'derivatives.json' in p}
    print(f'Clean release source verified: {len(rows)} hashed files, 61 exact optimized WebP, no private ancestry/docs/masters in delta.')
if __name__=='__main__':main()

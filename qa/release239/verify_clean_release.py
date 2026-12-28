"""Exact clean 0.9.3 tree guard; read-only, never deploy or publish."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PUBLIC='444d1843178d737d98d3c7c7f5ad6b0f4e2efba0'
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT)
def digest(b):return hashlib.sha256(b).hexdigest()
def main():
    m=json.loads((ROOT/'RELEASE_093_MANIFEST.json').read_bytes())
    assert m['version']=='0.9.3' and m['public_parent']==PUBLIC
    assert m['approvedForPublic'] is False and m['campaignReset'] is False
    assert git('rev-list','--parents','-1','HEAD').decode().strip().split()[1:]==[PUBLIC]
    rows=m['changed_files']; allowed={r['path'] for r in rows}
    assert len(allowed)==len(rows)
    actual=set(git('diff','--name-only',PUBLIC,'HEAD').decode().splitlines())
    assert actual==allowed|{'RELEASE_093_MANIFEST.json','.github/workflows/shron093-release.yml'},(actual-allowed,allowed-actual)
    protected=['backend/alembic','ops','backend/app/core/campaign228.py','backend/app/core/release_schema086.py','backend/app/api/owner_reset211a.py','backend/app/domains/auth/telegram.py','qa/release228/publication228.json','game_data/road_stories_234_source.json','qa/road233/packaging.json','qa/night234t/manifest.json']
    assert not git('diff','--name-only',PUBLIC,'--',*protected)
    images=json.loads((ROOT/'qa/release234w/private_assets.json').read_bytes())
    mapping={'frontend/public/assets/'+f['file']:f for f in images['files']}
    assert images['approvedForPublic'] is False and len(mapping)==images['count']==m['newWebp']
    assert sum(f['bytes'] for f in mapping.values())==m['newWebpBytes']
    assert set(mapping)=={p for p in allowed if p.startswith('frontend/public/assets/')}
    for r in rows:
        p=ROOT/r['path'];b=p.read_bytes()
        assert p.is_file() and not p.is_symlink() and len(b)==r['bytes'] and digest(b)==r['sha256'],r['path']
        if r['path'] in mapping:
            x=mapping[r['path']];assert b[:4]==b'RIFF' and b[8:12]==b'WEBP' and len(b)==x['bytes'] and digest(b)==x['sha256']
        else:
            assert p.suffix.lower() not in {'.png','.jpg','.jpeg','.tif','.tiff','.psd','.xcf','.zip','.bundle','.7z','.rar','.gif','.bmp','.svg','.webp'}
            assert not any(x in b for x in (b'libfile'+b'_',b'drive.'+b'google.com',b'/workspace'+b'/scratch/',b'potapovalexandr999'+b'@gmail.com',b'89279'+b'9041'))
        assert not r['path'].startswith('docs/')
    print(f"Clean 0.9.3: {len(rows)} exact runtime/test files; {len(mapping)} new WebP; prior 61 WebP and campaign/auth/ops unchanged; no publication approval.")
if __name__=='__main__':main()

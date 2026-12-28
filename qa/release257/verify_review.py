"""Integrity gate for the offline review tree. Does not publish or deploy."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/'RELEASE_095_REVIEW.json'
def git(*a):return subprocess.check_output(['git','-C',str(ROOT),*a])
def main():
    m=json.loads(MANIFEST.read_bytes())
    assert m['approved_for_public'] is True, 'SHR-258 approval manifest required'
    assert m['version']=='0.9.5' and m['derivative_count']==len(m['derivative_paths']) and m['derivative_count']==32
    assert git('rev-parse',m['base_sha']+'^{tree}').decode().strip()==m['base_tree']
    assert git('rev-parse','HEAD^').decode().strip()==m['base_sha']
    rows=m['files'];paths={r['path'] for r in rows}
    assert len(rows)==len(paths)
    actual=set(git('diff','--name-only','-z',m['base_sha'],'HEAD').decode().strip('\0').split('\0'))
    assert actual==paths|{'RELEASE_095_REVIEW.json'}
    assert set(m['derivative_paths'])=={p for p in paths if p.startswith('frontend/public/assets/')}
    for row in rows:
        path=ROOT/row['path'];data=path.read_bytes()
        assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256'],row['path']
    assert not git('status','--porcelain')
    print(json.dumps({'status':'PASS','review_manifest_sha256':hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),'files':len(rows),'derivatives':m['derivative_count'],'public_approval':m['approved_for_public']}))
if __name__=='__main__':main()

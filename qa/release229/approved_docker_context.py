"""Prepare exact approved Docker context AFTER explicit owner approval, never deploy.
Requires tracked, clean release commit, a matching exact owner-approved manifest and
runtime asset set. The local unapproved candidate intentionally fails the guard.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, re, shutil, subprocess, tarfile, tempfile

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=Path('qa/release228/publication228.json')
ROOTS=('fate201-private','pilot208','shron217-private','shron218-private','shron219-private','shron220-private','shron221-private','shron225-private','shron226-private','shron227-private')
FLAGS=('VITE_FATE201_PRIVATE_ART','VITE_SHRON217_PRIVATE_ART','VITE_SHRON218_PRIVATE_ART','VITE_SHRON219_PRIVATE_ART','VITE_SHRON220_PRIVATE_ART','VITE_SHRON221_PRIVATE_ART','VITE_SHRON225_PRIVATE_ART','VITE_SHRON227_PRIVATE_ART')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def approved_paths(manifest):
    assert manifest.get('approvedForPublic') is True and not manifest.get('privateOnly',True), 'Exact owner approval required'
    assert str(manifest.get('ownerApprovalReference') or '').strip(), 'Owner approval reference required'
    rows=manifest['files']
    fingerprint=hashlib.sha256(json.dumps([[r['file'],r['bytes'],r['sha256']] for r in rows],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    assert manifest['filesFingerprint']==manifest['approvedFingerprint']==fingerprint
    assert manifest['count']==len(rows)==len({r['file'] for r in rows})
    result=[]
    for r in rows:
        rel=PurePosixPath(r['file'])
        assert str(rel)==r['file'] and not rel.is_absolute() and '..' not in rel.parts and rel.parts[0] in ROOTS
        assert rel.suffix in ('.webp','.json') or str(rel)=='shron225-private/prologue/breath.mp3'
        assert all(c.isalnum() or c in '._/-' for c in str(rel)) and str(rel).isascii()
        result.append(rel)
    return result

def dockerignore_suffix(paths):
    # First allow necessary parents, then close their content again, and allow
    # precisely nested parents/files. No wildcard allow is ever emitted.
    parent_paths={p for f in paths for p in f.parents if str(p)!='.'}
    prefix='frontend/public/assets/'
    lines=['# Exact SHR-DEV-229 owner-approved paths for this isolated context only.']
    for p in sorted(parent_paths,key=lambda p:(len(p.parts),str(p))):
        lines.extend([f'!{prefix}{p}/',f'{prefix}{p}/*'])
    lines.extend('!'+prefix+str(p) for p in sorted(paths))
    return '\n'.join(lines)+'\n'

def prepare(root:Path,dest:Path):
    def git(*args):return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
    assert not dest.exists(), 'Use an unused local build-context directory'
    assert not git('status','--porcelain'), 'Release source must be clean and exact'
    manifest=json.loads((root/MANIFEST).read_text())
    paths=approved_paths(manifest)
    source=manifest.get('approvedSourceSha')
    assert isinstance(source,str) and re.fullmatch(r'[0-9a-f]{40}',source), 'Exact separately approved source SHA required'
    assert git('cat-file','-t',source)=='commit'
    assert subprocess.run(['git','-C',str(root),'merge-base','--is-ancestor',source,'HEAD'],check=False).returncode==0, 'Approved source is not an ancestor'
    changed=set(git('diff','--name-only','--no-renames',source,'HEAD').splitlines())
    allowed={str(MANIFEST)}|{'frontend/public/assets/'+str(p) for p in paths}
    assert str(MANIFEST) in changed and changed<=allowed, 'Approval commit contains unapproved source or file changes'
    env={**os.environ,'SHRON_228_ART_RELEASE':'1',**{k:'1' for k in FLAGS}}
    # Guard on checkout verifies exact contents; a private checkout, even with
    # unauthorized files in ignored paths, cannot create a build context.
    subprocess.run(['node',str(root/'frontend/build/release228Guard.mjs'),str(root/'frontend/public/assets'),str(root/MANIFEST)],env=env,check=True)
    tracked=set(git('ls-files','frontend/public/assets').splitlines())
    assert all('frontend/public/assets/'+str(p) in tracked for p in paths), 'Approved release files must be tracked on approved source commit'
    assert git('ls-files',str(MANIFEST))==str(MANIFEST)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='shron229-context-',dir=dest.parent) as tmp:
        stage=Path(tmp)/'context';stage.mkdir()
        tar=Path(tmp)/'source.tar'
        with tar.open('wb') as f:subprocess.run(['git','-C',str(root),'archive','--format=tar','HEAD'],stdout=f,check=True)
        with tarfile.open(tar) as f:f.extractall(stage,filter='data')
        # Re-run the guard after taking tracked-only snapshot: no local/ignored
        # content or untracked binaries can slip into the actual build.
        subprocess.run(['node',str(stage/'frontend/build/release228Guard.mjs'),str(stage/'frontend/public/assets'),str(stage/MANIFEST)],env=env,check=True)
        with (stage/'.dockerignore').open('a') as f:f.write('\n'+dockerignore_suffix(paths))
        stage.rename(dest)
    print('Approved exact tracked build context prepared locally; no publish or build performed:',len(paths),git('rev-parse','HEAD'))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path)
    a=p.parse_args();prepare(ROOT,a.destination.resolve())

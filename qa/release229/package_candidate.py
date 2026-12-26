#!/usr/bin/env python3
"""Build private self-contained checkpoint, keeping exact historical proof refs."""
import argparse,hashlib,json,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('base',type=Path);p.add_argument('stage',type=Path);p.add_argument('archive',type=Path)
p.add_argument('--refs',nargs='*',default=[]);p.add_argument('--status',required=True);p.add_argument('--launcher',type=Path)
a=p.parse_args()
base,stage,archive=map(Path.resolve,(a.base,a.stage,a.archive))
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args],text=True).strip()
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert not stage.exists() and not archive.exists() 
m=json.loads((base/'CHECKPOINT.json').read_text())
assert m['sha']=='5869f921b19d33479d10c52678b4062f54392fca' and m['tree']=='014bb27ae9d0db334a32313b0e6553e7d535e4b4' and m['privateOnly']
main='refs/heads/private/shr-dev-229'
head=git('rev-parse','HEAD')
assert head==git('rev-parse',main) and not git('status','--porcelain')
assert git('remote','get-url','--push','origin')=='DISABLED'
assert git('rev-parse','refs/heads/main')==m['publicBase']
for rel,h in m['runtimeAssets'].items():
    assert sha(ROOT/rel)==sha(base/rel)==h,rel
assert len(m['runtimeAssets'])==242
assert not git('diff','--name-only',m['sha'],'HEAD','--','frontend/public/assets','qa/release228/publication228.json')
refs={**m['proofRefs'],m['bundleRef']:m['sha']}
for r in a.refs:
    assert r.startswith('refs/heads/private/') and r!=main
    refs[r]=git('rev-parse',r)
for r,h in refs.items():assert git('rev-parse',r)==h,r
shutil.copytree(base,stage)
(stage/m['bundle']).unlink()
bundle=stage/'SHR-DEV-229-private.bundle'
# Include the complete public history AND every listed private ref. No "^base".
subprocess.run(['git','-C',str(ROOT),'bundle','create',str(bundle),main,'refs/heads/main',*refs],check=True)
with bundle.open('rb') as f:
    assert 'git bundle' in f.readline().decode()
    for raw in f:
        if not raw.strip():break
        assert not raw.startswith(b'-'),'Bundle unexpectedly requires a base commit'
subprocess.run(['git','-C',str(ROOT),'bundle','verify',str(bundle)],check=True)
m.update(base228=m['sha'],sha=head,tree=git('rev-parse','HEAD^{tree}'),bundle=bundle.name,bundleRef=main,bundleSha256=sha(bundle),proofRefs=refs,prerequisites=[],selfContained=True,stage='229',stageStatus=a.status,ownerPhysicalIphoneAccepted=False,approvedForPublic=False)
(stage/'CHECKPOINT.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
shutil.copyfile(ROOT/'qa/release229/restore_candidate.py',stage/'restore_candidate.py')
for rel in ('PROJECT_STATE.md','CHANGELOG.md','SHRON_HANDOFF_2026-12-25.md','AGENTS.md'):
    shutil.copyfile(ROOT/rel,stage/rel)
for f in (ROOT/'docs').glob('SHRON_229*.md'):shutil.copyfile(f,stage/f.name)
launcher=a.launcher or ROOT/'qa/owner222/START_IPHONE.sh'
(stage/'START_IPHONE.sh').write_text(launcher.read_text().replace('SHR-DEV-222','SHR-DEV-229').replace('SHR-DEV-228','SHR-DEV-229'))
(stage/'START_IPHONE.sh').chmod(0o755)
command=ROOT/'qa/owner222/START_IPHONE.command'
if command.exists():
    shutil.copyfile(command,stage/'START_IPHONE.command');(stage/'START_IPHONE.command').chmod(0o755)
(stage/'README.md').write_text(f'# SHR-DEV-229 private candidate 0.9.0\nSHA {head}; tree {m["tree"]}. Status: {a.status}. Standalone restore: python3 restore_candidate.py NEW_DIR. No GitHub download needed. Runtime dependencies still needed for local test. No deployment, no real data.\n')
archive.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for f in sorted(stage.rglob('*')):
        if f.is_file():z.write(f,f.relative_to(stage))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print('ARCHIVE',archive.name,archive.stat().st_size,sha(archive),'SHA',head,'TREE',m['tree'],'ASSETS',len(m['runtimeAssets']),'PREREQUISITES 0')

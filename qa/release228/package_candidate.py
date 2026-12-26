"""Private 226–228 restore archive. No network writes or deployment."""
import argparse,hashlib,json,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
MAIN='refs/heads/private/shr-dev-226-228'
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('base',type=Path);p.add_argument('stage',type=Path);p.add_argument('archive',type=Path);p.add_argument('--number',required=True,choices=('226','227','228'));p.add_argument('--assets',type=Path);p.add_argument('--refs',nargs='*',default=[]);p.add_argument('--status',default='checkpoint')
a=p.parse_args()
base,stage,archive=map(Path.resolve,(a.base,a.stage,a.archive))
assert not stage.exists() and not archive.exists()
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args],text=True).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((base/'CHECKPOINT.json').read_text())
assert m['sha']=='ad48be112199da35423ecb53983aec165b9462f5' and m['tree']=='15e10857f74493245b80cbec902de2f67e92f40a' and m['privateOnly']
assert git('status','--porcelain')=='' and git('rev-parse','HEAD')==git('rev-parse',MAIN)
assert git('remote','get-url','--push','origin')=='DISABLED'
for ref in ('refs/heads/private/222-balance','refs/heads/private/qa036-222'):
 assert git('rev-parse',ref)==m['proofRefs'][ref]
 assert subprocess.run(['git','-C',str(ROOT),'merge-base','--is-ancestor',ref,MAIN]).returncode==1
for rel,h in m['runtimeAssets'].items():assert sha(ROOT/rel)==sha(base/rel)==h,rel
extra=json.loads(a.assets.read_text()) if a.assets else {};assert isinstance(extra,dict)
assert not set(extra)&set(m['runtimeAssets'])
for rel,h in extra.items():
 f=ROOT/rel
 assert f.resolve().is_relative_to(ROOT/'frontend/public/assets') and f.suffix.lower() in ('.webp','.json'),rel
 assert f.is_file() and sha(f)==h and not git('ls-files',rel),rel
 assert subprocess.run(['git','-C',str(ROOT),'check-ignore','-q',rel]).returncode==0
assert not git('diff','--name-only',m['sha'],'HEAD','--','frontend/public/assets','qa/release221/results/publication221.json')
shutil.copytree(base,stage);(stage/m['bundle']).unlink();bundle=stage/f'SHR-DEV-{a.number}-private.bundle'
proof=dict(m['proofRefs']);proof['refs/heads/private/225-final']=m['sha']
for ref in a.refs:
 assert ref.startswith('refs/heads/private/') and ref!=MAIN
 proof[ref]=git('rev-parse',ref)
for ref,h in proof.items():assert git('rev-parse',ref)==h,ref
subprocess.run(['git','-C',str(ROOT),'bundle','create',str(bundle),MAIN,*proof,'^'+m['publicBase']],check=True)
with bundle.open('rb') as f:
 assert 'git bundle' in f.readline().decode();pr=[]
 for raw in f:
  if not raw.strip():break
  if raw.startswith(b'-'):pr.append(raw[1:].decode().split()[0])
for c in pr:git('cat-file','-e',c+'^{commit}')
subprocess.run(['git','-C',str(ROOT),'bundle','verify',str(bundle)],check=True)
for rel,h in extra.items():
 f=stage/rel;f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,f);assert sha(f)==h
m.update(base225=m['sha'],sha=git('rev-parse',MAIN),tree=git('rev-parse',MAIN+'^{tree}'),bundle=bundle.name,bundleRef=MAIN,bundleSha256=sha(bundle),proofRefs=proof,prerequisites=pr,runtimeAssets={**m['runtimeAssets'],**extra},newPrivate226228Assets=extra,ownerPhysicalIphoneAccepted=False,approvedForPublic=False,stage=a.number,stageStatus=a.status)
(stage/'CHECKPOINT.json').write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
original=(base/'restore_candidate.py').read_text().replace('private/shr-dev-225','private/shr-dev-226-228')
original=original.replace("'refs/heads/private/225F')","'refs/heads/private/225F',"+','.join(repr(x) for x in ('refs/heads/private/225-final',*a.refs))+")")
(stage/'restore_candidate.py').write_text(original)
for rel in ('PROJECT_STATE.md','CHANGELOG.md','SHRON_HANDOFF_2026-12-25.md','AGENTS.md'):
 shutil.copyfile(ROOT/rel,stage/rel)
for f in (ROOT/'docs').glob('SHRON_22[678]*.md'):shutil.copyfile(f,stage/f.name)
(stage/'START_IPHONE.sh').write_text((base/'START_IPHONE.sh').read_text().replace('SHR-DEV-225',f'SHR-DEV-{a.number}'))
(stage/'README.md').write_text(f'# SHR-DEV-{a.number} private candidate 0.9.0\nSHA {m["sha"]}; tree {m["tree"]}. Status: {a.status}. Restore: python3 restore_candidate.py NEW_DIR. Then use isolated START_IPHONE.sh. No production data.\n')
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in sorted(stage.rglob('*')):
  if f.is_file():z.write(f,f.relative_to(stage))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print('ARCHIVE',archive.name,archive.stat().st_size,sha(archive),'SHA',m['sha'],'TREE',m['tree'],'ASSETS',len(m['runtimeAssets']))

#!/usr/bin/env python3
"""Restore the private, self-contained SHR-DEV-229 archive. No network or database."""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess
p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path)
a=p.parse_args()
source=Path(__file__).resolve().parent
def digest(f): return hashlib.sha256(f.read_bytes()).hexdigest()
m=json.loads((source/'CHECKPOINT.json').read_text())
assert m['privateOnly'] and not m['approvedForPublic'] and not m['prerequisites']
bundle=source/m['bundle']
assert bundle.resolve().is_relative_to(source) and digest(bundle)==m['bundleSha256']
assert len(m['runtimeAssets'])==242
for rel,h in m['runtimeAssets'].items():
    f=source/rel
    assert f.resolve().is_relative_to(source) and f.is_file() and digest(f)==h, rel
dest=a.destination.resolve()
assert not dest.exists(), 'Choose an unused directory; never overwrite a previous checkout.'
subprocess.run(['git','init',str(dest)],check=True)
def git(*args):
    return subprocess.check_output(['git','-C',str(dest),*args],text=True).strip()
git('bundle','verify',str(bundle))
refs={m['bundleRef']:m['sha'], **m['proofRefs'], 'refs/heads/main':m['publicBase']}
for r,h in refs.items():
    assert r.startswith('refs/heads/') and (r.startswith('refs/heads/private/') or r.startswith('refs/heads/proof/211/') or r=='refs/heads/main')
    git('fetch','--no-tags',str(bundle),r+':'+r)
    assert git('rev-parse',r)==h,r
git('checkout',m['bundleRef'].removeprefix('refs/heads/'))
assert git('rev-parse','HEAD')==m['sha'] and git('rev-parse','HEAD^{tree}')==m['tree']
git('remote','add','origin','https://github.com/TearsDevil/shron.git')
git('remote','set-url','--push','origin','DISABLED')
git('update-ref','refs/remotes/origin/main',m['publicBase'])
git('fsck','--connectivity-only','--no-reflogs')
for rel,h in m['runtimeAssets'].items():
    f=dest/rel
    assert f.resolve().is_relative_to(dest)
    f.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source/rel,f);assert digest(f)==h,rel
assert not git('status','--porcelain'), 'unexpected tracked changes'
print('Verified standalone 229:',m['sha'],m['tree'],len(m['runtimeAssets']),'assets; all refs, no prerequisites and no network.')

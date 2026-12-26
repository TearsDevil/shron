"""Prepare only a private source-only release ref from the verified public base."""
import json,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PUBLIC='be581010c5be0211719d16c93c7b8ce40d47f7d0'
def git(*a,env=None):return subprocess.check_output(['git',*a],cwd=ROOT,env=env,text=True).strip()
assert git('remote','get-url','--push','origin')=='DISABLED'
assert git('rev-parse','refs/remotes/origin/main')==PUBLIC
assert not git('status','--porcelain')
final=git('rev-parse','HEAD')
with tempfile.TemporaryDirectory(prefix='shron229-source-index-') as tmp:
    env={**os.environ,'GIT_INDEX_FILE':str(Path(tmp)/'index')}
    git('read-tree',PUBLIC,env=env)
    paths=['backend','frontend','game_data','ops','.dockerignore','.gitignore','Dockerfile','.github/workflows','RELEASE_MANIFEST.json',
      'qa/release228','qa/campaign228','qa/heat226/wood_balance.py','qa/siege226/run_native.py','qa/feedback227/vitals227.test.mjs','qa/atmosphere227/contract.mjs','qa/world227','qa/balance226','qa/state223/client_order.test.mjs','qa/lifecycle136.mjs']
    # Only CI/build tooling from 229, not the full raw private evidence or synthetic saves.
    new_scripts=[f for f in git('ls-files','qa/release229').splitlines() if Path(f).suffix in ('.py','.mjs','.sh')]
    paths.extend(new_scripts)
    subprocess.run(['git','restore','--staged','--source='+final,'--',*paths],cwd=ROOT,env=env,check=True)
    git('rm','--cached','-r','--ignore-unmatch','frontend/public/assets/pilot208',env=env)
    tree=git('write-tree',env=env)
ref='refs/heads/private/229-clean-release-source'
commit=git('commit-tree',tree,'-p',PUBLIC,'-m','SHR-DEV-229 closed source-only release preparation; no publication approval')
git('update-ref',ref,commit)
for path in ('backend','game_data','ops','frontend/src','frontend/build'):
    assert git('rev-parse',commit+':'+path)==git('rev-parse',final+':'+path),path
assert not git('diff','--name-only',PUBLIC,commit,'--','frontend/public/assets')
print(json.dumps({'sourceRef':ref,'sourceSha':commit,'sourceTree':tree,'publicParent':PUBLIC,'runtimeCandidate':final,'artApproved':False,'publicCIExecuted':False,'deployable':False},indent=2))

"""Non-OCI fallback audit for the declared Dockerfile steps; cannot replace Docker/CI."""
from pathlib import Path
import argparse, ast, json, os, re, shutil, subprocess, sys
p=argparse.ArgumentParser()
p.add_argument('--dist',type=Path,required=True,help='Already built private frontend dist from candidate')
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
root=Path(__file__).resolve().parents[2];dist=a.dist.resolve()
assert dist.is_dir() and (dist/'index.html').is_file()
out=a.out.resolve();out.parent.mkdir(parents=True,exist_ok=True)
steps=[]
def run(label,args,*,cwd=root,env=None,expect=0):
 r=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,text=True,timeout=60)
 steps.append({'test':label,'exit':r.returncode,'expect':expect,'output':(r.stdout+r.stderr)[-3000:]})
 return r.returncode==expect
env={k:os.environ[k] for k in ('PATH','HOME','LANG','LC_ALL') if k in os.environ}
env.update(APP_ENV='development',GAME_DATA_DIR=str(root/'game_data'),PYTHONPATH=str(root/'backend'),PYTHONDONTWRITEBYTECODE='1',
 DATABASE_URL='postgresql+asyncpg://synthetic:synthetic@127.0.0.1:1/shron_parity',REDIS_URL='unix:///tmp/shron229-parity-no-redis.sock',BOT_TOKEN='')
# Check exact Dockerfile COPY source inventory, excluding cross-stage dist.
docker=(root/'Dockerfile').read_text()
logical=docker.replace('\\\n',' ')
copies=[]
for row in logical.splitlines():
 if not row.startswith('COPY ') or row.startswith('COPY --from='):continue
 parts=row.split()[1:];copies.extend(parts[:-1])
missing=[s for s in copies if not (root/s).exists()]
py_files=list((root/'backend/app').rglob('*.py'))+list((root/'backend/alembic').rglob('*.py'))
for f in py_files:ast.parse(f.read_bytes(),str(f.relative_to(root)))
# The read-only sandbox allows package import with no live/runtime credentials.
wrapper=shutil.which('bwrap')
import_code='import app.main; from app.core.config import Settings; import json, pathlib; f=json.loads(pathlib.Path("qa/release228/release-flags.json").read_text()); fields={k.upper() for k in Settings.model_fields}; assert set(f["required_true"]+f["required_false"]+f["operator_secret_fields"])<=fields; assert f["approved"] is False; assert f["production_mutation"] is False; print("runtime app version",app.main.app.version,"config fields",len(fields))'
if wrapper:
 run('readonly namespace import and release configuration',[wrapper,'--unshare-user','--ro-bind','/','/','--proc','/proc','--dev','/dev','--chdir',root,'--',sys.executable,'-c',import_code],env=env)
else:run('local import and release configuration',[sys.executable,'-c',import_code],env=env)
# Same publication rejection path as Docker, no approval or publication.
guard=run('closed asset release rejected',[shutil.which('node') or 'node','frontend/build/release228Guard.mjs','frontend/public/assets','qa/release228/publication228.json'],env=env,expect=1)
run('synthetic publication guard contract',['node','--test','qa/release228/publication_guard.test.mjs'],env=env)
assets=dist/'assets'
verifiers=[
 ('verify_shron083_assets.py','--root',assets),
 ('verify_shron086_assets.py','--root',assets),
 ('verify_shron091_assets.py','--root',assets),
 ('verify_wolf133.py',assets/'live133'),
 ('verify_border134.py',assets/'live134'),
 ('verify_gatekeeper140.py',assets/'live140'),
 ('verify_bellringer151.py',assets/'live151'),
 ('verify_map154_art.py','--root',assets/'102-private'),
 ('verify_shishiga154a.py',assets/'live154'),
 ('art165_contract.py','--root',assets),
 ('art070_contract.py','--root',assets),
]
for script,*args in verifiers:run(script,[sys.executable,root/'qa'/script,*args],env=env)
executables={name:shutil.which(name) for name in ('docker','podman','nerdctl','buildah','ctr','runc','crun','skopeo','bwrap')}
sockets={name:Path(name).exists() for name in ('/var/run/docker.sock','/run/podman/podman.sock')}
report={'candidate':subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip(),
 'tree':subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD^{tree}'],text=True).strip(),
 'dist':str(dist.relative_to(dist.parents[2])) if len(dist.parents)>=3 else dist.name,
 'scope':'Local, not OCI image; dist supplied separately and upstream build identity not independently attested',
 'dockerfileImages':re.findall(r'^FROM\s+([^\s]+)',docker,re.M),
 'python':sys.version.split()[0],'node':subprocess.check_output(['node','--version'],text=True).strip(),
 'containerTools':executables,'sockets':sockets,'copyInputs':len(copies),'copyMissing':missing,
 'pythonParsed':len(py_files),'steps':steps,'allLocalChecksPassed':not missing and all(t['exit']==t['expect'] for t in steps),
 'dockerBuilt':False,'publicCIExecuted':False}
out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='steps'},ensure_ascii=False))
sys.exit(0 if report['allLocalChecksPassed'] else 1)

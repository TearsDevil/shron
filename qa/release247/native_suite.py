"""Private loopback, disposable PG17 regression runner. Nothing from deployment env."""
import argparse,asyncio,os,secrets,subprocess,sys,tempfile
from pathlib import Path
import asyncpg
p=argparse.ArgumentParser()
p.add_argument('--pg-bin',type=Path,required=True)
p.add_argument('--port',type=int,default=55458)
p.add_argument('--database',default='shron_mire063_ridge067')
p.add_argument('--out',type=Path,required=True)
p.add_argument('--memory',action='store_true')
p.add_argument('--coop',action='store_true')
p.add_argument('--chronicle',action='store_true')
p.add_argument('--junit',type=Path)
p.add_argument('--deselect',action='append',default=[])
p.add_argument('--night-chrome',type=Path)
p.add_argument('--night-out',type=Path)
p.add_argument('--buffy-chrome',type=Path)
p.add_argument('--buffy-out',type=Path)
p.add_argument('--atlas',action='store_true')
p.add_argument('tests',nargs='+')
a=p.parse_args()
assert 55450<=a.port<=55469 and a.database.startswith('shron_') and a.database.replace('_','').isalnum()
root=Path(__file__).resolve().parents[2];pg=a.pg_bin.resolve();out=a.out.resolve();out.parent.mkdir(parents=True,exist_ok=True)
password=secrets.token_urlsafe(24)
url=f'postgresql://postgres:{password}@127.0.0.1:{a.port}/{a.database}'
env={k:os.environ[k] for k in ('PATH','HOME','TMPDIR','LANG','LC_ALL') if k in os.environ}
env.update(APP_ENV='development', BOT_TOKEN='123456:LOCAL_TEST_BOT' if a.database=='shron_mire063_ridge067' else '',SECRET_KEY=secrets.token_urlsafe(40),FATE201_SECRET=secrets.token_urlsafe(50),DATABASE_URL=url,SHRON_TEST_DATABASE_URL=url.replace("postgresql://","postgresql+asyncpg://",1),PGPASSWORD=password,PYTHONPATH=str(root/'backend'),GAME_DATA_DIR=str(root/'game_data'),GAME_DATA_AUTO_WATCH='false',REDIS_URL='unix:///tmp/shron228-nonexistent.sock',WEBAPP_URL='',LD_LIBRARY_PATH=str(pg.parent/'lib'))
if a.memory or a.database=='shron_candidate203_recovery':env['ENABLE_DECISION_MEMORY196']='true'
if a.coop:env['ENABLE_COOP156']='true'
if a.chronicle:env['ENABLE_CHRONICLE158']='true'
# Explicit closed browser proof; no inherited production environment.
assert bool(a.night_chrome)==bool(a.night_out)
if a.night_chrome:
 assert a.night_chrome.resolve().is_file()
 env.update(SHRON_NIGHT234_CHROME=str(a.night_chrome.resolve()),SHRON_NIGHT234_OUT=str(a.night_out.resolve()),SHRON_NIGHT234_HTTP_PORT='18755')
if a.buffy_chrome or a.buffy_out:
 assert a.buffy_chrome and a.buffy_out and a.buffy_chrome.resolve().is_file()
 env.update(SHRON245_CHROME=str(a.buffy_chrome.resolve()),SHRON245_UI_OUT=str(a.buffy_out.resolve()/'245'),
            SHRON246_CHROME=str(a.buffy_chrome.resolve()),SHRON246_UI_OUT=str(a.buffy_out.resolve()/'246'))
 if a.atlas:env['SHRON245D_UI']='1'
with tempfile.TemporaryDirectory(prefix='shron247-suite-') as name, out.open('w') as log:
 folder=Path(name);pw=folder/'pw';pw.write_text(password);pw.chmod(0o600);data=folder/'db'
 def run(cmd,check=True,**kw):return subprocess.run([str(x) for x in cmd],env=env,stdout=log,stderr=subprocess.STDOUT,check=check,**kw)
 async def create():
  con=await asyncpg.connect(url.rsplit('/',1)[0]+'/postgres')
  try:
   await con.execute('CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role')
   await con.execute('CREATE DATABASE '+a.database)
   assert await con.fetchval('SHOW server_version_num')=='170012'
  finally:await con.close()
 async def install():
  con=await asyncpg.connect(url)
  try:
   for n in ('shron155_remains.sql','shron156_coop.sql','shron157_battles.sql','shron158_chronicle.sql','shron196_decision_memory.sql','shron211a_owner_reset.sql','shron211b_owner_reset_generations.sql'):
    await con.execute((root/'ops'/n).read_text())
  finally:await con.close()
 try:
  run([pg/'initdb','-D',data,'-U','postgres','--auth=scram-sha-256','--pwfile='+str(pw),'--encoding=UTF8','--locale=C'])
  run([pg/'pg_ctl','-D',data,'-l',folder/'pg.log','-o',f'-h 127.0.0.1 -p {a.port} -c unix_socket_directories=""','-w','start'])
  asyncio.run(create())
  run([sys.executable,'-m','alembic','upgrade','0004_bestiary084'],cwd=root/'backend')
  asyncio.run(install())
  run([sys.executable,'-m','alembic','upgrade','head'],cwd=root/'backend')
  args=[sys.executable,'-m','pytest','-q','-ra',*a.tests]
  if a.junit:args+=['--junitxml',str(a.junit.resolve())]
  for item in a.deselect:args+=['--deselect',item]
  result=run(args,cwd=root/'backend',check=False)
 finally:
  if data.exists():run([pg/'pg_ctl','-D',data,'-m','immediate','-w','stop'],check=False)
  log.flush()
  for f in [out, a.junit.resolve() if a.junit else None]:
   if f is not None and f.exists():
    content=f.read_text()
    for secret in (password,env['SECRET_KEY'],env['FATE201_SECRET']):
     content=content.replace(secret,'<synthetic-secret-redacted>')
    # XML attribute/text escaping keeps a failing report parseable.
    if f.suffix=='.xml':content=content.replace('<synthetic-secret-redacted>','SYNTHETIC_SECRET_REDACTED')
    f.write_text(content)
 sys.exit(result.returncode)

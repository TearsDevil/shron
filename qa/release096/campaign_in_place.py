"""Synthetic active 0.9.5 world -> 0.9.6, no generation switch.
Test real signed auth, an in-flight tutorial route and native item creation.
Only a disposable local PG17.12. Does not accept any production URL or secret.
"""
from pathlib import Path
import argparse,asyncio,hashlib,hmac,json,os,secrets,subprocess,sys,tempfile,time,uuid
from urllib.parse import urlencode
import asyncpg,httpx
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--pg-bin',type=Path,required=True);p.add_argument('--port',type=int,default=55462);p.add_argument('--http-port',type=int,default=18462);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
old=a.baseline.resolve();pg=a.pg_bin.resolve();assert 55450<=a.port<=55469 and 18450<=a.http_port<=18479
assert subprocess.check_output(['git','-C',str(old),'rev-parse','HEAD'],text=True).strip()=='4b2c8a3d62c098d7a26be68e79e42b45643e0cf7'
assert not a.out.exists()
for checkout in (old,ROOT):
 for loc in (checkout,checkout/'backend',checkout/'frontend'):
  assert not any(f.name!='.env.example' for f in loc.glob('.env*'))
password,writer_pw,secret=(secrets.token_urlsafe(36) for _ in range(3));bot='0000000000:'+secrets.token_urlsafe(32)
world=uuid.uuid4();epoch=7;started=int(time.time())-3600;db='shron_mire063_ridge067';copydb='shron_230_restore';role='writer230';flagfile=json.loads((ROOT/'qa/release232/release-flags.json').read_text())
env={k:os.environ[k] for k in ('PATH','HOME','LANG','LC_ALL','TMPDIR') if k in os.environ}
env.update({flag:'true' for flag in flagfile['required_true'] if flag not in ('ENABLE_MIRE063_LIVE','ENABLE_RIDGE067_LIVE','ENABLE_NIGHT230','ENABLE_ROAD_CONTENT232')}); env.update({flag:'false' for flag in flagfile['required_false']});env.update(APP_ENV='development',ENABLE_MIRE063_LIVE='false',ENABLE_RIDGE067_LIVE='false',MIRE063_MODE='on',RIDGE067_MODE='on',SECRET_KEY=secret,BOT_TOKEN=bot,FATE201_SECRET=secrets.token_urlsafe(40),REDIS_URL='unix:///tmp/shron230-synthetic-redis.sock',WEBAPP_URL='',GAME_DATA_AUTO_WATCH='false',PGPASSWORD=password,LD_LIBRARY_PATH=str(pg.parent/'lib'))
report={'scope':'one disposable synthetic active campaign; baseline and candidate use identical DB, marker, epoch, secrets and token','steps':[]}
def dsn(name=db,user='postgres'):
 return f'postgresql://{user}:{password if user=="postgres" else writer_pw}@127.0.0.1:{a.port}/{name}'
def run(*cmd,runenv=env,cwd=ROOT):return subprocess.run([str(x) for x in cmd],env=runenv,cwd=cwd,stdout=subprocess.DEVNULL,check=True,timeout=90)
def sign(tg):
 pairs={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'Синтетическая приёмка'},ensure_ascii=False,separators=(',',':'))};key=hmac.new(b'WebAppData',bot.encode(),hashlib.sha256).digest();pairs['hash']=hmac.new(key,'\n'.join(f'{k}={v}' for k,v in sorted(pairs.items())).encode(),hashlib.sha256).hexdigest();return urlencode(pairs)
async def setup():
 c=await asyncpg.connect(dsn('postgres'))
 try:
  assert await c.fetchval('SHOW server_version_num')=='170012'
  await c.execute('CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role BYPASSRLS; CREATE ROLE authenticator; GRANT anon,authenticated,service_role TO authenticator')
  await c.execute(f"CREATE ROLE {role} LOGIN PASSWORD '{writer_pw}'")
  for name in (db,copydb):await c.execute('CREATE DATABASE '+name);await c.execute('REVOKE CONNECT ON DATABASE '+name+' FROM PUBLIC')
 finally:await c.close()
 admin={**env,'DATABASE_URL':dsn(),'PYTHONPATH':str(old/'backend'),'GAME_DATA_DIR':str(old/'game_data')}
 run(sys.executable,'-m','alembic','upgrade','0004_bestiary084',runenv=admin,cwd=old/'backend')
 c=await asyncpg.connect(dsn())
 try:
  for file in ('shron155_remains.sql','shron156_coop.sql','shron157_battles.sql','shron158_chronicle.sql','shron196_decision_memory.sql','shron211a_owner_reset.sql','shron211b_owner_reset_generations.sql'):await c.execute((old/'ops'/file).read_text())
 finally:await c.close()
 run(sys.executable,'-m','alembic','upgrade','0005_fate201',runenv=admin,cwd=old/'backend')
 c=await asyncpg.connect(dsn())
 try:
  # Initialise only the synthetic world ONCE; not a reset, no rows exist yet.
  async with c.transaction():
   for k,v in {'expected_database':db,'writer':role,'id':str(world),'epoch':str(epoch),'started_at':str(started)}.items():await c.execute('SELECT set_config($1,$2,true)','shron.prepare228_'+k,v)
   await c.execute((old/'ops/shron228_world_fence.sql').read_text())
  await c.execute("UPDATE shron_campaign228.world SET state='active',activated_at=clock_timestamp() WHERE singleton AND state='prepared'")
 finally:await c.close()
async def start(checkout,folder,night):
 e={**env,'DATABASE_URL':dsn(user=role),'CAMPAIGN228_ID':str(world),'CAMPAIGN228_EPOCH':str(epoch),'CAMPAIGN228_STARTED_AT':str(started),'PYTHONPATH':str(checkout/'backend'),'GAME_DATA_DIR':str(checkout/'game_data'),'ENABLE_NIGHT230':'true','ENABLE_ROAD_CONTENT232':'true','ENABLE_CONTENT235236':'true','ENABLE_MARINERIS234W':'true','ENABLE_BUFFY245':'true','ENABLE_BUFFY_NIGHTS246':'true','ENABLE_BUFFY_MARINERIS246':'true','ENABLE_RELIC252':'true','ENABLE_RAID_DAMAGE249':'false','ENABLE_WISDOM266':'true' if night else 'false','ENABLE_CUDGEL266':'true' if night else 'false','ENABLE_CONTEXT279':'true' if night else 'false','ENABLE_DEPTH284':'true' if night else 'false','ENABLE_TALES275':'true' if night else 'false'}
 with (folder/'runtime.log').open('ab') as log:
  proc=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(a.http_port)],env=e,cwd=checkout/'backend',stdout=log,stderr=log)
 try:
  async with httpx.AsyncClient(base_url=f'http://127.0.0.1:{a.http_port}',trust_env=False,timeout=2) as cli:
   for _ in range(100):
    if proc.poll() is not None:break
    try:
     if (await cli.get('/ready')).status_code==200:return proc
    except httpx.TransportError:pass
    await asyncio.sleep(.2)
  raise RuntimeError('synthetic runtime not ready')
 except BaseException:stop(proc);raise

def stop(proc):
 if proc and proc.poll() is None:
  proc.terminate();proc.wait(timeout=15)
async def digest(c):
 rows={}
 for x in await c.fetch("SELECT schemaname,tablename FROM pg_tables WHERE schemaname IN ('public','shron_campaign228') ORDER BY 1,2"):
  name=x['schemaname']+'.'+x['tablename'];assert name.replace('_','').replace('.','').isalnum();v=await c.fetch(f'SELECT to_jsonb(t)::text AS j FROM {name} t ORDER BY 1');rows[name]=[len(v),hashlib.sha256('\n'.join(r['j'] for r in v).encode()).hexdigest()]
 seq={}
 for r in await c.fetch("SELECT n.nspname AS sequence_schema,c.relname AS sequence_name FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind='S' AND n.nspname IN ('public','shron_campaign228') ORDER BY 1,2"):
  name=r['sequence_schema']+'.'+r['sequence_name'];seq[name]=dict(await c.fetchrow(f'SELECT last_value,is_called FROM {name}'))
 acl=[tuple(x) for x in await c.fetch("""SELECT n.nspname,c.relname,c.relrowsecurity,c.relforcerowsecurity,c.relowner::regrole::text,c.relacl::text FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname IN ('public','shron_campaign228') AND c.relkind IN ('r','S') ORDER BY 1,2""")]
 policies=[tuple(x) for x in await c.fetch("""SELECT schemaname,tablename,policyname,roles::text,cmd,qual,with_check FROM pg_policies WHERE schemaname IN ('public','shron_campaign228') ORDER BY 1,2,3""")]
 triggers=[tuple(x) for x in await c.fetch("""SELECT n.nspname,c.relname,t.tgname,t.tgenabled,pg_get_triggerdef(t.oid) FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE NOT t.tgisinternal AND n.nspname IN ('public','shron_campaign228') ORDER BY 1,2,3""")]
 return {'rows':rows,'seq':seq,'acl':acl,'policies':policies,'triggers':triggers}
async def proof(folder):
 await setup();proc=None;c=await asyncpg.connect(dsn())
 async with httpx.AsyncClient(base_url=f'http://127.0.0.1:{a.http_port}',trust_env=False,timeout=15) as cli:
  async def auth(tg):
   r=await cli.post('/auth/telegram',json={'init_data':sign(tg),'campaign_protocol':228});assert r.status_code==200,(r.status_code,r.text[:200]);return r.json()
  def hdr(token):return {'Authorization':'Bearer '+token}
  async def snap(token):
   r=await cli.get('/v030/snapshot',headers=hdr(token));assert r.status_code==200,r.text[:200];return r.json()
  async def step(token,s,action,**kw):
   r=await cli.post('/v030/command',headers=hdr(token),json={'revision':s['revision'],'action':action,**kw});assert r.status_code==200,(action,r.status_code,r.text[:200]);report['steps'].append(action);return r.json()
  try:
   proc=await start(old,folder,False);assert (await cli.get('/health')).json()['version']=='0.9.5'
   me=await auth(2300000001);peer=await auth(2300000002);token=me['access_token'];st=await snap(token);st=await step(token,st,'intro224_seen');st=await step(token,st,'preset_f_herbalist_0',name='Синтетический герой',origin='herbalist')
   pt=peer['access_token'];ps=await snap(pt);ps=await step(pt,ps,'intro224_seen');ps=await step(pt,ps,'preset_m_wanderer_0',name='Синтетический спутник',origin='wanderer')
   for act in ('approach_stove142','where_am_i','go_stove','confirm_stove','stove_inspected','tinder_collected','firewood_collected','stove_lit','search_key','depart','boundary_stone'):
    st=await step(token,st,act)
   before=st['revision'];identity=(me['snapshot']['me']['id'],peer['snapshot']['me']['id'],me['snapshot']['hut']['id']);marker=tuple(await c.fetchrow('SELECT * FROM shron_campaign228.world'));finger=await digest(c);stop(proc);proc=None
   proc=await start(ROOT,folder,True);health=(await cli.get('/health')).json();assert health['version']=='0.9.6' and health['campaign228'] and health['night230'] and health['roadContent232']
   # Old authentic bearer remains valid within the SAME campaign. No login reset.
   resumed=await snap(token);assert resumed['revision']==before and resumed['edge']['event']['id']==st['edge']['event']['id']
   again=await auth(2300000001);peer2=await auth(2300000002);assert (again['snapshot']['me']['id'],peer2['snapshot']['me']['id'],again['snapshot']['hut']['id'])==identity
   assert again['generation228']==me['generation228'] and peer2['generation228']==peer['generation228']
   assert tuple(await c.fetchrow('SELECT * FROM shron_campaign228.world'))==marker
   assert (await cli.post('/owner-reset/prepare',headers=hdr(token))).status_code==404
   w=await cli.get('/v030/wisdom266',headers=hdr(token));assert w.status_code==200 and w.json()['enabled']
   assert not any(x['id'] in ('raid366','regional364','campaign396') for x in w.json()['rules'])
   st=await step(token,resumed,'clear_moss_around_base');assert st['edge']['key'];assert st['edge']['decisionResult163']['text']
   for act in ('fallen_birch','pry_bark_with_tool_or_hand','home','cellar_key_found','hatch_unlocked','descended_to_cellar_1','workbench_inspected'):
    st=await step(token,st,act)
   assert st['craft224']['ready'];st=await step(token,st,'first_weapon_crafted');item=uuid.UUID(st['craft224']['craftedItem']['id']);st=await step(token,st,'first_weapon_equipped');assert await c.fetchval('SELECT equipped_slot FROM items WHERE id=$1',item)=='MAIN_HAND'
   assert (await c.fetchval('SELECT count(*) FROM characters'))==2 and (await c.fetchval('SELECT count(*) FROM huts'))==1
   assert await c.fetchval('SELECT count(*) FROM shron_owner_reset211a')==0 and await c.fetchval('SELECT count(*) FROM shron_owner_reset211b')==0
   assert tuple(await c.fetchrow('SELECT * FROM shron_campaign228.world'))==marker
   stop(proc);proc=None;final=await digest(c)
   archive=folder/'synthetic.dump';run(pg/'pg_dump','-h','127.0.0.1','-p',a.port,'-U','postgres','-Fc','-f',archive,db);run(pg/'pg_restore','-h','127.0.0.1','-p',a.port,'-U','postgres','-d',copydb,'--single-transaction','--exit-on-error',archive)
   r=await asyncpg.connect(dsn(copydb))
   try:assert await digest(r)==final
   finally:await r.close()
   report.update(passed=True,oldVersion='0.9.5',newVersion='0.9.6',sameCampaign=True,sameGeneration=True,preservedCharacters=2,preservedHut=1,oldBearerAccepted=True,activeEventResumed=True,nativeCraftUUID=True,resetRejected=404,tablesRestored=len(final['rows']),sequencesRestored=len(final['seq']),aclRlsTriggerExact=True,beforeTables=len(finger['rows']),schema='0005_fate201',proposedWisdomEnabled=True,upgradeProposed=['ENABLE_WISDOM266','ENABLE_CUDGEL266','ENABLE_CONTEXT279','ENABLE_DEPTH284','ENABLE_TALES275'])
  finally:stop(proc);await c.close()
with tempfile.TemporaryDirectory(prefix='shron232-inplace-') as d:
 folder=Path(d);data=folder/'pg';pw=folder/'pw';pw.write_text(password);pw.chmod(0o600)
 try:
  run(pg/'initdb','-D',data,'-U','postgres','--auth=scram-sha-256','--pwfile='+str(pw),'--encoding=UTF8','--locale=C');run(pg/'pg_ctl','-D',data,'-l',folder/'pg.log','-o',f'-h 127.0.0.1 -p {a.port} -c unix_socket_directories=""','-w','start');asyncio.run(proof(folder))
 finally:
  if data.exists():subprocess.run([str(pg/'pg_ctl'),'-D',str(data),'-m','immediate','-w','stop'],env=env,stdout=subprocess.DEVNULL)
  a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))

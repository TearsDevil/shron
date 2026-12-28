"""0.9.2 actual accepted tree to 0.9.3, same disposable local fenced campaign.
No live access, no backup repetitions; prior 234W portable proof unchanged.
"""
from pathlib import Path
import argparse,asyncio,hashlib,hmac,json,os,secrets,subprocess,sys,tempfile,time,uuid
from urllib.parse import urlencode
import asyncpg,httpx
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--pg-bin',type=Path,required=True);p.add_argument('--port',type=int,default=55462);p.add_argument('--http-port',type=int,default=18462);p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
old=a.baseline.resolve();pg=a.pg_bin.resolve();assert 55450<=a.port<=55469 and 18450<=a.http_port<=18479
assert subprocess.check_output(['git','-C',str(old),'rev-parse','HEAD'],text=True).strip()=='444d1843178d737d98d3c7c7f5ad6b0f4e2efba0'
for checkout in (old,ROOT):
 for loc in (checkout,checkout/'backend',checkout/'frontend'):
  assert not any(f.name!='.env.example' for f in loc.glob('.env*'))
password,writer_pw,secret=(secrets.token_urlsafe(36) for _ in range(3));bot='0000000000:'+secrets.token_urlsafe(32)
world=uuid.uuid4();epoch=7;started=int(time.time())-3600;db='shron_mire063_ridge067';copydb='shron_234r_restore';role='writer234r';flagfile=json.loads((ROOT/'qa/release234r/release-flags.json').read_text())
env={k:os.environ[k] for k in ('PATH','HOME','LANG','LC_ALL','TMPDIR') if k in os.environ}
env.update({flag:'true' for flag in flagfile['required_true'] if flag not in ('ENABLE_MIRE063_LIVE','ENABLE_RIDGE067_LIVE','ENABLE_NIGHT230','ENABLE_ROAD_CONTENT232')}); env.update({flag:'false' for flag in flagfile['required_false']});env.update(APP_ENV='development',ENABLE_MIRE063_LIVE='false',ENABLE_RIDGE067_LIVE='false',MIRE063_MODE='on',RIDGE067_MODE='on',SECRET_KEY=secret,BOT_TOKEN=bot,FATE201_SECRET=secrets.token_urlsafe(40),REDIS_URL='unix:///tmp/shron234r-synthetic-redis.sock',WEBAPP_URL='',GAME_DATA_AUTO_WATCH='false',PGPASSWORD=password,PGSSLMODE='disable',PGPASSFILE='/tmp/shron234r-no-pgpass',PGSERVICEFILE='/tmp/shron234r-no-pgservice',LD_LIBRARY_PATH=os.environ.get("LD_LIBRARY_PATH",str(pg.parent/'lib')))
report={'scope':'one disposable synthetic active campaign; baseline and candidate use identical DB, marker, epoch, secrets and token','steps':[]}
def dsn(name=db,user='postgres',port=None):
 return f'postgresql://{user}:{password if user=="postgres" else writer_pw}@127.0.0.1:{port or a.port}/{name}'
def run(*cmd,runenv=env,cwd=ROOT):return subprocess.run([str(x) for x in cmd],env=runenv,cwd=cwd,stdout=subprocess.DEVNULL,check=True,timeout=90)
def sign(tg):
 pairs={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'Синтетическая приёмка'},ensure_ascii=False,separators=(',',':'))};key=hmac.new(b'WebAppData',bot.encode(),hashlib.sha256).digest();pairs['hash']=hmac.new(key,'\n'.join(f'{k}={v}' for k,v in sorted(pairs.items())).encode(),hashlib.sha256).hexdigest();return urlencode(pairs)
async def install_roles(c):
 # Database archives carry role names/grants, not cluster-global passwords.
 # Recreate only our known synthetic role set in the fresh cluster.
 assert await c.fetchval('SHOW server_version_num')=='170012'
 await c.execute('CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role BYPASSRLS; CREATE ROLE authenticator; GRANT anon,authenticated,service_role TO authenticator')
 await c.execute(f"CREATE ROLE {role} LOGIN PASSWORD '{writer_pw}'")
async def setup():
 c=await asyncpg.connect(dsn('postgres'))
 try:
  await install_roles(c)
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
async def start(checkout,folder,night,port=None,new=False):
 e={**env,'DATABASE_URL':dsn(user=role,port=port),'CAMPAIGN228_ID':str(world),'CAMPAIGN228_EPOCH':str(epoch),'CAMPAIGN228_STARTED_AT':str(started),'PYTHONPATH':str(checkout/'backend'),'GAME_DATA_DIR':str(checkout/'game_data'),'ENABLE_NIGHT230':'true' if night else 'false','ENABLE_ROAD_CONTENT232':'true' if night else 'false','ENABLE_CONTENT235236':'true' if new else 'false','ENABLE_MARINERIS234W':'true' if new else 'false'}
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
   proc=await start(old,folder,True);assert (await cli.get('/health')).json()['version']=='0.9.2'
   me=await auth(2300000001);peer=await auth(2300000002);token=me['access_token'];st=await snap(token);st=await step(token,st,'intro224_seen');st=await step(token,st,'preset_f_herbalist_0',name='Ива QA',origin='herbalist')
   for act in ('approach_stove142','where_am_i','go_stove','confirm_stove','stove_inspected','tinder_collected','firewood_collected','stove_lit','search_key','depart','boundary_stone'):
    st=await step(token,st,act)
   # Two explicitly synthetic, directed legacy save fixtures. All
   # actual decisions and settlements below use signed real HTTP endpoints.
   traveller=await auth(2300000003);travel_token=traveller['access_token'];peer_token=peer['access_token']
   peer_id=uuid.UUID(peer['snapshot']['me']['id']);traveller_id=uuid.UUID(traveller['snapshot']['me']['id'])
   identity=(me['snapshot']['me']['id'],str(peer_id),str(traveller_id),me['snapshot']['hut']['id'])
   allocated=dict(strength=1,dexterity=1,endurance=1,intellect=1,will=0,charisma=0)
   skills={'fate090':{'schema':2,'rules_version':'201.candidate.1','xp':200,'allocated':allocated,'milestones':[]}}
   old_history={'ADV_232_MUSH':{'endings':['E2'],'endingFacts232':{'E2':['old_cap']},'firstSeenAt':1,'rewarded':True}}
   common={'version':'0.3.0','resident':True,'room':'izba','road_count':8,'journeys':8,
           'position':[185,765],'revision':0,'rest':int(time.time()),
           'narrative':{'chapter_completed':True,'active_stage':8,'completed_stages':list(range(1,9)),
                        'server_flags':['first_night_survived']}}
   pending={'id':'9:3:merchant','scene':'merchant'}
   night={**common,'roadStories164':old_history,'night230':{'pending':pending,'receipts':{},'seen':[],'lastEventDay':9}}
   air={'weather':'clear','part':'day','slot':1}
   road={**common,'edge':{'area':'overgrown_edge','phase':'day','visited':['PROP_042_EVT_OE_04'],'bag':{},
        'event':None,'journey094':{'hpLost':0,'staminaSpent':0,'spent':{}},'stock':{},
        'sick':False,'notice':'','wounds':0,'resolved232':1,'stories164':True,'roadContent232':True,
        'adventureAir164':air,'adventure164':{'id':'ADV_232_LAPOT','stage':'1'},'sideUsed164':True,
        'lifeEligible153':True,'adventureGear164':[]},
        'roadStories164':{**old_history,'ADV_232_LAPOT':{'stage':'1','flags':[],'decisions':[],'endings':[],
            'firstSeenAt':1,'content232':True,'facts232':[],'air232':air}}}
   item_id=uuid.uuid4()
   seed=await asyncpg.connect(dsn(user=role))
   try:
    async with seed.transaction():
     # Same synthetic writer and generation stamp as the application; the
     # database fence remains installed and no superuser bypass is used.
     await seed.execute("SELECT set_config('shron.campaign228',$1,true)",f'{world}:{epoch}')
     for cid,raw in ((peer_id,night),(traveller_id,road)):
      await seed.execute("UPDATE characters SET onboarding_step=5,customization_completed=true,skills=$2::jsonb,narrative=$3::jsonb,night_duty='WATCH_GUARD',hp=92 WHERE id=$1",cid,json.dumps(skills),json.dumps(raw))
     await seed.execute("INSERT INTO items(id,owner_char_id,hut_id,template_code,category,quantity,durability,max_durability,quality_score,rarity,genetics,equipped_slot) VALUES($1,$2,$3,'spiked_club','WEAPON',1,31,50,65,'FINE','{}','MAIN_HAND')",item_id,peer_id,uuid.UUID(identity[3]))
   finally:await seed.close()
   async def hut_snapshot(tok):
    r=await cli.get('/hut/snapshot',headers=hdr(tok));assert r.status_code==200,r.text[:200];return r.json()
   old_night=await hut_snapshot(peer_token);assert old_night['hut']['night226']['pendingEvents'][0]['id']==pending['id']
   old_road=await snap(travel_token)
   assert old_road['edge']['adventure164']['stage']=='1'
   old_road=await step(travel_token,old_road,'side164:ADV_232_LAPOT:1:LAPOT_1_1')
   assert old_road['edge']['adventure164']['stage']=='2'
   def j(x):return json.loads(x) if isinstance(x,str) else x
   async def persisted():
    profiles={}
    for cid in (peer_id,traveller_id):
     row=await c.fetchrow('SELECT skills,narrative,night_duty FROM characters WHERE id=$1',cid)
     raw=j(row['narrative'])
     profiles[str(cid)]={'skills':j(row['skills']),'stories':raw['roadStories164'],'watch':raw.get('night230'),'duty':row['night_duty'],'active':raw.get('edge',{}).get('adventure164')}
    return profiles, dict(await c.fetchrow('SELECT * FROM items WHERE id=$1',item_id))
   # A genuine pre-upgrade chat line in the same hut (old client payload).
   talk_path=f'/hut/{identity[3]}/talk'
   original=str(uuid.uuid4())
   old_letter_body={'id':original,'text':'Синтетическая запись до обновления'}
   old_letter=await cli.post(talk_path,headers=hdr(peer_token),json=old_letter_body)
   assert old_letter.status_code==200,old_letter.text[:200]
   old_line=old_letter.json()
   profile_before=await persisted();before=st['revision'];marker=tuple(await c.fetchrow('SELECT * FROM shron_campaign228.world'));stop(proc);proc=None
   proc=await start(ROOT,folder,True,new=True);health=(await cli.get('/health')).json();assert health['version']=='0.9.3' and health['campaign228'] and health['night230'] and health['roadContent232']
   # Old authentic bearer remains valid within the SAME campaign. No login reset.
   resumed=await snap(token);assert resumed['revision']==before and resumed['edge']['event']['id']==st['edge']['event']['id']
   assert await persisted()==profile_before, 'old XP/history/active/duty/item changed after process switch'
   # The existing JSON message survives, and a 234S reply refers to its
   # original identifier, not a duplicate of old message text.
   reply_body={'id':str(uuid.uuid4()),'text':'Синтетический ответ после обновления','replyTo':original}
   reply=await cli.post(talk_path,headers=hdr(token),json=reply_body)
   assert reply.status_code==200,reply.text[:200]
   retry=await cli.post(talk_path,headers=hdr(token),json=reply_body)
   assert retry.status_code==200 and retry.json()==reply.json()
   chat=j(await c.fetchval('SELECT world_flags FROM huts WHERE id=$1',uuid.UUID(identity[3])))['_talk']['lines']
   assert len([x for x in chat if x['id']==reply_body['id']])==1
   assert next(x for x in chat if x['id']==original)==old_line
   assert next(x for x in chat if x['id']==reply_body['id'])['replyTo']==original
   report.update(oldChatLinePreserved=True,chatReplyStoredOnce=True)
   again=await auth(2300000001);peer2=await auth(2300000002);traveller2=await auth(2300000003)
   assert (again['snapshot']['me']['id'],peer2['snapshot']['me']['id'],traveller2['snapshot']['me']['id'],again['snapshot']['hut']['id'])==identity
   assert again['generation228']==me['generation228'] and peer2['generation228']==peer['generation228'] and traveller2['generation228']==traveller['generation228']
   new_road=await snap(travel_token);assert new_road['revision']==old_road['revision'] and new_road['edge']['adventure164']['stage']=='2'
   assert new_road['edge']['decisionResult163']['text']==old_road['edge']['decisionResult163']['text']
   action=new_road['edge']['event']['choices'][0]['id']
   travel_state=await step(travel_token,new_road,action)
   new_night=await hut_snapshot(peer_token);assert new_night['hut']['night226']['pendingEvents']==old_night['hut']['night226']['pendingEvents']
   body={'eventId':pending['id'],'choiceId':'1'}
   async def reward_qty():
    return await c.fetchval("SELECT COALESCE(sum(quantity),0) FROM items WHERE owner_char_id=$1 AND template_code='watch_field_resin'",peer_id)
   reward_before=await reward_qty()
   r=await cli.post('/night/event',headers=hdr(peer_token),json=body);assert r.status_code==200,r.text[:200]
   receipt=r.json()['result'];assert receipt['xp']>0 and receipt['changes']=={'watch_field_resin':1}
   retry=await cli.post('/night/event',headers=hdr(peer_token),json=body);assert retry.status_code==200 and retry.json()['result']==receipt
   assert await reward_qty()==reward_before+1
   assert (await cli.post('/night/event',headers=hdr(peer_token),json={**body,'choiceId':'0'})).status_code==409
   assert j(await c.fetchval('SELECT skills FROM characters WHERE id=$1',peer_id))['fate090']['xp']==200+receipt['xp']
   report.update(preservedOldStory=True,oldStoryReceiptResumed=True,oldWatchPendingResumed=True,oldWatchRewardOnce=True,
                 existingEquipmentUUIDPreserved=True,existingXpAllocationHistoryPreserved=True)
   assert tuple(await c.fetchrow('SELECT * FROM shron_campaign228.world'))==marker
   assert (await cli.post('/owner-reset/prepare',headers=hdr(token))).status_code==404
   st=await step(token,resumed,'clear_moss_around_base');assert st['edge']['key'];assert st['edge']['decisionResult163']['text']
   for act in ('fallen_birch','pry_bark_with_tool_or_hand','home','cellar_key_found','hatch_unlocked','descended_to_cellar_1','workbench_inspected'):
    st=await step(token,st,act)
   assert st['craft224']['ready'];st=await step(token,st,'first_weapon_crafted');item=uuid.UUID(st['craft224']['craftedItem']['id']);st=await step(token,st,'first_weapon_equipped');assert await c.fetchval('SELECT equipped_slot FROM items WHERE id=$1',item)=='MAIN_HAND'
   assert (await c.fetchval('SELECT count(*) FROM characters'))==3 and (await c.fetchval('SELECT count(*) FROM huts'))==1
   assert await c.fetchval('SELECT count(*) FROM shron_owner_reset211a')==0 and await c.fetchval('SELECT count(*) FROM shron_owner_reset211b')==0
   assert tuple(await c.fetchrow('SELECT * FROM shron_campaign228.world'))==marker
   # Finish the already admitted old story by native decisions before the
   # directed synthetic admission of new 234 content. No old history removed.
   for _ in range(20):
    if not (travel_state.get('edge') or {}).get('adventure164'):break
    travel_state=await step(travel_token,travel_state,travel_state['edge']['event']['choices'][0]['id'])
   else:raise AssertionError('legacy story did not drain')
   old_lapot=j(await c.fetchval('SELECT narrative FROM characters WHERE id=$1',traveller_id))['roadStories164']['ADV_232_LAPOT']
   assert old_lapot['endings'] and old_lapot['rewarded']
   # Introduce a directed synthetic admission of each new story on the same
   # old account, with its real previously completed story and inventory intact.
   cases=[('ADV_232_VILLAGE235','start'),('ADV_232_MAR_meet','meet')]
   from app.domains.world import adventure164 as adv, content235236 as content, marineris234w as marineris
   catalogue=adv._catalogue(True,True,True,True)
   for sid,_ in cases:
    story=catalogue[sid];stage=story['start_scene']
    seed=await asyncpg.connect(dsn(user=role))
    try:
     async with seed.transaction():
      await seed.execute("SELECT set_config('shron.campaign228',$1,true)",f'{world}:{epoch}')
      rr=j(await seed.fetchval('SELECT narrative FROM characters WHERE id=$1',traveller_id))
      rr['roadStories164'][sid]={'stage':stage,'flags':[],'decisions':[],'endings':[], 'firstSeenAt':20,'content232':True,'facts232':[],'air232':air}
      rr['edge']={**road['edge'],'adventure164':{'id':sid,'stage':stage}}
      if story.get('region'):
       regions=json.loads((ROOT/'game_data/expeditions_045.json').read_text())['regions']
       region=next((i for i,r in enumerate(regions) if r['id']==story['region']),None)
       if region is not None:
        rr['road_flags']=sorted(set(rr.get('road_flags',()))|set(regions[region]['any']))
        rr['edge'].update(region=region,mode=0,limit=5,solved=1,camps=0,bleed=False,curse=0,gear=[],supplies=[],routes=[])
      await seed.execute('UPDATE characters SET narrative=$2::jsonb WHERE id=$1',traveller_id,json.dumps(rr))
    finally:await seed.close()
    view=await snap(travel_token);assert view['edge']['adventure164']['stage']==stage,(sid,view.get('edge'))
    view=await step(travel_token,view,view['edge']['event']['choices'][0]['id'])
    first_receipt=view['edge']['decisionResult163'];stage=view['edge']['adventure164']['stage']
    stop(proc);proc=None
    # Containment: same compatible new reader, admission closed, no old binary downgrade.
    proc=await start(ROOT,folder,True,new=False)
    resumed=await snap(travel_token);assert resumed['edge']['adventure164']['stage']==stage and resumed['edge']['decisionResult163']==first_receipt
    for _ in range(75):
     if not (resumed.get('edge') or {}).get('adventure164'):break
     previous=resumed['revision'];choice=resumed['edge']['event']['choices'][0]['id'];resumed=await step(travel_token,resumed,choice)
    else:raise AssertionError('new story failed to drain '+sid)
    receipt=resumed['edge']['decisionResult163'];assert receipt.get('endingId')
    saved_before=await persisted()
    stale=await cli.post('/v030/command',headers=hdr(travel_token),json={'revision':previous,'action':choice});assert stale.status_code==200 and stale.json()['edge']['decisionResult163']==receipt
    assert (await cli.post('/v030/command',headers=hdr(travel_token),json={'revision':resumed['revision'],'action':choice})).status_code==409
    assert await persisted()==saved_before
    report.setdefault('newStoryDrained',{})[sid]=receipt['endingId']
    stop(proc);proc=None;proc=await start(ROOT,folder,True,new=True)
    check=await snap(travel_token);assert check['edge']['decisionResult163']==receipt and await persisted()==saved_before
    await step(travel_token,check,'home')
   assert tuple(await c.fetchrow('SELECT * FROM shron_campaign228.world'))==marker
   assert (await c.fetchval('SELECT count(*) FROM characters'))==3
   assert (await c.fetchval('SELECT version_num FROM alembic_version'))=='0005_fate201'
   assert await c.fetchval('SELECT count(*) FROM shron_owner_reset211a')==0 and await c.fetchval('SELECT count(*) FROM shron_owner_reset211b')==0
   report.update(passed=True,oldVersion='0.9.2',newVersion='0.9.3',sameCampaign=True,sameGeneration=True,preservedCharacters=3,preservedHut=1,oldBearerAccepted=True,activeEventResumed=True,nativeCraftUUID=True,resetRejected=404,schema='0005_fate201',newAdmissionFlagsDrain=True,compatibleForwardCorrection=True)
  finally:stop(proc);await c.close()
with tempfile.TemporaryDirectory(prefix='shron239-inplace-') as d:
 folder=Path(d);data=folder/'pg';pw=folder/'pw';pw.write_text(password);pw.chmod(0o600)
 try:
  run(pg/'initdb','-D',data,'-U','postgres','--auth=scram-sha-256','--pwfile='+str(pw),'--encoding=UTF8','--locale=C');run(pg/'pg_ctl','-D',data,'-l',folder/'pg.log','-o',f'-h 127.0.0.1 -p {a.port} -c unix_socket_directories=""','-w','start')
  asyncio.run(proof(folder))
 except BaseException:
  if (folder/'runtime.log').exists():
   tail='\n'.join((folder/'runtime.log').read_text(errors='replace').splitlines()[-30:])
   for credential in (password,writer_pw,secret,bot,env['FATE201_SECRET']):tail=tail.replace(credential,'<synthetic-secret-redacted>')
   print(tail,file=sys.stderr)
  raise
 finally:
  if data.exists():subprocess.run([str(pg/'pg_ctl'),'-D',str(data),'-m','immediate','-w','stop'],env=env,stdout=subprocess.DEVNULL)
  a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))

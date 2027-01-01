"""Closed synthetic production-bound C smoke, no real users or authored solution routes."""
import asyncio,json,os,secrets,subprocess,sys,tempfile,time,uuid
from pathlib import Path
from urllib.parse import urlsplit
import asyncpg,httpx,pytest
from sqlalchemy import select,text
from sqlalchemy.ext.asyncio import async_sessionmaker,create_async_engine
from app.core import campaign228
from app.models.game import Character,Item,ItemCategory
from .test_package5_integration import test_client,_build_signed_init_data
from .test_mire060 import game_view,ok

ROOT=Path(__file__).resolve().parents[2]
BOT='123456:LOCAL_QA_TOKEN_NOT_REAL'
URL='/v030/village299'
CLUES={'village316:tracks','village316:rumour','village316:reed'}

async def open_child(flags):
    env={k:v for k,v in os.environ.items() if k in ('PATH','HOME','TMPDIR','LANG','LC_ALL','FATE201_SECRET','SECRET_KEY','REDIS_URL')}
    env.update(GAME_DATA_DIR=str(ROOT/'game_data'),GAME_DATA_AUTO_WATCH='false',PYTHONPATH=str(ROOT/'backend'),**flags)
    script="import asyncio,uvicorn; from app.core.game_data import game_data_manager; asyncio.run(game_data_manager.reload(trigger='synthetic-ci')); uvicorn.run('app.main:app',host='127.0.0.1',port=18867,lifespan='off',log_level='warning')"
    logfile=tempfile.TemporaryFile();proc=subprocess.Popen([sys.executable,'-c',script],cwd=ROOT/'backend',env=env,stdout=logfile,stderr=logfile)
    cli=httpx.AsyncClient(base_url='http://127.0.0.1:18867',timeout=10,trust_env=False)
    for _ in range(150):
        if proc.poll() is not None:break
        try:
            if (await cli.get('/ready')).status_code==200:return cli,proc,logfile
        except httpx.HTTPError:pass
        await asyncio.sleep(.075)
    await cli.aclose();proc.terminate();await asyncio.to_thread(proc.wait,10);logfile.close();raise AssertionError('synthetic production reader never ready')

async def close_child(child):
    cli,proc,logfile=child;await cli.aclose();proc.terminate();await asyncio.to_thread(proc.wait,10);logfile.close()

async def stamp(db,binding):
    await db.execute(text('select pg_advisory_xact_lock_shared(:k)'),{'k':campaign228.LOCK})
    await db.execute(text("select set_config('shron.campaign228',:b,true)"),{'b':binding})

@pytest.mark.asyncio
async def test_C_existing_pin_across_live_bridge_migration(test_client):
    dsn=os.environ['DATABASE_URL'];u=urlsplit(dsn);assert u.hostname=='127.0.0.1' and u.path=='/shron_card431_570'
    admin=await asyncpg.connect(dsn);engine=None;child=None
    try:
        assert await admin.fetchval('select count(*) from public.characters')==0
        role='writer644';pw=secrets.token_urlsafe(24);world=str(uuid.uuid4());epoch=1;ts=int(time.time())-10
        await admin.execute(f"CREATE ROLE {role} LOGIN PASSWORD '{pw}'")
        async with admin.transaction():
            for key,val in {'expected_database':'shron_card431_570','writer':role,'id':world,'epoch':str(epoch),'started_at':str(ts)}.items():
                await admin.execute('select set_config($1,$2,true)','shron.prepare228_'+key,val)
            await admin.execute((ROOT/'ops/shron228_world_fence.sql').read_text())
        await admin.execute("UPDATE shron_campaign228.world SET state='active',activated_at=clock_timestamp() WHERE state='prepared'")
        binding=world+':1';writer=f'postgresql://{role}:{pw}@127.0.0.1:{u.port}/shron_card431_570'
        flags={name.upper():'true' for name in campaign228.REQUIRED_RELEASE_FLAGS}
        flags.update(APP_ENV='production',DATABASE_URL=writer,BOT_TOKEN=BOT,CAMPAIGN228_ID=world,CAMPAIGN228_EPOCH='1',CAMPAIGN228_STARTED_AT=str(ts),MIRE063_MODE='on',RIDGE067_MODE='on',ENABLE_DEPTH288='true',ENABLE_TIKHOVODIE268='true',ENABLE_TIKHOVODIE273_ART='false',ENABLE_VILLAGE588='true',ENABLE_WISDOM266='true',ENABLE_CUDGEL266='true')
        engine=create_async_engine(writer.replace('postgresql://','postgresql+asyncpg://',1));sessions=async_sessionmaker(engine,expire_on_commit=False)
        child=await open_child(flags);c=child[0]
        assert (await c.get('/ready')).json()['database_revision']=='0005_fate201'
        health=(await c.get('/health')).json();assert health['depth288'] and health['tikhovodie268'] and health['village588'] is True and not health['custody286'] and not health['ownerReset211a']
        login=await c.post('/auth/telegram',json={'init_data':_build_signed_init_data(uuid.uuid4().int%2**48,'Synthetic release QA',BOT),'campaign_protocol':228});assert login.status_code==200
        body=login.json();cid=uuid.UUID(body['snapshot']['me']['id']);h={'Authorization':'Bearer '+body['access_token']}
        async with sessions() as db:
            await stamp(db,binding);ch=await db.get(Character,cid);ch.onboarding_step=5;ch.hp=75;ch.stamina=ch.max_stamina
            ch.narrative={'version':'0.3.0','resident':True,'room':'izba','road_count':4,'position':[185,765],'revision':0,'rest':int(time.time()),'narrative':{'chapter_completed':True,'active_stage':8,'completed_stages':list(range(1,9)),'server_flags':['first_night_survived']}}
            for code in ('dry_branch','bast'):db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code=code,quantity=5,category=ItemCategory.RESOURCE))
            db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code='knotted_cudgel',quantity=1,category=ItemCategory.WEAPON,equipped_slot='MAIN_HAND',max_durability=35,durability=35,quality_score=50,genetics={'stats':{'dmg_max':8}}));await db.commit()
        assert (await c.get(URL,headers=h)).json()=={'enabled':False}
        bad=await c.post(URL,headers=h,json={'revision':0,'action':'DV-001.01','enter_economy':True});assert bad.status_code==409
        # Natural route admission, bounded ordinary trips. No hidden outcome fixture.
        seen=False
        for _ in range(24):
            async with sessions() as db:
                await stamp(db,binding);ch=await db.get(Character,cid);assert not ch.narrative.get('edge');ch.narrative={**ch.narrative,'rest':int(time.time())-86400};await db.commit()
            v=await game_view(c,h);v=await ok(c,h,v,'depart:road:0:0')
            for _ in range(45):
                e=v.get('edge') or {}
                if not e:break
                offer=e.get('aside129') or {}
                if e.get('complete') and offer.get('id'):
                    maybe=offer.get('id','')
                    if any(x in maybe for x in CLUES) or offer.get('name') in {'Рассмотреть зарубки на пне','Выслушать встречного путника','Прочитать бирку на камыше'}:
                        v=await ok(c,h,v,maybe)
                        if (v['edge']['event']['id'] in CLUES):seen=True;break
                if e.get('complete'):break
                if e.get('enemy'):act='retreat' if v['selfVitals']['hp']<25 or v['selfVitals']['stamina']<5 else 'strike'
                elif e.get('event'):
                    legal=[x for x in e['event']['choices'] if not x.get('unavailable') and x.get('stamina_cost',0)<=v['selfVitals']['stamina'] and all(e.get('stock',{}).get(k,0)>=q for k,q in x.get('supplies',{}).items())]
                    act=min(legal,key=lambda x:(x.get('stamina_cost',0),len(x.get('supplies',{}))))['id'] if legal else 'retreat'
                else:act='path:0' if v['selfVitals']['stamina']>=8 else 'home'
                v=await ok(c,h,v,act)
            if seen:break
            if v.get('edge'):await ok(c,h,v,'home')
        assert seen,'ordinary clue not reached within finite synthetic test'
        assert (await c.get(URL,headers=h)).json()=={'enabled':False}
        # With a pinned native C route still open, perform authorized synthetic
        # operator migration. No alteration to the original campaign fence.
        assert await admin.fetchval('select version_num from alembic_version')=='0005_fate201'
        marker=await admin.fetchval("SELECT encode(sha256(convert_to(coalesce(string_agg(to_jsonb(x)::text,E'\n' ORDER BY to_jsonb(x)::text),''),'UTF8')),'hex') FROM shron_campaign228.world x")
        async with admin.transaction():
            await admin.execute("SET LOCAL lock_timeout='10s'; SET LOCAL shron.storage659_authorized='storage659-release';")
            await admin.execute("SELECT set_config('shron.storage659_marker_digest',$1,true)",marker)
            await admin.execute((ROOT/'ops/shron612_storage.sql').read_text())
        assert await admin.fetchval('select version_num from alembic_version')=='0006_storage612'


        # Same running reader, no process restart, no extra game action.
        assert (await c.get('/ready')).json()['database_revision']=='0006_storage612'
        migrated_health=(await c.get('/health')).json()
        assert migrated_health['depth288'] and migrated_health['tikhovodie268'] and migrated_health['village588']
        assert migrated_health['storage612'] is False and migrated_health['storageRoom648'] is False
        current=await game_view(c,h)
        assert current['edge']['event']['id']==v['edge']['event']['id'] and current['revision']==v['revision']
        assert current['selfVitals']==v['selfVitals']
        await close_child(child);child=None
        # Close new admissions; committed open clue still readable by compatible reader.
        flags['ENABLE_VILLAGE588']='false';child=await open_child(flags);c=child[0];res=await game_view(c,h)
        close_health=(await c.get('/health')).json();assert close_health['village588'] is False and close_health['depth288'] and close_health['tikhovodie268']
        assert res['edge']['event']['id']==v['edge']['event']['id'] and res['revision']==v['revision']
        assert (await c.get(URL,headers=h)).json()=={'enabled':False}
        # The existing clue remains actionable; use native first non-unavailable choice.
        choices=[x for x in res['edge']['event']['choices'] if not x.get('unavailable')];assert choices
    finally:
        if child:await close_child(child)
        if engine:await engine.dispose()
        await admin.close()

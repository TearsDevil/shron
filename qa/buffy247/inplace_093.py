"""Directed 0.9.3 -> 0.9.4 -> 0.9.4 closed-admission containment, actual API.
All three processes share only an isolated, synthetic, fenced PG17 campaign.
No production credentials, no legacy reset, no network/Redis/Bot calls.
The pre-upgrade player/item/history fixtures explicitly represent prior play,
not a complete naturally played campaign. All target actions are native API.
"""
from pathlib import Path
import argparse,asyncio,hashlib,hmac,json,os,secrets,subprocess,sys,tempfile,time,uuid
from urllib.parse import urlencode,urlsplit
from copy import deepcopy

BASE_SHA='4ad3f4a4293a2fb63273f232a7c5f191412ef9dc'
BASE_TREE='8bf0774d6176eb0d6a9fa76c9e948d0f04dfb68e'
ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--baseline',type=Path)
parser.add_argument('--admin-dsn')
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--worker',choices=('old','candidate','contain'))
parser.add_argument('--checkout',type=Path)
parser.add_argument('--state',type=Path)
a=parser.parse_args()

def git(path,*args):return subprocess.check_output(['git','-C',str(path),*args],text=True).strip()
def j(x):return json.loads(x) if isinstance(x,str) else x

def verify_uri(uri,db):
    u=urlsplit(uri.replace('postgresql+asyncpg','postgresql'))
    assert u.hostname=='127.0.0.1' and 55450<=u.port<=55550 and u.path=='/'+db and not u.query

async def orchestrate():
    import asyncpg
    old=a.baseline.resolve()
    assert git(old,'rev-parse','HEAD')==BASE_SHA and git(old,'rev-parse','HEAD^{tree}')==BASE_TREE
    verify_uri(a.admin_dsn,'postgres')
    u=urlsplit(a.admin_dsn); db='shron_247_compat'; role='shron_writer247'
    password=secrets.token_urlsafe(36); world=uuid.uuid4(); epoch=7; started=int(time.time())-3600
    admin_dsn=a.admin_dsn.rsplit('/',1)[0]+'/'+db
    writer_dsn=f'postgresql://{role}:{password}@127.0.0.1:{u.port}/{db}'
    # Whitelist only local OS variables; no inherited production settings.
    env={k:os.environ[k] for k in ('PATH','HOME','LANG','LC_ALL','LD_LIBRARY_PATH','TMPDIR') if k in os.environ}
    flags=json.loads((ROOT/'qa/release239/release-flags.json').read_text())
    env.update({flag:'true' for flag in flags['required_true']})
    env.update({flag:'false' for flag in flags['required_false']})
    env.update(APP_ENV='development',MIRE063_MODE='on',RIDGE067_MODE='on',
               ENABLE_MIRE063_LIVE='false',ENABLE_RIDGE067_LIVE='false',
               BOT_TOKEN='0000000000:'+secrets.token_urlsafe(30),SECRET_KEY=secrets.token_urlsafe(36),
               FATE201_SECRET=secrets.token_urlsafe(40),REDIS_URL='unix:///tmp/shron247-synthetic-none.sock',
               WEBAPP_URL='',GAME_DATA_AUTO_WATCH='false',PGSSLMODE='disable')
    pg=await asyncpg.connect(a.admin_dsn)
    try:
        version=await pg.fetchval("SHOW server_version_num")
        assert int(version)//10000==17,version
        # Refuse reuse, do not delete any existing database/role.
        assert not await pg.fetchval("SELECT EXISTS(SELECT 1 FROM pg_database WHERE datname=$1)",db)
        assert not await pg.fetchval("SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=$1)",role)
        await pg.execute(f"CREATE ROLE {role} LOGIN PASSWORD '{password}'")
        await pg.execute(f'CREATE DATABASE {db}')
    finally:await pg.close()
    admin={**env,'DATABASE_URL':admin_dsn,'PYTHONPATH':str(old/'backend'),'GAME_DATA_DIR':str(old/'game_data')}
    subprocess.run([sys.executable,'-m','alembic','upgrade','head'],env=admin,cwd=old/'backend',check=True)
    conn=await asyncpg.connect(admin_dsn)
    try:
        for f in ('shron155_remains.sql','shron156_coop.sql','shron157_battles.sql','shron158_chronicle.sql','shron196_decision_memory.sql','shron211a_owner_reset.sql','shron211b_owner_reset_generations.sql'):
            await conn.execute((old/'ops'/f).read_text())
        async with conn.transaction():
            for k,v in {'expected_database':db,'writer':role,'id':str(world),'epoch':str(epoch),'started_at':str(started)}.items():
                await conn.execute('SELECT set_config($1,$2,true)','shron.prepare228_'+k,v)
            await conn.execute((old/'ops/shron228_world_fence.sql').read_text())
        await conn.execute("UPDATE shron_campaign228.world SET state='active',activated_at=clock_timestamp() WHERE singleton AND state='prepared'")
        marker=tuple(await conn.fetchrow('SELECT * FROM shron_campaign228.world'))
        fences=await conn.fetchval("SELECT count(*) FROM pg_trigger WHERE tgname='campaign228_fence' AND tgenabled='A'")
        # A writer without generation stamp still cannot write.
        unstamped=await asyncpg.connect(writer_dsn)
        try:
            try:await unstamped.execute("UPDATE characters SET hp=hp")
            except asyncpg.InsufficientPrivilegeError:pass
            else:raise AssertionError('missing fence')
        finally:await unstamped.close()
        with tempfile.TemporaryDirectory(prefix='shron247-synthetic-') as tmp:
            state=Path(tmp)/'state.json'
            for mode,checkout in (('old',old),('candidate',ROOT),('contain',ROOT)):
                active=mode=='candidate'
                e={**env,'DATABASE_URL':writer_dsn,'CAMPAIGN228_ID':str(world),'CAMPAIGN228_EPOCH':str(epoch),
                    'CAMPAIGN228_STARTED_AT':str(started),'PYTHONPATH':str(checkout/'backend'),'GAME_DATA_DIR':str(checkout/'game_data'),
                    'ENABLE_BUFFY245':str(active).lower(),'ENABLE_BUFFY_MARINERIS246':str(active).lower(),'ENABLE_BUFFY_NIGHTS246':str(active).lower()}
                subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',mode,'--checkout',str(checkout),'--state',str(state),'--out',str(a.out)],env=e,cwd=checkout/'backend',check=True)
        assert tuple(await conn.fetchrow('SELECT * FROM shron_campaign228.world'))==marker
        assert await conn.fetchval("SELECT count(*) FROM pg_trigger WHERE tgname='campaign228_fence' AND tgenabled='A'")==fences
        r=j(a.out.read_text());r.update(pg_server_version_num=version,unchanged_world_marker=True,unchanged_fences=fences,unstamped_writer_rejected=True)
        a.out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
        print('247 isolated fenced 0.9.3 -> 0.9.4 -> closed admission: PASS')
    finally:await conn.close()

async def worker():
    verify_uri(os.environ['DATABASE_URL'],'shron_247_compat')
    checkout=a.checkout.resolve();sha=git(checkout,'rev-parse','HEAD')
    import httpx
    import app.core.config as config
    assert Path(config.__file__).resolve().is_relative_to(checkout/'backend')
    from app.core.config import settings
    from app.core.game_data import game_data_manager
    from app.core.database import AsyncSessionLocal,engine
    from app.main import app
    from app.models.game import Character,Hut,Item,ItemCategory
    from app.domains.world import adventure164 as adv,marineris234w as mar,felix212,sparks153
    from sqlalchemy import select
    await game_data_manager.reload(trigger='qa247-compat')
    def sign(tg):
        fields={'auth_date':str(int(time.time())),'query_id':'QA247_SYNTHETIC','user':json.dumps({'id':tg,'first_name':'Синтетический свидетель 247'},ensure_ascii=False,separators=(',',':'))}
        secret=hmac.new(b'WebAppData',settings.bot_token.encode(),hashlib.sha256).digest()
        fields['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(fields.items())).encode(),hashlib.sha256).hexdigest()
        return urlencode(fields)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://testserver') as client:
        async def auth(tg):
            r=await client.post('/auth/telegram',json={'init_data':sign(tg),'campaign_protocol':228})
            assert r.status_code==200,r.text[:300];return r.json()
        def hdr(token):return {'Authorization':'Bearer '+token}
        async def snap(token):
            r=await client.get('/v030/snapshot',headers=hdr(token));assert r.status_code==200,r.text[:300];return r.json()
        async def post(token,s,action):
            return await client.post('/v030/command',headers=hdr(token),json={'revision':s['revision'],'action':action})
        async def step(token,s,action):
            r=await post(token,s,action);assert r.status_code==200,(action,r.text[:300]);v=r.json();assert v['revision']==s['revision']+1;return v
        async def preserved(cid,items):
            async with AsyncSessionLocal() as db:
                c=await db.get(Character,uuid.UUID(cid))
                rs=[]
                for i in items:
                    row=await db.get(Item,uuid.UUID(i))
                    rs.append([str(row.id),row.template_code,row.quantity,row.durability,row.equipped_slot])
                raw=c.narrative
                return dict(hut=str(c.hut_id),skills=deepcopy(c.skills),duty=str(c.night_duty),mar=deepcopy(raw.get(mar.STATE)),felix=deepcopy(raw.get(felix212.KEY)),spark=deepcopy(raw.get(sparks153.KEY,{})),items=rs,old_story=deepcopy(raw[adv.STATE][mar.key('meet')]))
        # Actual readiness on installed local campaign fence, not mock SQL.
        r=await client.get('/ready');assert r.status_code==200,r.text[:300]
        if a.worker=='old':
            assert sha==BASE_SHA
            assert (await client.get('/health')).json()['version']=='0.9.3'
            main=await auth(2470000001);road=await auth(2470000002)
            cid=main['snapshot']['me']['id'];rid=road['snapshot']['me']['id'];hid=main['snapshot']['hut']['id']
            t=main['access_token'];rt=road['access_token']
            mar_end=adv.catalogue({})[mar.key('meet')]['endings'][0]['id']
            common={'version':'0.3.0','resident':True,'room':'izba','road_count':8,'journeys':8,'position':[185,765],'revision':0,'rest':int(time.time()),'narrative':{'chapter_completed':True,'active_stage':8,'completed_stages':list(range(1,9)),'server_flags':['first_night_survived']}}
            skills={'fate090':{'schema':2,'rules_version':'201.candidate.1','xp':200,'allocated':dict(strength=1,dexterity=1,endurance=1,intellect=1,will=0,charisma=0),'milestones':[]}}
            async with AsyncSessionLocal() as db:
                c=await db.get(Character,uuid.UUID(cid));tr=await db.get(Character,uuid.UUID(rid))
                for hero in (c,tr):
                    hero.onboarding_step=5;hero.customization_completed=True;hero.hp=85;hero.stamina=80;hero.skills=deepcopy(skills)
                c.narrative={**common,adv.STATE:{mar.key('meet'):{'firstSeenAt':1,'lastEnding':mar_end,'endings':[mar_end],'rewarded':True}},mar.STATE:{'trust':3,'flags':['known'],'gifts':['brooch'],'lastAt':1},felix212.KEY:{'seen':['prior'],'trust':1},sparks153.KEY:{'sparks':3,'lastRestoreAt':int(time.time())}}
                air={'weather':'clear','part':'day','slot':1}
                tr.narrative={**common,'edge':{'area':'overgrown_edge','phase':'day','visited':['PROP_042_EVT_OE_04'],'bag':{},'event':None,'journey094':{'hpLost':0,'staminaSpent':0,'spent':{}},'stock':{},'sick':False,'notice':'','wounds':0,'resolved232':1,'stories164':True,'roadContent232':True,'adventureAir164':air,'adventure164':{'id':'ADV_232_LAPOT','stage':'1'},'sideUsed164':True,'lifeEligible153':True,'adventureGear164':[]},
                    adv.STATE:{'ADV_232_LAPOT':{'stage':'1','flags':[],'decisions':[],'endings':[],'firstSeenAt':1,'content232':True,'facts232':[],'air232':air},'ADV_232_MUSH':{'endings':['E2'],'endingFacts232':{'E2':['old_cap']},'firstSeenAt':1,'rewarded':True}}}
                rows=[Item(owner_char_id=c.id,hut_id=c.hut_id,category=ItemCategory.RESOURCE,template_code='fresh_fish',quantity=3),Item(owner_char_id=c.id,hut_id=c.hut_id,category=ItemCategory.RESOURCE,template_code='story_marineris_brooch',quantity=1,genetics={'custom_name':'Бронзовая лошадка','storyReward':True,'protected':True}),Item(owner_char_id=c.id,hut_id=c.hut_id,category=ItemCategory.WEAPON,template_code='spiked_club',quantity=1,durability=31,max_durability=50,quality_score=65,equipped_slot='MAIN_HAND')]
                db.add_all(rows);await db.flush();ids=[str(x.id) for x in rows];await db.commit()
            state=await snap(t);rs=await snap(rt)
            assert 'buffy245Offer' not in state and rs['edge']['adventure164']['stage']=='1'
            rs=await step(rt,rs,'side164:ADV_232_LAPOT:1:LAPOT_1_1');assert rs['edge']['adventure164']['stage']=='2'
            old=dict(token=t,roadToken=rt,cid=cid,rid=rid,hid=hid,generation=main['generation228'],items=ids,oldRows=await preserved(cid,ids),roadStage=rs['edge']['adventure164']['stage'],roadRevision=rs['revision'],roadReceipt=rs['edge']['decisionResult163'],oldRevision=state['revision'])
            a.state.write_text(json.dumps(old,ensure_ascii=False));print('0.9.3 native old road + prior NPC, items, campaign token recorded')
        else:
            from app.domains.world import buffy245_stories as b, buffy245
            old=j(a.state.read_text());t=old['token'];rt=old['roadToken']
            assert (await client.get('/health')).json()['version']=='0.9.4'
            state=await snap(t);rs=await snap(rt)
            assert rs['revision']==old['roadRevision'] and rs['edge']['adventure164']['stage']==old['roadStage'] and rs['edge']['decisionResult163']==old['roadReceipt']
            again=await auth(2470000001);assert again['snapshot']['me']['id']==old['cid'] and again['snapshot']['hut']['id']==old['hid'] and again['generation228']==old['generation']
            if a.worker=='candidate':
                assert state['revision']==old['oldRevision']
                assert await preserved(old['cid'],old['items'])==old['oldRows']
                assert state['buffy245Offer']['id']=='buffy245:story'
                state=await step(t,state,'buffy245:story');state=await step(t,state,state['edge']['event']['choices'][0]['id'])
                assert state['edge']['adventure164']['stage']=='N1'
                old.update(newRevision=state['revision'],newReceipt=state['edge']['decisionResult163'],candidateSha=sha)
                a.state.write_text(json.dumps(old,ensure_ascii=False));print('0.9.4 same campaign upgrade: first actual Buffy story, old active road preserved')
            else:
                assert not settings.enable_buffy245 and not settings.enable_buffy_marineris246 and not settings.enable_buffy_nights246
                assert state['revision']==old['newRevision'] and state['edge']['adventure164']['stage']=='N1' and state['edge']['decisionResult163']==old['newReceipt']
                fish=next(c['id'] for c in state['edge']['event']['choices'] if c['label']=='Отдать свою рыбину')
                prev=state
                x,y=await asyncio.gather(post(t,prev,fish),post(t,prev,fish))
                assert x.status_code==y.status_code==200,(x.text[:200],y.text[:200]);state=x.json()
                assert y.json()['edge']['decisionResult163']==state['edge']['decisionResult163']
                assert sum(d['delta'] for d in state['edge']['decisionResult163']['changes'] if d.get('code')=='fresh_fish')==-1
                state=await step(t,state,'home');state=await step(t,state,'bed_open');await asyncio.sleep(2);state=await snap(t)
                assert state['buffy245Offer']['id']=='buffy245:story'
                state=await step(t,state,'buffy245:story');assert state['edge']['adventure164']['stage']=='N2'
                for _ in range(2):state=await step(t,state,state['edge']['event']['choices'][0]['id'])
                assert state['edge']['decisionResult163']['endingId']=='E4'
                state=await step(t,state,'home');assert not state['edge'] and 'buffy245Offer' not in state
                data=await preserved(old['cid'],old['items'])
                for k in ('hut','duty','mar','felix','old_story'):assert data[k]==old['oldRows'][k],k
                assert data['items'][1:]==old['oldRows']['items'][1:]
                assert data['items'][0][0:2]==old['oldRows']['items'][0][0:2] and data['items'][0][2]==2
                assert data['spark']['sparks']==old['oldRows']['spark']['sparks']==3
                async with AsyncSessionLocal() as db:
                    c=await db.get(Character,uuid.UUID(old['cid']))
                    assert c.narrative[adv.STATE][b.MEET]['endings']==['E4'] and buffy245.acquainted(c.narrative)
                    assert c.narrative['journeys']==8 and c.narrative['road_count']==8
                    assert await db.get(Hut,uuid.UUID(old['hid'])) is not None
                # Resume and advance unrelated already-active 0.9.3 road after
                # new cat history was committed, no binary downgrade.
                rs=await step(rt,rs,rs['edge']['event']['choices'][0]['id'])
                assert rs['edge']['decisionResult163']['text']
                a.out.write_text(json.dumps({'status':'PASS','baseline_sha':BASE_SHA,'baseline_tree':BASE_TREE,'candidate_sha':old['candidateSha'],'containment_sha':sha,'same_database':True,'same_campaign_token_and_generation':True,'old_char_hut_and_item_UUIDs':True,'old_equipment_preserved':True,'old_npc_memory_preserved':True,'old_road_stage_receipt_resume':True,'last_sparks_preserved':True,'new_admission_off_drains_accepted':True,'fish_debit_once':1,'old_road_counts_preserved':True,'scope':'three processes, signed native ASGI, directed synthetic prior history; no physical iPhone, no live database or binary downgrade'},ensure_ascii=False,indent=2)+'\n')
    await engine.dispose()

if __name__=='__main__':asyncio.run(worker() if a.worker else orchestrate())

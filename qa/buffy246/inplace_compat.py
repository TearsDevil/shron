"""Exact 245 -> 246 in-place local PostgreSQL check in two Python processes.
Actual signed Telegram auth and native API commands via ASGI transport, same
DB/secret and bearer. Synthetic prior-story conditions seeded before real
choices; not a full campaign playthrough or a Production migration.

Use a disposable UTF8 postgres://...@127.0.0.1:PORT/shron_246_compat only.
See qa/buffy246/README.md for the two invocations.
"""
from pathlib import Path
import argparse,asyncio,hashlib,hmac,json,os,secrets,subprocess,time,uuid
from urllib.parse import urlencode,urlsplit
from copy import deepcopy

p=argparse.ArgumentParser();p.add_argument('mode',choices=['base','candidate']);p.add_argument('--checkout',type=Path,required=True);p.add_argument('--state',type=Path,required=True);p.add_argument('--report',type=Path,required=True);args=p.parse_args()
u=urlsplit(os.environ['DATABASE_URL'].replace('postgresql+asyncpg','postgresql'))
assert u.hostname=='127.0.0.1' and u.path=='/shron_246_compat' and u.port and 55450<=u.port<=55550 and not u.query
assert os.environ.get('APP_ENV')=='development'
checkout=args.checkout.resolve();sha=subprocess.check_output(['git','-C',str(checkout),'rev-parse','HEAD'],text=True).strip()
if args.mode=='base':assert sha=='a1564d4cd798722255dc08e778d5619cc8e782f2'
import app.core.config as config
assert Path(config.__file__).resolve().is_relative_to(checkout/'backend')
import httpx
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.core.game_data import game_data_manager
from app.main import app
from app.models.game import Character,Hut,Item,ItemCategory
from app.domains.world import adventure164 as adv,buffy245_stories as b,buffy245,marineris234w


def sign(tg):
    fields={'auth_date':str(int(time.time())),'query_id':'QA246_INPLACE','user':json.dumps({'id':tg,'first_name':'Синтетический свидетель 246'},ensure_ascii=False,separators=(',',':'))}
    secret=hmac.new(b'WebAppData',settings.bot_token.encode(),hashlib.sha256).digest()
    fields['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(fields.items())).encode(),hashlib.sha256).hexdigest()
    return urlencode(fields)

async def test():
    await game_data_manager.reload(trigger='qa246-inplace')
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://testserver') as client:
        async def snap(h):
            r=await client.get('/v030/snapshot',headers=h);assert r.status_code==200,r.text[:200];return r.json()
        async def step(h,s,action):
            r=await client.post('/v030/command',headers=h,json={'revision':s['revision'],'action':action});assert r.status_code==200,(action,r.text[:300]);a=r.json();assert a['revision']==s['revision']+1;return a
        if args.mode=='base':
            r=await client.post('/auth/telegram',json={'init_data':sign(2460000001)});assert r.status_code==200,r.text[:200]
            auth=r.json();token=auth['access_token'];cid=uuid.UUID(auth['snapshot']['me']['id']);hid=uuid.UUID(auth['snapshot']['hut']['id']);h={'Authorization':'Bearer '+token}
            # Prior completed tutorial + known Marineris, with an actual UUID
            # from previously earned authored gift. No fabricated target stage.
            async with AsyncSessionLocal() as db:
                c=await db.get(Character,cid);c.onboarding_step=5;c.hp=85;c.stamina=80
                mar_end=adv.catalogue({})[marineris234w.key('meet')]['endings'][0]['id']
                c.narrative={'version':'0.3.0','resident':True,'room':'izba','road_count':2,'journeys':2,'position':[185,765],'revision':0,'rest':int(time.time()),'narrative':{'chapter_completed':True,'active_stage':8,'completed_stages':list(range(1,9)),'server_flags':['first_night_survived']},adv.STATE:{marineris234w.key('meet'):{'firstSeenAt':1,'lastEnding':mar_end,'endings':[mar_end],'rewarded':True}},marineris234w.STATE:{'trust':3,'flags':[],'gifts':['brooch'],'lastAt':1}}
                fish=Item(owner_char_id=cid,hut_id=hid,category=ItemCategory.RESOURCE,template_code='fresh_fish',quantity=3)
                gift=Item(owner_char_id=cid,hut_id=hid,category=ItemCategory.RESOURCE,template_code='story_marineris_brooch',quantity=1,genetics={'custom_name':'Бронзовая лошадка','storyReward':True,'protected':True})
                db.add_all([fish,gift]);await db.flush();fishid,giftid=str(fish.id),str(gift.id);await db.commit()
            s=await snap(h);assert s['buffy245Offer']['id']=='buffy245:story';s=await step(h,s,'buffy245:story');s=await step(h,s,s['edge']['event']['choices'][0]['id']);assert s['edge']['adventure164']['stage']=='N1'
            async with AsyncSessionLocal() as db:
                c=await db.get(Character,cid);old={'cid':str(cid),'hut':str(hid),'fish':fishid,'gift':giftid,'token':token,'active':deepcopy(c.narrative[adv.STATE][b.MEET]),'mar':deepcopy(c.narrative[marineris234w.STATE]),'cat':deepcopy(c.narrative[buffy245.KEY]),'other_story':deepcopy(c.narrative[adv.STATE][marineris234w.key('meet')]),'receipt':s['edge']['decisionResult163'],'revision':s['revision']}
            args.state.write_text(json.dumps(old,ensure_ascii=False));print('245 actual native active N1 + real item UUIDs')
        else:
            old=json.loads(args.state.read_text());cid=uuid.UUID(old['cid']);hid=uuid.UUID(old['hut']);h={'Authorization':'Bearer '+old['token']}
            base_before=await snap(h);assert base_before['revision']==old['revision'] and base_before['edge']['adventure164']['stage']=='N1';assert old['receipt']==base_before['edge']['decisionResult163']
            async with AsyncSessionLocal() as db:
                c=await db.get(Character,cid);assert c.hut_id==hid
                assert c.narrative[adv.STATE][b.MEET]==old['active'] and c.narrative[marineris234w.STATE]==old['mar'] and c.narrative[buffy245.KEY]==old['cat']
                assert c.narrative[adv.STATE][marineris234w.key('meet')]==old['other_story']
            # Closed new flags do not block active 245. Actual fish spend, a
            # second client request with the old revision, then resume at bed.
            action=next(a['id'] for a in base_before['edge']['event']['choices'] if a['label']=='Отдать свою рыбину');s=await step(h,base_before,action)
            replay=await client.post('/v030/command',headers=h,json={'revision':base_before['revision'],'action':action});assert replay.status_code==200 and replay.json()['edge']['decisionResult163']==s['edge']['decisionResult163']
            s=await step(h,s,'home');s=await step(h,s,'bed_open');await asyncio.sleep(2);s=await snap(h);s=await step(h,s,'buffy245:story');assert s['edge']['adventure164']['stage']=='N2'
            for _ in range(2):s=await step(h,s,s['edge']['event']['choices'][0]['id'])
            assert s['edge']['decisionResult163']['endingId']=='E4';s=await step(h,s,'home');assert not s['edge']
            settings.enable_buffy_marineris246=True;settings.enable_buffy_nights246=True
            before=await client.get('/hut/snapshot',headers=h);after=await client.get('/hut/snapshot',headers=h);assert before.status_code==after.status_code==200
            async with AsyncSessionLocal() as db:
                c=await db.get(Character,cid);fish=await db.get(Item,uuid.UUID(old['fish']));gift=await db.get(Item,uuid.UUID(old['gift']));assert c.hut_id==hid and fish.quantity==2 and gift.quantity==1 and gift.template_code=='story_marineris_brooch'
                assert c.narrative[marineris234w.STATE]==old['mar'] and c.narrative[adv.STATE][marineris234w.key('meet')]==old['other_story'];assert c.narrative[adv.STATE][b.MEET]['endings']==['E4']
                assert c.narrative['road_count']==2 and c.narrative['journeys']==2
                assert await db.get(Hut,hid) is not None
            args.report.write_text(json.dumps({'status':'PASS','baseline_sha':'a1564d4cd798722255dc08e778d5619cc8e782f2','candidate_source_sha':sha,'same_database':True,'same_bearer':True,'active_stage_resumed':True,'same_old_hut_and_character':True,'same_old_item_UUIDs':True,'fish_debit_once':1,'marineris_memory_preserved':True,'old_buffy_history_preserved':True,'closed_new_flags_drain_old':True,'new_flags_read_only':True,'road_count_unchanged':True,'scope':'directed synthetic preconditions + actual signed native ASGI decisions, two processes; not full campaign or production'},ensure_ascii=False,indent=2)+'\n');print('246 in-place old active story + old token/UUID/memory: PASS')
    await engine.dispose()
asyncio.run(test())

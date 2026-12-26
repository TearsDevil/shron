"""Actually enter the tale, lose access to gear, retry, escape, and rebuild.
Only runs on explicitly named local disposable PostgreSQL; no remote app calls.
Fixture setup creates synthetic residents and ages an already committed clock.
"""
from copy import deepcopy
from urllib.parse import urlsplit
from collections import Counter
from unittest.mock import patch
import os,time,uuid,random
import pytest
from sqlalchemy import select,text
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character,CharacterStatus,Hut,HutRoom,Item,ItemCategory,ItemRarity
from app.domains.world import fate201,fate200,survival
from app.domains.crafting import economy167
import httpx
from app.main import app
from app.core.database import AsyncSessionLocal,engine

pytestmark=pytest.mark.asyncio

@pytest.fixture
async def local_recovery(monkeypatch):
    parsed=urlsplit(os.environ.get('SHRON_TEST_DATABASE_URL',''))
    assert parsed.hostname in ('127.0.0.1','localhost') and parsed.path=='/shron_candidate203_recovery' and not parsed.query
    assert settings.app_env=='development' and not settings.bot_token
    monkeypatch.setattr(settings,'enable_fate201',True);monkeypatch.setattr(settings,'fate201_secret','local-203-recovery-synthetic-secret-321')
    native=urlsplit(str(settings.database_url))
    assert native.hostname in ('127.0.0.1','localhost') and native.path==parsed.path and native.port==parsed.port
    await game_data_manager.reload(trigger='qa203-recovery')
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
            yield client,AsyncSessionLocal
    finally:
        await engine.dispose()

async def call(client,headers,path,body=None,expect=200):
    r=await (client.get(path,headers=headers) if body is None else client.post(path,headers=headers,json=body))
    assert r.status_code==expect,(path,body,r.status_code,r.text)
    return r.json()

async def actor(client,ss,*,gear=False,weak=False):
    a=await call(client,{},'/auth/telegram',{'dev_tg_id':uuid.uuid4().int%(2**51-1)+1})
    cid=uuid.UUID(a['snapshot']['me']['id']); h={'Authorization':'Bearer '+a['access_token']}
    async with ss() as db:
        c=await db.get(Character,cid);c.onboarding_step=5;c.status=CharacterStatus.IDLE;c.hp=45 if weak else c.max_hp;c.stamina=10 if weak else c.max_stamina;c.has_chill=False
        c.customization_completed=True;c.room_location='izba';c.narrative={'resident':True,'onboarding_completed':True,'room':'izba','road_count':3,'rest':int(time.time()),'revision':0,'position':[185,765]}
        cell=await db.scalar(select(HutRoom).where(HutRoom.hut_id==c.hut_id,HutRoom.room_code=='cellar_1'));cell.is_unlocked=True;cell.stations={'workbench':1}
        if gear:
            w=Item(id=uuid.uuid4(),owner_char_id=cid,hut_id=c.hut_id,template_code='knotted_cudgel',quantity=1,category=ItemCategory.WEAPON,rarity=ItemRarity.COMMON,durability=21,max_durability=35,equipped_slot='MAIN_HAND',genetics={'custom_name':'Старая дубина'})
            fate200.roll_incantation(w,fate201.secret(),'test203-existing',force='ash_edge');db.add(w)
        await db.commit()
    return cid,h

async def state(ss,cid):
    async with ss() as db:
        c=await db.get(Character,cid);run=(await db.execute(text('select revision,state from shron_fate201_run where character_id=:c'),{'c':cid})).mappings().first()
        rows=(await db.execute(text('select id,template_code,quantity,rarity::text,durability,max_durability,equipped_slot,genetics from items where owner_char_id=:c order by id'),{'c':cid})).mappings().all()
        ledger=(await db.execute(text('select item_id,state,payload from shron_item_custody090 where owner_char_id=:c order by item_id'),{'c':cid})).mappings().all()
        return {'hp':c.hp,'stamina':c.stamina,'raw':deepcopy(c.narrative),'run':dict(run) if run else None,'rows':[dict(i) for i in rows],'custody':[dict(i) for i in ledger]}

async def command(c,h,v,path,**args):
    body={'revision':v['revision'],'operation':str(uuid.uuid4()),**args}
    out=await call(c,h,'/v201/tale/'+path,body)
    return out,body

async def choose(c,h,v,k):
    assert all(set(x)=={'id','label'} for x in v['stage']['choices'])
    a=next(x['id'] for x in v['stage']['choices'] if x['id'].endswith(':'+k))
    return await command(c,h,v,'choice',action=a)

def sid(v):return (v.get('stage') or {}).get('id','').rsplit(':',1)[-1]

async def capture(c,h):
    v=await call(c,h,'/v201/tale');v,_=await command(c,h,v,'start')
    v,_=await choose(c,h,v,'CP01_A');v,_=await choose(c,h,v,'CP02_C')
    if sid(v)=='P03':v,_=await choose(c,h,v,'CP03_D')
    v,_=await choose(c,h,v,'CP04_C');v,_=await choose(c,h,v,'C01_A')
    v,_=await choose(c,h,v,'C02_A');v,_=await choose(c,h,v,'C03_A');v,b=await choose(c,h,v,'C04_C')
    assert v['ending']['id']=='END_BETRAYED' and v['active'] and v['canStart'];return v,b

async def age(ss,cid,seconds,*,mute=False,weak=False):
    async with ss() as db:
        c=await db.get(Character,cid);now=int(time.time())
        c.narrative={**c.narrative,'rest':now-seconds,'rest_s':0,'rest_h':0}
        if weak:c.hp=1;c.stamina=0
        if mute:
            run=fate201.condition_state(c,now);fate200.inflict(run,'mute');fate201.save_condition_state(c,run)
        await db.commit()

async def silent_escape(c,h,v):
    for k in ['C03_A','C04_G','C05_F','CN02_B','CN04_B','CN05_C','CN06_C','CN07_A','CN08_B','CN09_F']:
        # CN05_C reaches N07 directly if a deal was made; this route makes none.
        v,_=await choose(c,h,v,k)
    assert not v['active'] and v['ending']['id'] in ('END_EMPTY_FREE','END_RETURNED_LATE'),v
    return v

async def test_captive_explicit_elapsed_resume_no_reroll_and_gearless_escape(local_recovery):
    c,ss=local_recovery;cid,h=await actor(c,ss,gear=True)
    original=await state(ss,cid);v,b=await capture(c,h)
    before=await state(ss,cid);assert len(before['custody'])==1 and before['custody'][0]['state']=='held'
    assert before['raw']['rest_s']==before['raw']['rest_h']==0
    assert not v['availableItems'];assert await call(c,h,'/v201/tale/choice',b)==v
    await call(c,h,'/v030/command',{'revision':0,'action':'depart'},expect=409)
    # Model actual server time passing after a persisted held ending, not a
    # player command or direct inventory grant. Refresh must remain a read.
    await age(ss,cid,1800,mute=True,weak=True);aged=await state(ss,cid)
    for _ in range(2):
        view=await call(c,h,'/v201/tale');assert view['hp']==1 and view['stamina']==0
    assert await state(ss,cid)==aged
    new,op=await command(c,h,view,'start')
    assert sid(new)=='S03' and (new['hp'],new['stamina'])==(50,50) and new['active']
    assert new['observed']==[{'label':'Здоровье','text':'+49'},{'label':'Силы','text':'+50'}]
    after=await state(ss,cid);assert after['rows']==aged['rows'] and after['custody']==aged['custody']
    assert await call(c,h,'/v201/tale/start',op)==new and await state(ss,cid)==after
    await call(c,h,'/v201/tale/start',{**op,'operation':str(uuid.uuid4()),'revision':new['revision']},expect=409)
    # Active-stage offline time is not a second grant.
    await age(ss,cid,3600);after=await state(ss,cid)
    assert (await call(c,h,'/v201/tale'))['hp']==50 and await state(ss,cid)==after
    final=await silent_escape(c,h,new)
    restored=await state(ss,cid);assert len(restored['rows'])==1 and restored['rows'][0]['id']==original['rows'][0]['id']
    assert restored['rows'][0]['genetics']==original['rows'][0]['genetics'] and restored['rows'][0]['durability']==original['rows'][0]['durability']
    # The route may deliberately restore the one confiscated item: if left or
    # returned, all states remain authoritative and not duplicated.
    assert restored['custody'][0]['state'] in ('returned','left');assert final['sparks']==v['sparks']

async def test_empty_purse_alternative_escape_and_rebuild_from_actual_road(local_recovery):
    c,ss=local_recovery;cid,h=await actor(c,ss,weak=True)
    v,_=await capture(c,h);assert not v['availableItems'] and not v['custody']
    await age(ss,cid,1800);v=await call(c,h,'/v201/tale');v,_=await command(c,h,v,'start')
    for k in ['C03_A','C04_D','C05_E']:v,_=await choose(c,h,v,k)
    assert not v['active'] and v['ending']['id'] in ('END_EMPTY_FREE','END_COMPANION_FREE')
    assert not (await state(ss,cid))['rows']
    # Honest gearless recovery loop through actual native commands on the public
    # Opushka. Directed route selects low-risk known action; RNG not forced.
    rng=random.Random(203);trace=[]
    async def road(v,action):return await call(c,h,'/v030/command',{'revision':v['revision'],'action':action})
    # Seed only the native event RNG for reproducible catalogue encounters;
    # no outcomes manufactured, no test resources injected.
    choice={'OE_01':'c3','OE_02':'c1','OE_03':'c1','OE_04':'c2','OE_05':'c2','OE_06':'c2','OE_07':'c2','OE_08':'c1','OE_09':'c1','OE_10':'c2','OE_11':'c2','OE_12':'c2','OE_13':'c2','OE_14':'c2','OE_15':'c1','OE_16':'c1'}
    with patch.object(survival.random,'choices',rng.choices),patch.object(survival.random,'random',rng.random):
        for trip in range(24):
            stock=Counter({i['template_code']:i['quantity'] for i in (await state(ss,cid))['rows'] if i['quantity']>0})
            if stock['dry_branch'] and stock['bast']:break
            await age(ss,cid,3600);v=await call(c,h,'/v030/snapshot');v=await road(v,'rest');v=await road(v,'depart:overgrown_edge')
            for i in range(4):
                if v['edge'].get('exhausted'):break
                v=await road(v,'explore');event=v['edge']['event'];action=choice[event['id'][-5:]]
                v=await road(v,action);trace.append([event['id'],action])
                if not v.get('edge') or 'area' not in v['edge']:break
            if v.get('edge') and 'area' in v['edge']:v=await road(v,'home')
        else:raise AssertionError(('could not gather',trace))
    assert trace
    st=await state(ss,cid);mats={i['template_code']:str(i['id']) for i in st['rows'] if i['quantity']>0}
    assert set(mats)>={'dry_branch','bast'}
    book=await call(c,h,'/crafting/book');body={'version':book['inventory_version'],'base_item_id':mats['dry_branch'],'binding_item_id':mats['bast']}
    made=await call(c,h,'/crafting/craft',body);assert made['result']['outcome']=='SUCCESS'
    after=await state(ss,cid);w=next(i for i in after['rows'] if i['template_code']=='knotted_cudgel')
    assert w['durability']>0 and w['rarity'] in ('TRASH','COMMON','FINE')
    await call(c,h,'/crafting/equip',{'item_id':str(w['id']),'equip':True})
    await call(c,h,'/crafting/craft',body,expect=409)
    assert sum(i['template_code']=='knotted_cudgel' for i in (await state(ss,cid))['rows'])==1
    print('native rearm: trips',trip,'events',len(trace),'weapon',w['rarity'],w['durability'],trace)

async def test_permanent_loss_community_and_barter_paid_repair(local_recovery):
    from app.domains.hut import service as hut_service,peddler168,hearth
    from app.domains.crafting import service as craft
    from app.models.game import HutPhase
    c,ss=local_recovery;cid,h=await actor(c,ss,gear=True)
    original=(await state(ss,cid))['rows'][0]
    v,_=await capture(c,h);v,_=await command(c,h,v,'start')
    for k in ['C03_A','C04_G','C05_F','CN02_B','CN04_B','CN05_C','CN06_C','CN07_D']:v,_=await choose(c,h,v,k)
    assert v['ending']['id']=='END_PERMANENT_LOSS' and not v['active']
    lost=await state(ss,cid)
    assert lost['custody'][0]['state']=='lost' and lost['rows'][0]['id']==original['id'] and not v['availableItems']
    assert lost['rows'][0]['genetics']==original['genetics'] and lost['rows'][0]['durability']==original['durability']
    # Donor is a synthetic previously resident player with actual ordinary
    # stock of his own. Tests use an existing item stack, then native deposit.
    donor,dh=await actor(c,ss)
    async with ss() as db:
        ch=await db.get(Character,cid);other=await db.get(Character,donor)
        other.hut_id=ch.hut_id
        db.add(Item(owner_char_id=donor,hut_id=ch.hut_id,template_code='dry_branch',quantity=hearth.COST+4,
             category=ItemCategory.RESOURCE,genetics={'custom_name':'Сухой сук'}))
        house=await db.get(Hut,ch.hut_id);house.shared_storage={'dry_branch':0};await db.commit()
    snap=await call(c,h,'/hut/snapshot');rev=snap['hut']['world_flags'].get('community_rev',0)
    await call(c,h,'/hut/community',{'revision':rev,'code':'take_branch'},expect=409)
    deposit=await call(c,dh,'/hut/community',{'revision':rev,'code':'deposit_bulk','materials':['dry_branch'],'quantities':{'dry_branch':hearth.COST+4}})
    assert deposit['snapshot']['hut']['shared_storage']['dry_branch']==hearth.COST+4
    rev=deposit['snapshot']['hut']['world_flags']['community_rev']
    take=await call(c,h,'/hut/community',{'revision':rev,'code':'take_branch'})
    assert take['snapshot']['hut']['shared_storage']['dry_branch']==hearth.COST+3
    rev=take['snapshot']['hut']['world_flags']['community_rev']
    await call(c,h,'/hut/community',{'revision':rev,'code':'take_branch'},expect=409)
    assert [i['template_code'] for i in take['snapshot']['me']['inventory']]==['dry_branch']
    # Trade is unavailable without actual payment. Use native calendar/stock
    # for a controlled DAY session, never a fake currency or unbounded stock.
    day=12
    async with ss() as db:
        ch=await db.get(Character,cid);house=await db.get(Hut,ch.hut_id);house.phase=HutPhase.DAY;house.day_number=day
        house.peddler_stock=hut_service.peddler_stock_for_day(day);peddler168.initialize_day(house,day);await db.commit()
    with patch('app.api.hut.compute_msk_cycle',return_value=(HutPhase.DAY,day,'')),patch('app.domains.hut.service.compute_msk_cycle',return_value=(HutPhase.DAY,day,'')):
        snap=await call(c,h,'/hut/snapshot');offer=snap['hut']['peddler_stock']['bast']
        price=offer['price_qty'];assert price==3 and offer['price_code']=='dry_branch'
        trade={'template_code':'bast','expected_day':day,'expected_stock':offer['stock']}
        await call(c,h,'/hut/peddler/trade',trade,expect=400)
        # Acquire needed extra wood by normal native gathering. Test sim corpus
        # uses controlled random seed, not fixed loot or admin grant.
        choice={'OE_01':'c3','OE_02':'c1','OE_03':'c1','OE_04':'c2','OE_05':'c2','OE_06':'c1','OE_07':'c2','OE_08':'c1','OE_09':'c1','OE_10':'c2','OE_11':'c2','OE_12':'c2','OE_13':'c2','OE_14':'c2','OE_15':'c1','OE_16':'c1'}
        rng=random.Random(310);events=0
        async def road(view,action):return await call(c,h,'/v030/command',{'revision':view['revision'],'action':action})
        with patch.object(survival.random,'choices',rng.choices),patch.object(survival.random,'random',rng.random):
            for trip in range(24):
                snap=await call(c,h,'/hut/snapshot');stock=Counter({i['template_code']:i['quantity'] for i in snap['me']['inventory']})
                if stock['dry_branch']>=price+2 and stock['bast']>=1:break
                await age(ss,cid,3600);view=await call(c,h,'/v030/snapshot');view=await road(view,'rest');view=await road(view,'depart:overgrown_edge')
                for j in range(4):
                    if view['edge'].get('exhausted'):break
                    view=await road(view,'explore');event=view['edge']['event'];view=await road(view,choice[event['id'][-5:]]);events+=1
                    if not view.get('edge') or 'area' not in view['edge']:break
                if view.get('edge') and 'area' in view['edge']:view=await road(view,'home')
            else:raise AssertionError(('not gathered enough',stock))
        # exact quote can now be paid; old price/stock replay cannot duplicate.
        snap=await call(c,h,'/hut/snapshot');offer=snap['hut']['peddler_stock']['bast'];trade['expected_stock']=offer['stock']
        before_stock={i['template_code']:i['quantity'] for i in snap['me']['inventory']}
        after_trade=await call(c,h,'/hut/peddler/trade',trade);stock={i['template_code']:i['quantity'] for i in after_trade['snapshot']['me']['inventory']}
        assert stock['dry_branch']==before_stock['dry_branch']-3 and stock['bast']==before_stock['bast']+1
        await call(c,h,'/hut/peddler/trade',trade,expect=409)
    mats={i['template_code']:i['id'] for i in after_trade['snapshot']['me']['inventory']}
    book=await call(c,h,'/crafting/book');made=await call(c,h,'/crafting/craft',{'version':book['inventory_version'],'base_item_id':mats['dry_branch'],'binding_item_id':mats['bast']})
    new=next(i for i in made['snapshot']['me']['inventory'] if i['template_code']=='knotted_cudgel')
    assert new['id']!=str(original['id'])
    # Test fixture records post-combat wear at half durability. Repair uses
    # exact native price, restores same UUID and binding, never old lost item.
    async with ss() as db:
        w=await db.get(Item,uuid.UUID(new['id']));w.durability=w.max_durability//2
        repair=economy167.repair_quote(w,game_data_manager.current);genetics=deepcopy(w.genetics);await db.commit()
    book=await call(c,h,'/crafting/book')
    await call(c,h,'/crafting/maintain',{'item_id':str(original['id']),'version':book['inventory_version']},expect=409)
    repaired=await call(c,h,'/crafting/maintain',{'item_id':new['id'],'version':book['inventory_version']})
    exact=next(i for i in (await state(ss,cid))['rows'] if str(i['id'])==new['id'])
    assert exact['genetics']==genetics and exact['durability']==exact['max_durability']
    assert (await state(ss,cid))['custody'][0]['state']=='lost'
    print('native permanent loss -> community reserve retained -> barter -> craft -> repair:',trip,events,repair)

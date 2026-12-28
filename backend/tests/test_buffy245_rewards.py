"""Finite effects on isolated state plus native API transactions with PG."""
import asyncio,time,uuid
from types import SimpleNamespace
from copy import deepcopy
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import buffy245_rewards as b, sparks153, life153, survival, hunt087
from app.domains.combat import ridge_067
from app.models.game import Character, CharacterStatus, Item, ItemCategory, HutRoom
from tests.test_package5_integration import test_client, fresh_hut_per_test
from tests.test_mire060 import make_hero, items_by_code, game_view, command


def test_ending_claims_independent_and_no_rearm():
    char=SimpleNamespace(biography_log=[]); raw={};edge={"bag":{}}
    for _ in range(2):b.award(char,raw,edge,"buffy",17,{"долг":1})
    assert edge["bag"]["story_buffy_yarn"]["qty"]==1
    assert b.pending(raw,"knot_recipe") and b.pending(raw,"ustinya_letter")
    assert not b.after_wood(raw,edge,["iron_strip"])
    assert b.after_wood(raw,edge,["dry_branch"]) and b.pending(raw,"ustinya_release")
    assert not b.after_wood(raw,edge,["dry_branch"])
    assert edge["bag"]["story_buffy_letter"]["qty"]==1
    assert not survival.lose(edge["bag"],1) # no destruction of story items
    b.award(char,raw,edge,"b2r",20,{})
    b.award(char,raw,edge,"b2r",33,{})
    assert b.pending(raw,"net_recipe") and edge["bag"]["story_buffy_seal"]["qty"]==1
    b.award(char,raw,edge,"b3",20,{})
    assert b.consume(raw,"echo")
    b.award(char,raw,edge,"b3",20,{})
    b.award(char,raw,edge,"b3",22,{})
    assert not b.pending(raw,"echo") and "story_buffy_warmer" not in edge["bag"]


def test_rescue_exact_last_ordinary_death_and_watch_bounds():
    for encounter,key,sparks,roll,expect in [("normal","hunt:1",1,0,True),("elite","road:2",1,0,True),("boss","mire:1",1,0,False),("story","road:1",1,0,False),("normal","hunt:1",2,0,False),("normal","hunt:1",0,0,False),("normal","hunt:1",1,99,False),("normal","other:1",1,0,False)]:
        raw={sparks153.KEY:{"sparks":sparks}};b.set_pending(raw,"echo")
        _,preview=sparks153.resolve_defeat(raw,now=100,outcome_id=key,encounter=encounter,roll=roll)
        rescued=b.rescue(raw,result=preview,key=key,encounter=encounter)
        assert rescued==expect
        if rescued:
            raw,result=sparks153.resolve_defeat(raw,now=100,outcome_id=key,encounter=encounter,roll=roll,preserve_by_buffy=True)
            assert result["state"]["sparks"]==1 and not result["lost_spark"] and not b.pending(raw,"echo")
            assert not b.rescue(raw,result=preview,key=key,encounter=encounter)
    raw={};b.set_pending(raw,"watch_shield")
    assert [b.night_help(raw,17,dmg) for dmg in (1,3,7)]==[1,3,1]
    assert b.night_help(raw,18,8)==0
    b.set_pending(raw,"insomnia");assert b.insomnia(raw,3)==3 and b.insomnia(raw,25)==0
    b.set_pending(raw,"dry_mat");assert b.dry_discount(raw,"clear",4)==0 and b.dry_discount(raw,"rain",2)==2 and b.dry_discount(raw,"rain",5)==0
    b.set_pending(raw,"warmer");assert b.cold_guard(raw,3)==3 and b.cold_guard(raw,8)==0


@pytest.mark.asyncio
async def test_native_last_spark_hunt_replay_and_second_defeat(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    monkeypatch.setattr(life153,"randbelow",lambda _:0)
    cid,h=await make_hero(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,cid);raw=deepcopy(char.narrative)
        raw[sparks153.KEY]={'sparks':1};b.award(char,raw,{"bag":{}},"b3",20,{})
        char.narrative=raw;await db.commit()
    async def seed_battle(revision):
        async with sessions() as db:
            char=await db.get(Character,cid)
            state={**hunt087.current({}),"status":"active","revision":revision,"region":"ridge","enemy":"slope_wolf","gearRows":{},"selected":{},life153.MARK:True}
            state["battle"]=ridge_067.start("slope_wolf",hp=1,stamina=80,route="main",seed=0,style="balanced",supplies={},weapon_condition=0)
            char.status=CharacterStatus.EXPEDITION;char.narrative={**char.narrative,hunt087.KEY:state};await db.commit()
    async def attack(rev):return await client.post('/v087/hunt/command',headers=h,json={'revision':rev,'action':'attack'})
    await seed_battle(1); replies=await asyncio.gather(attack(1),attack(1))
    assert [r.status_code for r in replies]==[200,200],[r.text[:300] for r in replies]
    assert sum(r.json()["applied"] for r in replies)==1
    for r in replies:
        data=r.json();assert data['sparks153']['sparks']==1
        assert data['lifeOutcome153']['buffyEcho245']['message']==b.ECHO_TEXT
        assert not data['lifeOutcome153']['lost_spark']
    await seed_battle(3); r=await attack(3)
    assert r.status_code==200,r.text[:300]
    assert r.json()['sparks153']['sparks']==0 and 'buffyEcho245' not in r.json()['lifeOutcome153']
    async with sessions() as db:
        char=await db.get(Character,cid);assert char.narrative[b.KEY]['echoOutcome']=='hunt:2'
        assert len([r for r in char.biography_log if b.ECHO_TEXT in r['text']])==1


@pytest.mark.asyncio
async def test_native_recipes_and_repair_atomic(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    cid,h=await make_hero(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,cid);raw=deepcopy(char.narrative);edge={'bag':{}}
        b.award(char,raw,edge,'buffy',17,{});b.award(char,raw,edge,'b2r',33,{})
        b.set_pending(raw,'needle');char.narrative=raw
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=='cellar_1'));room.is_unlocked=True;room.stations={'workbench':1}
        for code in ('story_buffy_yarn','story_buffy_needle'):
            db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code=code,category=ItemCategory.RESOURCE,quantity=1,genetics={'protected':True,'storyReward':True}))
        cloth=Item(owner_char_id=cid,hut_id=char.hut_id,template_code='bast_lapti',category=ItemCategory.ARMOR,quantity=1,durability=1,max_durability=30);db.add(cloth);await db.flush();clothid=str(cloth.id)
        db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code='bast',category=ItemCategory.RESOURCE,quantity=10))
        await db.commit()
    async def book():
        r=await client.get('/crafting/book',headers=h);assert r.status_code==200,r.text[:300];return r.json()
    async def action(path,**body):return await client.post('/crafting/'+path,headers=h,json=body)
    for rid in ('buffy245_knot','buffy245_net'):
        q=await book();assert rid in [r['id'] for r in q['workshop125']['recipes']]
        pair=await asyncio.gather(*[action('provisions',recipe_id=rid,version=q['inventory_version']) for _ in range(2)])
        assert sorted(r.status_code for r in pair)==[200,409],[r.text[:200] for r in pair]
        q=await book();assert rid not in [r['id'] for r in q['workshop125']['recipes']]
    q=await book();pair=await asyncio.gather(*[action('maintain',item_id=clothid,buffy_needle=True,version=q['inventory_version']) for _ in range(2)])
    assert sorted(r.status_code for r in pair)==[200,409],[r.text[:200] for r in pair]
    items=await items_by_code(sessions,cid)
    assert items['story_buffy_knot']==items['story_buffy_net']==1 and items['story_buffy_yarn']==items['story_buffy_needle']==0
    async with sessions() as db:
        cloth=await db.get(Item,uuid.UUID(clothid));assert cloth.durability==cloth.max_durability==30


@pytest.mark.asyncio
async def test_native_deferred_choice_requires_location_and_consumes_real_item(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client;monkeypatch.setattr(settings,'app_env','development')
    cid,h=await make_hero(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,cid);raw=deepcopy(char.narrative);edge={'bag':{}}
        b.award(char,raw,edge,'b2r',33,{});b.mark_crafted(raw,'net');char.narrative=raw
        db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code='story_buffy_net',category=ItemCategory.RESOURCE,quantity=1,genetics={'protected':True,'storyReward':True}));await db.commit()
    # Directed already-admitted native shoreline encounter, not scripted payout.
    async with sessions() as db:
        char=await db.get(Character,cid);raw=deepcopy(char.narrative)
        raw['edge']=dict(area='overgrown_edge',phase='day',visited=['PROP_042_EVT_OE_10'],bag={},event='PROP_042_EVT_OE_10',stock=survival.stock(await survival.inventory(db,char)),sick=False,notice='',journey094=dict(hpLost=0,staminaSpent=0,spent={}))
        char.narrative=raw;char.status=CharacterStatus.EXPEDITION;await db.commit()
    before=await game_view(client,h);rev=before['revision']
    invalid=await command(client,h,rev,b.PREFIX+'ferry');assert invalid.status_code==409
    pair=await asyncio.gather(*[command(client,h,rev,b.PREFIX+'net') for _ in range(2)])
    assert [r.status_code for r in pair]==[200,200],[r.text[:300] for r in pair]
    assert pair[0].json()["revision"]==pair[1].json()["revision"]==rev+1
    result=pair[0].json()
    async with sessions() as db:
        char=await db.get(Character,cid);raw=char.narrative
        assert raw['edge']['bag']['fresh_fish']['qty']==2 and b.read(raw)['used']['net_fished']
        assert raw['edge']['decisionResult163']['text'].startswith('Сеть расправилась')
    assert (await items_by_code(sessions,cid))['story_buffy_net']==0
    assert (await command(client,h,result['revision'],'home')).status_code==200
    assert (await items_by_code(sessions,cid))['fresh_fish']==2


@pytest.mark.asyncio
async def test_native_watch_protection_personal_and_one_wave_per_slot(test_client,fresh_hut_per_test,monkeypatch):
    from app.models.game import Hut,HutPhase
    from app.domains.combat.service import resolve_siege_wave_for_hut
    from app.domains.hut import service,siege226
    client,sessions=test_client
    for flag in ('enable_siege226','enable_night230'):monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,'app_env','development')
    clock=[HutPhase.DAY,121,'12:00'];monkeypatch.setattr(service,'compute_msk_cycle',lambda:tuple(clock))
    cid,h=await make_hero(client,sessions);peer,peer_h=await make_hero(client,sessions)
    async with sessions() as db:
        c=await db.get(Character,cid);hid=c.hut_id;house=await db.get(Hut,hid);house.phase=HutPhase.DAY;house.day_number=121;house.door_hp=150;house.world_flags={}
        raw=deepcopy(c.narrative);b.award(c,raw,{'bag':{}},'buffy',16,{});b.award(c,raw,{'bag':{}},'b2r',35,{});c.narrative=raw;await db.commit()
    r=await client.post('/night/duty',headers=h,json={'duty':'HEARTH_MEDIC','day':121,'revision':0});assert r.status_code==200,r.text
    clock[0]=HutPhase.NIGHT
    async with sessions() as db:
        house=await db.get(Hut,hid,with_for_update=True);service.synchronize_hut_phase(house);await db.commit()
    async def resolve(hour):
        async with sessions() as db:return await resolve_siege_wave_for_hut(db,hid,hour,expected_day=121)
    pair=await asyncio.gather(resolve(3),resolve(3));assert sum(not r.get('skipped') for r in pair)==1
    p=(await client.get('/hut/snapshot',headers=h)).json()['hut']['night226']
    w=p['waves'][0];assert str(cid) in w.get('buffy245',{})
    assert w['doorBefore']-w['doorAfter']==w['damage'] and w['doorAfter']>=w['doorBefore']-siege226.DAMAGE_LIMIT
    p=(await client.get('/hut/snapshot',headers=peer_h)).json()['hut']['night226'];assert not p['waves'][0].get('buffy245')
    for hour in (13,21):await resolve(hour)
    clock[:]=[HutPhase.DAY,122,'12:00']
    async with sessions() as db:
        house=await db.get(Hut,hid,with_for_update=True);service.synchronize_hut_phase(house);await db.commit()
        c=await db.get(Character,cid);assert not b.pending(c.narrative,'watch_shield') and not b.pending(c.narrative,'rooster')
        assert 0<=b.read(c.narrative)['watchActive']['remaining']<=5
    morning=(await client.get('/hut/snapshot',headers=h)).json()['hut']['night226']['morning'];mine=next(r for r in morning['participants'] if r['id']==str(cid));assert mine['buffy245']
    morning2=(await client.get('/hut/snapshot',headers=peer_h)).json()['hut']['night226']['morning'];assert not next(r for r in morning2['participants'] if r['id']==str(cid)).get('buffy245')

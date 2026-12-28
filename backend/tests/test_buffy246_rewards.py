"""Directed native/small pure tests of new authored reward effects. No live data."""
from copy import deepcopy
from datetime import datetime,timezone
from types import SimpleNamespace
import asyncio,uuid
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import buffy245_rewards as old,buffy246_rewards as b,survival,expedition
from app.models.game import Character, CharacterStatus, Item, ItemCategory, HutRoom
from tests.test_package5_integration import test_client,fresh_hut_per_test
from tests.test_mire060 import make_hero,items_by_code,game_view,command


def test_earned_marineris_and_nights_cannot_repeat():
    char=SimpleNamespace(biography_log=[]);raw={};edge={'bag':{}}
    assert b.award_marineris(char,raw,edge,10)
    assert edge['bag'][b.SAFE_NET]['qty']==1
    assert old.pending(raw,'safe_net')
    assert not b.award_marineris(char,raw,edge,10) and not b.award_marineris(char,raw,edge,11)
    assert b.SWALLOW not in edge['bag']
    assert b.award_nights(char,raw,edge,'duet') and edge['bag'][b.WHISTLE]['qty']==1
    assert not b.award_nights(char,raw,edge,'mitten')
    assert not old.pending(raw,'double_mitten_recipe')
    # The ordinary fish recipe is a real prerequisite; no artificial base net.
    raw={};edge={'bag':{}}
    old.award(char,raw,edge,'b2r',33,{})
    b.award_marineris(char,raw,edge,10)
    assert old.recipe_available(raw,'safe_net') and not old.pending(raw,'safe_net') and b.SAFE_NET not in edge['bag']
    old.mark_crafted(raw,'safe_net');assert old.pending(raw,'safe_net') and not old.recipe_available(raw,'safe_net')
    raw={};edge={'bag':{}}
    b.award_marineris(char,raw,edge,11)
    assert edge['bag'][b.SWALLOW]['category']=='ARMOR'
    raw2={};b.award_nights(char,raw2,{'bag':{}},'mitten');assert old.recipe_available(raw2,'double_mitten')
    old.mark_crafted(raw2,'double_mitten');assert old.pending(raw2,'double_mitten') and not old.recipe_available(raw2,'double_mitten')


def test_one_crossing_cold_warning_saturday_bounds():
    char=SimpleNamespace(stamina=98,max_stamina=100,biography_log=[]);raw={};edge={}
    b.award_nights(char,raw,{'bag':{}},'hearth')
    fri=datetime(2026,12,25,12,tzinfo=timezone.utc);sat=datetime(2026,12,26,12,tzinfo=timezone.utc);nextsat=datetime(2027,1,2,12,tzinfo=timezone.utc)
    assert not b.shadow_offer(raw,fri);assert b.shadow_offer(raw,sat)
    before=deepcopy(raw);assert b.shadow_offer(raw,sat) and before==raw
    assert 'Силы +2' in b.shadow_visit(char,raw,sat) and char.stamina==100
    assert not b.shadow_offer(raw,sat)
    assert b.shadow_offer(raw,nextsat);char.stamina=75;b.shadow_visit(char,raw,nextsat);assert char.stamina==75
    raw={};old.set_pending(raw,'swallow');item=SimpleNamespace(template_code=b.SWALLOW,equipped_slot='NECK',category=ItemCategory.ARMOR,quantity=1,durability=50)
    assert b.ferry_discount(raw,edge,'EVT_045_R1A_RM_10','c3',0,[item])==0
    assert b.ferry_discount(raw,edge,'WRONG','c3',2,[item])==0
    assert b.ferry_discount(raw,edge,'EVT_045_R1A_RM_10','c3',1,[item])==1
    assert b.ferry_discount(raw,edge,'EVT_045_R1A_RM_10','c3',8,[item])==0
    assert b.ferry_discount(raw,{},'EVT_045_R1A_RM_10','c3',8,[item])==2
    item.equipped_slot=None;assert b.ferry_discount(raw,{},'EVT_045_R1A_RM_10','c3',8,[item])==0
    old.set_pending(raw,'warmer');old.set_pending(raw,'double_mitten')
    assert b.cold_guard(raw,7)==(5,'Грелка Борислава') and old.pending(raw,'double_mitten')
    assert b.cold_guard(raw,2)==(2,'Двойная рукавица') and b.cold_guard(raw,7)==(0,None)
    old.set_pending(raw,'rooster');old.set_pending(raw,'whistle')
    assert b.warning(raw,9)[0]==3 and old.pending(raw,'whistle')
    assert b.warning(raw,1)[0]==1 and b.warning(raw,9)==(0,None)


async def resident(client,sessions):
    cid,h=await make_hero(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,cid);room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=='cellar_1'));room.is_unlocked=True;room.stations={'workbench':1};await db.commit()
    return cid,h


@pytest.mark.asyncio
async def test_native_safe_net_mitten_crafts_and_trapped_animal(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client;monkeypatch.setattr(settings,'app_env','development')
    cid,h=await resident(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,cid);raw=deepcopy(char.narrative)
        old.award(char,raw,{'bag':{}},'b2r',33,{});old.mark_crafted(raw,'net')
        b.award_marineris(char,raw,{'bag':{},'stock':{'story_buffy_net':1}},10)
        b.award_nights(char,raw,{'bag':{}},'mitten');char.narrative=raw
        for code,n in [('story_buffy_net',1),('rags',2)]:db.add(Item(owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code=code,quantity=n))
        await db.commit()
    async def book():
        r=await client.get('/crafting/book',headers=h);assert r.status_code==200,r.text[:300];return r.json()
    for code in ('buffy246_safe_net','buffy246_double_mitten'):
        version=(await book())['inventory_version'];body={'recipe_id':code,'version':version}
        rs=await asyncio.gather(*[client.post('/crafting/provisions',headers=h,json=body) for _ in range(2)])
        assert sorted(r.status_code for r in rs)==[200,409],[r.text[:300] for r in rs]
    goods=await items_by_code(sessions,cid)
    assert goods[b.SAFE_NET]==goods[b.MITTEN]==1 and goods['story_buffy_net']==0 and goods['rags']==0
    async with sessions() as db:
        char=await db.get(Character,cid);raw=deepcopy(char.narrative);assert old.pending(raw,'double_mitten') and old.pending(raw,'safe_net')
        weapon=Item(owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.WEAPON,template_code='knotted_cudgel',quantity=1,durability=20,max_durability=20,equipped_slot='MAIN_HAND');db.add(weapon);await db.flush();wid=weapon.id
        raw['edge']=dict(area='overgrown_edge',phase='day',visited=['PROP_042_EVT_OE_09'],bag={},event='PROP_042_EVT_OE_09',stock=survival.stock(await survival.inventory(db,char)),sick=False,notice='',journey094=dict(hpLost=0,staminaSpent=0,spent={}))
        char.narrative=raw;char.status=CharacterStatus.EXPEDITION;await db.commit()
    before=await game_view(client,h);rev=before['revision'];event=before['edge']['event'];aid=old.PREFIX+'safe_net'
    assert 'бьётся зверёк' in event['description'] and aid in {x['id'] for x in event['choices']}
    pair=await asyncio.gather(*[command(client,h,rev,aid) for _ in range(2)])
    assert [r.status_code for r in pair]==[200,200],[r.text[:300] for r in pair]
    assert pair[0].json()['revision']==pair[1].json()['revision']==rev+1
    async with sessions() as db:
        char=await db.get(Character,cid);weapon=await db.get(Item,wid)
        assert weapon.durability==20 and not old.pending(char.narrative,'safe_net')
        assert 'Ничего рубить не пришлось' in char.narrative['edge']['decisionResult163']['text']
    goods=await items_by_code(sessions,cid);assert goods[b.SAFE_NET]==0


@pytest.mark.asyncio
async def test_native_swallow_owned_and_neck_projected(test_client,fresh_hut_per_test,monkeypatch):
    from app.domains.combat.service import grant_item_to_character
    client,sessions=test_client;monkeypatch.setattr(settings,'app_env','development')
    cid,h=await resident(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,cid);raw=deepcopy(char.narrative);edge={'bag':{}}
        b.award_marineris(char,raw,edge,11);char.narrative=raw
        for code,row in edge['bag'].items():await grant_item_to_character(db,cid,char.hut_id,code,row['category'],row['qty'],row['name'])
        await db.flush();item=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code==b.SWALLOW));ident=str(item.id);await db.commit()
    response=await client.post('/crafting/equip',headers=h,json={'item_id':ident,'equip':True});assert response.status_code==200,response.text[:300]
    item=next(i for i in response.json()['snapshot']['me']['inventory'] if i['id']==ident)
    assert item['equipped_slot']=='NECK' and item['equip_slot']=='NECK' and item['category']=='ARMOR' and item['salvage_policy']=='protected'
    async with sessions() as db:
        char=await db.get(Character,cid);raw=deepcopy(char.narrative);items=await survival.inventory(db,char);char.stamina=60
        edge=dict(area='overgrown_edge',phase='day',region=next(i for i,r in enumerate(expedition.regions) if r['id']=='REG_045_BLACKWOODS'),encounter='EVT_045_R1A_BW_10',stock={},bag={},visited=['EVT_045_R1A_BW_10'],solved=0,limit=5,wounds=0,mode=0,camps=0,curse=0,bleed=False,sick=False,supplies=[],gear=[],notice='')
        await expedition.resolve(db,char,raw,edge,items,'c3')
        assert char.stamina==58 and edge['buffy246SwallowUsed'] and 'Ласточка помогла' in edge['notice']
        edge['encounter']='EVT_045_R1A_BW_10'
        await expedition.resolve(db,char,raw,edge,items,'c3');assert char.stamina==54  # no second discount
        await db.rollback()


@pytest.mark.asyncio
async def test_guest_lodging_and_net_replacement_never_trap_recipe(monkeypatch):
    from app.domains.world import xp203
    day=[100];monkeypatch.setattr(xp203,'game_day',lambda *_:day[0])
    char=SimpleNamespace(stamina=97,max_stamina=100,biography_log=[]);raw={};edge={'bag':{}}
    old.award(char,raw,edge,'b2r',34,{});b.award_marineris(char,raw,edge,12)
    event='EVT_045_R1A_RM_10';action=old.PREFIX+'dunya_lodging'
    assert action in {k for k,_ in b.options(raw,edge,event,[],day=100)}
    text=await b.choose(None,char,raw,edge,event,[],action)
    assert char.stamina==100 and 'Силы +3' in text and 'Своя шапка' in text
    assert action not in {k for k,_ in b.options(raw,edge,event,[],day=106)}
    day[0]=107;char.stamina=80;assert await b.choose(None,char,raw,edge,event,[],action);assert char.stamina==85
    # The player earned the upgrade while owning their base net, but later
    # elected normal fishing; a finite original recipe must not softlock E10.
    raw={};edge={'bag':{},'stock':{'story_buffy_net':1}}
    old.award(char,raw,edge,'b2r',33,{});old.mark_crafted(raw,'net');b.award_marineris(char,raw,edge,10)
    state=old.read(raw);state['used']['net_fished']=True;raw[old.KEY]=state;edge['stock']['story_buffy_net']=0
    replace=old.PREFIX+'safe_net_replacement';assert replace in {k for k,_ in b.options(raw,edge,event,[])}
    await b.choose(None,char,raw,edge,event,[],replace)
    assert edge['bag'][b.SAFE_NET]['qty']==1 and not old.recipe_available(raw,'safe_net')
    assert replace not in {k for k,_ in b.options(raw,edge,event,[])}

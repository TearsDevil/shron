"""Pinned retained-card contract and real signed API/PG directed rehearsal."""
import asyncio
from copy import deepcopy
import json
import pytest
from app.domains.combat import cards389 as e,cards439 as h,cards483 as c,release560
from app.core.config import settings
from app.domains.world import expedition
from app.models.game import Character, Item, ItemCategory
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view,command,ok

def fixture(seed=1,retained=True,**kw):
    return c.start_fixture(seed=seed,hand_rules=h.HAND702 if retained else None,**kw)

@pytest.mark.parametrize("played",range(4))
def test_refill_retains_exactly_and_one_intent(played):
    # Build distinct low-cost ordinary card instances; no forced
    # production deals, this deliberately verifies precise zone arithmetic.
    s=e.start((1,0,0),227,card_codes=['jab']*12,enemy_kind='ordinary',
        enemy_hp=100,enemy_rules=['Test',1,2,[['strike','brace','heavy']],{'strike':'s','brace':'b','heavy':'h'}],
        max_hp=100,power=4,six={'rule':c.VERSION,h.HAND_KEY:h.HAND702,'roles':['skill']*12,'refs':[None]*12,'retain':False,'build':'balanced'})
    initial=s['hand'][:]
    for k in initial[:played]: h.play(s,k);e.validate(s)
    expected=s['hand'][:]; draw=s['draw'][:]; spent=s['played']; prev_turn=s['turn'];prev_hp=s['hp']; incoming=e.incoming(s); projected=e.projection(s)
    assert len(expected)==5-played and projected['handLimit']==5 and not projected['canRedraw']
    assert projected['drawCount']==len(draw) and projected['discardCount']==played
    with pytest.raises(e.RuleError): h.redraw(s,expected[0])
    h.end(s);e.validate(s)
    assert s['turn']==prev_turn+1
    assert s['hand']==expected+(list(reversed(draw[-played:])) if played else [])
    assert s['played']==spent and prev_hp-s['hp']==incoming
    assert s['six439']['slots']==3 and len(s['draw'])==len(draw)-played

def test_old_and_new_reconnect_and_exhaustion():
    old=fixture(19,False);new=fixture(19)
    assert len(old['hand'])==6 and len(new['hand'])==5
    initial=new['hand'][:]
    reloaded=json.loads(json.dumps(new))
    assert e.projection(reloaded)==e.projection(new)
    h.end(new);h.end(reloaded);assert reloaded==new and new['hand']==initial
    oldhan=old['hand'][:];h.end(old);assert set(old['hand']).isdisjoint(oldhan)
    # One band can be spent only once and is permanently outside draw/discard.
    s=e.start((1,0,0),44,card_codes=['band','jab'],max_hp=100,power=4,
      enemy_kind='ordinary',enemy_hp=100,enemy_rules=['Test',1,2,[['strike','brace','heavy']],{'strike':'s','brace':'b','heavy':'h'}],
      six={'rule':c.VERSION,h.HAND_KEY:h.HAND702,'roles':['supply','skill'],'refs':[None,None],'retain':False,'build':'balanced'})
    s['hp']=70;h.play(s,0);assert s['used']==[0];h.play(s,1)
    h.end(s);e.validate(s);assert s['hand']==[1] and s['used']==[0]
    assert not e.legal(s,0)
    h.end(s);assert s['hand']==[1] and s['used']==[0]

@pytest.mark.asyncio
async def test_authenticated_ambient_admission_reconnect_drain(test_client,fresh_hut_per_test,monkeypatch):
    client,dbs=test_client
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'enable_card560_ambient',True)
    monkeypatch.setattr(settings,'enable_card663_release',True)
    monkeypatch.setattr(settings,'enable_card702_retained',True)
    monkeypatch.setattr(settings,'enable_wisdom266',True)
    # Preserve native binding scope policy; only the isolated PG test permits
    # the production-gated native adapter. No real database or user involved.
    monkeypatch.setattr(release560,'scope',lambda db:True)
    cid,auth=await make_hero(client,dbs,hp=100)
    async with dbs() as db:
        hero=await db.get(Character,cid);hero.hp=hero.max_hp;await db.commit()
    view=await game_view(client,auth)
    view=await ok(client,auth,view,'depart:road:0:0')
    base=expedition.random.choice
    def pick(rows):
        if rows and isinstance(rows[0],dict) and 'id' in rows[0]:
            return next((row for row in rows if row['id'].startswith(('EVT_045_BW_','EVT_045_R1A_BW_'))),base(rows))
        return base(rows)
    monkeypatch.setattr(expedition.random,'choice',pick)
    monkeypatch.setattr(expedition.random,'random',lambda:0.0)
    view=await ok(client,auth,view,'path:0')
    edge=view['edge']; card=edge['card431']
    assert card['rulesVersion']==h.HAND702 and len(card['hand'])==5
    assert card['health']==card['maxHealth']
    wisdom=(await client.get('/v030/wisdom266',headers=auth)).json()
    assert any(x['id']=='card_road702' for x in wisdom['rules']) if isinstance(wisdom['rules'],list) else 'card_road702' in wisdom['rules']
    for disposition in ('skipped','read'):
        answer=await client.post('/v030/wisdom266',headers=auth,json={'id':'card_road702','disposition':disposition})
        assert answer.status_code==200,answer.text
    assert any(x['id']=='card_road702' and x['status']=='read' for x in (await client.get('/v030/wisdom266',headers=auth)).json()['history'])
    original=deepcopy(card)
    # Existing save drains even after the new admission is turned off.
    monkeypatch.setattr(settings,'enable_card702_retained',False)
    view2=await game_view(client,auth);assert view2['edge']['card431']==original
    attack=next((x for x in card['hand'] if x['enabled'] and x.get('sourceRole')!='supply'),None)
    assert attack
    action='card431:play:'+attack['id']; rev=view['revision']
    results=await asyncio.gather(*(command(client,auth,rev,action) for _ in range(2)))
    assert any(r.status_code==200 for r in results) and all(r.status_code in (200,409) for r in results)
    assert all(r.json()['revision']==rev+1 for r in results if r.status_code==200)
    after=await game_view(client,auth); new=after['edge']['card431']
    assert after['revision']==rev+1 and new['slotsRemaining']==2 and len(new['hand'])==4
    remaining=[x['id'] for x in new['hand']]
    after=await ok(client,auth,after,'card431:end')
    new=after['edge']['card431'];assert len(new['hand'])==5 and [x['id'] for x in new['hand']][:4]==remaining
    assert new['slotsRemaining']==3
    assert (await game_view(client,auth))['edge']['card431']==new
    await ok(client,auth,after,'card431:retreat')

@pytest.mark.asyncio
@pytest.mark.parametrize('stamina_after,supply',[(0,False),(6,False),(15,True)])
async def test_native_preparation_and_finite_uuid(test_client,fresh_hut_per_test,monkeypatch,stamina_after,supply):
    from app.domains.combat import road431
    from sqlalchemy import select
    client,dbs=test_client
    for key,val in (('app_env','development'),('enable_card560_ambient',True),('enable_card663_release',True),('enable_card702_retained',True)):
        monkeypatch.setattr(settings,key,val)
    monkeypatch.setattr(release560,'scope',lambda db:True)
    # Fixed deterministic seed only in synthetic tests so real wrap appears.
    monkeypatch.setattr(road431.secrets,'randbits',lambda n:10)
    cid,auth=await make_hero(client,dbs,hp=41)
    wrap_id=broken_id=None
    async with dbs() as db:
        hero=await db.get(Character,cid)
        if supply:
            item=Item(owner_char_id=cid,hut_id=hero.hut_id,category=ItemCategory.CONSUMABLE,template_code='field_wrap',quantity=1,genetics={'stats':{'heal':9}})
            db.add(item);await db.flush();wrap_id=item.id
        if stamina_after==6:
            broken=Item(owner_char_id=cid,hut_id=hero.hut_id,category=ItemCategory.WEAPON,template_code='knotted_cudgel',quantity=1,equipped_slot='MAIN_HAND',max_durability=10,durability=0,genetics={'stats':{'attack':2}})
            db.add(broken);await db.flush();broken_id=broken.id
        await db.commit()
    view=await game_view(client,auth)
    view=await ok(client,auth,view,'depart:road:0:0')
    async with dbs() as db:
        hero=await db.get(Character,cid)
        # Set preparation before the actual path cost; do not alter active
        # combat state/revision or award supplies to a real player.
        hero.stamina=expedition.step_cost(hero.narrative['edge'],hero)+stamina_after
        await db.commit()
    view=await game_view(client,auth)
    base=expedition.random.choice
    monkeypatch.setattr(expedition.random,'choice',lambda rows:next((r for r in rows if isinstance(r,dict) and str(r.get('id','')).startswith(('EVT_045_BW_','EVT_045_R1A_BW_'))),base(rows)))
    monkeypatch.setattr(expedition.random,'random',lambda:0.0)
    view=await ok(client,auth,view,'path:0')
    card=view['edge']['card431']
    assert card['stamina']==stamina_after and card['handLimit']==5 and card['canEnd'] and card['canRetreat']
    if supply:
        chosen=next(x for x in card['hand'] if x['sourceRole']=='supply')
        assert chosen['enabled']
        action='card431:play:'+chosen['id'];rev=view['revision']
        rs=await asyncio.gather(command(client,auth,rev,action),command(client,auth,rev,action))
        assert any(x.status_code==200 for x in rs) and all(x.status_code in (200,409) for x in rs)
        view=await game_view(client,auth);new=view['edge']['card431']
        assert view['revision']==rev+1 and new['health']==card['health']+9 and new['spentCount']==1 and new['slotsRemaining']==2
        async with dbs() as db:
            hero=await db.get(Character,cid)
            assert await db.get(Item,wrap_id) is None
            receipt=hero.narrative['card456Receipt']
            assert receipt['sourceUUID']==str(wrap_id) and receipt['debits']['wraps']==1
        assert (await command(client,auth,view['revision'],action)).status_code==409
        assert (await game_view(client,auth))['edge']['card431']==new
    else:
        if not stamina_after:
            assert all(not x['enabled'] or x['staminaCost']==0 for x in card['hand'])
        oldhand=[x['id'] for x in card['hand']]
        view=await ok(client,auth,view,'card431:end')
        assert [x['id'] for x in view['edge']['card431']['hand']]==oldhand
        if broken_id:
            async with dbs() as db:
                row=await db.get(Item,broken_id);assert row and row.durability==0 and row.equipped_slot=='MAIN_HAND'
    await ok(client,auth,view,'card431:retreat')

@pytest.mark.asyncio
async def test_native_old_pin_keeps_old_deal_when_new_flag_on(test_client,fresh_hut_per_test,monkeypatch):
    from app.domains.combat import road431
    client,dbs=test_client
    for key,val in (('app_env','development'),('enable_card560_ambient',True),('enable_card663_release',True),('enable_card702_retained',False)):
        monkeypatch.setattr(settings,key,val)
    monkeypatch.setattr(release560,'scope',lambda db:True)
    monkeypatch.setattr(road431.secrets,'randbits',lambda n:10)
    cid,auth=await make_hero(client,dbs,hp=85)
    view=await game_view(client,auth)
    view=await ok(client,auth,view,'depart:road:0:0')
    base=expedition.random.choice
    monkeypatch.setattr(expedition.random,'choice',lambda rows:next((r for r in rows if isinstance(r,dict) and str(r.get('id','')).startswith(('EVT_045_BW_','EVT_045_R1A_BW_'))),base(rows)))
    monkeypatch.setattr(expedition.random,'random',lambda:0.0)
    view=await ok(client,auth,view,'path:0')
    card=view['edge']['card431']
    assert card['trainingRules']=='6x3' and card['handLimit']==6 and len(card['hand'])==6
    monkeypatch.setattr(settings,'enable_card702_retained',True)
    assert (await game_view(client,auth))['edge']['card431']==card
    new=await ok(client,auth,view,'card431:end')
    next_card=new['edge']['card431']
    assert next_card['trainingRules']=='6x3' and next_card['handLimit']==6
    assert not set(x['id'] for x in next_card['hand'])&set(x['id'] for x in card['hand'])
    await ok(client,auth,new,'card431:retreat')

@pytest.mark.asyncio
@pytest.mark.parametrize("route,retained",[(0,True),(1,True),(4,True),(7,True),(0,False),(1,False),(4,False),(7,False)])
async def test_all_four_native_region_admissions(test_client,fresh_hut_per_test,monkeypatch,route,retained):
    from app.domains.combat import road431
    from app.models.game import ItemRarity
    from app.core.game_data import game_data_manager
    client,dbs=test_client
    for key,val in (('app_env','development'),('enable_card560_ambient',True),('enable_card663_release',True),('enable_card702_retained',retained)):
        monkeypatch.setattr(settings,key,val)
    monkeypatch.setattr(release560,'scope',lambda db:True)
    monkeypatch.setattr(road431.secrets,'randbits',lambda n:10)
    cid,auth=await make_hero(client,dbs,hp=85,roads=4)
    async with dbs() as db:
        hero=await db.get(Character,cid)
        for code,category,slot in (('hunter_spear',ItemCategory.WEAPON,'MAIN_HAND'),('hide_coat',ItemCategory.ARMOR,'BODY')):
            recipe=game_data_manager.current.recipes_riddles.recipes[code]
            db.add(Item(owner_char_id=cid,hut_id=hero.hut_id,category=category,template_code=code,quantity=1,
                        equipped_slot=slot,rarity=ItemRarity.COMMON,quality_score=36,max_durability=30,durability=30,
                        genetics={'stats':dict(recipe.base_stats)}))
        await db.commit()
    view=await game_view(client,auth)
    view=await ok(client,auth,view,f'depart:road:{route}:0')
    region=expedition.regions[route]['id'];prefix=release560.SPECS[region][2]
    base=expedition.random.choice
    monkeypatch.setattr(expedition.random,'choice',lambda rows:next((r for r in rows if isinstance(r,dict) and str(r.get('id','')).startswith((f'EVT_045_{prefix}_',f'EVT_045_R1A_{prefix}_'))),base(rows)))
    monkeypatch.setattr(expedition.random,'random',lambda:0.0)
    view=await ok(client,auth,view,f'path:{route}')
    card=view['edge']['card431'];size=5 if retained else 6
    assert card['enemyKind']==release560.REGIONS[region][0] and card['enemyMaxHealth']==release560.REGIONS[region][1]
    assert card['handLimit']==size and len(card['hand'])==size
    monkeypatch.setattr(settings,'enable_card702_retained',not retained)
    assert (await game_view(client,auth))['edge']['card431']==card
    oldhand=[x['id'] for x in card['hand']]
    view=await ok(client,auth,view,'card431:end')
    new=view['edge']['card431'];assert new['handLimit']==size
    if retained:assert [x['id'] for x in new['hand']]==oldhand
    else:assert not set(x['id'] for x in new['hand'])&set(oldhand)
    await ok(client,auth,view,'card431:retreat')

@pytest.mark.asyncio
async def test_classic_saved_ambush_not_migrated(test_client,fresh_hut_per_test,monkeypatch):
    client,dbs=test_client
    for key,val in (('app_env','development'),('enable_card560_ambient',False),('enable_card663_release',False),('enable_card702_retained',False)):
        monkeypatch.setattr(settings,key,val)
    monkeypatch.setattr(release560,'scope',lambda db:True)
    cid,auth=await make_hero(client,dbs,hp=85)
    view=await game_view(client,auth);view=await ok(client,auth,view,'depart:road:0:0')
    base=expedition.random.choice
    monkeypatch.setattr(expedition.random,'choice',lambda rows:next((r for r in rows if isinstance(r,dict) and str(r.get('id','')).startswith(('EVT_045_BW_','EVT_045_R1A_BW_'))),base(rows)))
    monkeypatch.setattr(expedition.random,'random',lambda:0.0)
    view=await ok(client,auth,view,'path:0')
    assert not view['edge'].get('card431')
    async with dbs() as db:
        saved=deepcopy((await db.get(Character,cid)).narrative)
        assert saved['edge']['foe']==10
    for key in ('enable_card560_ambient','enable_card663_release','enable_card702_retained'):
        monkeypatch.setattr(settings,key,True)
    after=await game_view(client,auth);assert not after['edge'].get('card431')
    async with dbs() as db:
        assert (await db.get(Character,cid)).narrative['edge']['foe']==10
    await ok(client,auth,after,'retreat')

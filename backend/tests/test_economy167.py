"""Measured economy changes, real locked mutations on a disposable database."""
import asyncio
from collections import Counter
from types import SimpleNamespace
import uuid
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import economy167, equipment160, mastery, workshop125
from app.domains.world import survival
from app.models.game import Character, Hut, HutPhase, HutRoom, Item, ItemCategory, ItemRarity
from .test_package5_integration import test_client


def sample(code,category,remaining,capacity=100,rarity=ItemRarity.COMMON,genes=None):
    return SimpleNamespace(template_code=code,category=category,quantity=1,equipped_slot=None,
                           durability=remaining,max_durability=capacity,rarity=rarity,genetics=genes or {})


@pytest.mark.asyncio
async def test_repair_quote_is_monotone_and_bounded_for_all_gear():
    cfg=await game_data_manager.reload('economy167')
    for code,recipe in cfg.recipes_riddles.recipes.items():
        if not recipe.repair_cost: continue
        item=sample(code,ItemCategory(recipe.category),100)
        charges=[]
        for remaining in range(100,-1,-1):
            item.durability=remaining;q=economy167.repair_quote(item,cfg)
            assert set(q)<=set(recipe.repair_cost) and all(0<n<=recipe.repair_cost[k] for k,n in q.items())
            charges.append(sum(q.values()))
        assert charges==sorted(charges) and charges[0]==0 and charges[1]==1 and charges[-1]==sum(recipe.repair_cost.values())
    boots=sample('bast_lapti',ItemCategory.ARMOR,80)
    assert economy167.repair_quote(boots,cfg)=={'bast':1}
    boots.durability=0
    assert economy167.repair_quote(boots,cfg)=={'bast':1,'rags':1}
    # New pricing never erases variant full-repair premium or quality.
    for entry in cfg.equipment160.items:
        r=cfg.recipes_riddles.recipes[entry.base]
        meta=equipment160._metadata(entry,r)
        it=sample(entry.base,ItemCategory(r.category),0,entry.durability,genes={equipment160.KEY:entry.id,equipment160.META:meta})
        assert economy167.repair_quote(it,cfg)==equipment160.repair_cost(it,r)


@pytest.mark.asyncio
async def test_early_rags_marginal_and_no_material_creation_loop():
    cfg=await game_data_manager.reload('economy167')
    event=next(e for e in survival.rules['events'] if e['id']=='PROP_042_EVT_OE_04')
    choice=next(c for c in event['choices'] if c['id']=='c1')
    assert event['location']=='overgrown_edge' and not event['spawn_conditions']['required_flags']
    assert choice['possible_outcomes'][0]['chance']==.60
    assert choice['possible_outcomes'][0]['loot_gain']==['hazel_rod','dry_branch','rags']
    for code,recipe,slots in mastery.patterns(cfg):
        paid=[k for k in slots if k]; item=sample(code,ItemCategory(recipe.category),50,genes={'materials':paid})
        part=workshop125.recovered_component(item,cfg)
        if part: assert part['code'] in paid and 1<=part['quantity']<len(paid)
        assert mastery.salvage_limit(len(paid),.6)<len(paid) if paid else True
    for row in (workshop125.RECIPES|workshop125.PRACTICE_RECIPES).values():
        assert sum(row['cost'].values()) > row.get('qty',1)
        assert cfg.recipes_riddles.recipes[row['out']].category==ItemCategory.CONSUMABLE
    for offer in cfg.monsters_bosses.peddler_day_pool:
        assert offer.price_qty>1
        if offer.template_code.startswith('riddle_'): assert cfg.get_riddle(offer.template_code)


@pytest.mark.asyncio
async def test_http_repair_quote_value_guard_and_atomic_salvage(test_client,monkeypatch):
    c,ss=test_client; monkeypatch.setattr(settings,'app_env','development')
    auth=(await c.post('/auth/telegram',json={'dev_tg_id':uuid.uuid4().int%2**51})).json();h={'Authorization':'Bearer '+auth['access_token']};cid=uuid.UUID(auth['snapshot']['me']['id'])
    async with ss() as db:
        char=await db.get(Character,cid);char.onboarding_step=5
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=='cellar_1'));room.is_unlocked=True
        for code in ('bast','rags','dry_branch'):
            db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code=code,category=ItemCategory.RESOURCE,quantity=8))
        items={}
        for label,code,cat,rarity,genes in [('boots','bast_lapti',ItemCategory.ARMOR,ItemRarity.FINE,{'materials':['bast','bast','rawhide_strap']}),('unique','knotted_cudgel',ItemCategory.WEAPON,ItemRarity.COMMON,{'materials':['dry_branch','bast'],'unique':True}),('ordinary','knotted_cudgel',ItemCategory.WEAPON,ItemRarity.COMMON,{'materials':['dry_branch','bast']})]:
            it=Item(owner_char_id=cid,hut_id=char.hut_id,template_code=code,category=cat,quantity=1,durability=80,max_durability=100,quality_score=74,rarity=rarity,genetics=genes);db.add(it);items[label]=it
        await db.flush();ids={k:str(v.id) for k,v in items.items()};await db.commit()
    async def book(): return (await c.get('/crafting/book',headers=h)).json()
    async def snap(): return (await c.get('/hut/snapshot',headers=h)).json()['me']['inventory']
    async def post(path,**kw):return await c.post('/crafting/'+path,headers=h,json=kw)
    old=await snap();row=next(i for i in old if i['id']==ids['boots']);assert row['repair_cost']=={'bast':1} and row['salvage_policy']=='valuable'
    def count(inventory,code):return sum(i['quantity'] for i in inventory if i['template_code']==code and i['category']=='RESOURCE')
    ver=(await book())['inventory_version'];res=await asyncio.gather(*[post('maintain',item_id=ids['boots'],version=ver) for _ in range(2)])
    assert sorted(r.status_code for r in res)==[200,409], [r.text for r in res]
    new=await snap();fixed=next(i for i in new if i['id']==ids['boots']);assert fixed['durability']==100 and fixed['quality_score']==row['quality_score'] and fixed['rarity']==row['rarity'] and fixed['genetics']==row['genetics'];assert count(new,'bast')==count(old,'bast')-1 and count(new,'rags')==count(old,'rags')
    ver=(await book())['inventory_version']
    for component in (False,True):
        assert (await post('salvage',item_id=ids['boots'],version=ver,component=component)).status_code==409
        assert (await post('salvage',item_id=ids['unique'],version=ver,component=component,confirm_valuable=True)).status_code==409
    assert await snap()==new
    res=await asyncio.gather(*[post('salvage',item_id=ids['boots'],version=ver,component=True,confirm_valuable=True) for _ in range(2)])
    assert sorted(r.status_code for r in res)==[200,409]
    assert count(await snap(),'rawhide_strap')==count(new,'rawhide_strap')+1
    assert (await post('salvage',item_id=ids['ordinary'])).status_code==200
    assert (await post('salvage',item_id=ids['ordinary'])).status_code==404


@pytest.mark.asyncio
async def test_peddler_quote_split_payments_and_riddle(test_client,monkeypatch):
    from app.domains.hut.service import peddler_stock_for_day
    c,ss=test_client; monkeypatch.setattr(settings,'app_env','development')
    auth=(await c.post('/auth/telegram',json={'dev_tg_id':uuid.uuid4().int%2**51})).json();h={'Authorization':'Bearer '+auth['access_token']};cid=uuid.UUID(auth['snapshot']['me']['id'])
    monkeypatch.setattr('app.api.hut.compute_msk_cycle',lambda:(HutPhase.DAY,42,''))
    monkeypatch.setattr('app.domains.hut.service.compute_msk_cycle',lambda:(HutPhase.DAY,42,''))
    async with ss() as db:
        char=await db.get(Character,cid);char.onboarding_step=5;hut=await db.get(Hut,char.hut_id);hut.phase=HutPhase.DAY;hut.day_number=42;hut.peddler_stock=peddler_stock_for_day()
        for code,qty,genes in [('dry_branch',2,{}),('dry_branch',4,{}),('dry_branch',99,{'unique':True}),('rusty_nails',8,{})]:
            db.add(Item(owner_char_id=cid,hut_id=hut.id,template_code=code,category=ItemCategory.RESOURCE,quantity=qty,genetics=genes))
        await db.commit()
    async def trade(code,stock,day=42):return await c.post('/hut/peddler/trade',headers=h,json={'template_code':code,'expected_stock':stock,'expected_day':day})
    res=await asyncio.gather(*[trade('rusty_nails',6) for _ in range(2)])
    assert sorted(r.status_code for r in res)==[200,409],[r.text for r in res]
    data=next(r.json() for r in res if r.status_code==200)['snapshot'];assert data['hut']['peddler_stock']['rusty_nails']['stock']==5
    old=data['me']['inventory'];assert sum(i['quantity'] for i in old if i['template_code']=='dry_branch' and i['genetics'].get('unique'))==99
    assert sum(i['quantity'] for i in old if i['template_code']=='dry_branch' and not i['genetics'].get('unique'))==2
    assert (await trade('rusty_nails',5,41)).status_code==409
    res=await trade('riddle_iron_cleaver',2);assert res.status_code==200,res.text
    stock=res.json()['snapshot'];assert stock['hut']['peddler_stock']['riddle_iron_cleaver']['stock']==1
    assert (await trade('riddle_iron_cleaver',1)).status_code==409
    book=(await c.get('/crafting/book',headers=h)).json();r=next(x for x in book['riddles'] if x['riddle_code']=='riddle_iron_cleaver');assert r['recipe_code']=='iron_cleaver' and r['tier']==3 and not r['is_solved']
    assert (await c.get('/hut/snapshot',headers=h)).json()['me']['inventory']==stock['me']['inventory']

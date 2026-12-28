"""Directed native requests: protect actual stock, finite order benefits."""
import asyncio
from copy import deepcopy
from types import SimpleNamespace
import uuid
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.hut import orders252
from app.domains.world import adventure164 as adv, survival
from app.models.game import Character, Item, ItemCategory, ItemRarity
from .test_orders252 import seed,get,send
from .test_mire060 import game_view,ok,command
from .test_package5_integration import test_client,fresh_hut_per_test
pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")

async def rows_for(dbs,cid,code):
    async with dbs() as db:
        return (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.template_code==code))).all()

def attrs(r):
    return r.rarity,r.quality_score,r.durability,r.max_durability,r.genetics

@pytest.mark.asyncio
@pytest.mark.parametrize("route",["cancel","unused","legacy"])
async def test_exact_escrow_and_retry(test_client,monkeypatch,route):
    monkeypatch.setattr(settings,"app_env","development")
    c,dbs=test_client;cid,h=await seed(c,dbs)
    async with dbs() as db:
        ch=await db.get(Character,cid)
        for r in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.template_code=="rags"))).all():
            if orders252.usable(r):await db.delete(r)
        db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.RESOURCE,
             template_code="rags",quantity=1,rarity=ItemRarity.TRASH,quality_score=17,
             durability=32,max_durability=56,genetics={}))
        await db.commit()
    before=await rows_for(dbs,cid,"rags")
    original=next(r for r in before if orders252.usable(r))
    special={r.id:(r.quantity,attrs(r)) for r in before if not orders252.usable(r)}
    req=str(uuid.uuid4())
    a,b=await asyncio.gather(send(c,h,0,"spare_wrap",req), send(c,h,0,"spare_wrap",req))
    assert a.status_code==b.status_code==200,(a.text,b.text)
    assert "escrow" not in (await get(c,h))["active"]
    assert not any(orders252.usable(r) for r in await rows_for(dbs,cid,"rags"))
    if route=="legacy":
        async with dbs() as db:
            ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
            del raw[orders252.KEY]["active"]["escrow"];ch.narrative=raw;await db.commit()
    if route=="unused":
        view=await ok(c,h,await game_view(c,h),"depart:road:0:0")
        after=await ok(c,h,view,"home")
        assert (await command(c,h,view["revision"],"home")).status_code==200
    else:
        req2=str(uuid.uuid4())
        a,b=await asyncio.gather(send(c,h,1,req=req2,action="cancel"),send(c,h,1,req=req2,action="cancel"))
        assert a.status_code==b.status_code==200,(a.text,b.text)
    after=await rows_for(dbs,cid,"rags")
    assert {r.id:(r.quantity,attrs(r)) for r in after if not orders252.usable(r)}==special
    restored=[r for r in after if orders252.usable(r)]
    assert len(restored)==1 and restored[0].quantity==1
    if route!="legacy":assert attrs(restored[0])==attrs(original)
    assert not (await get(c,h))["active"]
    assert (await send(c,h,0,"spare_wrap",req)).status_code==(200 if route=="unused" else 409)
    assert sum(r.quantity for r in await rows_for(dbs,cid,"rags") if orders252.usable(r))==1

@pytest.mark.asyncio
async def test_ordinary_road_loot_avoids_special_uuid_stacks(test_client,monkeypatch):
    monkeypatch.setattr(settings,"app_env","development")
    c,dbs=test_client;cid,h=await seed(c,dbs)
    async with dbs() as db:
        ch=await db.get(Character,cid)
        for r in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.template_code=="wood_chips"))).all():
            await db.delete(r)
        for rarity,genetics in [(ItemRarity.COMMON,{"found200":True}),
                                  (ItemRarity.COMMON,{"unique":True}),
                                  (ItemRarity.FINE,{})]:
            db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code="wood_chips",
                   category=ItemCategory.RESOURCE,quantity=3,rarity=rarity,genetics=genetics))
        await db.commit()
    before={r.id:(r.quantity,attrs(r)) for r in await rows_for(dbs,cid,"wood_chips")}
    await ok(c,h,await game_view(c,h),"depart:road:0:0")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        raw["edge"]["bag"]={"wood_chips":{"qty":2,"name":survival.materials["wood_chips"]["name"],"category":"RESOURCE"}}
        ch.narrative=raw;await db.commit()
    view=await game_view(c,h);await ok(c,h,view,"home")
    assert (await command(c,h,view["revision"],"home")).status_code==200
    after=await rows_for(dbs,cid,"wood_chips")
    assert {r.id:(r.quantity,attrs(r)) for r in after if r.id in before}==before
    assert sum(r.quantity for r in after if orders252.usable(r))==2
    assert (await send(c,h,0,"quiet_chest")).status_code==200
    assert sum(r.quantity for r in await rows_for(dbs,cid,"wood_chips") if orders252.usable(r))==1

def test_bounded_order_sensitivity():
    for durability in range(11):
        for wear in range(1,6):
            for surcharge in (0,1):
                edge={orders252.KEY:{"code":"spare_wrap","used":False}}
                w=SimpleNamespace(category=ItemCategory.WEAPON,equipped_slot="MAIN_HAND",durability=durability)
                amount=wear+surcharge
                improved=orders252.weapon_wear(edge,w,amount)
                assert max(0,durability-improved)-max(0,durability-amount)==int(durability>=amount)
                assert orders252.weapon_wear(edge,w,amount)==amount
    for qty in range(1,13):
        for code in ("iron_strip","story_unique"):
            edge={orders252.KEY:{"code":"quiet_chest","used":False}}
            entry={"qty":qty,"category":"RESOURCE","name":code}
            assert orders252.protect_loss(edge,code,entry,qty)==qty-int(code=="iron_strip")
    for duration in (300,480):
        for floor in (0,250,450,480,600):
            raw={orders252.KEY:{"active":{"id":"a","code":"dry_bed","phase":"reserved","cost":{"rags":1}}},
                 "recover_until":1000+floor}
            v=orders252.sleep_duration(raw,duration,1000)
            assert max(v,floor)<=max(duration,floor)
            assert max(duration,floor)-max(v,floor)<=duration*.1

@pytest.mark.asyncio
async def test_story_weapon_wear_consumes_actual_wrap(test_client,monkeypatch):
    from .test_adventure164 import seed_trip
    for name in ("enable_adventure164","enable_world_stories227","enable_equipment160"):
        monkeypatch.setattr(settings,name,True)
    monkeypatch.setattr(settings,"app_env","development")
    c,dbs=test_client;cid,h=await seed(c,dbs,arm=True)
    assert (await send(c,h,0,"spare_wrap")).status_code==200
    await ok(c,h,await game_view(c,h),"depart:road:0:0")
    async with dbs() as db:
        ch=await db.get(Character,cid)
        marker=deepcopy(ch.narrative["edge"][orders252.KEY])
    sid="ADV_164_02_NAMING_WELL";stage="L227_02_08"
    story=adv._catalogue(True)[sid]
    await seed_trip(dbs,cid,story)
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        raw["edge"][orders252.KEY]=marker
        raw["edge"]["adventure164"]["stage"]=stage
        raw["roadStories164"][sid]["stage"]=stage
        adv.refresh(await survival.inventory(db,ch),raw["edge"])
        ch.narrative=raw
        await db.commit()
    before=await game_view(c,h)
    action="side164:"+sid+":"+stage+":L227_02_C08_2"
    assert any(o["id"]==action for o in before["edge"]["event"]["choices"]),before
    after=await ok(c,h,before,action)
    assert (await command(c,h,before["revision"],action)).status_code==200
    async with dbs() as db:
        ch=await db.get(Character,cid)
        assert ch.narrative["edge"][orders252.KEY]["used"]
        w=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))
        assert w.durability==48
    assert "Обмотка" in after["edge"]["decisionResult163"]["text"]

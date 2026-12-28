"""Directed real API orders and native road/sleep lifecycle, disposable DB."""
from collections import Counter
from copy import deepcopy
from types import SimpleNamespace
import asyncio,time,uuid
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.hut import orders252
from app.domains.world import survival, expedition, life153, fate201
from app.models.game import Character,Hut,Item,ItemCategory,ItemRarity
from .test_mire060 import make_hero,game_view,ok,command,items_by_code
from .test_package5_integration import test_client,fresh_hut_per_test
pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")
PATH="/hut/orders252"

async def get(c,h):
    r=await c.get(PATH,headers=h);assert r.status_code==200,r.text
    return r.json()
async def send(c,h,rev,code=None,req=None,action="reserve"):
    return await c.post(PATH,headers=h,json={"revision":rev,"code":code,"request_id":req or str(uuid.uuid4()),"action":action})
async def seed(c,dbs,*,arm=False):
    cid,h=await make_hero(c,dbs,roads=8,arm=arm)
    async with dbs() as db:
        ch=await db.get(Character,cid)
        for qty,genetics,rarity in [(4,{},ItemRarity.COMMON),(2,{"unique":True},ItemRarity.COMMON),(3,{},ItemRarity.FINE)]:
            db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.RESOURCE,
                       template_code="rags",quantity=qty,genetics=genetics,rarity=rarity))
        db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.RESOURCE,template_code="wood_chips",quantity=3))
        await db.commit()
    return cid,h

@pytest.mark.asyncio
async def test_atomic_duplicate_reservation_cancel_and_old_uuid(test_client,monkeypatch):
    monkeypatch.setattr(settings,"app_env","development")
    c,dbs=test_client
    cid,h=await seed(c,dbs)
    initial=await get(c,h)
    assert initial["canOrder"] and len(initial["offers"])==3
    assert next(x for x in initial["offers"] if x["id"]=="dry_bed")["cost"][0]["owned"]==4
    before=await items_by_code(dbs,cid);id1=str(uuid.uuid4())
    a,b=await asyncio.gather(send(c,h,0,"dry_bed",id1),send(c,h,0,"dry_bed",id1))
    assert a.status_code==b.status_code==200,(a.text,b.text)
    assert (await items_by_code(dbs,cid))["rags"]==before["rags"]-1
    assert (await get(c,h))["revision"]==1
    stale=await send(c,h,0,"spare_wrap")
    assert stale.status_code==409
    stack=await send(c,h,1,"spare_wrap")
    assert stack.status_code==409
    id2=str(uuid.uuid4())
    x,y=await asyncio.gather(send(c,h,1,req=id2,action="cancel"),send(c,h,1,req=id2,action="cancel"))
    assert x.status_code==y.status_code==200,(x.text,y.text)
    assert await items_by_code(dbs,cid)==before
    assert (await send(c,h,0,"dry_bed",id1)).status_code==409
    assert (await get(c,h))["active"] is None
    async with dbs() as db:
        assert sum(r.quantity for r in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.template_code=="rags"))).all()
                   if r.genetics.get("unique"))==2

@pytest.mark.asyncio
async def test_road_wrap_actual_strike_and_unused_refund(test_client,monkeypatch):
    monkeypatch.setattr(settings,"app_env","development")
    c,dbs=test_client;cid,h=await seed(c,dbs,arm=True)
    before=await items_by_code(dbs,cid)
    assert (await send(c,h,0,"spare_wrap")).status_code==200
    view=await ok(c,h,await game_view(c,h),"depart:road:0:0")
    assert not (await get(c,h))["canOrder"]
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);raw["edge"]["foe"]=100
        raw[fate201.CONDITIONS]={"step":0,"curses":{"rust_breath":{"until_step":100,"until_at":int(time.time())+6000}},"cooldowns":{}}
        ch.narrative=raw
        weapon=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))
        wid=weapon.id;assert weapon.durability==50
        await db.commit()
    view=await game_view(c,h)
    after=await ok(c,h,view,"strike")
    assert "Обмотка" in after["edge"]["notice"]
    replay=await command(c,h,view["revision"],"strike")
    assert replay.status_code==200
    async with dbs() as db:
        assert (await db.get(Item,wid)).durability==49 # curse surcharge remains
    after=await ok(c,h,after,"strike")
    async with dbs() as db:assert (await db.get(Item,wid)).durability==47
    after=await ok(c,h,after,"home")
    st=await get(c,h);assert not st["active"] and st["last"]["used"]
    assert (await items_by_code(dbs,cid))["rags"]==before["rags"]-1
    assert (await send(c,h,st["revision"],"quiet_chest")).status_code==200
    view=await ok(c,h,await game_view(c,h),"depart:road:0:0")
    view=await ok(c,h,view,"home")
    assert (await items_by_code(dbs,cid))["wood_chips"]==before["wood_chips"]
    st=await get(c,h);assert not st["active"] and not st["last"]["used"]

@pytest.mark.asyncio
async def test_full_native_sleep_thermal_floor_and_no_second_payment(test_client,monkeypatch):
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_stove222",True)
    c,dbs=test_client;cid,h=await seed(c,dbs)
    assert (await send(c,h,0,"dry_bed")).status_code==200
    now=int(time.time())
    from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
    async with dbs() as db:
        ch=await db.get(Character,cid);house=await db.get(Hut,ch.hut_id)
        house.world_flags={"stove044":{"until":now+1000,"fires":1}}
        raw=deepcopy(ch.narrative);raw.update(position=list(LIVING_IZBA_NAVMESH.waypoints["wp_bed"]),rest=now)
        ch.narrative=raw;ch.hp=70;ch.stamina=10;await db.commit()
    view=await ok(c,h,await game_view(c,h),"bed_sleep")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        assert raw["bed_sleep_duration226"]==270 and raw[orders252.KEY]["active"]["phase"]=="sleep"
        assert raw["bed_sleep_until"]>=now+270
        raw["bed_sleep_until"]=now-1;ch.narrative=raw;await db.commit()
    before=await game_view(c,h);after=await ok(c,h,before,"bed_collect")
    assert (await command(c,h,before["revision"],"bed_collect")).status_code==200
    status=await get(c,h);assert status["active"] is None and status["last"]["used"]
    assert (await items_by_code(dbs,cid))["rags"]==8
    raw={orders252.KEY:{"active":{"id":"a","code":"dry_bed","phase":"reserved","cost":{"rags":1}}},"recover_until":now+600}
    assert orders252.sleep_duration(raw,300,now)==300
    assert raw[orders252.KEY]["active"]["phase"]=="reserved"

def test_loss_protects_only_one_ordinary_unit_and_never_ghost_materials():
    edge={orders252.KEY:{"code":"quiet_chest","used":False}}
    bag={"quest_relic":{"category":"RESOURCE","qty":1},"iron_strip":{"category":"RESOURCE","qty":3,"name":"Железо"}}
    # Ordinary loss may take one story-prefixed row under old rule; it must
    # not consume the protection. The protected unit is real original loot.
    assert survival.lose(bag,.5,edge=edge)==2
    assert bag["iron_strip"]["qty"]==2
    assert survival.lose(bag,.5,edge=edge)==1
    assert bag["iron_strip"]["qty"]==1
    edge={orders252.KEY:{"code":"quiet_chest","used":False}}
    bag={"iron_strip":{"category":"RESOURCE","qty":5,"name":"Железо"},
         "story_a":{"category":"RESOURCE","qty":1,"unique":True}}
    ledger=life153.take_journey_loot(bag,40,edge=edge)
    assert sum(x["quantity"] for x in ledger)==1 and bag["iron_strip"]["qty"]==4
    assert bag["story_a"]["qty"]==1
    w=SimpleNamespace(category=ItemCategory.WEAPON,equipped_slot="MAIN_HAND",durability=1)
    edge={orders252.KEY:{"code":"spare_wrap","used":False}}
    assert orders252.weapon_wear(edge,w,2)==2 and not edge[orders252.KEY]["used"]
    assert orders252.weapon_wear(edge,w,1)==0 and edge[orders252.KEY]["used"]

@pytest.mark.asyncio
async def test_quiet_chest_native_retreat_and_duplicate_receipt(test_client,monkeypatch):
    monkeypatch.setattr(settings,"app_env","development")
    c,dbs=test_client;cid,h=await seed(c,dbs)
    id1=str(uuid.uuid4());before=await items_by_code(dbs,cid)
    assert (await send(c,h,0,"quiet_chest",id1)).status_code==200
    view=await ok(c,h,await game_view(c,h),"depart:road:0:0")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        raw["edge"].update(foe=100,bag={"iron_strip":{"category":"RESOURCE","qty":4,"name":"Железная полоса"}})
        ch.narrative=raw;await db.commit()
    view=await game_view(c,h)
    after=await ok(c,h,view,"retreat")
    assert "Тихий ларь" in after["edge"]["notice"]
    assert (await command(c,h,view["revision"],"retreat")).status_code==200
    after=await ok(c,h,after,"home")
    counts=await items_by_code(dbs,cid)
    assert counts["iron_strip"]==before["iron_strip"]+4
    assert counts["wood_chips"]==before["wood_chips"]-1
    st=await get(c,h);assert st["active"] is None and st["last"]["used"]
    retry=await send(c,h,0,"quiet_chest",id1)
    assert retry.status_code==200 and retry.json()["state"]["active"] is None
    assert await items_by_code(dbs,cid)==counts

@pytest.mark.asyncio
async def test_wrap_can_save_last_point_when_field_mend_impossible(test_client,monkeypatch):
    monkeypatch.setattr(settings,"app_env","development")
    c,dbs=test_client;cid,h=await seed(c,dbs,arm=True)
    assert (await send(c,h,0,"spare_wrap")).status_code==200
    view=await ok(c,h,await game_view(c,h),"depart:road:0:0")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);raw["edge"]["foe"]=1;ch.narrative=raw
        w=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))
        w.durability=1;wid=w.id;await db.commit()
    assert not (await items_by_code(dbs,cid))["iron_strip"]
    view=await game_view(c,h)
    assert (await command(c,h,view["revision"],"mend")).status_code==409
    view=await ok(c,h,view,"strike")
    async with dbs() as db:assert (await db.get(Item,wid)).durability==1
    assert "Обмотка" in view["edge"]["notice"]

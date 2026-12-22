"""Existing crafting/repair paths plus bounded 174 conversions (disposable DB)."""
import asyncio
from copy import deepcopy

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import workshop125, economy167
from app.domains.world import floor172, floor174, grave173, mire063, ore174, survival
from app.domains.world.navigation_030 import DEFAULT_SMELTERY_3_NAVMESH as ROOM
from app.models.game import Character, Hut, HutRoom, Item, ItemCategory, ItemRarity
from .test_floor172 import fixture, read, command
from .test_package5_integration import test_client


@pytest.fixture(autouse=True)
def switches(monkeypatch):
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_floor172",True)
    monkeypatch.setattr(settings,"enable_floor174",True)
    monkeypatch.setattr(settings,"enable_grave173",True)
    monkeypatch.setattr(settings,"enable_coop156",False)
    monkeypatch.setattr(settings,"enable_coop157",False)


async def grant_old_right(db, cid, *, smeltery=False, site="forge174"):
    ch=await db.get(Character,cid)
    raw=deepcopy(ch.narrative)
    raw[floor172.KEY]={"briefed":True,"marked":True,"visited":True,"ledger":True,"decision":"preserve","reported":True}
    raw[grave173.KEY]={"step":"complete","rewarded":True,"smelteryRight":True,"ending":"open"}
    if smeltery:
        raw[floor174.KEY]={"briefed":True,"inspected":True,"marked":True,"opened":True,"visited":True,"surveyed":True,"fired":True}
        raw.update(room="smeltery_3",position=list(ROOM.waypoints["wp_"+site]),arrive_at=0)
        ch.room_location="smeltery_3"
    ch.narrative=deepcopy(raw)
    return ch


def test_ore_prospect_is_once_and_never_remote():
    e={"area":"rotting_marsh","bag":{},"prospect174":True}
    assert ore174.minimum_find(e)==2
    assert ore174.minimum_find(deepcopy(e))==0
    assert e["bag"]["marsh_ore"]["qty"]==2
    assert ore174.minimum_find({"area":"rotting_marsh","bag":{},"prospect174":True,"region":2})==0
    old={"area":"rotting_marsh","bag":{}}
    assert ore174.minimum_find(old)==0 and old["bag"]=={}
    for qty,extra in ((1,1),(2,0),(3,0),(4,0)):
        e={"area":"rotting_marsh","bag":{"marsh_ore":{"qty":qty}},"prospect174":True}
        assert ore174.minimum_find(e)==extra
        assert e["bag"]["marsh_ore"]["qty"]==max(2,qty)


@pytest.mark.asyncio
async def test_old_paid_floor2_grants_only_short_mire_and_native_trip(test_client,monkeypatch):
    c,ss=test_client
    hid,players=await fixture(c,ss,("ridge","before"),opened=True)
    cid,h=players[0]; _,other=players[1]
    async with ss() as db:
        house=await db.get(Hut,hid);house.season_chapter=1
        await grant_old_right(db,cid)
        await db.commit()
    async def snap(h):
        r=await c.get("/hut/snapshot",headers=h);assert r.status_code==200,r.text;return r.json()
    assert (await snap(h))["hut"]["short_mire_174"] is True
    assert (await snap(other))["hut"]["short_mire_174"] is False
    assert (await command(c,other,await read(c,other),"depart:rotting_marsh")).status_code==409
    state=await read(c,h)
    assert (await command(c,h,state,"depart:ancient_sanctum")).status_code==409
    assert (await command(c,h,state,"depart:burnt_graveyard")).status_code==409
    trip=await command(c,h,state,"depart:rotting_marsh")
    assert trip.status_code==200,trip.text
    async with ss() as db:
        ch=await db.get(Character,cid)
        assert ch.narrative["edge"]["prospect174"] is True
        assert (await db.get(Hut,hid)).season_chapter==1
        assert floor172.personal(ch.narrative)["reported"] and grave173.complete(grave173.saved(ch.narrative))
    # No ore has been created simply by departing. Then perform one real
    # native search, pin a successful RNG outcome in the unit test only,
    # return, and replay the return to establish the normal loot transaction.
    assert trip.json()["edge"]["bag"] == {}
    def sample(options, **kwargs):
        return [next((o for o in options if o.get("loot_gain") and not o.get("loot_loss_ratio")), options[0])]
    def event_sample(options, **kwargs):
        return [next(e for e in options if any(
            not x["action_cost"].get("supplies") and any(o.get("loot_gain") and not o.get("loot_loss_ratio") for o in x["possible_outcomes"])
            for x in e["choices"]))]
    monkeypatch.setattr(survival.random,"choices",event_sample)
    found=await command(c,h,trip.json(),"explore")
    assert found.status_code==200,found.text
    e=survival.catalog[found.json()["edge"]["event"]["id"]]
    choice=next(x for x in e["choices"] if not x["action_cost"].get("supplies")
                and any(o.get("loot_gain") and not o.get("loot_loss_ratio") for o in x["possible_outcomes"]))
    monkeypatch.setattr(survival.random,"choices",sample)
    monkeypatch.setattr(survival.random,"random",lambda:1)
    result=await command(c,h,found.json(),choice["id"])
    assert result.status_code==200,result.text
    assert result.json()["edge"]["bag"]["marsh_ore"]["qty"]==2
    replay=await command(c,h,found.json(),choice["id"])
    assert replay.status_code==200 and replay.json()["edge"]["bag"]["marsh_ore"]["qty"]==2
    back=await command(c,h,result.json(),"home")
    assert back.status_code==200,back.text
    repeat=await command(c,h,result.json(),"home")
    assert repeat.status_code==200
    async with ss() as db:
        items=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
        assert sum(i.quantity for i in items if i.template_code=="marsh_ore")==2
    assert (await snap(h))["hut"]["season_chapter"]==1


@pytest.mark.asyncio
async def test_forge_replay_protected_materials_and_native_anvil_repair(test_client,monkeypatch):
    c,ss=test_client
    hid,players=await fixture(c,ss,("ridge","ridge"),opened=True)
    cid,h=players[0]; cid2,h2=players[1]
    async with ss() as db:
        ch=await grant_old_right(db,cid,smeltery=True)
        ch.unlocked_recipes=["smith_hammer","spiked_club"]
        room=await floor174.load_room(db,ch);room.is_unlocked=True
        room.stations={**room.stations,"forge174_restored":True}
        # Fixture is already a qualified old hero; ordinary resources only.
        for code,qty,genetics,rarity in [
            ("marsh_ore",2,{},ItemRarity.COMMON),
            ("marsh_ore",99,{"unique":True},ItemRarity.COMMON),
            ("marsh_ore",9,{},ItemRarity.FINE),
            ("rawhide_strap",1,{},ItemRarity.COMMON),
        ]:
            db.add(Item(hut_id=hid,owner_char_id=cid,template_code=code,quantity=qty,
                        category=ItemCategory.RESOURCE,rarity=rarity,genetics=genetics))
        await db.commit()
    async def book(headers=h):
        r=await c.get("/crafting/book",headers=headers);assert r.status_code==200,r.text;return r.json()
    async def make(recipe,version,headers=h):
        return await c.post("/crafting/provisions",headers=headers,json={"recipe_id":recipe,"version":version})
    b=await book()
    recipe=next(r for r in b["workshop125"]["recipes"] if r["id"]=="floor174_smelt_iron")
    assert recipe["ready"] and recipe["floor174"]=="forge174"
    assert next(m for m in recipe["cost"] if m["code"]=="marsh_ore")["have"]==2
    assert (await make(recipe["id"],(await book(h2))["inventory_version"],h2)).status_code==409
    responses=await asyncio.gather(make(recipe["id"],b["inventory_version"]),make(recipe["id"],b["inventory_version"]))
    assert sorted(r.status_code for r in responses)==[200,409],[(r.status_code,r.text[:300]) for r in responses]
    assert next(r.json() for r in responses if r.status_code==200)["result"]["items"][0]["template_code"]=="iron_strip"
    assert (await make(recipe["id"],(await book())["inventory_version"])).status_code==409
    b=await book()
    assert (await make("floor174_forge_spike",b["inventory_version"])).status_code==200
    assert (await make("floor174_forge_spike",b["inventory_version"])).status_code==409
    async with ss() as db:
        ch=await db.get(Character,cid);assert floor174.personal(ch.narrative)["produced"] is True
        items=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
        ore=[i for i in items if i.template_code=="marsh_ore"]
        assert sorted(i.quantity for i in ore)==[9,99]
        assert sum(i.quantity for i in items if i.template_code=="iron_strip")==0
        assert sum(i.quantity for i in items if i.template_code=="forged_spike")==1
        ids={i.template_code:str(i.id) for i in items}
        ch.narrative={**ch.narrative,"position":list(ROOM.waypoints["wp_anvil174"])}
        cellar=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hid,HutRoom.room_code=="cellar_1"))
        cellar.stations={**cellar.stations,"workbench":2}
        await db.commit()
    payload={"version":(await book())["inventory_version"],"base_item_id":ids["dry_branch"],
             "binding_item_id":ids["rawhide_strap"],"working_part_item_id":ids["forged_spike"]}
    craft=await c.post("/crafting/craft",headers=h,json=payload)
    assert craft.status_code==200,craft.text
    assert craft.json()["result"]["outcome"]=="SUCCESS"
    weapon=craft.json()["result"]["item"]["id"]
    async with ss() as db:
        ch=await db.get(Character,cid)
        assert ch.room_location=="smeltery_3"
        ch.narrative={**ch.narrative,"position":list(ROOM.waypoints["wp_grind174"])}
        item=next(i for i in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all() if str(i.id)==weapon)
        item.durability-=5
        price=economy167.repair_quote(item,game_data_manager.current)
        assert price
        old=(item.id,item.max_durability,item.quality_score,item.rarity,item.genetics.copy())
        await db.commit()
    version=(await book())["inventory_version"]
    payload={"version":version,"item_id":weapon}
    repaired=await c.post("/crafting/maintain",headers=h,json=payload)
    assert repaired.status_code==200,repaired.text
    assert (await c.post("/crafting/maintain",headers=h,json=payload)).status_code==409
    async with ss() as db:
        ch=await db.get(Character,cid);assert ch.room_location=="smeltery_3"
        item=next(i for i in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all() if str(i.id)==weapon)
        assert item.durability==item.max_durability
        assert old==(item.id,item.max_durability,item.quality_score,item.rarity,item.genetics.copy())
    monkeypatch.setattr(settings,"enable_floor174",False)
    assert not any(r.get("floor174") for r in (await book())["workshop125"]["recipes"])
    assert (await make("floor174_smelt_iron",(await book())["inventory_version"])).status_code==409

"""Authenticated 0.8.13 equipment compatibility and native chapter recipes."""
import asyncio
import pytest
from sqlalchemy import select
from app.api.ridge_067 import worn
from app.domains.world import ridge067, mire063
from app.models.game import Character, Item, ItemCategory, HutRoom
from .test_ridge067_integration import get, go, post, prepare, isolated, test_client  # noqa:F401

pytestmark = pytest.mark.asyncio

async def seed(ss, hero, rows, *, step="supply"):
    async with ss() as db:
        char = await db.get(Character, hero)
        state = ridge067.initial("restore")
        state["step"] = step
        char.narrative = {**char.narrative, ridge067.KEY: state}
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True
        added=[]
        for fields in rows:
            item=Item(owner_char_id=hero,hut_id=char.hut_id,quantity=1,**fields)
            db.add(item); added.append(item)
        await db.flush()
        ids=[str(i.id) for i in added]
        await db.commit()
        return ids

async def equip(c,h,id,want=True):
    return await c.post("/crafting/equip",headers=h,json={"item_id":id,"equip":want})

async def snapshot(c,h):
    r=await c.get("/hut/snapshot",headers=h)
    assert r.status_code==200,r.text
    return {i["id"]:i for i in r.json()["me"]["inventory"]}

@pytest.mark.parametrize("legacy",[False,True])
async def test_cloak_slot_keeps_weapon_bag_armor_and_identity(isolated,legacy):
    c,ss=isolated
    hero,h,_=await prepare(c,ss,"restore")
    gear=[dict(template_code=code,category=cat,equipped_slot=slot) for code,cat,slot in (
        ("knotted_cudgel",ItemCategory.WEAPON,"MAIN_HAND" if not legacy else None),
        ("rawhide_satchel",ItemCategory.ARMOR,"BACK"),
        ("hide_coat",ItemCategory.ARMOR,"BODY"))]
    if legacy:
        gear.append(dict(template_code="ridge_wind_cloak",category=ItemCategory.TOOL,equipped_slot="MAIN_HAND",
                         durability=37,max_durability=100,quality_score=73,genetics={"ridgeCraft":True,"custom_name":"Ветровая накидка"}))
    else:
        gear.append(dict(template_code="ridge_watch_felt",category=ItemCategory.RESOURCE))
    ids=await seed(ss,hero,gear)
    if not legacy:
        v=await get(c,h)
        a,b=await asyncio.gather(post(c,h,v,"craft_cloak"),post(c,h,v,"craft_cloak"))
        assert a.status_code==b.status_code==200 and sum(r.json()["applied"] for r in (a,b))==1
        items=await snapshot(c,h)
        cloak=next(i for i in items.values() if i["template_code"]=="ridge_wind_cloak")
        assert cloak["category"]=="ARMOR" and cloak["equipped_slot"] is None
        cloak_id=cloak["id"]
    else:
        cloak_id=ids[3]
        cloak=(await snapshot(c,h))[cloak_id]
        assert cloak["category"]=="ARMOR" and cloak["equip_slot"]=="CLOAK" and cloak["equipped_slot"]=="CLOAK"
    r=await equip(c,h,cloak_id)
    assert r.status_code==200,r.text
    if legacy:
        assert (await equip(c,h,ids[0])).status_code==200
    items=await snapshot(c,h)
    assert items[cloak_id]["equipped_slot"]=="CLOAK"
    assert items[cloak_id]["durability"]==cloak["durability"]
    assert items[cloak_id]["quality_score"]==cloak["quality_score"]
    assert items[ids[0]]["equipped_slot"]=="MAIN_HAND" and items[ids[1]]["equipped_slot"]=="BACK" and items[ids[2]]["equipped_slot"]=="BODY"
    async with ss() as db:
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==hero))).all()
        assert worn(rows,gear160=True)[2]
        cloak_row=next(i for i in rows if str(i.id)==cloak_id)
        cloak_row.durability=0
        assert not worn(rows,gear160=True)[2]
        await db.commit()
    assert (await equip(c,h,cloak_id)).status_code==409
    # Finite materials cannot be converted into ordinary salvage.
    assert (await c.post("/crafting/salvage",headers=h,json={"item_id":cloak_id})).status_code in {400,409}

async def test_legacy_cloak_conflict_does_not_discard_gear(isolated):
    c,ss=isolated
    hero,h,_=await prepare(c,ss,"restore")
    ids=await seed(ss,hero,[
        dict(template_code="ridge_wind_cloak",category=ItemCategory.TOOL,equipped_slot="MAIN_HAND",durability=76,quality_score=63),
        dict(template_code="ridge_wind_cloak",category=ItemCategory.ARMOR,equipped_slot="CLOAK",durability=90,max_durability=100),
        *[dict(template_code=f"fixture_{i}",category=ItemCategory.RESOURCE) for i in range(mire063.CARRY_LIMIT)]])
    before=await snapshot(c,h)
    response=await equip(c,h,ids[0])
    assert response.status_code==409
    assert {i:(await snapshot(c,h))[i]["equipped_slot"] for i in ids[:2]}=={i:before[i]["equipped_slot"] for i in ids[:2]}
    async with ss() as db:
        char=await db.get(Character,hero)
        row=await db.scalar(select(Item).where(Item.owner_char_id==hero,Item.template_code=="fixture_0"))
        # Remove enough existing fixture material slots (including starter inventory).
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==hero,Item.template_code.like("fixture_%")))).all()
        for row in rows:
            await db.delete(row)
        await db.commit()
    assert (await equip(c,h,ids[0])).status_code==200
    after=await snapshot(c,h)
    assert after[ids[0]]["equipped_slot"]=="CLOAK"
    assert after[ids[1]]["equipped_slot"] is None
    assert after[ids[0]]["quality_score"]==63 and after[ids[1]]["durability"]==90

async def test_expedition_tools_remain_carried_and_real_cloak_repair(isolated):
    c,ss=isolated
    hero,h,_=await prepare(c,ss,"restore")
    ids=await seed(ss,hero,[
        dict(template_code="ridge_wind_cloak",category=ItemCategory.TOOL,durability=1,max_durability=100,quality_score=55),
        *[dict(template_code=code,category=ItemCategory.RESOURCE) for code in ("ridge_slate","ridge_bell_bronze","hazel_rod","rags")]])
    v=await get(c,h)
    for action,code in (("craft_marker","ridge_trail_marker"),("craft_mallet","ridge_signal_mallet")):
        v=await go(c,h,v,action)
        item=next(i for i in (await snapshot(c,h)).values() if i["template_code"]==code)
        assert item["equip_slot"] is None and item["equipped_slot"] is None
        assert (await equip(c,h,item["id"])).status_code==409
        assert (await c.post("/crafting/salvage",headers=h,json={"item_id":item["id"]})).status_code==409
    r=await c.post("/crafting/maintain",headers=h,json={"item_id":ids[0]})
    assert r.status_code==200,r.text
    item=(await snapshot(c,h))[ids[0]]
    assert item["durability"]==100 and item["quality_score"]==55 and item["repair_cost"]=={"bast":1,"rags":1}

async def test_active_old_hunt_untouched_until_return(isolated):
    from app.models.game import CharacterStatus
    c,ss=isolated
    hero,h,_=await prepare(c,ss,"restore")
    (cid,)=await seed(ss,hero,[dict(template_code="ridge_wind_cloak",category=ItemCategory.TOOL,
                                   equipped_slot="MAIN_HAND",durability=31,max_durability=50)])
    async with ss() as db:
        char=await db.get(Character,hero)
        raw={**char.narrative}
        raw[ridge067.KEY]={**raw[ridge067.KEY],"away":True,"step":"ascent"}
        char.narrative=raw
        char.status=CharacterStatus.EXPEDITION
        await db.commit()
    assert (await snapshot(c,h))[cid]["equipped_slot"]=="MAIN_HAND"
    async with ss() as db:
        char=await db.get(Character,hero)
        row=await db.get(Item,__import__("uuid").UUID(cid))
        assert row.category==ItemCategory.TOOL and row.durability==31
        char.status=CharacterStatus.IDLE
        char.narrative={**char.narrative,ridge067.KEY:{**char.narrative[ridge067.KEY],"away":False,"step":"paused"}}
        await db.commit()
    assert (await snapshot(c,h))[cid]["equipped_slot"]=="CLOAK"
    async with ss() as db:
        row=await db.get(Item,__import__("uuid").UUID(cid))
        assert row.category==ItemCategory.ARMOR and row.durability==31

async def test_cloak_is_not_combat_protection(isolated):
    from app.domains.world import expedition
    from app.domains.combat import gear_062, sandbox_061
    from app.api.mire_063 import gear_rows
    c,ss=isolated
    hero,h,_=await prepare(c,ss,"restore")
    await seed(ss,hero,[
        dict(template_code="ridge_wind_cloak",category=ItemCategory.ARMOR,equipped_slot="CLOAK",durability=100,max_durability=100),
        dict(template_code="hunter_spear",category=ItemCategory.WEAPON,equipped_slot="MAIN_HAND",durability=100,max_durability=100)])
    async with ss() as db:
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==hero))).all()
        assert not expedition.prepared(rows,4)
        assert sandbox_061.training_loadout(rows)["armor"]==0
        assert gear_062.build_loadout(rows,gear160=True)["armorPoints"]==0
        assert "CLOAK" not in gear_rows(rows)

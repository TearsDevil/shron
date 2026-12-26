"""Real production-shape native combat HTTP on explicitly isolated PostgreSQL."""
import asyncio
import uuid

import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.combat import fate201_magic as magic
from app.domains.world import fate201
from app.models.game import Character, Item, ItemCategory, ItemRarity
from .test_package5_integration import test_client
from .test_ridge067_integration import isolated, prepare, get as ridge_get, go as ridge_go, post
from .test_hunt087 import local, actor, get as hunt_get, go as hunt_go, send

pytestmark = pytest.mark.asyncio
SECRET="isolated-fate201-test-no-production" * 2

async def arm(ss, ident):
    async with ss() as db:
        char=await db.get(Character,ident)
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==ident))).all():
            if item.category == ItemCategory.WEAPON: item.equipped_slot=None
            if item.template_code == "iron_strip": item.quantity=0
        for _ in range(500):
            weapon=Item(id=uuid.uuid4(),owner_char_id=ident,hut_id=char.hut_id,template_code="iron_cleaver",
                        quantity=1,category=ItemCategory.WEAPON,equipped_slot="MAIN_HAND",durability=100,max_durability=100,
                        quality_score=75,rarity=ItemRarity.MYTHIC,genetics={})
            if magic.bind_new_weapon(weapon,SECRET.encode()) == "cold_iron": break
        else: raise AssertionError("No natural cold iron seal")
        material=Item(owner_char_id=ident,hut_id=char.hut_id,template_code="iron_strip",quantity=2,category=ItemCategory.RESOURCE)
        db.add_all([weapon,material]); await db.flush(); wid,mid=weapon.id,material.id
        await db.commit()
        return wid,mid

async def facts(ss,ident,wid,mid):
    async with ss() as db:
        char=await db.get(Character,ident)
        weapon=await db.get(Item,wid); material=await db.get(Item,mid)
        return (char.hp,char.stamina,weapon.durability,material.quantity if material else 0,fate201.condition_state(char))

@pytest.mark.parametrize("surface",["ridge","hunt"])
async def test_paid_cast_through_native_transport(local,monkeypatch,surface):
    c,ss=local
    monkeypatch.setattr(settings,"enable_fate201",True)
    monkeypatch.setattr(settings,"enable_gear160",True)
    monkeypatch.setattr(settings,"enable_equipment160",True)
    monkeypatch.setattr(settings,"fate201_secret",SECRET)
    if surface=="ridge":
        ident,h,_=await prepare(c,ss,"restore")
        getter=ridge_get; submit=post; go=ridge_go
    else:
        ident,h=await actor(c,ss)
        getter=hunt_get; submit=send; go=hunt_go
    wid,mid=await arm(ss,ident)
    v=await getter(c,h)
    if surface=="ridge":
        for a in ("talk","read_signal_track","depart","ridge_high","face"): v=await go(c,h,v,a)
        key="battle"
    else:
        v=await go(c,h,v,"start",enemyId="slope_wolf")
        v=await go(c,h,v,"ambush")
        key="combat"
    before=await facts(ss,ident,wid,mid)
    row=next(a for a in v[key]["actions"] if a["id"]=="incantation")
    assert row["enabled"] and "износ −4" in row["label"]
    results=await asyncio.gather(submit(c,h,v,"incantation"),submit(c,h,v,"incantation"))
    assert [r.status_code for r in results]==[200,200],[r.text for r in results]
    assert sum(bool(r.json()["applied"]) for r in results)==1
    current=await getter(c,h)
    assert current["revision"]==v["revision"]+1
    after=await facts(ss,ident,wid,mid)
    assert after[3] == before[3]-1
    assert after[2] <= before[2]-4
    assert after[4]["step"]==before[4]["step"]+1
    assert "cold_blood" in magic.f.active_curses(after[4])
    assert current[key]["revision"]==v[key]["revision"]+1
    assert "Хладное железо" in current[key]["lastEvent"]
    assert current["magicReceipt201"]["nativeAction"]=="heavy"
    assert current["magicReceipt201"]["resources"]=={"iron_strip":1}
    assert after[:2]==(current[key]["player"]["hp"],current[key]["player"]["stamina"])
    assert (await submit(c,h,current,"incantation")).status_code==409
    assert await facts(ss,ident,wid,mid)==after

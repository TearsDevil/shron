"""Directed PostgreSQL regression for the 229A room divergence.

Previous chapter prerequisites are prepared synthetic fixtures; all crafting,
room movement and V175 decisions under test use actual native HTTP commands.
"""
import asyncio
import math
import pytest
from sqlalchemy import select
from app.models.game import Character, CharacterStatus, HutRoom, Item
from .test_memory175 import pg, fixture, get, step, transit
from .test_floor172 import read, arrive, step as move
from .test_package5_integration import test_client


async def saved(ss,cid):
    async with ss() as db:
        char=await db.get(Character,cid)
        raw=char.narrative
        return (char.room_location,char.pos_x,char.pos_y,raw.get("room"),tuple(raw.get("position",[])),raw.get("revision"))


async def craft_request(c,ss,cid,h,*,success=True):
    async with ss() as db:
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.template_code.in_(("dry_branch","bast"))))).all()
        found={i.template_code:str(i.id) for i in rows if not (i.genetics or {}).get("unique")}
    book=await c.get("/crafting/book",headers=h)
    assert book.status_code==200,book.text
    return {"base_item_id":found["dry_branch"],"binding_item_id":found["bast"] if success else None,
            "version":book.json()["inventory_version"]}


@pytest.mark.asyncio
async def test_resident_crafting_keeps_both_rooms_and_native_choices(pg):
    c,ss=pg
    _,cid,h=await fixture(c,ss)
    initial=await read(c,h)
    assert initial["room"]=="izba"
    b=await saved(ss,cid)
    assert b[0]==b[3]=="izba"
    for success in (True,False):
        request=await craft_request(c,ss,cid,h,success=success)
        action=await c.post("/crafting/craft",headers=h,json=request)
        assert action.status_code==200,action.text
        assert action.json()["result"]["outcome"]==("SUCCESS" if success else "FAILED")
        assert action.json()["snapshot"]["me"]["room_location"]=="izba"
        assert await saved(ss,cid)==b
    retry=await c.post("/hut/onboarding/unlock-hatch",headers=h)
    assert retry.status_code==200,retry.text
    assert await saved(ss,cid)==b
    # Chapter V remains actionable in the real room; no fake final/choice.
    s=await get(c,h)
    assert any(x["id"]=="review_answer" for x in s["choices"])
    s=await step(c,h,s,"review_answer")
    assert s["location"]=="cellar_1" and not s["choices"]
    await transit(c,ss,cid,h,"down")
    b=await saved(ss,cid)
    assert b[0]==b[3]=="cellar_1"
    for success in (True,False):
        request=await craft_request(c,ss,cid,h,success=success)
        action=await c.post("/crafting/craft",headers=h,json=request)
        assert action.status_code==200,action.text
        assert action.json()["result"]["outcome"]==("SUCCESS" if success else "FAILED")
        assert action.json()["snapshot"]["me"]["room_location"]=="cellar_1"
        assert await saved(ss,cid)==b
    s=await get(c,h)
    assert any(x["id"]=="read_roster" for x in s["choices"])
    s=await step(c,h,s,"read_roster")
    assert s["location"]=="butchery_2"


@pytest.mark.asyncio
@pytest.mark.parametrize("old_x,old_y",[(.34,.72),(.45,.65)])
async def test_normal_snapshot_repairs_only_known_old_projection(pg,old_x,old_y):
    c,ss=pg
    _,cid,h=await fixture(c,ss)
    initial=await read(c,h)
    exact=await saved(ss,cid)
    # Reproduce exact old writer corruption, without changing narrative progress.
    async with ss() as db:
        char=await db.get(Character,cid)
        char.room_location="cellar_1";char.pos_x=old_x;char.pos_y=old_y
        await db.commit()
    assert not (await get(c,h))["choices"]
    recovered=await read(c,h)
    assert recovered["room"]=="izba" and recovered["revision"]==initial["revision"]
    assert recovered["position"]==initial["position"]
    assert await saved(ss,cid)==exact
    assert (await read(c,h))["revision"]==initial["revision"]
    assert any(x["id"]=="review_answer" for x in (await get(c,h))["choices"])
    await step(c,h,await get(c,h),"review_answer")


@pytest.mark.asyncio
async def test_concurrent_native_movement_and_craft_cannot_move_back(pg):
    c,ss=pg
    _,cid,h=await fixture(c,ss)
    initial=await read(c,h)
    req=await craft_request(c,ss,cid,h)
    results=await asyncio.gather(
        c.post("/crafting/craft",headers=h,json=req),
        c.post("/v030/command",headers=h,json={"action":"down","revision":initial["revision"]}),
    )
    assert [r.status_code for r in results]==[200,200],[r.text for r in results]
    await arrive(ss,cid)
    after=await read(c,h)
    assert after["room"]=="cellar_1" and after["revision"]==initial["revision"]+1
    state=await saved(ss,cid)
    assert state[0]==state[3]=="cellar_1"
    assert math.isclose(state[1],state[4][0]/540) and math.isclose(state[2],state[4][1]/960)
    # Repeat the obsolete movement revision: no new room action.
    replay=await c.post("/v030/command",headers=h,json={"action":"up","revision":initial["revision"]})
    assert replay.status_code==200
    assert replay.json()["room"]=="cellar_1" and await saved(ss,cid)==state

@pytest.mark.asyncio
async def test_old_projection_repair_rejects_active_invalid_and_locked(pg):
    from app.domains.hut.service import repair_old_craft_room229
    c,ss=pg
    hut,cid,h=await fixture(c,ss)
    async with ss() as db:
        char=await db.get(Character,cid,with_for_update=True)
        original=dict(char.narrative)
        char.room_location="cellar_1";char.pos_x=.34;char.pos_y=.72
        for changes in ({"arrive_at":"invalid"},{"arrive_at":None},{"position":None},
                        {"position":["185",765]},{"position":[float("nan"),765]},
                        {"position":[0,0]},{"room":"unknown"},{"room":"sanctum_5"},
                        {"fate201Presence":{"active":True}},{"edge":{"area":"overgrown_edge"}}):
            char.narrative={**original,**changes}
            assert not await repair_old_craft_room229(db,char),changes
            assert char.room_location=="cellar_1" and (char.pos_x,char.pos_y)==(.34,.72)
            assert char.narrative["revision"]==original["revision"]
        char.narrative=original
        char.status=CharacterStatus.EXPEDITION
        assert not await repair_old_craft_room229(db,char)
        char.status=CharacterStatus.IDLE
        from app.domains.world.navigation_030 import DEFAULT_CELLAR_1_NAVMESH
        position=list(DEFAULT_CELLAR_1_NAVMESH.waypoints["wp_stairs"])
        char.narrative={**original,"room":"cellar_1","position":position}
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=False
        assert not await repair_old_craft_room229(db,char)
        room.is_unlocked=True
        assert await repair_old_craft_room229(db,char)
        assert char.room_location=="cellar_1"
        assert math.isclose(char.pos_x,position[0]/540)
        assert char.narrative["revision"]==original["revision"]
        await db.rollback()

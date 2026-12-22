"""Native physical third room: old saves, simultaneous shared payments and retained story."""
from __future__ import annotations

import asyncio
from copy import deepcopy

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.domains.hut.service import resident_location, serialize_character_public
from app.domains.world import floor172, floor174 as f, grave173
from app.domains.world.navigation_030 import DEFAULT_BUTCHERY_2_NAVMESH as lower, DEFAULT_SMELTERY_3_NAVMESH as nav
from app.models.game import Character,Hut,HutRoom,Item,ItemCategory,ItemRarity
from .test_floor172 import fixture as base_fixture, read, step, command, arrive
from .test_package5_integration import test_client


@pytest.fixture(autouse=True)
def switch(monkeypatch):
    monkeypatch.setattr(settings,"enable_floor172",True)
    monkeypatch.setattr(settings,"enable_floor174",True)
    monkeypatch.setattr(settings,"enable_grave173",True)
    monkeypatch.setattr(settings,"enable_coop157",False)
    monkeypatch.setattr(settings,"enable_coop156",False)
    monkeypatch.setattr(settings,"app_env","development")


def test_mesh_and_payment():
    for mesh in (lower,nav):
        for a in mesh.waypoints.values():
            assert mesh.is_point_walkable(a)
            for b in mesh.waypoints.values():
                route=mesh.find_path(a,b)
                assert route and all(mesh.segment_clear(u,v) for u,v in zip(route,route[1:]))
    for blocked in ((130,750),(400,779),(400,690),(100,840),(370,610),(30,770)):
        assert not nav.is_point_walkable(blocked)
    assert not lower.is_point_walkable((380,840))
    p={r["code"]:r for r in f.payment({"marsh_ore":5,"rusty_nails":4},{"marsh_ore":8,"rusty_nails":6,"bog_amber":1},{"marsh_ore":7,"rusty_nails":3})}
    assert p["marsh_ore"]["credit"]==2 and p["marsh_ore"]["fromOwn"]==8 and p["marsh_ore"]["missing"]==0
    assert p["rusty_nails"]["credit"]==0 and p["bog_amber"]["fromOwn"]==1


async def fixture(client,ss,endings=("open","sealed"),*,opened=False,partial=False):
    hut,players=await base_fixture(client,ss,tuple("ridge" if e else "new" for e in endings),opened=True)
    async with ss() as db:
        house=await db.get(Hut,hut)
        house.season_chapter=1  # old common room opened under legacy rules
        house.shared_storage={"marsh_ore":5,"rusty_nails":4,"dry_branch":4}
        for room in (await db.scalars(select(HutRoom).where(HutRoom.hut_id==hut))).all():
            if room.room_code==f.ROOM:
                room.is_unlocked=opened
                if partial:room.unlock_progress={"marsh_ore":7,"rusty_nails":3,"old":"keep"}
        for (cid,h), ending in zip(players,endings):
            char=await db.get(Character,cid)
            if not ending:continue
            raw=deepcopy(char.narrative)
            raw[floor172.KEY]={"briefed":True,"marked":True,"visited":True,"ledger":True,"decision":"question","reported":True}
            raw[grave173.KEY]={**grave173.initial(raw),"step":"complete","rewarded":True,"smelteryRight":True,
                               "ending":ending,"completedStages":list(grave173.scenes())}
            raw["story174_sentinel"]="preserved";char.narrative=raw
            for code,qty in {"marsh_ore":12,"rusty_nails":6,"bog_amber":1}.items():
                db.add(Item(owner_char_id=cid,hut_id=hut,template_code=code,quantity=qty,
                            category=ItemCategory.RESOURCE,rarity=ItemRarity.COMMON,genetics={}))
            db.add(Item(owner_char_id=cid,hut_id=hut,template_code="marsh_ore",quantity=100,
                        category=ItemCategory.RESOURCE,rarity=ItemRarity.COMMON,genetics={"unique":True}))
        await db.commit()
    return hut,players


async def travel(client,ss,pair,s,action):
    cid,h=pair
    s=await step(client,h,s,action)
    await arrive(ss,cid)
    return s


async def approach(client,ss,pair):
    cid,h=pair;s=await read(client,h)
    assert s["smeltery174"]["eligible"]
    assert (await command(client,h,s,"down3")).status_code==409
    s=await step(client,h,s,"floor174:brief")
    for action in ("down","down2","floor174:inspect"):
        s=await travel(client,ss,pair,s,action)
    assert s["room"]==floor172.ROOM and s["smeltery174"]["inspected"]
    return await step(client,h,s,"floor174:mark")


async def forge(client,ss,pair,s):
    s=await travel(client,ss,pair,s,"down3")
    s=await travel(client,ss,pair,s,"floor174:station:forge174")
    s=await step(client,pair[1],s,"floor174:survey")
    return s


async def produce(client,h):
    book=await client.get("/crafting/book",headers=h)
    assert book.status_code==200,book.text
    r=await client.post("/crafting/provisions",headers=h,json={"recipe_id":"floor174_smelt_iron","version":book.json()["inventory_version"]})
    assert r.status_code==200,r.text
    return await read(client,h)


@pytest.mark.asyncio
async def test_two_players_share_paid_passage_and_restoration_not_personal_choices(test_client,monkeypatch):
    client,ss=test_client
    hub,pairs=await fixture(client,ss,("open","sealed",None),partial=True)
    a,b,new=pairs
    snew=await read(client,new[1])
    assert not snew["smeltery174"]["eligible"] and "clueText" not in snew["smeltery174"]
    assert (await command(client,new[1],snew,"floor174:brief")).status_code==409
    reject=await client.post("/hut/community",headers=a[1],json={"revision":7,"code":"unlock"})
    assert reject.status_code==409 and "сюжетные проходы" in reject.text
    sa,sb=await approach(client,ss,a),await approach(client,ss,b)
    assert sa["smeltery174"]["canUnlock"] and sb["smeltery174"]["canUnlock"]
    assert "свет" in sa["smeltery174"]["briefText"] and "печатью" in sb["smeltery174"]["briefText"]
    assert (await command(client,a[1],sa,"floor174:unlock")).status_code==409
    replies=await asyncio.gather(*(command(client,h,s,"floor174:unlock",floorQuote=s["smeltery174"]["quote"]) for (_,h),s in ((a,sa),(b,sb))))
    assert all(r.status_code==200 for r in replies),[(r.status_code,r.text) for r in replies]
    replay=await command(client,a[1],sa,"floor174:unlock",floorQuote=sa["smeltery174"]["quote"])
    assert replay.status_code==200
    sa,sb=[r.json() for r in replies]
    # Same operation once; personal acknowledged independently.
    async with ss() as db:
        house=await db.get(Hut,hub)
        room=await f.load_room(db,await db.get(Character,a[0]))
        assert house.shared_storage["marsh_ore"]==0 and house.shared_storage["rusty_nails"]==0
        assert room.unlock_progress["floor174_paid"]==f.COST and room.unlock_progress["old"]=="keep"
        assert house.season_chapter==3
        rows=(await db.scalars(select(Item).where(Item.hut_id==hub,Item.template_code=="marsh_ore"))).all()
        assert sum(r.quantity for r in rows if not r.genetics)==24-8
        assert sum(r.quantity for r in rows if r.genetics.get("unique"))==200
    sa,sb=await forge(client,ss,a,sa),await forge(client,ss,b,sb)
    assert not sa["smeltery174"]["restored"] and not sb["smeltery174"]["restored"]
    # At forge, first successful shared restoration debits one and second
    # command acknowledges the shared heat free of additional resources.
    replies=await asyncio.gather(*(command(client,h,s,"floor174:restore",floorQuote=s["smeltery174"]["restoreQuote"]) for (_,h),s in ((a,sa),(b,sb))))
    assert all(r.status_code==200 for r in replies),[(r.status_code,r.text) for r in replies]
    sa,sb=[r.json() for r in replies]
    assert all(s["smeltery174"]["restored"] and s["smeltery174"]["fired"] for s in (sa,sb))
    async with ss() as db:
        house=await db.get(Hut,hub)
        assert house.shared_storage["dry_branch"]==3
        assert (await f.load_room(db,await db.get(Character,a[0]))).stations["forge174_restored"]
        for cid,h in (a,b):
            c=await db.get(Character,cid)
            assert resident_location(c)[:2]==(f.ROOM,True)
            assert serialize_character_public(c,[],[])["room_location"]==f.ROOM
    assert not sb["smeltery174"]["produced"]
    sa=await produce(client,a[1])
    assert sa["smeltery174"]["produced"] and not sa["smeltery174"]["clue"]
    assert not (await read(client,b[1]))["smeltery174"]["produced"]
    assert (await command(client,a[1],sa,"floor174:clue")).status_code==409
    sa=await travel(client,ss,a,sa,"floor174:station:anvil174")
    sa=await step(client,a[1],sa,"floor174:clue")
    assert "запястье" in sa["smeltery174"]["clueText"]
    sa=await step(client,a[1],sa,"floor174:decision:question")
    assert (await command(client,a[1],sa,"floor174:decision:keep")).status_code==409
    for action in ("up3","up2","up"):
        sa=await travel(client,ss,a,sa,action)
    sa=await step(client,a[1],sa,"floor174:report")
    assert sa["smeltery174"]["reported"] and "сугроба" in sa["smeltery174"]["reportText"]
    again=await step(client,a[1],sa,"floor174:report")
    assert again["revision"]==sa["revision"]
    async with ss() as db:
        hero=await db.get(Character,a[0]);peer=await db.get(Character,b[0])
        assert hero.narrative["story174_sentinel"]=="preserved"
        assert hero.narrative[grave173.KEY]["ending"]=="open"
        assert peer.narrative[grave173.KEY]["ending"]=="sealed"
        assert not f.personal(peer.narrative)["clue"] and not f.personal(peer.narrative)["reported"]
    monkeypatch.setattr(settings,"enable_floor174",False)
    sb=await read(client,b[1]);assert sb["room"]==floor172.ROOM
    assert not sb["smeltery174"]["enabled"]
    async with ss() as db:
        hero=await db.get(Character,b[0])
        assert hero.room_location==floor172.ROOM and f.personal(hero.narrative)["fired"]
        assert (await f.load_room(db,hero)).is_unlocked


@pytest.mark.asyncio
async def test_paid_room_one_player_retains_old_progress_disable_floor2(test_client,monkeypatch):
    client,ss=test_client
    hub,(pair,)=await fixture(client,ss,("release",),opened=True,partial=True)
    cid,h=pair
    s=await approach(client,ss,pair)
    assert "чужого долга" in s["smeltery174"]["briefText"]
    assert s["smeltery174"]["opened"] and s["smeltery174"]["cost"]==[]
    # No repeated deduction even when explicit unlock is forced on an older paid state.
    old=await step(client,h,s,"floor174:unlock")
    assert old["revision"]==s["revision"]
    s=await forge(client,ss,pair,old)
    assert (await command(client,h,s,"walk",goal=[130,750])).status_code==409
    async with ss() as db:
        hero=await db.get(Character,cid)
        assert (await db.get(Hut,hub)).shared_storage=={"marsh_ore":5,"rusty_nails":4,"dry_branch":4}
        assert hero.narrative[grave173.KEY]["rewarded"]
        assert hero.narrative[f.KEY]["visited"]
    # Toggle second floor, which disables third automatically, and actual
    # startup drainage returns directly to cellar instead of a disabled room.
    monkeypatch.setattr(settings,"enable_floor172",False)
    async with ss() as db: assert await f.evacuate_all(db)>=1
    s=await read(client,h)
    assert s["room"]=="cellar_1" and not s["smeltery174"]["enabled"]
    async with ss() as db:
        hero=await db.get(Character,cid)
        assert f.personal(hero.narrative)["surveyed"] and (await f.load_room(db,hero)).is_unlocked

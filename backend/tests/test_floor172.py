"""Floor 2 native commands and shared unlock using only disposable PostgreSQL."""
from __future__ import annotations

import asyncio
import time
import uuid
from copy import deepcopy
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import floor172 as f, mire063, ridge067
from app.domains.world.navigation_030 import DEFAULT_BUTCHERY_2_NAVMESH as nav
from app.domains.hut.service import resident_location, serialize_character_public
from app.models.game import Character,Hut,HutRoom,Item,ItemRarity,ItemCategory
from .test_package5_integration import test_client


@pytest.fixture(autouse=True)
def switch(monkeypatch):
    monkeypatch.setattr(settings,"enable_floor172",True)
    monkeypatch.setattr(settings,"enable_coop157",False)
    monkeypatch.setattr(settings,"enable_coop156",False)
    monkeypatch.setattr(settings,"app_env","development")


def test_actual_geometry_and_payment_contract():
    for a in nav.waypoints.values():
        assert nav.is_point_walkable(a)
        for b in nav.waypoints.values():
            path=nav.find_path(a,b)
            assert path and all(nav.segment_clear(u,v) for u,v in zip(path,path[1:]))
    for blocked in [(125,735),(380,725),(100,820),(430,615),(150,660),(30,770)]:
        assert not nav.is_point_walkable(blocked)
    rows=f.payment({"dry_branch":14,"bast":5,"wolf_fang":2,"rusty_nails":1},
                   {"dry_branch":6,"bast":5,"rusty_nails":5},{"rusty_nails":1})
    by={r["code"]:r for r in rows}
    assert by["wolf_fang"]["needed"]==2
    assert by["rusty_nails"]=={"code":"rusty_nails","name":"Ржавые гвозди","needed":6,"stock":1,"owned":5,
                              "fromShared":1,"fromOwn":5,"credit":0,"missing":0}
    assert f.payment({},{"rusty_nails":9},{"rusty_nails":1})[-1]["credit"]==1
    assert f.payment({},{"rusty_nails":9},{"rusty_nails":1})[-1]["missing"]==0


def mire_record():
    s=mire063.initial()
    s.update(status="complete",rewardStatus="granted",episode="sluice",discovered=True,
             clues=[*mire063.REQUIRED],defeated=["bog_wraith",mire063.BOSS],
             atHut=True,decision="restore",readyForNext=True)
    return s


async def identity(client):
    r=await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51+1,"dev_name":"QA172"})
    assert r.status_code==200,r.text
    data=r.json()
    return uuid.UUID(data["snapshot"]["me"]["id"]),{"Authorization":"Bearer "+data["access_token"]}


async def fixture(client,ss,stages=("mire","mire"),*,opened=False,partial=False,prepared=False):
    players=[await identity(client) for _ in stages]
    async with ss() as db:
        house=Hut(name="Butchery QA",season_chapter=2 if opened else 1,shared_storage={"dry_branch":14,"bast":5,"wolf_fang":2,"rusty_nails":1},
                  world_flags={"keep":"unchanged","community_rev":7})
        db.add(house);await db.flush()
        for room in game_data_manager.current.onboarding.starter_hut.rooms:
            db.add(HutRoom(hut_id=house.id,room_code=room.room_code,is_unlocked=room.is_unlocked_by_default or room.room_code=="cellar_1" or opened and room.room_code==f.ROOM,
                           unlock_progress={"rusty_nails":1} if partial and room.room_code==f.ROOM else {},stations=dict(room.default_stations)))
        for n,((cid,_),stage) in enumerate(zip(players,stages)):
            char=await db.get(Character,cid)
            char.hut_id=house.id
            char.name=f"QA172 {n}"
            if stage!="new":
                char.onboarding_step=5
                char.customization_completed=True
                char.narrative={"version":"0.3.0","resident":True,"room":"cellar_1" if prepared else "izba",
                                "position":[380,791] if prepared else [185,765],"road_count":1,"revision":0,
                                "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]}}
                char.room_location=char.narrative["room"]
                char.pos_x,char.pos_y=[char.narrative["position"][0]/540,char.narrative["position"][1]/960]
                if stage in {"mire","ridge"}:
                    char.narrative={**char.narrative,mire063.KEY:mire_record(),"mire060":{"state":"goal","clue":True,"outcome":"A_FULL"}}
                    if stage=="ridge":
                        state=ridge067.initial("restore")
                        state.update(step="complete",bossDefeated=True,choice="silent",rewardGranted=True,clues=[*ridge067.CLUES])
                        char.narrative={**char.narrative,ridge067.KEY:state}
                if prepared:
                    char.narrative={**char.narrative,f.KEY:{"briefed":True,"marked":True}}
            for code,qty in {"dry_branch":8,"bast":6,"rusty_nails":7}.items():
                db.add(Item(hut_id=house.id,owner_char_id=cid,template_code=code,quantity=qty,
                            category=ItemCategory.RESOURCE,genetics={},rarity=ItemRarity.COMMON))
            db.add(Item(hut_id=house.id,owner_char_id=cid,template_code="bast",quantity=100,
                        category=ItemCategory.RESOURCE,genetics={"unique":True},rarity=ItemRarity.COMMON))
        await db.commit()
        return house.id,players


async def read(c,h):
    r=await c.get("/v030/snapshot",headers=h)
    assert r.status_code==200,r.text
    return r.json()


async def command(c,h,s,action,**kw):
    return await c.post("/v030/command",headers=h,json={"revision":s["revision"],"action":action,**kw})


async def step(c,h,s,action,**kw):
    r=await command(c,h,s,action,**kw)
    assert r.status_code==200,(action,r.text)
    return r.json()


async def arrive(ss,cid):
    # Fast-forward only server test walking clock after accepted path. No story writes.
    async with ss() as db:
        ch=await db.get(Character,cid)
        ch.narrative={**ch.narrative,"arrive_at":0}
        await db.commit()


@pytest.mark.asyncio
async def test_story_sequence_open_navigation_reconnect_and_flag_off(test_client,monkeypatch):
    client,ss=test_client
    hut,players=await fixture(client,ss,("new","before","ridge"),opened=True)
    for cid,h in players[:2]:
        s=await read(client,h)
        assert not s["butchery172"]["eligible"]
        assert (await command(client,h,s,"down2")).status_code==409
        assert (await command(client,h,s,"floor172:brief")).status_code==409
    cid,h=players[2]
    s=await read(client,h)
    assert s["butchery172"]["open"] and s["butchery172"]["eligible"]
    s=await step(client,h,s,"floor172:brief")
    assert s["butchery172"]["briefed"] and "Переправа снова у людей благодаря тебе" in s["butchery172"]["briefText"]
    s=await step(client,h,s,"down");await arrive(ss,cid)
    assert s["room"]=="cellar_1"
    assert (await command(client,h,s,"down2")).status_code==409
    s=await step(client,h,s,"floor172:mark");await arrive(ss,cid)
    assert s["butchery172"]["marked"] and not s["butchery172"]["cost"]
    s=await step(client,h,s,"down2");await arrive(ss,cid)
    assert s["room"]==f.ROOM and s["butchery172"]["visited"]
    assert s["position"]==[402,647]
    assert (await command(client,h,s,"walk",goal=[125,735])).status_code==409
    assert (await command(client,h,s,"floor172:read")).status_code==409
    s=await step(client,h,s,"floor172:inspect");await arrive(ss,cid)
    s=await step(client,h,s,"floor172:read")
    assert "нижний ярус" in s["butchery172"]["ledgerText"]
    s=await step(client,h,s,"floor172:decision:question")
    assert (await command(client,h,s,"floor172:decision:share")).status_code==409
    same=await read(client,h)
    assert same["room"]==f.ROOM and same["butchery172"]["decision"]=="question"
    s=await step(client,h,s,"floor172:station:vat172");await arrive(ss,cid)
    async with ss() as db:
        char=await db.get(Character,cid);room=await f.load_room(db,char)
        assert f.can_use_station(char,room,"vat172")
        assert not f.can_use_station(char,room,"table172")
        assert resident_location(char)[:2]==(f.ROOM,True)
    s=await step(client,h,s,"up2");await arrive(ss,cid)
    s=await step(client,h,s,"up");await arrive(ss,cid)
    s=await step(client,h,s,"floor172:report")
    assert s["butchery172"]["completed"]
    same=await step(client,h,s,"floor172:report")
    assert same["revision"]==s["revision"]
    # Revisit without charging/replaying, then safely turn the feature off.
    s=await step(client,h,s,"down");await arrive(ss,cid)
    s=await step(client,h,s,"down2");await arrive(ss,cid)
    monkeypatch.setattr(settings,"enable_floor172",False)
    s=await read(client,h)
    assert s["room"]=="cellar_1" and not s["butchery172"]["enabled"]
    async with ss() as db:
        hero=await db.get(Character,cid)
        assert hero.room_location=="cellar_1" and hero.narrative[f.KEY]["reported"]
        assert hero.narrative[ridge067.KEY]["rewardGranted"]
        assert (await db.get(Hut,hut)).shared_storage=={"dry_branch":14,"bast":5,"wolf_fang":2,"rusty_nails":1}


@pytest.mark.asyncio
async def test_atomic_shared_unlock_quote_partial_protection_and_isolation(test_client):
    client,ss=test_client
    hut,players=await fixture(client,ss,prepared=True,partial=True)
    outsider,other=await fixture(client,ss,("mire",),prepared=True)
    (a,ha),(b,hb)=players
    c,hc=other[0]
    sa,sb,sc=await asyncio.gather(read(client,ha),read(client,hb),read(client,hc))
    qa,qb=sa["butchery172"]["quote"],sb["butchery172"]["quote"]
    assert sa["butchery172"]["canUnlock"] and sb["butchery172"]["canUnlock"]
    assert (await command(client,ha,sa,"floor172:unlock")).status_code==409
    assert (await command(client,hc,sc,"floor172:unlock",floorQuote=qa)).status_code==409
    aa,bb=await asyncio.gather(command(client,ha,sa,"floor172:unlock",floorQuote=qa),command(client,hb,sb,"floor172:unlock",floorQuote=qb))
    assert aa.status_code==bb.status_code==200
    assert aa.json()["butchery172"]["open"] and bb.json()["butchery172"]["open"]
    async with ss() as db:
        house=await db.get(Hut,hut); assert house.world_flags["community_rev"]==8 and house.world_flags["keep"]=="unchanged"
        assert not any(house.shared_storage.values())
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut,HutRoom.room_code==f.ROOM))
        assert room.is_unlocked and room.unlock_progress["rusty_nails"]==1
        items=(await db.scalars(select(Item).where(Item.owner_char_id.in_([a,b]),Item.hut_id==hut))).all()
        counts={}
        for i in items:
            if i.genetics.get("unique"):
                assert i.quantity==100
            else:
                counts[i.template_code]=counts.get(i.template_code,0)+i.quantity
        assert counts=={"dry_branch":10,"bast":7,"rusty_nails":9}
        assert (await db.get(Hut,outsider)).shared_storage["dry_branch"]==14
    sa,sb=await asyncio.gather(read(client,ha),read(client,hb))
    sa=await step(client,ha,sa,"down2");await arrive(ss,a)
    async with ss() as db:
        ca=await db.get(Character,a);cb=await db.get(Character,b)
        assert resident_location(ca)[:2]==(f.ROOM,True)
        assert resident_location(cb)[:2]==("cellar_1",True)
    sb=await step(client,hb,sb,"down2");await arrive(ss,b)
    async with ss() as db:
        ca=await db.get(Character,a);cb=await db.get(Character,b)
        assert resident_location(ca)[:2]==resident_location(cb)[:2]==(f.ROOM,True)
        assert serialize_character_public(ca,{str(a),str(b)})["room_location"]==f.ROOM
        assert "floor172" not in serialize_character_public(ca,{str(a),str(b)})

import asyncio
import time
import uuid
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import survival as s
from app.domains.world.navigation_030 import DEFAULT_CELLAR_1_NAVMESH as room
from app.models.game import Character, Hut, Item, ItemCategory
from tests.test_package5_integration import test_client


def test_floor_and_collision():
    assert not room.is_point_walkable((290,660))
    assert not room.is_point_walkable((258,710))
    assert not room.is_point_walkable((165,777))
    for a in room.waypoints.values():
        for b in room.waypoints.values():
            path = room.find_path(a,b)
            assert path and all(room.segment_clear(x,y) for x,y in zip(path,path[1:]))


def test_catalog_and_cooldown():
    assert list(Counter(e["location"] for e in s.catalog.values()).values()) == [16,10,8,6]
    for area in s.areas:
        for phase in ["day","night"]:
            trip = dict(area=area,phase=phase,visited=[])
            available = s.pool({},trip,100)
            assert available
            if len(available)>1:
                assert available[0] not in s.pool({"recent":[[available[0]["id"]]]},trip,100)
    for event in s.catalog.values():
        assert len(event["choices"]) >= 2 and event["danger_signs"]
        for choice in event["choices"]:
            assert s.warning(choice)
            assert s.cost({},choice)>=0
            assert all(set(o.get("loot_gain",[]))<=s.materials.keys() for o in choice["possible_outcomes"])


@pytest.mark.asyncio
async def test_every_outcome(monkeypatch):
    async def empty(*args):
        return [SimpleNamespace(category=ItemCategory.RESOURCE,quantity=8,template_code=k,equipped_slot=None)
                for k in ("dry_branch","bast")]
    monkeypatch.setattr(s,"inventory",empty)
    n=0
    for e in s.catalog.values():
        for c in e["choices"]:
            for o in c["possible_outcomes"]:
                char=SimpleNamespace(hp=100,max_hp=100,stamina=80,max_stamina=100,traits={})
                edge=dict(area=e["location"],phase="night",bag={},stock={"dry_branch":8,"bast":8})
                with patch.object(s.random,"choices",return_value=[o]), patch.object(s.random,"random",return_value=1):
                    await s.resolve(None,char,{},edge,c)
                assert 0<char.hp<=100 and 0<=char.stamina<=100 and edge["event"] is None
                n+=1
    print("simulated",n)


@pytest.mark.asyncio
async def test_survival_transactions(test_client,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    auth=(await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json()
    headers={"Authorization":"Bearer "+auth["access_token"]}
    cid=uuid.UUID(auth["snapshot"]["me"]["id"])
    async def send(rev,action,status=200):
        r=await client.post("/v030/command",headers=headers,json={"revision":rev,"action":action})
        assert r.status_code==status,r.text
        return r.json()
    async def snapshot():
        return (await client.get("/v030/snapshot",headers=headers)).json()
    async with sessions() as db:
        c=await db.get(Character,cid)
        # Explicit starting tier: other integration fixtures may have paid a lower floor.
        house=await db.get(Hut,c.hut_id)
        house.season_chapter=1
        c.onboarding_step=5
        c.narrative={"room":"cellar_1","position":[290,660],"resident":True}
        c.hp=84
        c.stamina=45
        db.add(Item(owner_char_id=cid,hut_id=c.hut_id,template_code="dry_branch",category=ItemCategory.RESOURCE,quantity=2))
        await db.commit()
    assert (await snapshot())["position"]==[309,806]
    assert (await send(0,"up"))["room"]=="izba"
    await send(1,"depart:bad",409)
    await send(1,"depart:ancient_sanctum",409)
    state=await send(1,"depart")
    assert state["edge"]["hp"]==84 and state["edge"]["energy"]==45
    results=await asyncio.gather(send(2,"explore"),send(2,"explore"))
    assert results[0]["edge"]==results[1]["edge"] and results[0]["edge"]["energy"]==42
    assert (await send(2,"home"))["revision"]==3
    async with sessions() as db:
        c=await db.get(Character,cid)
        edge={**c.narrative["edge"],"event":"PROP_042_EVT_OE_01"}
        c.narrative={**c.narrative,"edge":edge}
        c.stamina=5
        await db.commit()
    projected=(await snapshot())["edge"]["event"]["choices"]
    assert all("risk" not in p and "possible_outcomes" not in p for p in projected)
    await send(3,"c1",409)
    assert (await snapshot())["edge"]["energy"]==5
    with patch.object(s.random,"choices",return_value=[{"poison":{"duration_expeditions":1},"stamina_loss":10}]):
        next_state=await send(3,"c2")
    assert next_state["edge"]["stock"]["dry_branch"]==1 and next_state["edge"]["sick"]
    assert next_state["edge"]["energy"]==0
    empty = await send(4,"home")
    assert empty["returnSummary"] == dict(revision=5,location="Заросшая опушка",
        loot=[],defeated=False,lostOnReturn=0,credited=False,
        journey=dict(visited=1,hpLost=0,staminaSpent=8,spent={"dry_branch":1}))
    assert (await snapshot())["returnSummary"] == empty["returnSummary"]
    async with sessions() as db:
        c=await db.get(Character,cid)
        c.hp=5
        c.stamina=50
        await db.commit()
    assert (await send(5,"depart"))["edge"]["sick"]
    async with sessions() as db:
        c=await db.get(Character,cid)
        edge={**c.narrative["edge"],"event":"PROP_042_EVT_OE_01","visited":["PROP_042_EVT_OE_01"],
              "bag":{"bast":dict(name="Лыко",qty=6,category="RESOURCE"),
                     "rune_key":dict(name="Ключ",qty=1,category="QUEST")}}
        c.narrative={**c.narrative,"edge":edge}
        await db.commit()
    with patch.object(s.random,"choices",return_value=[{"wound":{"hp_loss":12}}]):
        results=await asyncio.gather(send(6,"c1"),send(6,"c1"))
    assert all(not r["edge"] and r["revision"]==7 and r["recover"] for r in results)
    receipt=results[0]["returnSummary"]
    assert results[1]["returnSummary"]==receipt
    assert receipt["revision"]==7 and receipt["defeated"] and receipt["lostOnReturn"]==3
    assert receipt["journey"]==dict(visited=1,hpLost=5,staminaSpent=9,spent={})
    assert {row["code"]:row["quantity"] for row in receipt["loot"]} == {"bast":3, "rune_key":1}
    await send(7,"depart",409)
    async with sessions() as db:
        qty={i.template_code:i.quantity for i in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()}
        assert qty["bast"]==3 and qty["rune_key"]==1 and qty["dry_branch"]==1
        c=await db.get(Character,cid)
        c.narrative={**c.narrative,"recover_until":int(time.time())-1}
        await db.commit()
    assert (await send(7,"rest"))["recover"]==0
    assert (await send(8,"depart"))["edge"]["hp"]>=50
    async with sessions() as db:
        c=await db.get(Character,cid)
        c.narrative={**c.narrative,"edge":dict(visited=["fallen_birch"],key=False,
            bag={"bast":dict(name="Лыко",qty=4,category="RESOURCE")},notice="Назад")}
        await db.commit()
    assert not (await snapshot())["edge"].get("area")
    await asyncio.gather(send(9,"home"),send(9,"home"))
    async with sessions() as db:
        assert await db.scalar(select(Item.quantity).where(Item.owner_char_id==cid,Item.template_code=="bast"))==7


@pytest.mark.asyncio
async def test_solo_breach_and_repair(test_client,monkeypatch):
    from app.models.game import HutPhase, NightDuty
    from app.domains.combat.service import resolve_siege_wave_for_hut
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    auth=(await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json()
    cid=uuid.UUID(auth["snapshot"]["me"]["id"])
    async with sessions() as db:
        from app.domains.hut.service import _allocate_hut_with_lock
        solo=await _allocate_hut_with_lock(db,0)
        solo.phase=HutPhase.NIGHT
        solo.door_hp=1
        solo.shared_storage={"dry_branch":1,"bast":6}
        char=await db.get(Character,cid)
        char.hut_id=solo.id
        char.onboarding_step=5
        char.night_duty=NightDuty.WATCH_GUARD
        char.hp=2
        await db.commit()
        result=await resolve_siege_wave_for_hut(db,solo.id,21)
        assert result["door_hp"]==0 and result["plundered"]["bast"]>0
        assert char.hp>=1 and solo.shared_storage["dry_branch"]==1
        assert (await resolve_siege_wave_for_hut(db,solo.id,21))["skipped"]
    res=await client.post("/hut/community",headers={"Authorization":"Bearer "+auth["access_token"]},
                          json={"revision":0,"code":"reinforce"})
    assert res.status_code==409
    headers={"Authorization":"Bearer "+auth["access_token"]}
    current=(await client.get("/hut/snapshot",headers=headers)).json()["hut"]
    assert current["door_hp"]==0 and current["shared_storage"]["dry_branch"]==1
    assert current["world_flags"]["community_rev"]==1
    res=await client.post("/hut/community",headers=headers,
                          json={"revision":current["world_flags"]["community_rev"],"code":"reinforce"})
    assert res.status_code==200,res.text
    assert res.json()["snapshot"]["hut"]["door_hp"]==15


@pytest.mark.asyncio
async def test_chain_paths(monkeypatch):
    async def inventory(*_):
        return [SimpleNamespace(category=ItemCategory.RESOURCE,quantity=20,template_code=k,equipped_slot=None)
                for k in ("dry_branch","bast")]
    monkeypatch.setattr(s, "inventory", inventory)
    for chain in s.trails["chains"]:
        raw = {}
        hero = SimpleNamespace(hp=100,max_hp=100,stamina=100,max_stamina=100,traits={},biography_log=[])
        for step in chain["stages"]:
            event = s.catalog[step["event_ref"]]
            assert step["location"] == event["location"]
            trip = dict(area=event["location"],phase=next(t for t in ("day","night") if t in event["spawn_conditions"]["time_of_day"]),visited=[],bag={},stock=s.stock(await inventory()))
            assert event in s.pool(raw,trip,97)
            choice,outcome = next((c,o) for c in event["choices"] for o in c["possible_outcomes"]
                                  if step["sets_flag"] in o.get("set_flags",[]) and o["chance"]>0)
            trip["event"] = event["id"]
            with patch.object(s.random, "choices",return_value=[outcome]),patch.object(s.random,"random",return_value=1):
                await s.resolve(None,hero,raw,trip,choice)
            assert event not in s.pool(raw,trip,97)
        assert list(s.tracks(raw)) == [chain["title"]+" · Завершено"]
        assert len(hero.biography_log)==len(chain["stages"])


def test_delayed_once():
    raw = dict(trail_flags=list(s.effects),version="0.3.0",narrative={"elder_trust":12})
    trip = dict(bag={})
    for n in range(1,9):
        raw["journeys"] = n
        s.after_trip(raw, trip)
        assert len(raw["trail_applied"])==sum(e["delay_expeditions"]<n for e in s.effects.values())
    assert raw["narrative"]["elder_trust"]==-8 and raw["alarm"] and raw["fever"]
    assert {k:i["qty"] for k,i in trip["bag"].items()}=={"wolf_sinew":1,"bog_amber":1}
    assert all(x["item_id"] in s.materials for entries in s.rare.values() for x in entries)


@pytest.mark.asyncio
async def test_locked_roll_and_delayed_reward(test_client,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    auth=(await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json()
    headers={"Authorization":"Bearer "+auth["access_token"]}
    cid=uuid.UUID(auth["snapshot"]["me"]["id"])
    async def send(rev,action):
        response=await client.post("/v030/command",headers=headers,json={"revision":rev,"action":action})
        assert response.status_code==200,response.text
        return response.json()
    async with sessions() as db:
        c=await db.get(Character,cid)
        c.onboarding_step=5
        event="PROP_042_EVT_OE_01"
        c.narrative=dict(resident=True,trail_due={"PROP_042_DELAYED_MIKULA_RETURN":1},
            edge=dict(area="overgrown_edge",phase="day",event=event,visited=[event],bag={},sick=False,
                      notice="",stock={"dry_branch":0,"bast":0}))
        await db.commit()
    def first(options,**kwargs):
        return [options[0]]
    with patch.object(s.random,"choices",side_effect=first) as roll,patch.object(s.random,"random",return_value=0):
        a,b=await asyncio.gather(send(0,"c1"),send(0,"c1"))
        assert a["edge"]==b["edge"] and roll.call_count==2  # outcome and one rare item
        assert (await client.get("/v030/snapshot",headers=headers)).json()["edge"]==a["edge"]
        await send(0,"c1")
        assert roll.call_count==2
    await asyncio.gather(send(1,"home"),send(1,"home"))
    async with sessions() as db:
        qty=Counter()
        for i in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all():
            qty[i.template_code]+=i.quantity
        assert qty["bog_amber"]==2 and qty["wolf_sinew"]==1

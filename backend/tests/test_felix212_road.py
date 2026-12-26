"""Felix roadside encounters use the existing optional road scene and receipt."""
from copy import deepcopy
from types import SimpleNamespace
import asyncio
import uuid

import pytest
from sqlalchemy import text
from fastapi import HTTPException

from app.core.config import settings
from app.domains.world import felix212 as f, asides129, expedition, survival
from app.models.game import Character
from .test_package5_integration import test_client
from .test_mire060 import make_hero,game_view,command,ok
from .test_adventure164 import seed_trip


def setup(scene, *, ghost=False):
    char=SimpleNamespace(id=uuid.uuid4(),narrative={},hp=80,stamina=50,max_stamina=100)
    raw={"journeys":4,f.KEY:{"dead":ghost}}
    edge={"asides129":True,"solved":1,"bag":{k:{"qty":5,"name":k} for k in survival.materials}}
    f.opened(raw,scene);edge[asides129.SCENE]=scene["id"]
    return char,raw,edge


def test_catalogue_all_30_scenes_choices_flags_and_observed_variant():
    rows=list(f.catalogue().values())
    assert len(rows)==30 and len([r for r in rows if r.get("ghost")])==1
    assert {r["region"] for r in rows}=={r["id"] for r in expedition.regions}
    assert len({r["title"] for r in rows})==30
    variants=0
    for scene in rows:
        assert len({c["id"] for c in scene["choices"]})==len(scene["choices"])>=3
        assert len({c["result"] for c in scene["choices"]})==len(scene["choices"])
        for choice in scene["choices"]:
            char,raw,edge=setup(scene,ghost=bool(scene.get("ghost")))
            # Any hidden "repay" option is tested only with actual debt and bag resource.
            raw[f.KEY]["debts"]=2
            public=f.present(raw,edge,scene)
            assert all(set(c)=={"id","label","stamina_cost"} for c in public["choices"])
            a=f.action_id(scene,choice);assert len(a)<=64
            assert a in {c["id"] for c in public["choices"]}
            before=deepcopy(raw)
            result=f.choose(char,raw,edge,scene,a)
            assert result==choice["result"] or choice.get("variants")
            assert f.current(raw,edge,scene["region"]) is None
            assert f.read(raw)["seen"]==f.read(before)["seen"]
            for key in (*choice.get("loot",{}),*choice.get("cost",{})):
                assert key in survival.materials
            for variant in choice.get("variants",[]):
                variants+=1
                char,raw,edge=setup(scene);raw[f.KEY].update(variant["when"])
                raw[f.KEY]["debts"]=max(2,raw[f.KEY].get("debts",0))
                assert f.choose(char,raw,edge,scene,a)==variant["result"]
    assert variants==8


def test_shared_lifetime_flag_contract_and_no_resurrection(monkeypatch):
    ch=SimpleNamespace(narrative={"other":{"untouched":True}})
    f.apply_flags(ch,["felix_saved:funeral:S01_A","felix_trusted:funeral:S01_A"])
    state=f.read(ch.narrative);assert state["rescues"]==1 and state["trust"]==5
    f.apply_flags(ch,["FELIX212_RESCUED:funeral:S01_A","felix_trusted:funeral:S01_A"])
    assert f.read(ch.narrative)==state
    f.apply_flags(ch,["felix_debt:tale:X1","felix_betrayed:tale:X1","felix_crime:tale:X1"])
    state=f.read(ch.narrative);assert state["betrayals"]==state["grudges"]==state["crimes"]==state["debts"]==1
    f.apply_flags(ch,["felix_debt_paid:tale:X2","felix_dead:tale:X2"])
    state=f.read(ch.narrative);assert state["dead"] and state["debts"]==0
    f.apply_flags(ch,["felix_saved:impossible:X3"]);assert f.read(ch.narrative)==state
    assert ch.narrative["other"]=={"untouched":True}
    # Old and malformed saves cannot accidentally acquire death or trust.
    assert not f.read({f.KEY:{"trust":True,"dead":"true"}})["dead"]
    assert f.read({f.KEY:{"trust":True}})["trust"]==0


def test_deterministic_rotation_gate_rare_ghost(monkeypatch):
    monkeypatch.setattr(settings,"enable_fate212",True)
    monkeypatch.setattr(settings,"enable_fate201",True)
    ch=SimpleNamespace(id=uuid.UUID(int=22),hp=80)
    edge={"asides129":True,"solved":1}
    region="REG_045_BLACKWOODS"
    found=[]
    for turn in range(1000):
        raw={"journeys":turn}
        row=f.offer(ch,raw,edge,region)
        assert f.offer(ch,raw,edge,region)==row
        if row:found.append(row["id"])
    assert len(set(found))==4 and 250<len(found)<450
    # Current encounter drains after feature disabled, never rerolls.
    row=f.catalogue()[found[0]];raw={"journeys":4}
    f.opened(raw,row);opened={**edge,asides129.SCENE:row["id"]}
    monkeypatch.setattr(settings,"enable_fate212",False)
    assert f.current(raw,opened,region)==row
    assert f.offer(ch,raw,edge,region) is None
    monkeypatch.setattr(settings,"enable_fate212",True)
    assert f.offer(ch,{"journeys":5,f.KEY:raw[f.KEY]},edge,region) is None
    raw["journeys"]=50;raw[f.KEY]["dead"]=True
    assert f.offer(ch,raw,edge,region) is None
    ghost_count=0
    for turn in range(50,1050):
        raw["journeys"]=turn
        offered=f.offer(ch,raw,edge,"REG_045_ABANDONED_GRAVEYARD")
        if offered:
            assert offered.get("ghost");ghost_count+=1
    assert 10<ghost_count<60
    raw[f.KEY]["ghostSeen"]=True
    assert all(f.offer(ch,{**raw,"journeys":n},edge,"REG_045_ABANDONED_GRAVEYARD") is None for n in range(50,150))


async def place(sessions,cid,target):
    """Fixture prepares an ordinary solved regional path, selects a real valid
    journey ordinal by the deterministic server roll, never seeds NPC outcomes."""
    scene=f.catalogue()[target]
    await seed_trip(sessions,cid,scene,open_scene=False)
    async with sessions() as db:
        char=await db.get(Character,cid)
        raw=deepcopy(char.narrative)
        for turn in range(max(raw["journeys"],f.read(raw)["lastAt"]+2),5000):
            raw["journeys"]=turn
            offer=f.offer(char,raw,raw["edge"],scene["region"])
            if offer and offer["id"]==target:
                break
        else:raise AssertionError("deterministic offer unavailable")
        char.narrative=raw
        await db.commit()
    return scene


@pytest.mark.asyncio
async def test_real_native_road_rescue_death_ghost_memory_replay(test_client,monkeypatch):
    client,sessions=test_client
    for k,v in dict(app_env="development",enable_fate201=True,enable_fate212=True,
        enable_decision_memory196=True,five_sparks153_enabled=True,enable_adventure164=True,
        fate201_secret="local-felix-road-test-only-long-persistent").items():
        monkeypatch.setattr(settings,k,v)
    cid,h=await make_hero(client,sessions,roads=8,arm=True)
    for target,choice in (("felix212_pole","reach"),("felix212_root","leave"),("felix212_ghost","remember")):
        scene=await place(sessions,cid,target)
        status=await game_view(client,h)
        assert status["edge"]["aside129"]["id"]==asides129.OPEN
        repeated=await game_view(client,h)
        assert repeated["edge"]["aside129"]==status["edge"]["aside129"]
        opened=await ok(client,h,status,asides129.OPEN)
        assert opened["edge"]["event"]["id"]==scene["id"].upper()
        assert opened["edge"]["event"].get("portrait") == ("felix214/ghost.webp" if scene.get("ghost") else "felix214/portrait.webp")
        assert "flags" not in opened["edge"]["event"]
        assert all(set(c)=={"id","label","stamina_cost"} for c in opened["edge"]["event"]["choices"])
        action=f.action_id(scene,{"id":choice})
        # Flag disable does not invalidate this admitted scene; retry replay identical.
        monkeypatch.setattr(settings,"enable_fate212",False)
        replies=await asyncio.gather(*(command(client,h,opened["revision"],action) for _ in range(2)))
        assert all(r.status_code==200 for r in replies),[r.text for r in replies]
        a,b=[r.json() for r in replies];assert a["revision"]==b["revision"]==opened["revision"]+1
        assert a["edge"]["decisionResult163"]==b["edge"]["decisionResult163"]
        monkeypatch.setattr(settings,"enable_fate212",True)
        async with sessions() as db:
            ch=await db.get(Character,cid);state=f.read(ch.narrative)
            memory=(await db.execute(text("""SELECT result,repeat_count FROM shron_memory196
              WHERE user_id=:u AND story_id='felix212' AND decision_id=:a"""),{"u":ch.user_id,"a":action})).mappings().one()
            assert memory["repeat_count"]==1 and memory["result"]
            if target.endswith("pole"):assert state["rescues"]==1 and not state["dead"]
            elif target.endswith("root"):assert state["dead"] and state["betrayals"]==1
            else:assert state["dead"] and state["ghostSeen"] and state["rescues"]==1
        await ok(client,h,a,"home")
    async with sessions() as db:
        ch=await db.get(Character,cid)
        assert set(f.read(ch.narrative)["seen"])=={"felix212_pole","felix212_root","felix212_ghost"}

@pytest.mark.asyncio
async def test_real_native_choice_hides_unaffordable_and_bag_cost_reward_once(test_client,monkeypatch):
    client,sessions=test_client
    for k,v in dict(app_env="development",enable_fate201=True,enable_fate212=True,
        enable_decision_memory196=True,five_sparks153_enabled=True,enable_adventure164=True,
        fate201_secret="local-felix-road-test-only-long-persistent").items():
        monkeypatch.setattr(settings,k,v)
    cid,h=await make_hero(client,sessions,roads=8,arm=True)
    scene=await place(sessions,cid,"felix212_basket")
    status=await game_view(client,h)
    opened=await ok(client,h,status,asides129.OPEN)
    action=f.action_id(scene,{"id":"mend"})
    assert action not in {c["id"] for c in opened["edge"]["event"]["choices"]}
    rejected=await command(client,h,opened["revision"],action)
    assert rejected.status_code==409
    # Fixture adds one already-collected material to the same road bag; never
    # fabricate this NPC choice, grant, receipt or memory. Real route resolver
    # consumes that material, produces reward and persists one accepted action.
    async with sessions() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        survival.add_material(raw["edge"],"bast",1);ch.narrative=raw
        await db.commit()
    reopened=await game_view(client,h)
    assert action in {c["id"] for c in reopened["edge"]["event"]["choices"]}
    replies=await asyncio.gather(*(command(client,h,reopened["revision"],action) for _ in range(2)))
    assert all(r.status_code==200 for r in replies),[r.text for r in replies]
    a,b=[r.json() for r in replies]
    changes=a["edge"]["decisionResult163"]["changes"]
    assert a["edge"]["decisionResult163"]==b["edge"]["decisionResult163"]
    assert {(c["code"],c["delta"]) for c in changes if c["kind"]=="bag"}=={("bast",-1),("bog_amber",1)}
    async with sessions() as db:
        ch=await db.get(Character,cid)
        assert f.read(ch.narrative)["trust"]==2
        assert ch.narrative["edge"]["bag"]["bog_amber"]["qty"]==1
        assert not ch.narrative["edge"]["bag"].get("bast")

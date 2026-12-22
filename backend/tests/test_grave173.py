"""Last Hearth IV contracts through the real native API and disposable PG.

Previous-chapter saves/equipment are explicit fixtures; no item or HP grants
during the new chapter. The player chooses graph actions and native combat turns.
"""
from __future__ import annotations

import asyncio
from copy import deepcopy
import time
from types import SimpleNamespace

import pytest
from sqlalchemy import select,text

from app.core.config import settings
from app.domains.world import grave173 as g, floor172, mire063,ridge067,life153,map_presence154
from app.models.game import Character,Hut,HutRoom,Item,ItemCategory,ItemRarity
from .test_floor172 import fixture as floor_fixture
from .test_package5_integration import test_client

PATH="/v173/graveyard"


@pytest.fixture(autouse=True)
def switch(monkeypatch):
    monkeypatch.setattr(settings,"enable_grave173",True)
    monkeypatch.setattr(settings,"enable_floor172",True)
    monkeypatch.setattr(settings,"enable_coop156",False)
    monkeypatch.setattr(settings,"enable_coop157",False)
    monkeypatch.setattr(settings,"enable_gear160",True)
    monkeypatch.setattr(settings,"enable_preparation166",True)
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    monkeypatch.setattr(settings,"app_env","development")


async def fixture(client,ss,*,armed=True,hp=None,previous=("restore","silent","question")):
    hut,players=await floor_fixture(client,ss,("ridge",),opened=True)
    cid,h=players[0]
    async with ss() as db:
        char=await db.get(Character,cid)
        raw=deepcopy(char.narrative)
        raw[mire063.KEY]["decision"]=previous[0]
        raw[ridge067.KEY]["choice"]=previous[1]
        raw[ridge067.KEY]["firstDecision"]=previous[0]
        raw[floor172.KEY]={"briefed":True,"marked":True,"visited":True,"ledger":True,
                           "decision":previous[2],"reported":True}
        # A previous real side story is not erased by the new graph.
        raw["fate"]={"complete":{"CHN_045_07_MISSING_FAMILY":"END_045_07_FAMILY_SAVED_DEBT_TAKEN"},
                     "progress":{}}
        raw["roadStories164"]={"sentinel":{"stage":"preserved"}}
        raw["rest"]=int(time.time())
        char.narrative=deepcopy(raw)
        char.appearance={**char.appearance,"origin":"smith"}
        if hp is not None:
            char.hp=hp
        if armed:
            for code,slot,cat in (
                ("spiked_club","MAIN_HAND",ItemCategory.WEAPON),
                ("hide_coat","BODY",ItemCategory.ARMOR),
                ("bark_buckler","OFF_HAND",ItemCategory.ARMOR),
            ):
                db.add(Item(hut_id=hut,owner_char_id=cid,template_code=code,quantity=1,
                            category=cat,rarity=ItemRarity.COMMON,quality_score=60,
                            equipped_slot=slot,durability=50,max_durability=50,genetics={}))
        await db.commit()
    return hut,cid,h


async def observe(c,h,path=PATH):
    r=await c.get(path,headers=h)
    assert r.status_code==200,r.text
    return r.json()


async def act(c,h,state,choice):
    return await c.post(PATH+"/command",headers=h,json={"revision":state["revision"],"action":choice})


async def step(c,h,state,choice):
    r=await act(c,h,state,choice)
    assert r.status_code==200,(choice,r.text)
    return r.json()


async def march(c,h,s,actions):
    for action in actions:
        s=await step(c,h,s,action)
    return s


async def win(c,h,s):
    for i in range(30):
        if s["step"]!="battle":return s
        battle=s["battle"];choices={x["id"]:x for x in battle["actions"] if x.get("enabled")}
        intent=battle["enemy"]["intent"]["id"]
        want=("heavy" if "heavy" in choices else "attack") if battle["opening"] else (
            "flank" if intent=="brace" else "guard" if intent=="thrust" else "heavy")
        if want not in choices:want="guard"
        s=await step(c,h,s,want)
    assert False,"Не удалось завершить естественную схватку"


@pytest.fixture
async def pg(test_client,monkeypatch):
    c,ss=test_client
    async with ss() as db:
        # General isolated checks may have no optional chronicle schema.
        has158=await db.scalar(text("select to_regclass('public.shron_chronicle_entry158') IS NOT NULL"))
        has155=await db.scalar(text("select to_regclass('public.shron_remains155') IS NOT NULL"))
    monkeypatch.setattr(settings,"enable_chronicle158",bool(has158))
    monkeypatch.setattr(settings,"legacy155_enabled",bool(has155))
    return c,ss


@pytest.mark.asyncio
async def test_real_gate_before_mire_ridge_and_floor_report(pg):
    c,ss=pg
    _,rows=await floor_fixture(c,ss,("new","mire","ridge"))
    for cid,h in rows:
        result=await c.get(PATH,headers=h)
        assert result.status_code==409
        view=await observe(c,h,"/v030/snapshot")
        assert "graveStory" not in view
        assert view["campaign171"]["chapter"]["id"]!="graveyard"
    _,cid,h=await fixture(c,ss)
    result=await observe(c,h)
    assert result["step"]=="s01" and result["clues"]==[]
    view=await observe(c,h,"/v030/snapshot")
    assert view["graveStory"]=={"canOpen":True,"mustResume":False}
    async with ss() as db:
        raw=(await db.get(Character,cid)).narrative
        assert g.KEY not in raw # GET never creates a save.


@pytest.mark.asyncio
@pytest.mark.parametrize("final,expected,history",[
    ("open_record","open",("restore","beacon","share")),
    ("seal_record","sealed",("burn","silent","preserve")),
    ("release_name","release",("secret","witness","question")),
])
async def test_all_endings_real_combat_delayed_clues_and_single_reward(pg,final,expected,history):
    c,ss=pg
    hut,cid,h=await fixture(c,ss,previous=history)
    s=await observe(c,h)
    s=await march(c,h,s,["copy_signature","depart","smith_search","inspect_cavity",
                         "challenge_claim","compare_stamp"])
    assert s["step"]=="s07"
    assert "hidden_erb" in {x["id"] for x in s["clues"]}
    assert "Сторож" in s["decisionResult163"]["text"] # actual delayed consequence appears on arrival
    assert any(x["id"]=="compare_safe_sheet" and x["enabled"] for x in s["choices"])
    assert (await c.post("/v030/command",headers=h,json={"revision":0,"action":"depart:overgrown_edge"})).status_code==409
    s=await march(c,h,s,["compare_safe_sheet","quiet_route","fight_guard"])
    assert s["step"]=="battle" and s["battle"]["enemy"]["id"]=="boundary_guard"
    assert s["battle"]["opening"] is True and s["battle"]["route"]=="ledge"
    native=await observe(c,h)
    assert native["battle"]["revision"]==s["battle"]["revision"]
    async with ss() as db:
        char=await db.get(Character,cid)
        assert map_presence154.position(char)[:2]==(g.REGION,"combat")
    s=await win(c,h,s)
    assert s["step"]=="s10",s
    s=await march(c,h,s,[final,"return_home"])
    assert not s["away"] and s["step"]=="s12"
    wrong=next(x for x in ("report_open","report_sealed","report_release") if x!="report_"+expected)
    assert (await act(c,h,s,wrong)).status_code==409
    # Two concurrent submissions of the same accepted report: one reward only.
    a,b=await asyncio.gather(act(c,h,s,"report_"+expected),act(c,h,s,"report_"+expected))
    assert a.status_code==b.status_code==200,(a.text,b.text)
    result=a.json()
    assert result["complete"]  # Chapter IV proper remains finished and rewarded.
    from app.domains.world import floor174
    if floor174.enabled():
        assert not result["campaign171"]["complete"]
        assert result["campaign171"]["chapter"]["id"]=="smeltery"
        assert result["campaign171"]["progress"]=={"done":0,"total":11}
        assert result["campaign171"]["goal"]["id"]=="floor174_brief"
        assert len([r for r in result["campaign171"]["steps"] if r["id"].startswith("4:s")])==12
    else:
        assert result["campaign171"]["complete"]
        assert result["campaign171"]["progress"]=={"done":12,"total":12}
    async with ss() as db:
        char=await db.get(Character,cid)
        raw=deepcopy(char.narrative)
        assert raw[g.KEY]["ending"]==expected and raw[g.KEY]["smelteryRight"]
        assert raw[g.KEY]["rewarded"]
        assert "smith_hammer" in char.unlocked_recipes
        assert raw[mire063.KEY]["decision"]==history[0]
        assert raw[ridge067.KEY]["choice"]==history[1]
        assert raw[floor172.KEY]["decision"]==history[2]
        assert raw["roadStories164"]["sentinel"]["stage"]=="preserved"
        assert raw["fate"]["complete"]["CHN_045_07_MISSING_FAMILY"]=="END_045_07_FAMILY_SAVED_DEBT_TAKEN"
        assert len([r for r in char.biography_log if r.get("ts")=="grave173:complete"])==1
        items=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
        counts={}
        for i in items:counts[i.template_code]=counts.get(i.template_code,0)+i.quantity
        assert counts.get("eternal_ember")==1
        assert counts.get("scrap_metal",0)==2*(expected=="open")+(expected=="sealed")
        assert counts.get("iron_strip",0)==2*(expected=="release")+(expected=="sealed")
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut,HutRoom.room_code=="smeltery_3"))
        assert not room.is_unlocked
        house=await db.get(Hut,hut)
        assert house.season_chapter==2


@pytest.mark.asyncio
async def test_real_defeat_reconnect_recovery_side_trip_and_disable(pg,monkeypatch):
    c,ss=pg
    hut,cid,h=await fixture(c,ss,armed=False,hp=7)
    monkeypatch.setattr(life153,"randbelow",lambda n:0)
    s=await observe(c,h)
    s=await march(c,h,s,["check_impression","depart","read_grave","preserve_grave","follow_claim","compare_stamp",
                         "public_evidence","cautious_route","fight_guard"])
    assert s["step"]=="battle" and not s["battle"]["opening"]
    for _ in range(8):
        if s["step"]!="battle":break
        s=await step(c,h,s,"attack")
    assert s["step"]=="paused" and not s["away"],s
    assert s["lifeOutcome153"]["lost_spark"] is True and s["sparks153"]["sparks"]==4
    same=await observe(c,h)
    assert same["sparks153"]["sparks"]==4 and same["step"]=="paused"
    assert same["campaign171"]["progress"]["done"]==8 and len(same["clues"])>=5
    assert (await act(c,h,same,"resume")).status_code==409
    # Simulate passage of recovery time only (existing normal home rest computes
    # healing on the next real command, no resource or HP grant).
    async with ss() as db:
        ch=await db.get(Character,cid)
        ch.narrative={**ch.narrative,"recover_until":int(time.time())-1}
        await db.commit()
    s=await observe(c,h)
    s=await step(c,h,s,"resume")
    assert s["step"]=="s09" and s["away"]
    s=await step(c,h,s,"home")
    assert s["step"]=="paused" and not s["away"]
    # Existing optional travel remains available when this chapter is paused.
    v=await observe(c,h,"/v030/snapshot")
    r=await c.post("/v030/command",headers=h,json={"revision":v["revision"],"action":"depart:road:2:0"})
    assert r.status_code==200,r.text
    v=r.json()
    r=await c.post("/v030/command",headers=h,json={"revision":v["revision"],"action":"home"})
    assert r.status_code==200,r.text
    same=await observe(c,h)
    assert same["clues"]==s["clues"]
    same=await step(c,h,same,"resume")
    monkeypatch.setattr(settings,"enable_grave173",False)
    async with ss() as db:
        assert await g.evacuate_all(db)>=1
    v=await observe(c,h,"/v030/snapshot")
    assert "graveStory" not in v and not v.get("edge")
    async with ss() as db:
        char=await db.get(Character,cid)
        assert char.status.value=="IDLE"
        assert char.narrative[g.KEY]["checkpoint"]=="s09"
        assert not char.narrative[g.KEY]["away"]
        assert life153.public(char.narrative)["sparks"]==4

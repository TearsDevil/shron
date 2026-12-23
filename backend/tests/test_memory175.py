"""Signed native calls with prepared previous saves; no resource or HP grants after s01."""
from __future__ import annotations

import asyncio
from copy import deepcopy
import time

import pytest
from sqlalchemy import select,text

from app.core.config import settings
from app.domains.world import floor172, floor174, grave173, memory175 as m, life153,map_presence154
from app.models.game import Character,Hut,HutRoom,Item,ItemCategory
from .test_floor172 import fixture as floor2_fixture,read as shelter,step as move,arrive
from .test_grave173 import fixture as prior_fixture
from .test_package5_integration import test_client

PATH="/v175/memory"
PREVIOUS={
    "CHN_045_04_FALSE_MEMORIES":"END_045_04_BLIGHT_MEMORY_HAZE",
    "CHN_045_07_MISSING_FAMILY":"END_045_07_WARDEN_OATH_FULFILLED",
    "CHN_045_10_WARDEN_VOWS":"END_045_10_STONE_ARCHIVE",
    "CHN_045_11_ANCIENT_PACT":"END_045_11_PACT_HONORED",
}


@pytest.fixture
async def pg(test_client,monkeypatch):
    c,ss=test_client
    for key,value in dict(enable_memory175=True,enable_floor172=True,enable_floor174=True,enable_grave173=True,
        enable_coop156=False,enable_coop157=False,enable_gear160=True,enable_preparation166=True,
        five_sparks153_enabled=True,app_env="development").items():
        monkeypatch.setattr(settings,key,value)
    async with ss() as db:
        has158=await db.scalar(text("select to_regclass('public.shron_chronicle_entry158') IS NOT NULL"))
        has155=await db.scalar(text("select to_regclass('public.shron_remains155') IS NOT NULL"))
    monkeypatch.setattr(settings,"enable_chronicle158",bool(has158))
    monkeypatch.setattr(settings,"legacy155_enabled",bool(has155))
    return c,ss


async def fixture(c,ss,*,choice="question",armed=True,hp=None,reported=True):
    hut,cid,h=await prior_fixture(c,ss,armed=armed,hp=hp)
    async with ss() as db:
        char=await db.get(Character,cid)
        raw=deepcopy(char.narrative)
        raw[grave173.KEY]={**grave173.initial(raw),"step":"complete","rewarded":True,
            "smelteryRight":True,"ending":"open","completedStages":list(grave173.scenes())}
        raw[floor174.KEY]={k:True for k in floor174.FLAGS}
        raw[floor174.KEY].update(decision=choice,reported=reported)
        raw["fate"]={"complete":deepcopy(PREVIOUS),"progress":{}}
        raw["roadStories164"]={"sentinel":{"stage":"preserved"},
            "ADV_164_07_DEAD_DOUBLE":{"lastEnding":"END_164_07_STOLEN_LIFE","endings":["END_164_07_STOLEN_LIFE"]}}
        raw["road_flags"]=["FLAG_045_MEZHA_CLUE_FOUND"]
        raw["road_count"]=2
        char.narrative=raw
        char.appearance={**char.appearance,"origin":"craftsman"}
        if armed:char.skills={**char.skills,"profession_smith":{"exp":8,"level":2}}
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut,HutRoom.room_code=="smeltery_3"))
        room.is_unlocked=True
        room.stations={"forge174_restored":True}
        house=await db.get(Hut,hut)
        house.season_chapter=3
        await db.commit()
    return hut,cid,h


async def get(c,h):
    r=await c.get(PATH,headers=h)
    assert r.status_code==200,r.text
    return r.json()


async def act(c,h,s,action):
    return await c.post(PATH+"/command",headers=h,json={"revision":s["revision"],"action":action})


async def step(c,h,s,action):
    r=await act(c,h,s,action)
    assert r.status_code==200,(action,r.text)
    return r.json()


async def transit(c,ss,cid,h,*actions):
    s=await shelter(c,h)
    for action in actions:
        s=await move(c,h,s,action)
        await arrive(ss,cid)
    return s


async def home_prefix(c,ss,cid,h,*,prior=None,hidden=False,quick=False):
    s=await get(c,h)
    assert s["location"]=="izba" and s["step"]=="s01"
    opening={"keep":"review_original","share":"review_copy","question":"review_answer"}.get(prior,"ask_mark")
    s=await step(c,h,s,opening)
    assert s["location"]=="cellar_1" and not s["choices"]
    assert s["title"]=="Следующая часть расследования"
    assert m.scenes()["s02"]["text"] not in s["text"]
    assert (await act(c,h,s,"read_roster")).status_code==409
    await transit(c,ss,cid,h,"down")
    s=await step(c,h,await get(c,h),"count_marks" if hidden else "read_roster")
    await transit(c,ss,cid,h,"down2")
    s=await step(c,h,await get(c,h),"copy_quickly" if quick else "check_ledger")
    await transit(c,ss,cid,h,"down3")
    s=await step(c,h,await get(c,h),"smith_inspect" if hidden else "inspect_blade")
    assert s["relic"]["id"]=="unfinished_blade"
    assert "Смутная ассоциация" in s["text"]
    s=await step(c,h,s,"find_fold" if hidden else "read_blade")
    assert s["relic"]["traceKnown"]
    await transit(c,ss,cid,h,"up3","up2","up")
    return await step(c,h,await get(c,h),"trust_borislav")


async def field_prefix(c,h,s,quiet=True,hidden=False,follow=False):
    for action in ("depart","follow_voice" if follow else "read_stones","compare_roster",
                   "hidden_passage" if hidden else "choose_quiet" if quiet else "force_passage"):
        s=await step(c,h,s,action)
    assert s["step"]=="s11" and s["away"]
    return s


async def battle_win(c,h,s):
    for _ in range(40):
        if s["step"]!="battle":
            return s
        b=s["battle"]
        choices={x["id"] for x in b["actions"] if x.get("enabled")}
        intent=b["enemy"]["intent"]["id"]
        want=("heavy" if "heavy" in choices else "attack") if b["opening"] else (
            "flank" if intent=="brace" else "guard" if intent=="thrust" else "heavy")
        if want not in choices:want="guard"
        s=await step(c,h,s,want)
    assert False,"Не удалось завершить естественную схватку"


@pytest.mark.asyncio
async def test_gate_requires_real_floor_report_and_read_only_projection(pg):
    c,ss=pg
    _,rows=await floor2_fixture(c,ss,("new","mire","ridge"))
    for cid,h in rows:
        assert (await c.get(PATH,headers=h)).status_code==409
        assert "memoryStory" not in await shelter(c,h)
    _,cid,h=await fixture(c,ss,reported=False)
    assert (await c.get(PATH,headers=h)).status_code==409
    _,cid,h=await fixture(c,ss)
    s=await get(c,h)
    assert s["step"]=="s01" and s["clues"]==[] and s["relic"] is None
    assert (await shelter(c,h))["memoryStory"]=={"canOpen":True,"mustResume":False,"location":"izba"}
    async with ss() as db:
        char=await db.get(Character,cid)
        assert m.KEY not in char.narrative


@pytest.mark.asyncio
@pytest.mark.parametrize("old_choice,final,ending,fight",[
    ("keep","keep_relic","keep",False),
    ("share","share_copy","share",False),
    ("question","question_origin","question",True),
])
async def test_native_all_endings_real_rooms_avoidance_and_defeat_option(pg,old_choice,final,ending,fight):
    c,ss=pg
    hut,cid,h=await fixture(c,ss,choice=old_choice)
    init=await get(c,h)
    assert ("FLAG_175_FLOOR_"+old_choice.upper()) in m.initial({
        floor174.KEY:{"decision":old_choice}
    })["flags"]
    hidden=old_choice=="share"
    s=await home_prefix(c,ss,cid,h,prior=old_choice,hidden=hidden,quick=hidden)
    s=await field_prefix(c,h,s,quiet=not fight,hidden=hidden,follow=hidden)
    if hidden:
        assert any(x["id"]=="hidden_fold" for x in s["clues"])
        # Delayed voice alarm arrives at the encounter, not on initial choice.
        assert "decisionResult163" in s and any(c["name"]=="Силы" and c["delta"]<0 for c in s["decisionResult163"]["changes"])
    hyp=next(x for x in s["clues"] if x["id"]=="owner_hypothesis")
    assert hyp["kind"]=="hypothesis" and hyp["refutedBy"]
    assert any(x["kind"]=="memory" for x in s["clues"])
    v=await shelter(c,h)
    assert v["memoryStory"]["mustResume"]
    assert (await c.post("/v030/command",headers=h,json={"revision":v["revision"],"action":"walk","goal":[185,765]})).status_code==409
    async with ss() as db:
        char=await db.get(Character,cid)
        assert map_presence154.position(char)[:2]==(m.REGION,"explore")
    if fight:
        assert not any(x["id"]=="avoid_guard" and x.get("enabled") for x in s["choices"])
        s=await step(c,h,s,"fight_guard")
        assert s["step"]=="battle" and s["battle"]["enemy"]["id"]==m.FOE
        assert not any(x["id"]=="crossing" for x in s["clues"])
        # Native tactical victory, no grants, enemy remains server-owned.
        s=await battle_win(c,h,s)
        assert s["step"]=="s12"
    else:
        s=await step(c,h,s,"avoid_guard")
        assert s["step"]=="s12" and "battle" not in s
    assert any(x["id"]=="crossing" for x in s["clues"])
    for action in ("read_herbalist","return_home",final):
        s=await step(c,h,s,action)
    assert not s["away"] and s["step"]=="s15"
    report="report_"+ending
    # Reconnect and duplicate report must not create another record or item.
    same=await get(c,h)
    assert same["clues"]==s["clues"] and same["revision"]==s["revision"]
    a,b=await asyncio.gather(act(c,h,s,report),act(c,h,s,report))
    assert a.status_code==b.status_code==200,(a.text,b.text)
    done=a.json()
    assert done["complete"]
    if settings.enable_floor176:
        assert done["campaign171"]["chapter"]["id"]=="herbalist"
        assert not done["campaign171"]["complete"]
        assert done["campaign171"]["goal"]["kind"]=="floor176"
        assert done["campaign171"]["progress"]=={"done":0,"total":12}
    else:
        assert done["campaign171"]["complete"]
        assert done["campaign171"]["progress"]=={"done":15,"total":15}
    assert done["relic"]["decision"]==ending
    assert len(done["clues"])>=8
    async with ss() as db:
        char=await db.get(Character,cid);raw=char.narrative
        assert raw[m.KEY]["herbalistRight"] and raw[m.KEY]["ending"]==ending
        assert raw[m.KEY]["encounterResolved"]
        if hidden:
            assert {"ledger_verify","elder_trust","voice_alarm"}<=set(raw[m.KEY]["appliedDelayed"])
        else:
            assert {"ledger_impression","elder_trust"}<=set(raw[m.KEY]["appliedDelayed"])
        assert raw[m.KEY].get("guardianVictory",False)==fight
        assert raw["fate"]["complete"]==PREVIOUS
        assert raw["roadStories164"]["sentinel"]["stage"]=="preserved"
        assert raw["roadStories164"]["ADV_164_07_DEAD_DOUBLE"]["lastEnding"]=="END_164_07_STOLEN_LIFE"
        assert "FLAG_175_OLD_164_07_STOLEN_LIFE" in raw[m.KEY]["flags"]
        assert raw[floor174.KEY]["decision"]==old_choice
        assert len([r for r in char.biography_log if r.get("ts")==m.KEY+":complete"])==1
        items=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
        assert not any(i.template_code=="unfinished_blade" for i in items)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut,HutRoom.room_code=="herbalist_4"))
        assert not room.is_unlocked


@pytest.mark.asyncio
async def test_retreat_defeat_reconnect_and_feature_drain(pg,monkeypatch):
    c,ss=pg
    _,cid,h=await fixture(c,ss,armed=False,hp=7)
    s=await home_prefix(c,ss,cid,h)
    s=await field_prefix(c,h,s,quiet=False)
    monkeypatch.setattr(life153,"randbelow",lambda n:0)
    s=await step(c,h,s,"fight_guard")
    s=await step(c,h,s,"retreat")
    assert s["step"]=="paused" and s["sparks153"]["sparks"]==5
    s=await step(c,h,s,"resume")
    assert s["step"]=="s11"
    s=await step(c,h,s,"fight_guard")
    for _ in range(12):
        if s["step"]!="battle":break
        s=await step(c,h,s,"attack")
    assert s["step"]=="paused" and not s["away"],s
    assert s["lifeOutcome153"]["lost_spark"] and s["sparks153"]["sparks"]==4
    same=await get(c,h)
    assert same["relic"]==s["relic"] and same["sparks153"]["sparks"]==4
    assert (await act(c,h,same,"resume")).status_code==409
    # Only elapsed recovery time is simulated; native rest computes healing.
    async with ss() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,"recover_until":int(time.time())-1}
        await db.commit()
    s=await step(c,h,await get(c,h),"resume")
    assert s["step"]=="s11" and s["away"]
    monkeypatch.setattr(settings,"enable_memory175",False)
    async with ss() as db:
        assert await m.evacuate_all(db)>=1
    v=await shelter(c,h)
    assert "memoryStory" not in v and not v.get("edge")
    async with ss() as db:
        char=await db.get(Character,cid)
        assert char.status.value=="IDLE"
        assert char.narrative[m.KEY]["checkpoint"]=="s11"
        assert life153.public(char.narrative)["sparks"]==4

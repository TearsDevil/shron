"""Authenticated native VI tests. Prior chapter states are explicit fixtures;
after entry the graph, battle, consequences and report use real HTTP commands.
"""
from __future__ import annotations

import asyncio
from copy import deepcopy
import time

import pytest
from sqlalchemy import select,text

from app.core.config import settings
from app.domains.world import floor172, floor174, floor176, grave173, memory175, starosta177 as chapter
from app.domains.world import life153, map_presence154
from app.models.game import Character,Hut,HutRoom,Item
from .test_floor172 import fixture as floor2_fixture,read as shelter,step as move,arrive
from .test_memory175 import fixture as prior_fixture
from .test_package5_integration import test_client

PATH="/v177/starosta"
ROOMS=("izba","cellar_1","butchery_2","smeltery_3","herbalist_4")
DOWN=("down","down2","down3","down4")
UP=("up","up2","up3","up4")


@pytest.fixture
async def pg(test_client,monkeypatch):
    for k,v in dict(enable_shrine178=False,enable_starosta177=True,enable_floor176=True,enable_memory175=True,
                    enable_floor174=True,enable_floor172=True,enable_grave173=True,
                    enable_coop156=False,enable_coop157=False,enable_gear160=True,
                    enable_preparation166=True,five_sparks153_enabled=True,
                    app_env="development").items():
        monkeypatch.setattr(settings,k,v)
    c,ss=test_client
    async with ss() as db:
        has158=await db.scalar(text("select to_regclass('public.shron_chronicle_entry158') IS NOT NULL"))
        has155=await db.scalar(text("select to_regclass('public.shron_remains155') IS NOT NULL"))
    monkeypatch.setattr(settings,"enable_chronicle158",bool(has158))
    monkeypatch.setattr(settings,"legacy155_enabled",bool(has155))
    return test_client


async def fixture(c,ss,*,prior="trust",memory="keep",grave="open",armed=True,hp=None,reported=True):
    hut,cid,h=await prior_fixture(c,ss,choice="question",armed=armed,hp=hp)
    async with ss() as db:
        char=await db.get(Character,cid)
        raw=deepcopy(char.narrative)
        raw[grave173.KEY]["ending"]=grave
        raw[memory175.KEY]={**memory175.initial(raw),"step":"complete","rewarded":True,
            "herbalistRight":True,"ending":memory,"completedStages":list(memory175.scenes()),
            "clues":list(memory175.catalogue()["required_clues"])}
        raw[floor176.KEY]={k:True for k in floor176.FLAGS}
        raw[floor176.KEY].update(decision=prior,reported=reported)
        char.narrative=raw
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut,HutRoom.room_code==floor176.ROOM))
        room.is_unlocked=True
        room.stations={"cauldron176_restored":True}
        house=await db.get(Hut,hut)
        house.season_chapter=4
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


async def transit(c,ss,cid,h,destination):
    s=await shelter(c,h)
    i,j=ROOMS.index(s["room"]),ROOMS.index(destination)
    while i!=j:
        action=DOWN[i] if i<j else UP[i-1]
        s=await move(c,h,s,action)
        await arrive(ss,cid)
        i+=1 if i<j else -1
    assert s["room"]==destination
    return await get(c,h)


def authored(s,choice_id):
    return next(row for row in chapter.scenes()[s["step"]]["choices"] if row["id"]==choice_id)


def options(s):
    return [authored(s,x["id"]) for x in s["choices"] if x.get("enabled")
            and any(row["id"]==x["id"] for row in chapter.scenes()[s["step"]]["choices"])]


async def fight_to_victory(c,h,s):
    for _ in range(40):
        if s["step"]!="battle":return s
        b=s["battle"];choices={x["id"] for x in b["actions"] if x.get("enabled")}
        intent=b["enemy"]["intent"]["id"]
        want=("heavy" if "heavy" in choices else "attack") if b["opening"] else (
            "flank" if intent=="brace" else "guard" if intent=="thrust" else "heavy")
        if want not in choices:want="guard"
        s=await step(c,h,s,want)
    assert False,"Не удалось завершить настоящую схватку"


async def state_and_items(ss,cid):
    async with ss() as db:
        char=await db.get(Character,cid)
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
        return deepcopy(char.narrative),{str(i.id):(i.template_code,i.quantity) for i in rows}


@pytest.mark.asyncio
async def test_gate_requires_personal_journal_and_no_read_mutation(pg):
    c,ss=pg
    _,rows=await floor2_fixture(c,ss,("new","mire","ridge"))
    for cid,h in rows:
        assert (await c.get(PATH,headers=h)).status_code==409
        assert "starostaStory" not in await shelter(c,h)
    _,cid,h=await fixture(c,ss,reported=False)
    assert (await c.get(PATH,headers=h)).status_code==409
    _,cid,h=await fixture(c,ss,prior="hide",memory="question",grave="sealed")
    s=await get(c,h)
    assert s["step"]=="s01" and s["clues"]==[]
    assert s["relic"]["id"]=="unfinished_blade" and s["relic"]["decision"]=="question"
    assert (await shelter(c,h))["starostaStory"]=={"canOpen":True,"mustResume":False,"location":"izba"}
    raw,_=await state_and_items(ss,cid)
    assert chapter.KEY not in raw
    flags=set(chapter.initial(raw)["flags"])
    assert {"FLAG_177_FLOOR_HIDE","FLAG_177_MEMORY_QUESTION","FLAG_177_GRAVE_SEALED",
            "FLAG_177_PRIOR_ROSTER","FLAG_177_PRIOR_LEDGER","FLAG_177_PRIOR_BLADE",
            "FLAG_177_PRIOR_CROSSING","FLAG_177_PRIOR_HERBALIST"}<=flags
    assert not any(c["id"].startswith("report_") for c in s["choices"])


# Full paths and dangerous encounter tests appended after graph registration.


COMMON={
    "s02":"read_lock","s03":"compare_ledger","s04":"read_stamp","s05":"read_timing",
    "s06":"follow_locks","s07":"present_lock","s08":"depart","s09":"locks_track",
    "s10":"read_cache","s11":"puzzle_lock_return_smoke","s12":"confirm_sequence",
    "s13":"avoid_guard","s14":"copy_order","s15":"return_home",
}


async def route(c,ss,cid,h,choices,*,stop=None,on_start=None):
    s=await get(c,h)
    for _ in range(24):
        if stop and s["step"]==stop:return s
        if s["complete"]:return s
        if s["step"]=="battle":
            s=await fight_to_victory(c,h,s)
            continue
        if s["location"] in ROOMS and s["location"]!=s["currentRoom"]:
            assert not s["choices"] and s["title"]=="Следующая часть расследования"
            expected=choices[s["step"]]
            assert (await act(c,h,s,expected)).status_code==409
            s=await transit(c,ss,cid,h,s["location"])
        action=choices[s["step"]]
        assert action in {x["id"] for x in s["choices"] if x.get("enabled")},(s["step"],action,s["choices"])
        if on_start and s["step"]=="s01":await on_start(s)
        if s["step"]=="s13" and action=="fight_guard":
            before={x["id"] for x in s["clues"]}
            s=await step(c,h,s,action)
            assert s["step"]=="battle" and s["battle"]["enemy"]["id"]==chapter.FOE
            assert {x["id"] for x in s["clues"]}==before
            continue
        if s["step"]=="s17":
            a,b=await asyncio.gather(act(c,h,s,action),act(c,h,s,action))
            assert a.status_code==b.status_code==200,(a.text,b.text)
            s=a.json()
            assert s["revision"]==b.json()["revision"]
            assert s["complete"]
        else:
            s=await step(c,h,s,action)
        if s["step"]=="s09":
            assert s["away"] and s["region"]==chapter.REGION
            v=await shelter(c,h)
            assert v["starostaStory"]["mustResume"]
            assert (await c.post("/v030/command",headers=h,json={
                "revision":v["revision"],"action":"walk","goal":[185,765]})).status_code==409
            async with ss() as db:
                char=await db.get(Character,cid)
                assert map_presence154.position(char)[:2]==(chapter.REGION,"explore")
    assert False,"Не завершилось расследование"


@pytest.mark.parametrize("prior,memory,grave,ending,variation",[
    ("trust","keep","open","guard",{
        "s01":"ask_trusted","s02":"follow_ring","s03":"use_grave_public_copy","s04":"hidden_stamp",
        "s05":"compare_patient_note","s10":"open_hidden_cache","s14":"file_public_copy","s16":"guard_records"}),
    ("question","share","sealed","witness",{
        "s01":"press_old_answer","s03":"preserve_grave_archive","s04":"show_shared_sketch",
        "s06":"follow_records","s07":"accuse_elder","s09":"records_track",
        "s11":"puzzle_smoke_lock_return","s12":"verify_hint","s14":"mark_without_unsealing","s16":"public_witness"}),
    ("hide","question","release","inquiry",{
        "s01":"keep_journal_private","s03":"separate_grave_debt","s04":"retain_open_question",
        "s06":"follow_witnesses","s07":"conceal_suspicions",
        "s09":"witness_track","s13":"fight_guard","s14":"record_separate_responsibility","s16":"independent_inquiry"}),
    ("investigate","keep","sealed","guard",{
        "s01":"follow_archives","s02":"recall_roster","s03":"recall_ledger","s04":"compare_kept_cast",
        "s07":"understand_reasons","s10":"recall_guard_path","s16":"guard_records"}),
])
@pytest.mark.asyncio
async def test_real_branches_ending_no_keys_or_inventory_dup(pg,prior,memory,grave,ending,variation):
    c,ss=pg
    hut,cid,h=await fixture(c,ss,prior=prior,memory=memory,grave=grave)
    raw_before,items_before=await state_and_items(ss,cid)
    choice={**COMMON,**variation,"s17":"report_"+ending}
    async def prior_options(s):
        expected={"ask_trusted","press_old_answer","keep_journal_private","follow_archives"}
        visible={x["id"] for x in s["choices"] if x.get("enabled")}
        assert visible&expected=={variation["s01"]}
        assert not any(c["id"] in {"starosta_order","wardens_duty"} for c in s["clues"])
    done=await route(c,ss,cid,h,choice,on_start=prior_options)
    assert done["complete"] and done["campaign171"]["complete"]
    assert done["campaign171"]["chapter"]["number"]==6
    assert done["campaign171"]["progress"]=={"done":len(chapter.scenes()),"total":len(chapter.scenes())}
    assert set(chapter.catalogue()["required_clues"])<={x["id"] for x in done["clues"]}
    assert done["relic"]["decision"]==memory and done["relic"]["investigationDecision"]==ending
    assert chapter.catalogue()["clues"]["blade_duty"]["text"] in done["relic"]["record"]
    assert "Древнее Капище пока запечатано" in done["objective"]
    same=await get(c,h)
    assert same["clues"]==done["clues"] and same["revision"]==done["revision"]
    raw_after,items_after=await state_and_items(ss,cid)
    state=raw_after[chapter.KEY]
    assert chapter.complete(state) and state["ending"]==ending
    assert len(set(state["completedStages"]))==17 and state["encounterResolved"]
    assert len(set(state["appliedDelayed"]))==len(state["appliedDelayed"])>=1
    assert items_before==items_after and not any(code in ("rune_key","unfinished_blade") for code,_ in items_after.values())
    for key in (grave173.KEY,memory175.KEY,floor176.KEY,"roadStories164","fate"):
        assert raw_before[key]==raw_after[key]
    if prior=="trust":
        assert {"hidden_stamp","hidden_cache"}<=set(state["clues"])
    if prior=="question":
        wrong=next(x for x in done["clues"] if x["id"]=="wrong_smoke")
        assert wrong.get("refutedBy")
        assert "sequence_verified" in state["clues"]
    if prior=="hide":
        assert state["guardianVictory"]
    async with ss() as db:
        char=await db.get(Character,cid)
        assert sum(row["ts"]==chapter.KEY+":complete" for row in char.biography_log)==1
        if settings.enable_chronicle158:
            assert await db.scalar(text("SELECT count(*) FROM public.shron_chronicle_entry158 WHERE hut_id=:hut AND source_key=:key"),
                {"hut":hut,"key":f"{chapter.KEY}:complete:{cid}"})==1
        assert not await db.scalar(select(HutRoom.is_unlocked).where(HutRoom.hut_id==hut,HutRoom.room_code=="sanctum_5"))


@pytest.mark.asyncio
async def test_retreat_death_recovery_and_flag_off(pg,monkeypatch):
    c,ss=pg
    hut,cid,h=await fixture(c,ss,armed=False,hp=7)
    choices={**COMMON,"s01":"begin_inquiry","s09":"read_track","s12":"prepare_direct","s13":"fight_guard"}
    s=await route(c,ss,cid,h,choices,stop="s13")
    assert s["away"]
    s=await step(c,h,s,"fight_guard")
    s=await step(c,h,s,"retreat")
    assert s["step"]=="paused" and s["sparks153"]["sparks"]==5
    same=await get(c,h);assert same["clues"]==s["clues"]
    s=await step(c,h,same,"resume")
    assert s["step"]=="s13" and s["away"]
    monkeypatch.setattr(life153,"randbelow",lambda n:0)
    s=await step(c,h,s,"fight_guard")
    for _ in range(12):
        if s["step"]!="battle":break
        s=await step(c,h,s,"attack")
    assert s["step"]=="paused" and not s["away"],s
    assert s["lifeOutcome153"]["lost_spark"] and s["sparks153"]["sparks"]==4
    same=await get(c,h)
    assert same["sparks153"]["sparks"]==4 and (await act(c,h,same,"resume")).status_code==409
    # Simulate elapsed recovery only, not a heal, item or narrative grant.
    async with ss() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,"recover_until":int(time.time())-1}
        await db.commit()
    s=await step(c,h,await get(c,h),"resume")
    assert s["step"]=="s13" and s["away"]
    monkeypatch.setattr(settings,"enable_starosta177",False)
    async with ss() as db:
        assert await chapter.evacuate_all(db)>=1
    v=await shelter(c,h)
    assert "starostaStory" not in v and not v.get("edge")
    async with ss() as db:
        char=await db.get(Character,cid)
        assert char.status.value=="IDLE"
        assert char.narrative[chapter.KEY]["checkpoint"]=="s13"
        assert life153.public(char.narrative)["sparks"]==4


@pytest.mark.asyncio
async def test_paused_investigation_allows_existing_pending_side_story(pg,monkeypatch):
    from app.domains.world import adventure164
    c,ss=pg
    _,cid,h=await fixture(c,ss)
    monkeypatch.setattr(settings,"enable_adventure164",True)
    # This is an existing pending side story before the sixth chapter, just as
    # a returning hero may already have it. Its next choice is not seeded.
    side=adventure164.catalogue()["ADV_164_05_LAST_FIRE"]
    side_id=side["id"]
    async with ss() as db:
        char=await db.get(Character,cid)
        raw=deepcopy(char.narrative)
        raw[adventure164.STATE][side_id]=dict(stage=side["start_scene"],flags=[],decisions=[],endings=[],
            rewarded=False,firstSeenAt=life153.now(),lastSeenAt=life153.now())
        char.narrative=raw
        await db.commit()
    s=await route(c,ss,cid,h,{**COMMON,"s01":"ask_trusted"},stop="s09")
    assert s["step"]=="s09" and s["away"]
    s=await step(c,h,s,"home")
    assert s["step"]=="paused" and not s["away"]
    v=await shelter(c,h)
    assert v["room"]=="izba"
    v=await move(c,h,v,"depart:road:0:0")
    assert v["edge"]["adventureOffer164"]["id"]=="side164:open:"+side_id
    v=await move(c,h,v,v["edge"]["adventureOffer164"]["id"])
    assert v["edge"]["adventure164"]["stage"]==side["start_scene"]
    # New main chapter is not allowed to mutate while the competing edge runs.
    pending=await get(c,h)
    assert pending["step"]=="paused" and not pending["choices"]
    assert (await act(c,h,pending,"resume")).status_code==409
    v=await move(c,h,v,f"side164:{side_id}:{side['start_scene']}:C01_A")
    assert v["edge"]["adventure164"]["stage"]=="S02"
    v=await move(c,h,v,"home")
    assert not v.get("edge")
    resumed=await get(c,h)
    assert resumed["step"]=="paused" and resumed["revision"]==s["revision"] and resumed["clues"]==s["clues"]
    resumed=await step(c,h,resumed,"resume")
    assert resumed["step"]=="s09" and resumed["away"]
    resumed=await step(c,h,resumed,"locks_track")
    assert resumed["step"]=="s10"
    async with ss() as db:
        char=await db.get(Character,cid)
        assert adventure164.progress(char.narrative,side_id)["stage"]=="S02"

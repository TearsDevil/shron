"""IX chapter gate, replay and no-payment contract; isolated PostgreSQL only."""
import asyncio
import pytest
from app.core.config import settings
from app.domains.world import rune193 as chapter, leshy179
from app.models.game import Character,Hut,HutRoom,Item,ItemCategory
from sqlalchemy import select
from .test_starosta177 import pg,state_and_items
from .test_package5_integration import test_client
from .test_floor172 import fixture as floor2_fixture

PATH="/v193/rune"

def prior(ending):
    return {"step":"complete","rewarded":True,"guardianVictory":True,
            "encounterResolved":True,"runeInquiryRight":True,"ending":ending}

def test_reachable_all_ending_paths_and_credit():
    for a in ("protect","witness","inquiry"):
        initial=chapter.initial({"leshy179":prior(a)})
        assert chapter.eligible({"leshy179":prior(a)})
        assert not chapter.eligible({"leshy179":{"runeInquiryRight":True}})
        pending=[initial]; endings=set()
        while pending:
            s=pending.pop()
            if chapter.complete(s):
                endings.add(s["ending"])
                assert s["futureKeyCredit"]=={"kind":"personal_verification","quantity":1,"used":False}
                continue
            scene=chapter.active_scene(s)
            for c in scene["choices"]:
                if not set(c["requirements"])<=set(s["flags"]):
                    continue
                x={**s,"flags":s["flags"]+c["set_flags"],"clues":s["clues"]+c["clues"]}
                if c.get("action")=="report":
                    e=chapter.endings()[c["ending_id"]]
                    assert chapter.report_ready(x,e)
                    chapter.finish_fields(x,e)
                else:x["step"]=c["next_scene"]
                pending.append(x)
        assert endings==set(chapter.endings())

@pytest.mark.parametrize("old,opening,decision,end,categories",[
    ("protect","preserve","seal","custodian",()),
    ("witness","testimony","copy","witness",("RESOURCE",)),
    ("inquiry","verify","question","inquiry",("RESOURCE","QUEST")),
    ("inquiry","verify","seal","custodian",("QUEST",)),
])
@pytest.mark.asyncio
async def test_native_inquiry_replay_no_inventory_or_room_mutation(pg,monkeypatch,old,opening,decision,end,categories):
    c,ss=pg
    for name in ("enable_shrine178","enable_leshy179","enable_leshy179_art_ready","enable_rune193"):
        monkeypatch.setattr(settings,name,True)
    hut,rows=await floor2_fixture(c,ss,("ridge",),opened=True,partial=True)
    cid,h=rows[0]
    assert (await c.get(PATH,headers=h)).status_code==409
    async with ss() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,"leshy179":prior(old)}
        if categories==("QUEST",):
            char.narrative={**char.narrative,"roadChoices123":{"mill_impressions":{"stage":2}}}
        house=await db.get(Hut,hut)
        if categories: house.shared_storage={**house.shared_storage,"rune_key":1}
        for category in categories:
            db.add(Item(hut_id=hut,owner_char_id=cid,template_code="rune_key",category=ItemCategory(category),quantity=1))
        db.add(Item(hut_id=hut,owner_char_id=cid,template_code="starosta_key",category=ItemCategory.QUEST,quantity=1))
        await db.commit()
    before_raw,before_items=await state_and_items(ss,cid)
    def floors(db):return select(HutRoom).where(HutRoom.hut_id==hut)
    async with ss() as db:
        before_house=(await db.get(Hut,hut)).shared_storage
        before_rooms=[(r.room_code,r.is_unlocked,r.unlock_progress,r.stations) for r in (await db.scalars(floors(db))).all()]
    async def get():
        res=await c.get(PATH,headers=h)
        assert res.status_code==200,res.text
        return res.json()
    async def act(s,action):
        res=await c.post(PATH+"/command",headers=h,json={"revision":s["revision"],"action":action})
        assert res.status_code==200,(s["step"],action,res.text)
        return res.json()
    s=await get()
    assert [r["id"] for r in s["choices"]]==[opening]
    assert all(set(r)<={"id","label","enabled"} for r in s["choices"])
    if settings.enable_decision_memory196:
        mem=await c.get("/chronicle158/memory",headers=h,params={"story":"rune193"})
        assert mem.status_code==200 and not mem.json()["items"]
    for action in (opening,"consult_velta" if categories==("QUEST",) else "compare","depart","trace"):
        s=await act(s,action)
        assert (await get())["revision"]==s["revision"]
    assert all(set(r)<={"id","label","enabled"} for r in s["choices"])
    assert not any(x["id"]=="counterseal" for x in s["clues"])
    if not categories:
        monkeypatch.setattr(settings,"enable_rune193",False)
        assert [x["id"] for x in (await get())["choices"]]==["home"]
        async with ss() as db:
            assert await chapter.evacuate_all(db)>=1
        paused=await get()
        assert paused["step"]=="paused" and paused["choices"]==[]
        monkeypatch.setattr(settings,"enable_rune193",True)
        s=await get()
        assert s["step"]=="paused"
    else:
        s=await act(s,"home")
    for action in ("resume","proof",decision):
        s=await act(s,action)
        assert (await get())["revision"]==s["revision"]
    assert s["step"]=="report"
    first,second=await asyncio.gather(act(s,"report_"+end),act(s,"report_"+end))
    assert first["complete"] and second["complete"] and first["revision"]==second["revision"]
    if settings.enable_decision_memory196:
        mem=await c.get("/chronicle158/memory",headers=h,params={"story":"rune193"})
        assert mem.status_code==200,mem.text
        rows=mem.json()["items"]
        assert len(rows)==7,rows
        assert all(v["repeat_count"]==1 for r in rows for v in r["observed"])
        assert {r["decision_id"] for r in rows}=={opening,"consult_velta" if categories==("QUEST",) else "compare","depart","trace","proof",decision,"report_"+end}
        assert (await c.get("/chronicle158/memory",headers=h,params={"story":"rune193"})).json()==mem.json()
    after_raw,after_items=await state_and_items(ss,cid)
    assert before_items==after_items
    assert after_raw["leshy179"]==before_raw["leshy179"]
    assert chapter.complete(after_raw[chapter.KEY])
    assert after_raw[chapter.KEY]["ending"]==end
    if categories==("QUEST",):
        assert "velta_record" in after_raw[chapter.KEY]["clues"]
        assert "FLAG_193_VELTA_CONSULTED" in after_raw[chapter.KEY]["flags"]
    async with ss() as db:
        house=await db.get(Hut,hut)
        assert house.shared_storage==before_house
        assert [(r.room_code,r.is_unlocked,r.unlock_progress,r.stations) for r in (await db.scalars(floors(db))).all()]==before_rooms

@pytest.mark.parametrize("elapsed,expected",[(0,(84,6)),(30,(85,9)),(940,(100,100))])
@pytest.mark.asyncio
async def test_rune_departure_only_normal_hearth_recovery(pg,monkeypatch,elapsed,expected):
    import time
    from types import SimpleNamespace
    from app.api import grave_173
    c,ss=pg
    for name in ("enable_shrine178","enable_leshy179","enable_leshy179_art_ready","enable_rune193"):
        monkeypatch.setattr(settings,name,True)
    _,rows=await floor2_fixture(c,ss,("ridge",),opened=True,partial=True)
    cid,h=rows[0]
    now=int(time.time())
    monkeypatch.setattr(grave_173,"time",SimpleNamespace(time=lambda:now))
    async with ss() as db:
        char=await db.get(Character,cid)
        char.hp,char.stamina=84,6
        char.max_hp,char.max_stamina=100,100
        char.narrative={**char.narrative,"leshy179":prior("witness"),
                        "rest":now-elapsed,"rest_s":0,"rest_h":0}
        await db.commit()
    async def get():
        r=await c.get(PATH,headers=h)
        assert r.status_code==200,r.text
        return r.json()
    async def act(s,action):
        r=await c.post(PATH+"/command",headers=h,json={"revision":s["revision"],"action":action})
        assert r.status_code==200,r.text
        return r.json()
    s=await get()
    for action in ("testimony","compare"):
        s=await act(s,action)
    assert (s["vitals"]["hp"],s["vitals"]["stamina"])==(84,6)
    depart_state=s
    s=await act(s,"depart")
    assert (s["vitals"]["hp"],s["vitals"]["stamina"])==expected
    assert ("дал время отдохнуть перед дорогой" in s["note"])==bool(elapsed)  # canonical gender-neutral 223/224 text
    assert (s["decisionResult163"]["changes"]!=[])==bool(elapsed)
    # A duplicate departure or a read while away must not grant rest again,
    # including after an arbitrary additional elapsed period.
    now+=1000
    replay=await act(depart_state,"depart")
    for state in (replay,await get(),await act(s,"trace")):
        assert (state["vitals"]["hp"],state["vitals"]["stamina"])==expected
    async with ss() as db:
        char=await db.get(Character,cid)
        assert char.hp==expected[0] and char.stamina==expected[1]

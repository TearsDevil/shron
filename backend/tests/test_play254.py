"""Two directed end-to-end native HTTP playthroughs for 254, no live data.

Fresh character: no SQL writes after registration, no progress/loot/health injection.
Veteran: explicitly prepared synthetic previous-generation-shaped checkpoint, then
real authenticated commands only. The test clock merely advances elapsed time;
there is no forced combat outcome or story/reward state.
"""
import asyncio
from collections import Counter
import json
import os
from pathlib import Path
import random
import time
from urllib.parse import urlsplit
import uuid

import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import adventure164 as adv, progression222, mire060, mire063, fate201
from app.models.game import Character,Hut,Item,ItemCategory,HutRoom
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_prologue217 import auth,getstate,execute,BOT
from .test_first_evening224 import to_bench
from .test_adventure164 import possible_paths,action_for
from .test_mire060 import items_by_code
from .test_orders252 import get as orders_get,send as orders_send
from .test_mire063 import get as mire_get,run as mire_run
from ._prepared_combat221 import choose as tactic,equip

ROOT=Path(__file__).resolve().parents[2]


@pytest.fixture
def play_profile(monkeypatch):
    url=urlsplit(os.environ.get("SHRON_TEST_DATABASE_URL",""))
    assert url.hostname=="127.0.0.1" and url.path=="/shron_mire063_ridge067"
    release=json.loads((ROOT/"qa/release239/release-flags.json").read_text())
    closed=json.loads((ROOT/"qa/252/flags.json").read_text())
    for flag in release["required_true"]+closed["closed_additional_true"]:
        if hasattr(settings,flag.lower()):monkeypatch.setattr(settings,flag.lower(),True)
    for flag in release["required_false"]+closed["keep_false"]:
        if hasattr(settings,flag.lower()):monkeypatch.setattr(settings,flag.lower(),False)
    for key,value in {"app_env":"development","bot_token":BOT,"mire063_mode":"on","ridge067_mode":"on",
                      "fate201_secret":"synthetic-play254-closed-only-secret"}.items():
        monkeypatch.setattr(settings,key,value)
    assert progression222.configured()
    old_clock=time.time
    elapsed=[0]
    monkeypatch.setattr(time,"time",lambda:old_clock()+elapsed[0])
    old_random=random.getstate()
    random.seed(254) # normal RNG/probabilities, no forced outcomes or fake loot
    try:
        yield elapsed
    finally:
        random.setstate(old_random)


def write(name,record):
    out=Path(os.environ.get("SHRON254_PLAY_OUT","/tmp/play254-evidence"))
    out.mkdir(parents=True,exist_ok=True)
    (out/f"{name}.json").write_text(json.dumps(record,ensure_ascii=False,indent=2))


def public_record(state):
    edge=state.get("edge") or {}
    receipt=edge.get("decisionResult163") or (state.get("returnSummary") or {}).get("decisionResult163")
    result={"revision":state["revision"],"vitals":state.get("selfVitals"),"done":state.get("done"),
            "road_count":(state.get("roads") or {}).get("completed"),"region":edge.get("regionId"),
            "event":(edge.get("event") or {}).get("id"),"stage":(edge.get("adventure164") or {}).get("stage"),
            "bed":state.get("bedRest")}
    if receipt:result["receipt"]={k:receipt.get(k) for k in ("choice","text","endingId","changes")}
    return result


class Journey:
    def __init__(self,c,s,h,uid,name,trace,clock):
        self.c=c;self.s=s;self.h=h;self.uid=uid;self.name=name;self.trace=trace;self.clock=clock
    async def step(self,v,action,**kw):
        n=await execute(self.c,self.h,v,action,**kw)
        self.trace.append({"command":action,**public_record(n)})
        return n
    async def reload(self,v):
        self.h,me=await auth(self.c,self.uid,self.name)
        r=await getstate(self.c,self.h)
        assert r["revision"]>=v["revision"] # passive home clock can bump revision
        assert (r.get("edge") or {}).get("adventure164")== (v.get("edge") or {}).get("adventure164")
        self.trace.append({"command":"signed re-login",**public_record(r)})
        return r,me
    async def sleep(self,v):
        # Actual occupied-bed path and full sleep action; advance simulated
        # game seconds only rather than changing the persisted deadline/vitals.
        assert not v.get("edge")
        if (v.get("bedRest") or {}).get("cooldown"):
            self.clock[0]+=v["bedRest"]["cooldown"]+1
            v=await getstate(self.c,self.h)
        v=await self.step(v,"bed_open")
        self.clock[0]+=4  # actual authored walking arrival
        v=await getstate(self.c,self.h)
        if v["selfVitals"]["hp"]>=v["heroMax217"]["hp"] and v["selfVitals"]["stamina"]>=v["heroMax217"]["energy"]:
            return v
        v=await self.step(v,"bed_sleep")
        deadline=v["bedRest"]["sleepUntil"]
        assert v["bedRest"]["sleepSeconds"]>0
        bad=await self.c.post("/v030/command",headers=self.h,json={"revision":v["revision"],"action":"depart:road:0:0"})
        assert bad.status_code==409,bad.text
        v,_=await self.reload(v)
        assert v["bedRest"]["sleepUntil"]==deadline
        assert (await self.c.get("/chronicle158",headers=self.h)).status_code==200
        self.clock[0]+=max(1,v["bedRest"]["sleepSeconds"])+2
        v=await getstate(self.c,self.h)
        assert v["bedRest"]["sleepUntil"]==deadline and not v["bedRest"]["sleepSeconds"]
        v=await self.step(v,"bed_collect")
        assert not v["bedRest"]["sleepUntil"]
        return v
    async def road(self,v,region,target=None):
        v=await self.step(v,f"depart:road:{region}:0")
        found=None
        for _ in range(45):
            e=v.get("edge")
            if not e:break
            offer=(e.get("adventureOffer164") or {}).get("id")
            if target and offer==adv.OPEN+target and not found:
                v=await self.step(v,offer)
                story=adv.catalogue()[target]
                finals={x["id"] for x in story["endings"] if x["outcome_type"]=="good"}
                if not finals:finals={x["id"] for x in story["endings"] if x["outcome_type"] not in adv.FATAL}
                path=min(possible_paths(story,lambda _,c:c.get("ending_id") in finals),key=lambda path:(sum(len(c.get("effects",[])) for _,c in path),len(path)))
                for stage,c in path:
                    action=action_for(story,stage,c)
                    visible=next(x for x in v["edge"]["event"]["choices"] if x["id"]==action)
                    assert not visible.get("unavailable"),visible
                    v=await self.step(v,action)
                    receipt=(v.get("edge") or v["returnSummary"])["decisionResult163"]
                    assert receipt["choice"]==visible["label"] and receipt["text"]
                    assert all(x["after"]-x["before"]==x["delta"] for x in receipt.get("changes",[]))
                found=path[-1][1]["ending_id"]
                continue
            if e.get("complete"):break
            if e.get("enemy"):
                # The actual ambush is accepted, not forced; withdraw if unsafe.
                if v["selfVitals"]["hp"]<24 or v["selfVitals"]["stamina"]<4:
                    v=await self.step(v,"retreat");break
                action="strike"
            elif e.get("event"):
                available=[x for x in e["event"]["choices"] if not x.get("unavailable") and all(e.get("stock",{}).get(k,0)>=n for k,n in x.get("supplies",{}).items()) and x.get("stamina_cost",0)<=v["selfVitals"]["stamina"]]
                if not available:
                    v=await self.step(v,"retreat");break
                action=min(available,key=lambda x:(x.get("stamina_cost",0), len(x.get("supplies",{}))))["id"]
            else:
                if v["selfVitals"]["stamina"]<8:break
                action=f"path:{region}"
            v=await self.step(v,action)
        if v.get("edge"):v=await self.step(v,"home")
        v,_=await self.reload(v)
        return v,found


@pytest.mark.asyncio
async def test_fresh_signed_native_story_progression_254(test_client,fresh_hut_per_test,play_profile,monkeypatch):
    c,s=test_client
    # Accepted 224 tutorial helpers use only real normal commands when warm=False.
    uid,h,me,v=await to_bench(c,monkeypatch,s,preset="preset_m_hunter_0",origin="hunter",warm=False)
    cid=uuid.UUID(me["id"])
    trace=[{"checkpoint":"native auth+intro+real first excursion and bench arrival",**public_record(v)}]
    j=Journey(c,s,h,uid,"Испытатель",trace,play_profile)
    before=await items_by_code(s,cid)
    assert v["craft224"]["ready"]
    v=await j.step(v,"first_weapon_crafted")
    crafted=v["craft224"]["craftedItem"]["id"]
    now=await items_by_code(s,cid)
    assert now["knotted_cudgel"]==1 and before["dry_branch"]-now["dry_branch"]==1 and before["bast"]-now["bast"]==1
    v=await j.step(v,"first_weapon_equipped")
    for action in ("ready_night","upstairs","door_exited","depart","fallen_birch","pry_bark_with_tool_or_hand","home",
                   "first_expedition_resolved","door_entered","loot_deposited_to_chest"):
        v=await j.step(v,action)
    while not v["done"]:
        v=await j.step(v,v["dialogue"]["choices"][0]["id"] if v.get("dialogue") else v["action"])
    assert v["roads"]["completed"]==0 and [x["id"] for x in v["roads"]["regions"]]==[progression222.ORDER[0]]
    endings={}
    # Native first-local guarantee offers these stories, not test injection.
    for target in progression222.LOCAL[progression222.ORDER[0]]:
        for attempt in range(3):
            if v["selfVitals"]["stamina"]<55 or v["selfVitals"]["hp"]<50:
                v=await j.sleep(v)
            v,end=await j.road(v,0,target)
            if end:
                endings[target]=end
                break
        assert target in endings,(target,trace[-10:])
    for _ in range(3):
        if progression222.ORDER[1] in {x["id"] for x in v["roads"]["regions"]}:break
        if v["selfVitals"]["stamina"]<55 or v["selfVitals"]["hp"]<50:
            v=await j.sleep(v)
        v,_=await j.road(v,0)
    assert progression222.ORDER[1] in {x["id"] for x in v["roads"]["regions"]},v["roads"]
    if v["selfVitals"]["stamina"]<55 or v["selfVitals"]["hp"]<50:v=await j.sleep(v)
    v=await j.step(v,"depart:road:1:0")
    assert v["edge"]["regionId"]==progression222.ORDER[1]
    v=await j.step(v,"home")
    v,returned=await j.reload(v)
    assert returned["id"]==me["id"]
    async with s() as db:
        hero=await db.get(Character,cid)
        assert all(hero.narrative[adv.STATE][sid]["endings"]==[end] for sid,end in endings.items())
        assert progression222.ORDER[1] in hero.narrative[progression222.KEY]["admitted"]
        item=await db.get(Item,uuid.UUID(crafted));assert item and item.owner_char_id==cid
    write("fresh",{"scope":"signed native commands only; no DB writes after registration; seeded ordinary RNG, no forced rolls; elapsed time only when necessary","endings":endings,
                   "completed_road_count":v["roads"]["completed"],"inventory":dict(await items_by_code(s,cid)),"trace":trace})


@pytest.mark.asyncio
async def test_developed_signed_checkpoint_boss_relic_order_254(test_client,fresh_hut_per_test,play_profile):
    c,s=test_client
    uid=uuid.uuid4().int%2**48
    h,me=await auth(c,uid,"Опытная испытательница")
    v=await getstate(c,h)
    v=await execute(c,h,v,"intro224_seen")
    v=await execute(c,h,v,"preset_f_scout_0",name="Опытная испытательница",origin="hunter")
    cid=uuid.UUID(me["id"])
    from app.core.game_data import game_data_manager
    from app.domains.world import relic252,buffy245_hut,buffy245_stories,fate199,marineris234w,felix212,sparks153
    from .test_content232 import skills_for,PROFILES
    # Explicit synthetic prior-save construction only. It stops before the
    # investigated Mire boss, before relic cleansing, before the commune order.
    # No later progress/health/loot injection.
    async with s() as db:
        hero=await db.get(Character,cid)
        hero.onboarding_step=5
        now=int(time.time())
        raw={"version":"0.3.0","resident":True,"room":"izba","road_count":8,"journeys":8,"position":[185,765],
             "revision":v["revision"],"rest":now,
             "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]},
             "road_flags":["FLAG_045_MEZHA_CLUE_FOUND"],
             mire060.KEY:{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL","receipt":{"mireOutcome":"A_FULL"}},
             marineris234w.STATE:{"trust":3,"flags":["known"],"gifts":["brooch"]},
             felix212.KEY:{"trust":1,"seen":["prior"]}}
        hero.skills={**hero.skills,**skills_for(PROFILES[-1])}
        hero.narrative=raw
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hero.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True;room.stations={"workbench":3}
        house=await db.get(Hut,hero.hut_id);house.world_flags={"stove044":{"until":now+3000,"fires":1}}
        for code in ("rags","wood_chips","dry_branch","bast","iron_strip","rawhide_strap","bog_oak","rusty_nails","wolf_sinew"):
            db.add(Item(owner_char_id=cid,hut_id=hero.hut_id,category=ItemCategory.RESOURCE,template_code=code,quantity=10))
        await db.commit()
    await equip(s,cid)
    async with s() as db:
        hero=await db.get(Character,cid)
        row=relic252.new_item(hero,"250_axe",game_data_manager.current.recipes_riddles.recipes["iron_cleaver"])
        row.equipped_slot="MAIN_HAND"
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))).all():item.equipped_slot=None
        for _ in range(3):relic252.trigger(hero,row)
        raw=dict(hero.narrative);relic252.mutable(raw)["claims"]["250_axe"]=str(row.id)
        hero.narrative=raw;rid=row.id;db.add(row)
        await db.commit()
    trace=[]
    j=Journey(c,s,h,uid,"Опытная испытательница",trace,play_profile)
    v=await getstate(c,h);v,existing=await j.reload(v)
    assert existing["id"]==str(cid) and v["done"]
    assert existing["appearance"]["preset"]=="preset_f_scout_0"
    before=await items_by_code(s,cid)
    # Native selected region boss investigation, real opening/rounds/decision.
    state=await mire_get(c,j.h)
    assert state["status"]=="available",state
    async def mire(action):
        nonlocal state
        state=await mire_run(c,j.h,state,action)
        trace.append({"mire_action":action,"revision":state["revision"],"status":state["status"],
                      "hp":state.get("combat",{}).get("player",{}).get("hp") if state.get("combat") else None,
                      "enemy":(state.get("combat") or {}).get("enemy",{}).get("id"),
                      "phase":(state.get("combat") or {}).get("enemy",{}).get("phase"),
                      "reward":state.get("rewardStatus")})
    for action in ("investigate","follow","read_tracks","inspect_patrol","approach_bolotnik","fight"):
        await mire(action)
    assert state["combat"]["enemy"]["id"]=="bog_wraith"
    for _ in range(30):
        if state["status"]!="combat":break
        await mire(tactic(state["combat"],"mire"))
    assert state["status"]=="aftermath",state
    for action in ("proceed","read_marks","examine_order","discover","home"):await mire(action)
    assert state["bossDiscovered"]
    # Voluntary order is purchased at actual home, consumes exact material.
    v=await getstate(c,j.h)
    orders=await orders_get(c,j.h)
    assert orders["canOrder"],orders
    order=await orders_send(c,j.h,orders["revision"],"dry_bed")
    assert order.status_code==200,order.text
    # Order and actual bed sleep are native; clock-only elapsed time.
    v=await getstate(c,j.h)
    v=await j.sleep(v)
    assert (await orders_get(c,j.h))["last"]["used"]
    assert (await items_by_code(s,cid))["rags"]==before["rags"]-1
    trace.append({"commune_order":"dry_bed","used":True,"rags_delta":-1})
    async def repair_equipment():
        async with s() as db:
            rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
            ids=[str(x.id) for x in rows if x.equipped_slot and x.durability is not None and x.durability<x.max_durability]
        for item_id in ids:
            res=await c.post("/crafting/maintain",headers=j.h,json={"item_id":item_id})
            assert res.status_code==200,res.text
            trace.append({"gear":"maintain","status":res.status_code})
    await repair_equipment()
    state=await mire_get(c,j.h)
    phases=set()
    for attempt in range(3):
        await mire("resume");await mire("prepare_boss");await mire("fight")
        for _ in range(30):
            if state["status"]!="combat":break
            combat=state["combat"]
            phases.add(combat["enemy"]["phase"]["number"])
            intent=combat["enemy"]["intent"]["id"]
            enabled={a["id"] for a in combat["actions"] if a["enabled"]}
            if intent=="heavy":candidates=("dodge","guard")
            elif combat["enemy"].get("opening"):candidates=("heavy","attack","guard")
            elif intent=="brace":candidates=("guard","attack") if combat["player"]["stamina"]<20 else ("attack","guard")
            else:candidates=("attack","guard")
            await mire(next(x for x in candidates if x in enabled))
        if state["status"]=="decision":break
        assert state["status"]=="return",state
        await mire("home")
        v=await getstate(c,j.h)
        v=await j.sleep(v)
        await repair_equipment()
        state=await mire_get(c,j.h)
    write("veteran-partial",{"state":state,"trace":trace})
    assert state["status"]=="decision",state
    assert phases=={1,2,3},phases
    for action in ("secret","home","report"):await mire(action)
    assert state["status"]=="complete" and state["rewardStatus"]=="granted"
    assert (await items_by_code(s,cid))[mire063.TROPHY["code"]]==1
    # Actual receipt replay cannot mint duplicate victory trophy.
    assert (await c.post("/v063/mire/command",headers=j.h,json={"revision":state["revision"],"action":"report"})).status_code==409
    v=await getstate(c,j.h)
    v,_=await j.reload(v)
    # Real worn UUID is repaired by normal endpoint, preserving binding/phase.
    async with s() as db:
        row=await db.get(Item,rid);wear=row.durability;cap=row.max_durability;assert wear<cap
    res=await c.post("/crafting/maintain",headers=j.h,json={"item_id":str(rid)})
    assert res.status_code==200,res.text
    async with s() as db:
        row=await db.get(Item,rid);assert row.durability==cap and relic252.state(row)["phase"]=="awake"
    trace.append({"gear":"repair","wear_before":wear,"wear_after":cap})
    v=await getstate(c,j.h)
    v=await j.sleep(v)
    # Existing relic's own narrative appears organically when visiting origin,
    # pause/return after the first real choice, then actual final cleansing.
    completed=False
    for attempt in range(4):
        v=await j.step(v,"depart:road:0:0")
        for _ in range(5):
            if (v["edge"].get("event") or {}).get("id")=="250_axe":break
            if v["edge"].get("enemy"):v=await j.step(v,"strike")
            elif v["edge"].get("event"):
                available=[x for x in v["edge"]["event"]["choices"] if not x.get("unavailable") and not x.get("supplies")]
                if not available:break
                v=await j.step(v,min(available,key=lambda x:x.get("stamina_cost",0))["id"])
            elif not v["edge"].get("complete"):v=await j.step(v,"path:0")
            else:break
        if (v["edge"].get("event") or {}).get("id")=="250_axe":
            labels={x["id"] for x in v["edge"]["event"]["choices"]}
            if relic252.PREFIX+"free" not in labels:
                v=await j.step(v,relic252.PREFIX+"a")
                v=await j.step(v,"home")
                v,_=await j.reload(v)
                continue
            v=await j.step(v,relic252.PREFIX+"free")
            assert "очищена" in v["edge"]["decisionResult163"]["text"].lower()
            completed=True
        v=await j.step(v,"home")
        if completed:break
    assert completed
    v,returned=await j.reload(v)
    assert returned["id"]==str(cid)
    async with s() as db:
        actor=await db.get(Character,cid);row=await db.get(Item,rid)
        assert relic252.state(row)["phase"]=="free"
        assert actor.narrative[marineris234w.STATE]["trust"]==3 and actor.narrative[felix212.KEY]["trust"]==1
        assert actor.narrative[mire063.KEY]["rewardStatus"]=="granted"
    write("veteran",{"scope":"explicit synthetic prior checkpoint; after preparation all changes by signed native commands, ordinary RNG, only elapsed time advanced","boss_phases":sorted(phases),"trophy_count":1,"relic":"cleansed existing UUID","inventory":dict(await items_by_code(s,cid)),"trace":trace})

"""Directed author-graph and native HTTP integration proofs (synthetic only)."""
import asyncio
from collections import deque
from copy import deepcopy
import json
import os
import re
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
import time
import uuid

import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.crafting import mastery
from app.domains.world import adventure164 as adv, content232 as c, fate201, fate199, survival, expedition, life153, weather130
from app.models.game import Character, Item, ItemCategory
from .test_mire060 import make_hero, game_view, ok, command, items_by_code
from .test_package5_integration import test_client, fresh_hut_per_test

@pytest.fixture(autouse=True)
def enable(monkeypatch):
    for k in ("enable_adventure164","enable_road_content232","five_sparks153_enabled","enable_fate201",
              "enable_decision_memory196"):
        monkeypatch.setattr(settings,k,True)
    monkeypatch.setattr(settings,"app_env","development")


PROFILES=(
    ("Первый выход",1,[3]*6,[]),
    ("Бондарь",5,[5,5,3,6,3,3],["carpenter","knife"]),
    ("Травница",6,[3,3,4,6,5,5],["herbalist","rain"]),
    ("Охотник",7,[5,6,6,3,5,3],["boots","weapon","knife"]),
    ("Кожевница",6,[3,6,4,4,3,6],["tanner","boots"]),
    ("Старый сказитель",9,[3,3,5,6,7,7],["rain"]),
    # broad but valid native level-14 specialization for hard conditions.
    ("Подготовленный",14,[7]*6,["smith","carpenter","tanner","herbalist","boots","weapon","knife","rain"]),
)
CROSS={
    "LAPOT":[("MUSH","E5",["mush_kin"])], "EGG":[("MUSH","E2",["old_cap"])],
    "SALT":[("BOG","E4",["frogs"])], "SUN":[("MUSH","E5",["mush_kin"])],
    "RING":[("SALT","E6",["fishing"])], "WAKE":[("LIPA","E8",["shifts","bells"])],
    "ROOF":[("CUCKOO","E6",["cu_home","cu_chorus"])],
    "MILK":[("HAY","E6",["hay_home","hay_seam"])],
}
def past(short):
    rows={}
    for source,end,facts in CROSS.get(short,[]):
        rows[c.key(source)]={"endings":[end],"endingFacts232":{end:facts},"firstSeenAt":1}
    return rows

def skills_for(profile):
    _,level,stats,tags=profile
    p={"schema":2,"rules_version":fate201.VERSION,"xp":fate199.THRESHOLDS[level-1],
       "allocated":dict(zip(fate199.STATS,[n-3 for n in stats])),"milestones":[]}
    settings_map={f"profession_{x}":{"exp":mastery.thresholds[1],"level":2}
                  for x in ("smith","carpenter","tanner","herbalist") if x in tags}
    return {fate201.KEY:p,**settings_map}

def projection_profile(profile,short):
    _,_,_,tags=profile
    char=SimpleNamespace(id=uuid.uuid4(),narrative={adv.STATE:past(short),"resident":True},
                         skills=skills_for(profile),appearance={},onboarding_step=5)
    gear=set()
    if "boots" in tags:gear.add("CONTENT232_BOOTS")
    if "knife" in tags:gear.add("CONTENT232_KNIFE")
    if "weapon" in tags or "knife" in tags:gear.add("EQUIP_WEAPON")
    edge={"adventureGear164":list(gear),"adventureAir164":{"weather":"rain" if "rain" in tags else "clear"}}
    return char,edge

def trace(story, profile):
    char,edge=projection_profile(profile,story["id"].removeprefix(c.PREFIX))
    scenes={x["id"]:x for x in story["scenes"]}
    # Prune marks no reachable future authored predicate refers to; this is a
    # graph state reduction, not a heuristic cutoff or skipped branch.
    marks={m for node in scenes.values() for ch in node["choices"] for m in ch["set_flags"]}
    needed={stage:{t for choice in node["choices"] for gate in (
        *[g.removeprefix("CONTENT232:") for g in choice["requirements"] if g.startswith("CONTENT232:")],
        *[v["when"] for v in choice.get("variants232",())]) for t in re.split("[+/]",gate) if t in marks}
        for stage,node in scenes.items()}
    successors={stage:{n for choice in node["choices"] for row in (choice,*choice.get("variants232",()))
                       if (n:=row["next_scene"])} for stage,node in scenes.items()}
    changed=True
    while changed:
        old=sum(map(len,needed.values()))
        for stage,nxt in successors.items():
            for n in nxt:needed[stage].update(needed[n])
        changed=sum(map(len,needed.values()))!=old
    @lru_cache(maxsize=None)
    def gate(text,flags):
        return c.requirement(char,edge,{"flags":flags},text)
    def allowed(choice,flags):
        return all(req=="CONTENT232_NEW" or gate(req.removeprefix("CONTENT232:"),flags)
                   for req in choice["requirements"])
    queue=deque([(story["start_scene"],frozenset(),[])])
    seen=set(); ends={}; reached=set(); variants=set()
    while queue:
        stage,flags,path=queue.popleft()
        flags=flags & needed[stage]
        if (stage,flags) in seen:continue
        seen.add((stage,flags))
        choices=[x for x in scenes[stage]["choices"] if allowed(x,flags)]
        assert choices,(story["id"],stage,flags,profile[0])
        for choice in choices:
            selected=next((v for v in choice.get("variants232",()) if gate(v["when"],flags)),choice)
            reached.add(choice["id"])
            if selected["result_text"]!=choice["result_text"]:
                variants.add((choice["id"],selected["result_text"]))
            next_path=[*path,(stage,choice["id"],selected["result_text"])]
            if end:=selected["ending_id"]:
                ends.setdefault(end,next_path)
            else:queue.append((selected["next_scene"],flags|frozenset(choice["set_flags"]),next_path))
    return ends,reached,variants

def catalog():
    # Pure catalog for parametrization independent of pytest runtime settings.
    return {s["id"]:s for s in adv._catalogue(True,True).values() if s["id"].startswith(c.PREFIX)}

def test_source_integrity_and_all_reachable():
    rows=catalog()
    assert len(rows)==20
    assert sum(len(s["scenes"]) for s in rows.values())==126
    assert sum(len(s["endings"]) for s in rows.values())==112
    assert sum(len(n["choices"]) for s in rows.values() for n in s["scenes"])==377
    ends_count=choices_count=variants_count=0
    for sid,story in rows.items():
        all_ends=set();all_choices=set();all_variants=set()
        for prof in PROFILES:
            endings,choices,variants=trace(story,prof)
            all_ends.update(endings);all_choices.update(choices);all_variants.update(variants)
        assert all_ends=={e["id"] for e in story["endings"]},(sid,all_ends)
        assert all_choices=={a["id"] for s in story["scenes"] for a in s["choices"]},(sid,all_choices)
        expected={(choice["id"],v["result_text"]) for s in story["scenes"] for choice in s["choices"] for v in choice.get("variants232",())}
        assert all_variants==expected,(sid,expected-all_variants)
        ends_count+=len(all_ends);choices_count+=len(all_choices);variants_count+=len(all_variants)
    assert (ends_count,choices_count,variants_count)==(112,377,33)
    original=adv._catalogue(True,False)
    expanded=adv._catalogue(True,True)
    for sid,story in original.items():
        for node,other in zip(story["scenes"],expanded[sid]["scenes"]):
            assert other["choices"][:len(node["choices"])]==node["choices"]
        assert story["endings"]==expanded[sid]["endings"]
    assert sum(len(n["choices"]) for sid,s in expanded.items() if sid not in rows for n in s["scenes"])-sum(
        len(n["choices"]) for s in original.values() for n in s["scenes"])==6

def test_conditions_use_facts_not_global_marks_and_equipment():
    char,edge=projection_profile(PROFILES[0],"LAPOT")
    assert c.requirement(char,edge,{},"mush_kin")
    char.narrative[adv.STATE][c.key("MUSH")]["endings"]=["E2"]
    assert not c.requirement(char,edge,{},"mush_kin")
    assert not c.requirement(char,edge,{},"knife/boots")
    assert not c.requirement(char,edge,{},"charisma>=5")
    assert not c.requirement(char,edge,{},"smith")
    assert c.requirement(char,edge,{"flags":["smith"]},"smith")

def test_followups_require_exact_final_not_last_or_uncommitted():
    rows=catalog()
    raw={adv.STATE:{"ADV_164_05_LAST_FIRE":{"endings":["END_164_05_TRAIL"],"lastEnding":"different"}}}
    assert c.source_ready(raw,rows[c.key("SHOES")])
    raw[adv.STATE][c.key("LIPA")]={"endings":["E2"],"endingFacts232":{"E8":["shifts","bells"],"E2":["darya_dead"]}}
    assert not c.source_ready(raw,rows[c.key("WAKE")])
    raw[adv.STATE][c.key("LIPA")]["endings"]=["E2","E8"]
    assert not c.source_ready(raw,rows[c.key("WAKE")])
    raw[adv.STATE][c.key("LIPA")]["endings"]=["E8"]
    assert c.source_ready(raw,rows[c.key("WAKE")])
    assert not c.source_ready(raw,rows[c.key("KNOCK")])

async def direct_fixture(client,sessions,story,profile,*,hp=100):
    # Directed prerequisites: synthetic learned origin/profile/region admission
    # only. No authored step or economic reward is pre-completed for target.
    hero,headers=await make_hero(client,sessions,roads=8,arm=False,hp=hp)
    _,_,_,tags=profile
    async with sessions() as db:
        char=await db.get(Character,hero)
        char.skills=skills_for(profile);char.hp=hp;char.max_hp=max(hp,char.max_hp);char.stamina=char.max_stamina
        char.appearance={}
        for tag,code,cat,slot in (("boots","bast_lapti",ItemCategory.ARMOR,"BOOTS"),
                                  ("knife","iron_cleaver",ItemCategory.WEAPON,"MAIN_HAND"),
                                  ("weapon","spiked_club",ItemCategory.WEAPON,"MAIN_HAND")):
            if tag not in tags or (tag=="weapon" and "knife" in tags):continue
            db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=cat,template_code=code,
                        quantity=1,equipped_slot=slot,durability=50,max_durability=50,genetics={}))
        await db.flush()
        raw=deepcopy(char.narrative)
        raw.update(journeys=10,road_turn=10)
        raw[adv.STATE]=past(story["id"].removeprefix(c.PREFIX))
        air={"weather":"rain" if "rain" in tags else "clear","part":"day","slot":1}
        items=await survival.inventory(db,char)
        edge=dict(area="overgrown_edge",phase="day",visited=["PROP_042_EVT_OE_04"],bag={},event=None,
                  journey094=dict(hpLost=0,staminaSpent=0,spent={}),stock=survival.stock(items),
                  sick=False, notice="", wounds=0, resolved232=1)
        if story["region"]!=c.EDGE:
            idx=next(i for i,r in enumerate(expedition.regions) if r["id"]==story["region"])
            raw["road_flags"]=list(expedition.regions[idx]["any"])
            # Directed existing route prerequisites; admission did not grant loot.
            if "knife" not in tags and "weapon" not in tags:
                # 164 existing regional road may require equipment for admission;
                # test behind that road's admitted marker with a bare hero.
                edge.update(region=idx,mode=0,limit=5,solved=1,camps=0,bleed=False,curse=0)
            else:
                expedition.start(raw,edge,f"road:{idx}:0",items,char)
                edge["solved"]=1
        edge.update({adv.MARK:True,c.MARK:True,"adventureAir164":air,adv.SCENE:{"id":story["id"],"stage":story["start_scene"]},"sideUsed164":True})
        life153.start_marker(edge)
        if "region" in edge:
            expedition.refresh(items,edge,char)
        else:adv.refresh(items,edge)
        raw[adv.STATE][story["id"]]=dict(stage=story["start_scene"],flags=[],decisions=[],endings=[],firstSeenAt=1,
                                         content232=True,facts232=[],air232=air)
        raw["edge"]=edge;char.narrative=raw
        await db.commit()
    return hero,headers,await game_view(client,headers)

@pytest.mark.asyncio
async def test_natural_edge_offer_and_resume_drain(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    hero,h=await make_hero(client,sessions,roads=1,hp=100)
    state=await game_view(client,h)
    state=await ok(client,h,state,"depart:overgrown_edge")
    assert "adventureOffer164" not in state["edge"]
    state=await ok(client,h,state,"explore")
    assert "adventureOffer164" not in state["edge"]
    # The real ordinary decision has already resolved before a novel cue
    # appears. Can't replace the native resource node.
    state=await ok(client,h,state,state["edge"]["event"]["choices"][0]["id"])
    offer=state["edge"]["adventureOffer164"]
    assert offer== (await game_view(client,h))["edge"]["adventureOffer164"]
    assert offer["id"].startswith(adv.OPEN+c.PREFIX)
    state=await ok(client,h,state,offer["id"])
    assert state["edge"]["adventure164"]["stage"]=="1"
    action=state["edge"]["event"]["choices"][0]["id"]
    state=await ok(client,h,state,action)
    stage=state["edge"]["adventure164"]["stage"]
    assert state["edge"]["decisionResult163"]["text"]
    assert "requirements" not in json.dumps(state["edge"]["event"])
    state=await ok(client,h,state,"home")
    monkeypatch.setattr(settings,"enable_road_content232",False)
    state=await ok(client,h,state,"depart:overgrown_edge")
    state=await ok(client,h,state,"explore")
    state=await ok(client,h,state,state["edge"]["event"]["choices"][0]["id"])
    assert state["edge"]["adventureOffer164"]["id"]==offer["id"]
    state=await ok(client,h,state,offer["id"])
    assert state["edge"]["adventure164"]["stage"]==stage
    assert state["edge"]["event"]==(await game_view(client,h))["edge"]["event"]

@pytest.mark.asyncio
async def test_all_endings_native(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    stats=[]
    for sid,story in catalog().items():
        # New stories have their own comprehensive native route test.
        if sid.removeprefix(c.PREFIX) in {"CUCKOO","HAY","ROOF","MILK"}:continue
        routes={}
        for profile in PROFILES:
            ends,_,_=trace(story,profile)
            for ending,path in ends.items():routes.setdefault(ending,(profile,path))
        assert len(routes)==len(story["endings"])
        for wanted,(profile,path) in routes.items():
            tags=profile[3]
            monkeypatch.setattr(weather130,"conditions",lambda *args: weather130.Conditions("day","rain" if "rain" in tags else "clear",600,1))
            hero,h,state=await direct_fixture(client,sessions,story,profile)
            deltas=[]
            for i,(stage,choice,text) in enumerate(path):
                action=f"side164:{sid}:{stage}:{choice}"
                assert state["edge"]["adventure164"]["stage"]==stage,(sid,wanted,stage,state["edge"])
                assert action in {a["id"] for a in state["edge"]["event"]["choices"]},(sid,wanted,stage,choice,profile[0])
                assert all(set(a)=={"id","label","stamina_cost"} for a in state["edge"]["event"]["choices"])
                before=state
                if i==len(path)-1:
                    dup=await asyncio.gather(command(client,h,before["revision"],action),command(client,h,before["revision"],action))
                    assert all(q.status_code==200 for q in dup),(sid,wanted,[(q.status_code,q.text) for q in dup])
                    state=dup[0].json()
                    assert state["edge"]["decisionResult163"]==dup[1].json()["edge"]["decisionResult163"]
                    assert state["edge"]["bag"]==dup[1].json()["edge"]["bag"]
                else:
                    state=await ok(client,h,state,action)
                receipt=state["edge"]["decisionResult163"]
                assert text in receipt["text"],(sid,wanted,choice,text,receipt)
                deltas.extend(receipt["changes"])
            assert state["edge"]["decisionResult163"]["endingId"]==wanted
            assert not state["edge"].get("adventure164")
            async with sessions() as db:
                raw=(await db.get(Character,hero)).narrative
                row=raw[adv.STATE][sid]
                assert row["endings"]==[wanted] and row["rewarded"] and not row.get("stage")
                assert len(row["lastDecisions"])==len(path)
            assert (await game_view(client,h))["edge"]["decisionResult163"]==state["edge"]["decisionResult163"]
            forged=await command(client,h,state["revision"],action)
            assert forged.status_code==409
            bag={k:v["qty"] for k,v in state["edge"]["bag"].items()}
            old=await items_by_code(sessions,hero)
            state=await ok(client,h,state,"home")
            actual=await items_by_code(sessions,hero)
            for k,n in bag.items():assert actual[k]-old[k]==n,(sid,wanted,k,n,actual,old)
            xp=sum(x["delta"] for x in deltas if x["kind"]=="xp" and x["name"]=="Опыт героя")
            if wanted in c.ADVERSE[sid.removeprefix(c.PREFIX)]: assert xp==0
            stats.append(dict(story=sid,ending=wanted,profile=profile[0],decisions=len(path),heroXp=xp,
                              hpLost=sum(max(0,-x["delta"]) for x in deltas if x["kind"]=="hp"),
                              staminaLost=sum(max(0,-x["delta"]) for x in deltas if x["kind"]=="stamina"),
                              materialUnits=sum(bag.values()),bag=bag,observed=deltas))
        print(f"native {sid}: {len(routes)} endings reached",flush=True)
    assert len(stats)==93
    if out:=os.getenv("SHRON_232_ROUTE_REPORT"):
        Path(out).write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding="utf-8")
    # Each ending was reached by native signed command (with individually
    # directed prerequisites); none guessed from static graph.

def test_story_offer_rotation_and_friday(monkeypatch):
    from datetime import datetime, timezone, timedelta
    char,edge=projection_profile(PROFILES[0],"PAY")
    raw=char.narrative;edge.update({c.MARK:True,"resolved232":1})
    char.hp=100
    raw["journeys"]=8
    c.pin(char,raw,edge,c.EDGE)
    one=edge[c.PIN]["id"]
    assert c.offer(char,raw,edge,c.EDGE)["id"]==one
    c.pin(char,raw,edge,c.EDGE)
    assert raw[c.SCHED][c.EDGE]["counts"][one]==1
    new=deepcopy(edge);new.pop(c.PIN);raw["journeys"]+=1
    c.pin(char,raw,new,c.EDGE)
    assert new[c.PIN]["id"]!=one
    msk=timezone(timedelta(hours=3))
    then=datetime(2026,12,23,11,tzinfo=msk)
    raw[adv.STATE]={c.key("LAPOT"):{"endings":["E2"],"endingFacts232":{"E2":["wage"]},
                                      "endingTimes232":{"E2":int(then.timestamp())}}}
    class Date(datetime):
        stamp=datetime(2026,12,24,23,59,tzinfo=msk)
        @classmethod
        def now(cls,tz=None):return cls.stamp.astimezone(tz)
    monkeypatch.setattr(c,"datetime",Date)
    assert c.key("PAY") not in {s["id"] for s in c.available(char,raw,new,c.EDGE)}
    Date.stamp=datetime(2026,12,25,0,0,tzinfo=msk)
    assert c.key("PAY") in {s["id"] for s in c.available(char,raw,new,c.EDGE)}
    Date.stamp=datetime(2026,12,29,12,tzinfo=msk)
    assert c.key("PAY") in {s["id"] for s in c.available(char,raw,new,c.EDGE)}

@pytest.mark.asyncio
async def test_terminal_defeat_does_not_claim_unreached_final(test_client,fresh_hut_per_test,monkeypatch):
    from app.models.game import CharacterStatus
    client,sessions=test_client;story=catalog()[c.key("MUSH")]
    hero,h,state=await direct_fixture(client,sessions,story,PROFILES[0],hp=2)
    state=await ok(client,h,state,"side164:ADV_232_MUSH:1:MUSH_1_1")
    state=await ok(client,h,state,"side164:ADV_232_MUSH:2:MUSH_2_2")
    assert not state["edge"]
    receipt=state["returnSummary"]["decisionResult163"]
    assert "endingId" not in receipt and "Встреча оборвалась" in receipt["text"]
    assert story["endings"][0]["description"] not in receipt["text"]
    async with sessions() as db:
        char=await db.get(Character,hero);raw=deepcopy(char.narrative)
        row=raw[adv.STATE][story["id"]]
        assert row["stage"]=="resume232_E1" and row["pendingEnding232"]=="E1"
        assert "E1:0" in row["effectClaims232"] and not row.get("endings") and not row.get("rewarded")
        # Directed recovery fixture: prior defeat already committed; a real
        # account would wait/rest via the native recovery timer.
        char.status=CharacterStatus.IDLE;char.hp=100;char.stamina=char.max_stamina
        raw.pop("recover_until",None);char.narrative=raw
        await db.commit()
    state=await game_view(client,h);state=await ok(client,h,state,"depart:overgrown_edge")
    state=await ok(client,h,state,"explore");state=await ok(client,h,state,state["edge"]["event"]["choices"][0]["id"])
    state=await ok(client,h,state,state["edge"]["adventureOffer164"]["id"])
    assert state["edge"]["adventure164"]["stage"]=="resume232_E1"
    state=await ok(client,h,state,"side164:ADV_232_MUSH:resume232_E1:resume_end232")
    assert state["edge"]["decisionResult163"]["endingId"]=="E1"
    assert not any(x["kind"]=="hp" and x["delta"]<0 for x in state["edge"]["decisionResult163"]["changes"])

@pytest.mark.asyncio
async def test_same_choice_real_variant_and_delta(test_client,fresh_hut_per_test):
    client,sessions=test_client;story=catalog()[c.key("STOVE")]
    seen=[]
    for profile in (PROFILES[0],PROFILES[-1]):
        _,h,state=await direct_fixture(client,sessions,story,profile)
        state=await ok(client,h,state,"side164:ADV_232_STOVE:1:STOVE_1_1")
        receipt=state["edge"]["decisionResult163"]
        seen.append((receipt["text"],sum(x["delta"] for x in receipt["changes"] if x["kind"]=="stamina")))
    assert seen[0][0]!=seen[1][0] and seen[0][1]==-3 and seen[1][1]==0

@pytest.mark.asyncio
async def test_all_fifteen_insertions_and_legacy_save_guard(test_client,fresh_hut_per_test):
    client,sessions=test_client
    rows=adv._catalogue(True,True)
    for pack in c.manuscripts():
        for insertion in pack["insertions"]:
            sid=insertion["story"] if insertion["story"].startswith("ADV_") else c.key(insertion["story"])
            story=rows[sid]
            hero,h,_=await direct_fixture(client,sessions,story,PROFILES[-1])
            async with sessions() as db:
                char=await db.get(Character,hero);raw=deepcopy(char.narrative)
                # Directed existing scene prerequisites, not authored rewards.
                row=raw[adv.STATE][sid];row["stage"]=insertion["scene"];raw["edge"][adv.SCENE]["stage"]=insertion["scene"]
                if insertion["id"]=="C231_06":
                    raw[adv.STATE][c.key("LAPOT")]={"endings":["E3"],"endingFacts232":{"E3":["shift_small"]}}
                if insertion["id"]=="C231_01":
                    raw[adv.STATE][c.key("LAPOT")]={"endings":["E5"],"endingFacts232":{"E5":["tiny_pair"]}}
                if insertion["story"].startswith("ADV_"):
                    row.pop("content232",None)
                char.narrative=raw;await db.commit()
            action=f"side164:{sid}:{insertion['scene']}:{insertion['id']}"
            state=await game_view(client,h)
            if insertion["story"].startswith("ADV_"):
                assert action not in {x["id"] for x in state["edge"]["event"]["choices"]}
                rejected=await command(client,h,state["revision"],action)
                assert rejected.status_code==409
                async with sessions() as db:
                    char=await db.get(Character,hero);raw=deepcopy(char.narrative)
                    raw[adv.STATE][sid]["content232"]=True;char.narrative=raw;await db.commit()
                state=await game_view(client,h)
            # All local insertions' special cross-memory fixtures are coherent.
            assert action in {x["id"] for x in state["edge"]["event"]["choices"]},insertion
            state=await ok(client,h,state,action)
            assert insertion["result_text"] in state["edge"]["decisionResult163"]["text"]
            if insertion["next_scene"].startswith("E"):
                assert state["edge"]["decisionResult163"]["endingId"]==insertion["next_scene"]
            else:
                assert state["edge"]["adventure164"]["stage"]==insertion["next_scene"]

"""Private 234. Native signed decisions, committed facts, no repeated payments."""
import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path

import pytest
from app.core.config import settings
from app.domains.world import adventure164 as adv, content232 as c, weather130, fate201, fate199, expedition
from app.models.game import Character
from .test_content232 import (
    test_client, fresh_hut_per_test, enable, catalog, PROFILES, projection_profile,
    direct_fixture, game_view, ok, command, items_by_code, make_hero, skills_for,
)

NEW = ("CUCKOO","HAY","ROOF","MILK")


def all_paths(story, profile):
    """All acyclic routes under one actual engine profile, including variants."""
    char, edge = projection_profile(profile, story["id"].removeprefix(c.PREFIX))
    scenes = {s["id"]:s for s in story["scenes"]}

    def walk(stage, flags, path, visited):
        assert stage not in visited, (story["id"],stage)
        saved={"flags":flags}
        for choice in scenes[stage]["choices"]:
            if adv.requirement(char,edge,saved,choice):
                continue
            variant=c.resolve_variant(char,edge,saved,choice)
            route=[*path,(stage,choice["id"],variant["result_text"])]
            if end:=variant["ending_id"]:
                yield end,route
            else:
                yield from walk(variant["next_scene"],sorted(set(flags)|set(choice["set_flags"])),route,visited|{stage})

    yield from walk(story["start_scene"],[],[],set())


def proof_routes(story):
    """Small deterministic route cover for ALL endings and all result variants."""
    expected={("end",e["id"]) for e in story["endings"]}
    expected|={(choice["id"],row["result_text"]) for node in story["scenes"] for choice in node["choices"]
               for row in (choice,*choice.get("variants232",()))}
    possible=[]
    for prof in PROFILES:
        for ending,path in all_paths(story,prof):
            coverage={("end",ending)}|{(choice,text) for _,choice,text in path}
            possible.append((prof,ending,path,coverage))
    possible_coverage=set().union(*(p[3] for p in possible))
    assert not expected-possible_coverage,(story["id"],expected-possible_coverage)
    while expected:
        route=max(possible,key=lambda p:(len(p[3]&expected),-len(p[2])))
        assert route[3]&expected
        expected-=route[3]
        yield route


def test_native_schema_and_all_base_results_reachable():
    rows=catalog()
    counts=[len(rows[c.key(short)]["endings"]) for short in NEW]
    assert counts==[6,7,3,3]
    assert sum(len(n["choices"]) for short in NEW for n in rows[c.key(short)]["scenes"])==55
    assert sum(len(v.get("variants232",())) for short in NEW for n in rows[c.key(short)]["scenes"] for v in n["choices"])==6
    for short in NEW:
        assert list(proof_routes(rows[c.key(short)]))


@pytest.mark.asyncio
async def test_new_routes_and_receipts(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    records=[]
    for short in NEW:
        story=catalog()[c.key(short)]
        ends=set();choices=set();texts=set()
        for profile,wanted,path,_ in proof_routes(story):
            monkeypatch.setattr(weather130,"conditions",lambda *args: weather130.Conditions("day","rain" if "rain" in profile[3] else "clear",600,1))
            # Directed isolated admission: no step of target story pre-completed.
            hero,h,state=await direct_fixture(client,sessions,story,profile,hp=80)
            initial_inventory=await items_by_code(sessions,hero)
            deltas=[]
            for i,(stage,choice,text) in enumerate(path):
                action=f"side164:{story['id']}:{stage}:{choice}"
                assert state["edge"]["adventure164"]["stage"]==stage
                assert action in {a["id"] for a in state["edge"]["event"]["choices"]}
                assert all(set(a)=={"id","label","stamina_cost"} for a in state["edge"]["event"]["choices"])
                before=state
                if i==len(path)-1:
                    # Concurrent retransmit uses same native revision and must
                    # neither repay nor resettle. The second response is replay.
                    pair=await asyncio.gather(command(client,h,state["revision"],action),command(client,h,state["revision"],action))
                    assert all(r.status_code==200 for r in pair), [r.text for r in pair]
                    state=pair[0].json()
                    assert pair[1].json()["edge"]["decisionResult163"]==state["edge"]["decisionResult163"]
                    assert pair[1].json()["edge"]["bag"]==state["edge"]["bag"]
                else:
                    state=await ok(client,h,state,action)
                receipt=state["edge"]["decisionResult163"]
                assert text in receipt["text"], (short,wanted,choice,receipt)
                assert all(d["delta"]==d["after"]-d["before"] for d in receipt["changes"])
                for kind,field in (("hp","hp"),("stamina","energy")):
                    assert sum(d["delta"] for d in receipt["changes"] if d["kind"]==kind)==state["edge"][field]-before["edge"][field]
                updated=await game_view(client,h)
                assert updated["edge"]["decisionResult163"]==receipt
                assert updated["edge"].get("adventure164")==state["edge"].get("adventure164")
                choices.add(choice);texts.add((choice,text));deltas.extend(receipt["changes"])
            ends.add(wanted)
            assert state["edge"]["decisionResult163"]["endingId"]==wanted
            assert not state["edge"].get("adventure164")
            async with sessions() as db:
                char=await db.get(Character,hero)
                row=char.narrative[adv.STATE][story["id"]]
                assert row["endings"]==[wanted] and row["rewarded"] and not row.get("stage")
                assert len(row["lastDecisions"])==len(path)
                expected=next(e for e in story["endings"] if e["id"]==wanted)
                facts={e["code"] for e in expected["effects"] if e["type"]=="fact232"}
                assert c._facts(char.narrative,short)==facts
                assert fate201.profile(char)["xp"]==fate199.THRESHOLDS[profile[1]-1]+sum(
                    d["delta"] for d in deltas if d["kind"]=="xp" and d["name"]=="Опыт героя")
            assert (await command(client,h,state["revision"],action)).status_code==409
            bag={k:v["qty"] for k,v in state["edge"]["bag"].items()}
            state=await ok(client,h,state,"home")
            inventory=await items_by_code(sessions,hero)
            for k in initial_inventory.keys()|inventory.keys():
                assert inventory[k]-initial_inventory[k]==bag.get(k,0),(short,k,bag)
            xp=sum(d["delta"] for d in deltas if d["kind"]=="xp" and d["name"]=="Опыт героя")
            if wanted in c.ADVERSE[short]: assert xp==0
            records.append(dict(story=short,ending=wanted,profile=profile[0],path=path,observed=deltas,bag=bag,heroXp=xp))
        assert ends=={e["id"] for e in story["endings"]}
        assert choices=={v["id"] for n in story["scenes"] for v in n["choices"]}
        assert texts=={(v["id"],r["result_text"]) for n in story["scenes"] for v in n["choices"] for r in (v,*v.get("variants232",()))}
        print(f"234 native {short}: {len(ends)} endings, {len(choices)} actions, {len(texts)} authored results",flush=True)
    if out:=os.getenv("SHRON_234_ROUTE_REPORT"):
        Path(out).write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")


@pytest.mark.parametrize("start,follow,need,extra,region",[
    ("CUCKOO","ROOF","cu_home","cu_chorus","REG_045_BLACKWOODS"),
    ("HAY","MILK","hay_home","hay_seam","REG_045_ROTTEN_MIRE"),
])
def test_admission_from_committed_ending_only(start,follow,need,extra,region):
    rows=catalog()
    char,edge=projection_profile(PROFILES[0],start)
    edge.update({c.MARK:True,"solved":1})
    char.hp=100; raw=char.narrative
    assert not c.source_ready(raw,rows[c.key(follow)])
    assert c.key(start) in {s["id"] for s in c.available(char,raw,edge,region)}
    assert c.key(follow) not in {s["id"] for s in c.available(char,raw,edge,region)}
    saved={"stage":"2","firstSeenAt":1,"flags":[need,extra],"facts232":[need,extra],"endingFacts232":{"E6":[need,extra]},"endings":[]}
    raw[adv.STATE][c.key(start)]=saved
    assert not c.source_ready(raw,rows[c.key(follow)])
    assert not c.requirement(char,edge,{},extra)
    saved["endings"]=["E6"]
    saved.pop("stage")
    assert c.source_ready(raw,rows[c.key(follow)])
    assert c.requirement(char,edge,{},extra)
    assert c.key(start) not in {s["id"] for s in c.available(char,raw,edge,region)}
    assert c.key(follow) in {s["id"] for s in c.available(char,raw,edge,region)}
    assert not c.available(char,raw,edge,"REG_045_OLD_GRAVEYARD")


@pytest.mark.asyncio
@pytest.mark.parametrize("region,primary,follow,final",[
    (0,"CUCKOO","ROOF","E6"),(1,"HAY","MILK","E6"),
])
async def test_native_regional_discovery_pause_and_real_continuation(test_client,fresh_hut_per_test,monkeypatch,region,primary,follow,final):
    client,sessions=test_client
    profile=(*PROFILES[-1][:3],["smith","carpenter","tanner","herbalist"])
    hero,h=await make_hero(client,sessions,roads=8,hp=100)
    # Synthetic pre-existing resident, valid native stats; target story
    # entries/scheduler and facts start completely absent.
    async with sessions() as db:
        char=await db.get(Character,hero)
        char.skills=skills_for(profile)
        raw=deepcopy(char.narrative);raw["journeys"]=4
        char.narrative=raw
        await db.commit()
    # Fixed ordinary-trip RNG (not authored path, requirements or outcomes).
    # The route engine itself still admits, opens, resolves and settles events.
    monkeypatch.setattr(expedition.random,"random",lambda:0.95)
    monkeypatch.setattr(expedition.random,"choice",lambda seq:seq[0])
    monkeypatch.setattr(expedition.random,"choices",lambda seq,weights,**_: [seq[max(range(len(seq)),key=lambda i:weights[i])]])
    row=catalog()[c.key(primary)]
    primary_path=next(path for ending,path in all_paths(row,profile) if ending==final)

    async def trip(state,target):
        for _ in range(8):
            state=await ok(client,h,state,f"depart:road:{region}:0")
            assert "adventureOffer164" not in state["edge"]
            assert (await command(client,h,state["revision"],adv.OPEN+c.key(target))).status_code==409
            state=await ok(client,h,state,f"path:{region}")
            assert "adventureOffer164" not in state["edge"]
            # Always resolve the ordinary encounter first; no skipping its
            # native result, reward or costs.
            stock=state["edge"]["stock"]
            choice=next(x for x in state["edge"]["event"]["choices"] if all(stock.get(k,0)>=v for k,v in x.get("supplies",{}).items()))
            state=await ok(client,h,state,choice["id"])
            offer=state["edge"].get("adventureOffer164")
            assert state["edge"]["decisionResult163"]["text"]
            if offer and offer["id"]==adv.OPEN+c.key(target):
                assert offer==(await game_view(client,h))["edge"]["adventureOffer164"]
                return await ok(client,h,state,offer["id"])
            state=await ok(client,h,state,"home")
        pytest.fail(("actual ordinary-trip rotation never offered target",target))

    state=await game_view(client,h)
    state=await trip(state,primary)
    first=primary_path[0]
    state=await ok(client,h,state,f"side164:{row['id']}:{first[0]}:{first[1]}")
    stage=state["edge"]["adventure164"]["stage"]
    assert stage!="1"
    state=await ok(client,h,state,"home")
    state=await trip(state,primary)
    assert state["edge"]["adventure164"]["stage"]==stage
    for step,choice,prose in primary_path[1:]:
        state=await ok(client,h,state,f"side164:{row['id']}:{step}:{choice}")
        assert prose in state["edge"]["decisionResult163"]["text"]
    assert state["edge"]["decisionResult163"]["endingId"]==final
    state=await ok(client,h,state,"home")
    async with sessions() as db:
        char=await db.get(Character,hero)
        assert c.source_ready(char.narrative,catalog()[c.key(follow)])
    state=await trip(state,follow)
    assert state["edge"]["adventure164"]["storyId"]==c.key(follow)
    # Special choice enabled by the *actual* prior E6; no memory injected.
    special=f"side164:{c.key(follow)}:1:{follow}_1_3"
    assert special in {a["id"] for a in state["edge"]["event"]["choices"]}
    state=await ok(client,h,state,special)
    assert state["edge"]["decisionResult163"]["text"]
    assert (await game_view(client,h))["edge"]["adventure164"]["stage"]=="3"

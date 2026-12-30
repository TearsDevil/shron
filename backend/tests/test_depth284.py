"""Directed native admission, drain and append-only contract for SHR-284T.
The native signed test uses synthetic region admission, not a campaign run.
"""
from copy import deepcopy
from collections import deque
from types import SimpleNamespace
import asyncio
import json
import pytest
from app.core.config import settings
from app.domains.world import adventure164 as a, survival
from app.models.game import Character
from .test_adventure164 import make, saved, stage_for, action_for
from .test_mire060 import game_view, command, ok
from .test_package5_integration import fresh_hut_per_test, test_client


@pytest.fixture(autouse=True)
def flags(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "development")
    for f in ("enable_adventure164", "five_sparks153_enabled", "enable_world_stories227",
              "enable_wisdom266", "enable_depth284", "enable_equipment160"):
        monkeypatch.setattr(settings, f, True)


def extensions():
    return json.loads((settings.game_data_dir / "road_stories_284.json").read_text())["extensions"]


def test_append_only_contract(monkeypatch):
    monkeypatch.setattr(settings, "enable_depth284", False)
    old = a.catalogue({})
    monkeypatch.setattr(settings, "enable_depth284", True)
    new = a.catalogue({})
    exts = extensions()
    assert len(exts) == 5
    assert {e["story"] for e in exts} == a.DEPTH_STORIES284
    for ext in exts:
        sid = ext["story"]
        before, after = old[sid], new[sid]
        assert before["start_scene"] == after["start_scene"]
        bnodes = {s["id"]: s for s in before["scenes"]}
        nodes = {s["id"]: s for s in after["scenes"]}
        ends = {e["id"]: e for e in after["endings"]}
        assert len(nodes) == len(after["scenes"]) and len(ends) == len(after["endings"])
        assert len(after["scenes"]) >= len(before["scenes"]) + len(ext["scenes"])
        for k, s in bnodes.items():
            n = nodes[k]
            assert {k:v for k,v in n.items() if k != "choices"} == {k:v for k,v in s.items() if k != "choices"}
            assert n["choices"][:len(s["choices"])] == s["choices"]
        assert after["endings"][:len(before["endings"])] == before["endings"]
        for n in nodes.values():
            assert len({c["id"] for c in n["choices"]}) == len(n["choices"])
            for c in n["choices"]:
                assert len(a.action_id(after,n,c)) <= 64
                assert bool(c["next_scene"]) != bool(c["ending_id"])
                if c["next_scene"]: assert c["next_scene"] in nodes
                if c["ending_id"]: assert c["ending_id"] in ends
        gate = ext["entry"]["choice"]
        assert "STORY_284_ENTRY" in gate["requirements"]
        assert a.requirement(SimpleNamespace(),{}, {},gate)
        assert not a.requirement(SimpleNamespace(),{}, {a.DEPTH284: True},gate)
        # One bounded acyclic appended graph; no side-door into a historical scene.
        e_nodes = {s["id"]:s for s in ext["scenes"]}
        reached, terminals = set(), set()
        def visit(n, active):
            assert n not in active
            if n in reached: return
            reached.add(n)
            for c in e_nodes[n]["choices"]:
                if c["next_scene"]:
                    assert c["next_scene"] in e_nodes
                    visit(c["next_scene"], active | {n})
                else: terminals.add(c["ending_id"])
        visit(gate["next_scene"],set())
        assert reached == set(e_nodes)
        assert terminals == {k["id"] for k in ext["endings"]}


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_native_admission_drain_and_wisdom(test_client,monkeypatch):
    client,dbs=test_client
    ext=extensions()[0]; sid=ext["story"]; story=a.catalogue({})[sid]
    entrance=ext["entry"]["choice"]
    e_action=action_for(story,ext["entry"]["scene"],entrance)
    # An already started pre-284 encounter retains the old choice set.
    h0,hdr0,v0=await make(client,dbs,story,open_scene=True)
    assert e_action not in {x["id"] for x in v0["edge"]["event"]["choices"]}
    denied=await command(client,hdr0,v0["revision"],e_action)
    assert denied.status_code >= 400
    assert not a.progress(await saved(dbs,h0),sid).get(a.DEPTH284)
    # Fresh actual start handler pins the version. No ending or resource grant.
    hero,hdr,_=await make(client,dbs,story,open_scene=False)
    async with dbs() as db:
        ch=await db.get(Character,hero)
        raw=deepcopy(ch.narrative);edge=raw["edge"]
        a.start_scene(ch,raw,edge,story)
        a.refresh(await survival.inventory(db,ch),edge)
        ch.narrative=raw
        await db.commit()
    assert a.progress(await saved(dbs,hero),sid)[a.DEPTH284] is True
    v=await game_view(client,hdr)
    assert e_action in {x["id"] for x in v["edge"]["event"]["choices"]}
    monkeypatch.setattr(settings,"enable_depth284",False)
    v=await game_view(client,hdr)
    assert e_action in {x["id"] for x in v["edge"]["event"]["choices"]}
    responses=await asyncio.gather(*(command(client,hdr,v["revision"],e_action) for _ in range(2)))
    assert all(r.status_code==200 for r in responses),[r.text for r in responses]
    x,y=[r.json() for r in responses]
    assert x["revision"]==y["revision"]==v["revision"]+1
    assert x["edge"]["decisionResult163"]==y["edge"]["decisionResult163"]
    v=await game_view(client,hdr)
    assert a.progress(await saved(dbs,hero),sid)["stage"]==entrance["next_scene"]
    assert a.progress(await saved(dbs,hero),sid)["decisions"][0]["choiceId"]==entrance["id"]
    for disposition in ("skipped","read"):
        r=await client.post("/v030/wisdom266",headers=hdr,json={"id":"depth284","disposition":disposition})
        assert r.status_code==200,r.text
        assert next(i for i in r.json()["history"] if i["id"]=="depth284")["status"]==disposition
    assert "depth284" not in str(v["edge"]["event"])
    # The same hero can leave and return via saved stage; here exercise
    # state projection after repeated API reads without a new choice.
    assert (await game_view(client,hdr))["edge"]["event"]["id"]==v["edge"]["event"]["id"]
    assert len(a.progress(await saved(dbs,hero),sid)["decisions"])==1


def positive_route(ext):
    """Longest safe-ish authored route with only earned in-story flags.
    External stat, gear, prior-story and item gates are excluded here rather
    than faked. Native fixture starts at full HP, then pays actual costs.
    """
    nodes={s["id"]:s for s in ext["scenes"]}
    ends={e["id"]:e for e in ext["endings"]}
    # Dynamic programming over DAG and actually accumulated internal facts.
    from functools import lru_cache
    @lru_cache(None)
    def walk(node, facts):
        routes=[]
        for c in nodes[node]["choices"]:
            if set(c["requirements"])-set(facts):continue
            if any(x["type"] in {"medicine","curse","curse285","poison","bleed","delayed_poison","injury","hp"} for x in c["effects"]):continue
            if c["ending_id"]:
                e=ends[c["ending_id"]]
                if e["outcome_type"] not in {"good","bittersweet","jackpot"}:continue
                if any(x["type"] in {"medicine","curse","curse285","poison","bleed","delayed_poison","injury","hp"} for x in e.get("effects",[])):continue
                routes.append(((node,c["id"]),))
            elif c["next_scene"]:
                nxt=walk(c["next_scene"],frozenset(set(facts)|set(c["set_flags"])))
                if nxt:routes.append(((node,c["id"]),)+nxt)
        return max(routes,key=len) if routes else ()
    gate=ext["entry"]["choice"]
    return ((ext["entry"]["scene"],gate["id"]),)+walk(gate["next_scene"],frozenset(gate["set_flags"]))


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
@pytest.mark.parametrize("sid",sorted(a.DEPTH_STORIES284))
async def test_native_five_extended_witnesses(test_client,sid):
    client,dbs=test_client
    ext=next(e for e in extensions() if e["story"]==sid)
    story=a.catalogue({})[sid]
    route=positive_route(ext)
    assert len(route)>5, (sid,route)
    hero,hdr,_=await make(client,dbs,story,open_scene=False)
    async with dbs() as db:
        ch=await db.get(Character,hero)
        raw=deepcopy(ch.narrative);edge=raw["edge"]
        a.start_scene(ch,raw,edge,story)
        a.refresh(await survival.inventory(db,ch),edge)
        ch.narrative=raw
        await db.commit()
    v=await game_view(client,hdr)
    final=None
    for i,(node,cid) in enumerate(route):
        c=next(c for c in stage_for(story,node)["choices"] if c["id"]==cid)
        action=action_for(story,node,c)
        from app.domains.world import adventure_art165 as art
        if key:=getattr(art,"DEPTH284_ART",{}).get((sid,node)):
            assert v["edge"]["adventure164"]["art165"]==art.descriptor(key)
        assert action in {x["id"] for x in v["edge"]["event"]["choices"]},(sid,node,cid)
        if i==len(route)-1:
            replies=await asyncio.gather(*(command(client,hdr,v["revision"],action) for _ in range(2)))
            assert all(r.status_code==200 for r in replies),[r.text for r in replies]
            v,w=[r.json() for r in replies]
            assert v["revision"]==w["revision"]
            assert (v.get("edge") or v["returnSummary"])["decisionResult163"]==(w.get("edge") or w["returnSummary"])["decisionResult163"]
            final=c["ending_id"]
        else:
            v=await ok(client,hdr,v,action)
            if i==3:
                v=await game_view(client,hdr)
    raw=await saved(dbs,hero)
    row=a.progress(raw,sid)
    assert final and row["endings"]==[final] and row["lastEnding"]==final
    assert len(row["lastDecisions"])==len(route)
    assert row["rewarded"]
    assert row["endingProse239"][final]
    if v.get("edge"):
        await ok(client,hdr,v,"home")
    assert a.progress(await saved(dbs,hero),sid)["endings"]==[final]


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_native_new_fatal_exactly_once(test_client):
    from app.domains.world import life153
    client,dbs=test_client
    sid="ADV_164_11_AXE";s=a.catalogue({})[sid]
    ext=next(e for e in extensions() if e["story"]==sid)
    hero,hdr,_=await make(client,dbs,s,open_scene=False,sparks=5)
    async with dbs() as db:
        ch=await db.get(Character,hero)
        raw=deepcopy(ch.narrative);edge=raw["edge"]
        a.start_scene(ch,raw,edge,s)
        a.refresh(await survival.inventory(db,ch),edge)
        ch.narrative=raw
        await db.commit()
    v=await game_view(client,hdr)
    for node,cid in (("S01",ext["entry"]["choice"]["id"]),("X284_AXE_01","X284_AXE_01_3"),
                     ("X284_AXE_04","X284_AXE_04_2"),("X284_AXE_08","X284_AXE_08_2")):
        c=next(c for c in stage_for(s,node)["choices"] if c["id"]==cid)
        v=await ok(client,hdr,v,action_for(s,node,c))
    rev=v["revision"]; action=action_for(s,"X284_AXE_12",next(c for c in stage_for(s,"X284_AXE_12")["choices"] if c["id"]=="X284_AXE_12_3"))
    replies=await asyncio.gather(*(command(client,hdr,rev,action) for _ in range(2)))
    assert all(r.status_code==200 for r in replies)
    x,y=[r.json() for r in replies]
    assert x["revision"]==y["revision"]==rev+1
    assert x["returnSummary"]["lifeOutcome153"]==y["returnSummary"]["lifeOutcome153"]
    assert x["returnSummary"]["lifeOutcome153"]["lost_spark"] is True
    assert x["sparks153"]["sparks"]==4
    raw=await saved(dbs,hero)
    assert a.progress(raw,sid)["endings"]==["X284_AXE_LOST"]
    assert len(raw[life153.REMAINS])==1
    assert (await game_view(client,hdr))["sparks153"]["sparks"]==4


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_native_thaw_persistent_curse_and_partial_ending(test_client):
    from app.domains.world import curse202, fate201
    client,dbs=test_client
    sid="ADV_164_13_THAW";s=a.catalogue({})[sid]
    ext=next(e for e in extensions() if e["story"]==sid)
    hero,hdr,_=await make(client,dbs,s,open_scene=False)
    async with dbs() as db:
        ch=await db.get(Character,hero)
        raw=deepcopy(ch.narrative);edge=raw["edge"]
        a.start_scene(ch,raw,edge,s)
        a.refresh(await survival.inventory(db,ch),edge)
        ch.narrative=raw
        await db.commit()
    v=await game_view(client,hdr)
    route=[("S01",ext["entry"]["choice"]["id"])]
    route.extend(("X284_THAW_"+i.split("_")[0],"X284_THAW_"+i) for i in ("01_1","02_2","06_3","10_3","15_1","19_2","22_2"))
    timer=None
    for node,cid in route:
        c=next(c for c in stage_for(s,node)["choices"] if c["id"]==cid)
        action=action_for(s,node,c)
        if cid.endswith("06_3"):
            r=await asyncio.gather(*(command(client,hdr,v["revision"],action) for _ in range(2)))
            assert all(i.status_code==200 for i in r)
            v,w=[i.json() for i in r]
            assert v["edge"]["decisionResult163"]==w["edge"]["decisionResult163"]
            assert any(q.get("code")=="cold_blood" and q["delta"]==1 for q in v["edge"]["decisionResult163"]["changes"])
            raw=await saved(dbs,hero)
            timer=raw[fate201.CONDITIONS]["curses"]["cold_blood"]
            v=await game_view(client,hdr)
        else:
            v=await ok(client,hdr,v,action)
    assert a.progress(await saved(dbs,hero),sid)["endings"]==["X284_THAW_PARTIAL"]
    if v.get("edge"):await ok(client,hdr,v,"home")
    async with dbs() as db:
        ch=await db.get(Character,hero)
        assert "cold_blood" in curse202.active_codes(ch)
        assert ch.narrative[fate201.CONDITIONS]["curses"]["cold_blood"]==timer
        assert curse202.damage(ch,10)>10


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_native_heavy_injury_is_measured_not_invented(test_client):
    client,dbs=test_client
    sid="ADV_164_12_ECHO";s=a.catalogue({})[sid]
    ext=next(e for e in extensions() if e["story"]==sid)
    hero,hdr,_=await make(client,dbs,s,open_scene=False)
    async with dbs() as db:
        ch=await db.get(Character,hero)
        raw=deepcopy(ch.narrative);edge=raw["edge"]
        a.start_scene(ch,raw,edge,s)
        a.refresh(await survival.inventory(db,ch),edge)
        ch.narrative=raw
        await db.commit()
    v=await game_view(client,hdr)
    route=[("S01",ext["entry"]["choice"]["id"])]
    route.extend(("X284_ECHO_"+i.split("_")[0],"X284_ECHO_"+i) for i in ("01_1","02_1","05_2","08_1","11_1"))
    for node,cid in route:
        c=next(c for c in stage_for(s,node)["choices"] if c["id"]==cid)
        v=await ok(client,hdr,v,action_for(s,node,c))
    before=v["edge"]["hp"]
    c=next(c for c in stage_for(s,"X284_ECHO_14")["choices"] if c["id"]=="X284_ECHO_14_3")
    v=await ok(client,hdr,v,action_for(s,"X284_ECHO_14",c))
    delta=v["edge"]["hp"]-before
    assert -20<=delta<=-10,delta
    assert any(q["kind"]=="hp" and q["delta"]==delta for q in v["edge"]["decisionResult163"]["changes"])
    assert v["sparks153"]["sparks"]==5
    assert a.progress(await saved(dbs,hero),sid)["stage"]=="X284_ECHO_15"


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_native_reeds_consumable_paid_once(test_client):
    from app.models.game import Item, ItemCategory
    client,dbs=test_client
    sid="ADV_164_10_REEDS";s=a.catalogue({})[sid]
    ext=next(e for e in extensions() if e["story"]==sid)
    hero,hdr,_=await make(client,dbs,s,open_scene=False)
    async with dbs() as db:
        ch=await db.get(Character,hero)
        raw=deepcopy(ch.narrative);edge=raw["edge"]
        a.start_scene(ch,raw,edge,s)
        a.refresh(await survival.inventory(db,ch),edge)
        ch.narrative=raw
        await db.commit()
    v=await game_view(client,hdr)
    route=[("S01",ext["entry"]["choice"]["id"])]
    route.extend(("X284_REEDS_"+i.split("_")[0],"X284_REEDS_"+i) for i in ("01_3","04_3","08_3"))
    for node,cid in route:
        c=next(c for c in stage_for(s,node)["choices"] if c["id"]==cid)
        v=await ok(client,hdr,v,action_for(s,node,c))
    action=action_for(s,"X284_REEDS_12",next(c for c in stage_for(s,"X284_REEDS_12")["choices"] if c["id"]=="X284_REEDS_12_1"))
    assert action not in {x["id"] for x in v["edge"]["event"]["choices"]}
    assert (await command(client,hdr,v["revision"],action)).status_code>=400
    assert (await saved(dbs,hero))["edge"]["sick"]
    # Synthetic paired kit fixture, not a campaign grant.
    async with dbs() as db:
        ch=await db.get(Character,hero)
        it=Item(owner_char_id=ch.id,hut_id=ch.hut_id,template_code="antivenom",category=ItemCategory.CONSUMABLE,
                quantity=1,durability=1,max_durability=1)
        db.add(it);await db.flush();uid=it.id
        raw=deepcopy(ch.narrative)
        a.refresh(await survival.inventory(db,ch),raw["edge"])
        ch.narrative=raw
        await db.commit()
    v=await game_view(client,hdr)
    assert action in {x["id"] for x in v["edge"]["event"]["choices"]}
    replies=await asyncio.gather(*(command(client,hdr,v["revision"],action) for _ in range(2)))
    assert all(r.status_code==200 for r in replies)
    x,y=[r.json() for r in replies]
    assert x["edge"]["decisionResult163"]==y["edge"]["decisionResult163"]
    assert any(q.get("code")=="antivenom" and q["delta"]==-1 for q in x["edge"]["decisionResult163"]["changes"])
    async with dbs() as db:
        assert await db.get(Item,uid) is None
    raw=await saved(dbs,hero)
    assert not raw["edge"]["sick"] and raw["edge"]["poison"]==0
    assert a.progress(raw,sid)["stage"]=="X284_REEDS_13"

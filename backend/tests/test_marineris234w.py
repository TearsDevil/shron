"""Directed closed NPC adapter checks. Native choice engine and optional signed HTTP."""
import json
import hashlib
import uuid
from types import SimpleNamespace
from pathlib import Path
import pytest
from app.core.config import settings
from app.domains.world import marineris234w as m, adventure164 as a, content232 as c, xp203, weather130
from .test_content232 import direct_fixture, PROFILES
from .test_mire060 import game_view, ok, command
from .test_package5_integration import test_client, fresh_hut_per_test

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for name in ("enable_marineris234w","enable_adventure164","enable_road_content232","five_sparks153_enabled","enable_fate201"):
        monkeypatch.setattr(settings,name,True)
    monkeypatch.setattr(weather130,"conditions",lambda *args:weather130.Conditions("day","rain",600,1))

def rows():return {s["id"]:s for s in a._catalogue(True,True,marineris=True).values() if m.is_story(s["id"])}

def test_exact_graph_and_art():
    d=m.source(); rs=rows()
    assert (len(rs),sum(len(r["scenes"]) for r in rs.values()),sum(len(n["choices"]) for r in rs.values() for n in r["scenes"]),sum(len(r["endings"]) for r in rs.values()))==(14,75,171,39)
    assert all(not m.is_story(k) for k in a._catalogue(True,True,marineris=False))
    art=json.loads((settings.game_data_dir/"marineris_234w_art.json").read_text())
    for code,entry in art.items():
        path=settings.game_data_dir.parent/"frontend/public/assets/marineris234w"/(code+".webp")
        assert hashlib.sha256(path.read_bytes()).hexdigest()==entry["sha256"]
    for row in rs.values():
        for scene in row["scenes"]:
            assert scene["text"]==d[scene["id"]]["body"].replace("¶","\n\n")
            assert [x["label"] for x in scene["choices"]]==[x["label"] for x in d[scene["id"]]["choices"]]

def hero(raw):
    return SimpleNamespace(id=uuid.uuid4(),narrative=raw,appearance={},skills={},hp=100,max_hp=100,stamina=42,max_stamina=100,biography_log=[])

def test_gate_relationship_and_cooldown(monkeypatch):
    rs=rows();raw={"journeys":8,a.STATE:{}}
    assert m.eligible(raw,rs[m.key("meet")])
    assert not m.eligible(raw,rs[m.key("cat")])
    raw[a.STATE][m.key("meet")]={"endings":["E_paw_1"]}
    raw[m.STATE]={"trust":2,"flags":["hurt"],"lastAt":6}
    assert m.eligible(raw,rs[m.key("peace")])
    assert not m.eligible(raw,rs[m.key("yard")])
    raw[m.STATE]["flags"]=[];raw[m.STATE]["lastAt"]=7
    assert not m.eligible(raw,rs[m.key("cat")])
    raw[m.STATE]["lastAt"]=5
    assert m.eligible(raw,rs[m.key("cat")])
    raw["felix212"]={"seen":["some"],"dead":True}
    assert not m.eligible(raw,rs[m.key("fair")])
    raw["felix212"]["dead"]=False
    assert m.eligible(raw,rs[m.key("fair")])
    monkeypatch.setattr(settings,"enable_marineris234w",False)
    assert not m.eligible(raw,rs[m.key("cat")])
    assert m.key("meet") in a.catalogue(raw)

def trace(root):
    source=m.source()
    q=[(root,frozenset({"fedot"}) if root=="visit" else frozenset(),[])]
    ends={}
    while q:
        node,flags,path=q.pop()
        for i,choice in enumerate(source[node]["choices"],1):
            if any(t[1:] not in flags for t in choice["tags"] if t.startswith("?")):continue
            route=[*path,(node,i)]
            if choice["to"]==".":ends["E_"+node+"_"+str(i)]=route
            else:q.append((choice["to"],flags|frozenset(t for t in choice["tags"] if not t.startswith("?")),route))
    return ends

@pytest.mark.asyncio
async def test_all_39_native_choice_engine_endings(monkeypatch):
    async def no_xp(*args,**kwargs):return 0 # DB grants checked separately through signed HTTP below.
    monkeypatch.setattr(xp203,"award",no_xp)
    total=0
    for story in rows().values():
        root=story["id"].removeprefix(m.PREFIX)
        routes=trace(root)
        assert set(routes)=={e["id"] for e in story["endings"]},root
        for ending,path in routes.items():
            saved=dict(stage=root,flags=[],decisions=[],endings=[],firstSeenAt=1,content232=True,facts232=[])
            raw={"journeys":10,a.STATE:{story["id"]:saved},m.STATE:{"flags":["fedot"]} if root=="visit" else {}}
            char=hero(raw);edge={a.MARK:True,c.MARK:True,a.SCENE:{"id":story["id"],"stage":root},"bag":{},"wounds":0}
            for node,i in path:
                opened=a.current(raw,edge,story["region"]);assert opened and opened[2]["id"]==node
                cmd=a.action_id(story,opened[2],opened[2]["choices"][i-1])
                evt,_=a.present(char,edge,opened);assert cmd in {x["id"] for x in evt["choices"]}
                await a.choose(None,char,raw,edge,story["region"],cmd,[])
                char.narrative=raw
            assert ending in saved["endings"] and not saved.get("stage")
            assert raw[m.STATE]["lastAt"]==10 and char.stamina<=char.max_stamina
            total+=1
    assert total==39

def test_unique_gift_and_real_measured_stamina():
    raw={"journeys":12};char=hero(raw);edge={"bag":{},"adventureGear164":[]}
    effect=dict(tags=["kind","thread","warm"],test=None,root="cat",node="sole")
    m.effect(char,raw,edge,{},effect,[])
    m.effect(char,raw,edge,{},effect,[])
    assert edge["bag"]["story_marineris_thread"]["qty"]==1
    assert raw[m.STATE]["trust"]==2 and char.stamina==54
    m.effect(char,raw,edge,{},dict(tags=["hurt","bruise"],test=None,root="meet",node="fight"),[])
    assert raw[m.STATE]["trust"]==-2 and raw[m.STATE]["bruise"]==2
    m.effect(char,raw,edge,{},dict(tags=["forgive"],test=None,root="peace",node="water"),[])
    assert raw[m.STATE]["trust"]==0 and "hurt" not in raw[m.STATE]["flags"]

@pytest.mark.asyncio
async def test_signed_http_resume_and_end(test_client,fresh_hut_per_test):
    client,sessions=test_client;story=rows()[m.key("meet")]
    ident,h,state=await direct_fixture(client,sessions,story,PROFILES[0])
    for node,i in [("meet",1),("nose",1),("paw",1)]:
        assert state["edge"]["adventure164"]["stage"]==node
        action=f"side164:{story['id']}:{node}:{node}_{i}"
        state=await ok(client,h,state,action)
        state=await game_view(client,h)
    assert not state["edge"].get("adventure164")
    from app.models.game import Character
    async with sessions() as db:
        char=await db.get(Character,ident)
        assert char.narrative[m.STATE]["trust"]==1 and char.narrative[a.STATE][story["id"]]["endings"]==["E_paw_1"]

def test_admission_once_and_sixth(monkeypatch):
    class Digest:
        def hexdigest(self):return "ffffffff"
    monkeypatch.setattr(m.hashlib,"sha256",lambda _:Digest())
    raw={};char=hero(raw);candidates=[rows()[m.key("meet")]]
    for turn in range(1,6):
        raw["journeys"]=turn
        assert not m.admission(char,raw,candidates)
        before=raw[m.STATE]["schedule"].copy()
        assert not m.admission(char,raw,candidates)
        assert raw[m.STATE]["schedule"]==before
    raw["journeys"]=6
    assert m.admission(char,raw,candidates)==candidates

@pytest.mark.asyncio
async def test_signed_all_terminal_routes_and_duplicate(test_client,fresh_hut_per_test):
    from app.models.game import Character
    client,sessions=test_client;total=0
    for story in rows().values():
        root=story["id"].removeprefix(m.PREFIX)
        for ending,path in trace(root).items():
            ident,h,state=await direct_fixture(client,sessions,story,PROFILES[0])
            if root=="visit":
                async with sessions() as db:
                    char=await db.get(Character,ident);char.narrative={**char.narrative,m.STATE:{"flags":["fedot"]}};await db.commit()
                state=await game_view(client,h)
            for node,i in path:
                action=f"side164:{story['id']}:{node}:{node}_{i}"
                assert action in {x["id"] for x in state["edge"]["event"]["choices"]}
                previous=state
                state=await ok(client,h,state,action)
            repeat=await command(client,h,previous["revision"],action)
            assert repeat.status_code==200
            async with sessions() as db:
                char=await db.get(Character,ident)
                saved=char.narrative[a.STATE][story["id"]]
                assert saved["endings"]==[ending] and not saved.get("stage")
                assert len(saved["lastDecisions"])==len(path)
                assert len(char.narrative[m.STATE]["gifts"])==len(set(char.narrative[m.STATE]["gifts"]))
            total+=1
    assert total==39

@pytest.mark.asyncio
async def test_confirmed_felix_death_interrupts_saved_joint_without_reward(monkeypatch):
    async def no_xp(*args,**kwargs):raise AssertionError("XP on aborted joint tale")
    monkeypatch.setattr(xp203,"award",no_xp)
    story=rows()[m.key("fair")]
    saved=dict(stage="barn",flags=[],decisions=[],endings=[],firstSeenAt=1,content232=True)
    raw={a.STATE:{story["id"]:saved},"felix212":{"dead":True}}
    char=hero(raw);edge={a.MARK:True,c.MARK:True,a.SCENE:{"id":story["id"],"stage":"barn"},"bag":{}}
    opened=a.current(raw,edge,story["region"]);event,meta=a.present(char,edge,opened)
    assert "Феликса уже нет" in event["description"] and meta["art"].endswith("portrait.webp")
    await a.choose(None,char,raw,edge,story["region"],event["choices"][0]["id"],[])
    assert saved["endings"]==["MAR_FELIX_ABSENT"] and not saved.get("stage") and not edge["bag"]

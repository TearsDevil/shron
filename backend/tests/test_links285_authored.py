"""Directed tests on actual authored extension JSON; no synthetic choice code.

Region admission uses existing test fixture, but source meanings/ending IDs,
all intermediate decisions, persistent curses and target gates are real API.
"""
from copy import deepcopy
import asyncio,json
import pytest
from app.core.config import settings
from app.models.game import Character
from app.domains.world import adventure164 as adv, survival, consequences285, fate201, curse202
from app.domains.crafting import cudgel266
from .test_adventure164 import possible_paths, seed_trip, saved, action_for
from .test_mire060 import make_hero,game_view,ok,command
from .test_package5_integration import test_client,fresh_hut_per_test

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for k in ("enable_adventure164","five_sparks153_enabled","enable_decision_memory196",
              "enable_depth284","enable_world_stories227","enable_fate201","enable_cudgel266","enable_wisdom266"):
        monkeypatch.setattr(settings,k,True)
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"fate201_secret","local-285-authored-only")

def get(short):
    return next(s for s in adv.catalogue({}).values() if s["id"].endswith("_"+short) and s["id"].startswith("ADV_164_"))

def route(s, *, ending=None, choice=None, external=()):
    ext={"STORY_284_ENTRY","STORY_227_ENTRY",*external}
    found=list(possible_paths(s,lambda _sid,c:c.get("ending_id")==ending if ending else c["id"]==choice,external=frozenset(ext)))
    assert found,(s["id"],ending,choice)
    # BFS witness paths; prefer minimum ordinary resource/health risk.
    return min(found,key=lambda p:(sum(1 for _,c in p for e in c["effects"] if e["type"] in {"injury","curse","curse285","supply_loss","medicine","gear_damage"}),len(p)))

async def admit(client,dbs,cid,h,s):
    await seed_trip(dbs,cid,s,open_scene=False)
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);edge=raw["edge"]
        adv.start_scene(ch,raw,edge,s)
        adv.refresh(await survival.inventory(db,ch),edge)
        ch.narrative=raw
        await db.commit()
    return await game_view(client,h)

async def follow(client,h,v,s,steps):
    for sid,c in steps:
        assert v["edge"]["adventure164"]["stage"]==sid
        a=action_for(s,sid,c)
        assert a in {x["id"] for x in v["edge"]["event"]["choices"]},(sid,c["id"],v["edge"]["event"])
        v=await ok(client,h,v,a)
    return v

def gated_choice(s,gate):
    return next(c for n in s["scenes"] for c in n["choices"] if gate in c["requirements"])

@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
@pytest.mark.parametrize("short,gate,source_short,source_end,target_choice",[
    ("REEDS","HISTORY227_WELL_WITNESS","NAMING_WELL","END_164_02_L227_J",None),
    ("ECHO","HISTORY285_REEDS_RESCUE","REEDS","X284_REEDS_WITNESS",None),
    ("ECHO","HISTORY285_REEDS_RESCUE","REEDS","X284_REEDS_WITNESS","X284_ECHO_30_1"),
    ("THAW","HISTORY285_FIRE_NAMES","LAST_FIRE","X284_FIRE_TRUTH",None),
])
async def test_authored_link_earned_once_and_resume(test_client,short,gate,source_short,source_end,target_choice):
    client,dbs=test_client
    target=get(short); source=get(source_short); c=(next(c for n in target["scenes"] for c in n["choices"] if c["id"]==target_choice) if target_choice else gated_choice(target,gate))
    p=route(target,choice=c["id"],external={gate})
    cid,h=await make_hero(client,dbs,roads=8,arm=True)
    v=await admit(client,dbs,cid,h,target);v=await follow(client,h,v,target,p[:-1])
    sid,last=p[-1];action=action_for(target,sid,last)
    assert action not in {x["id"] for x in v["edge"]["event"]["choices"]}
    w=await client.get("/v030/wisdom266",headers=h)
    assert w.status_code==200 and "links285" not in {i["id"] for i in w.json()["rules"]}
    assert (await command(client,h,v["revision"],action)).status_code==409
    await ok(client,h,v,"home")
    v=await admit(client,dbs,cid,h,source)
    v=await follow(client,h,v,source,route(source,ending=source_end))
    assert v["edge"]["decisionResult163"]["endingId"]==source_end
    if gate.startswith("HISTORY285_"):
        assert consequences285.allowed(await saved(dbs,cid),gate)
    raw=await saved(dbs,cid);index=raw["edge"]["region"]
    source_ending=next(e for e in source["endings"] if e["id"]==source_end)
    delay=next((e for e in source_ending["effects"] if e["type"]=="delayed"),None)
    if delay:
        key=source["id"]+":"+delay["id"]
        assert key in raw[adv.DEFER]["echoes"]
    v=await ok(client,h,v,"home")
    if delay:
        # Actual new road departure, not advancing the clock or setting the due
        # marker by hand. Reopening snapshots may not replay the consequence.
        v=await ok(client,h,v,f"depart:road:{index}:0")
        arrived=await saved(dbs,cid)
        assert key not in arrived[adv.DEFER]["echoes"]
        await game_view(client,h)
        async with dbs() as db:
            ch=await db.get(Character,cid)
            assert sum(x.get("text")==delay["text"] for x in ch.biography_log)==1
        await ok(client,h,v,"home")
    v=await admit(client,dbs,cid,h,target)
    assert v["edge"]["adventure164"]["stage"]==sid
    assert action in {x["id"] for x in v["edge"]["event"]["choices"]}
    assert gate not in json.dumps(v["edge"],ensure_ascii=False)
    replies=await asyncio.gather(*(command(client,h,v["revision"],action) for _ in range(2)))
    assert all(x.status_code==200 for x in replies)
    raw=await saved(dbs,cid)
    assert raw[adv.STATE][source["id"]]["endings"]==[source_end]
    assert sum(x["choiceId"]==last["id"] for x in raw[adv.STATE][target["id"]]["decisions"])==1
    for disposition in ("skipped","read"):
        w=await client.post("/v030/wisdom266",headers=h,json={"id":"links285","disposition":disposition})
        assert w.status_code==200,w.text
        assert next(i for i in w.json()["history"] if i["id"]=="links285")["status"]==disposition
    assert (await client.get("/v030/wisdom266",headers=h)).json()["version"]=="update285"


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_authored_earned_uuid_echo_and_curse_thaw(test_client):
    from app.models.game import Item
    client,dbs=test_client
    cid,h=await make_hero(client,dbs,roads=8,arm=True)
    echo=get("ECHO");p=route(echo,choice="X284_ECHO_04_3",external={"ITEM285_VOIDS"})
    v=await admit(client,dbs,cid,h,echo);v=await follow(client,h,v,echo,p[:-1])
    sid,c=p[-1];a=action_for(echo,sid,c)
    assert a not in {x["id"] for x in v["edge"]["event"]["choices"]}
    # Pre-owned named UUID fixture, only actual use and wear via accepted action.
    async with dbs() as db:
        ch=await db.get(Character,cid);item=next(i for i in await survival.inventory(db,ch) if i.equipped_slot=="MAIN_HAND")
        uid=item.id;item.template_code=cudgel266.CODE;item.durability=35;item.max_durability=35
        item.genetics={cudgel266.META:{"schema":1,"trait":cudgel266.TRAIT,
                    "uses":[{"kind":"fixture","context":f"admission{i}"} for i in range(3)]}}
        raw=deepcopy(ch.narrative);adv.refresh(await survival.inventory(db,ch),raw["edge"]);ch.narrative=raw;await db.commit()
    v=await game_view(client,h);assert a in {x["id"] for x in v["edge"]["event"]["choices"]}
    r=await asyncio.gather(*(command(client,h,v["revision"],a) for _ in range(2)))
    assert all(x.status_code==200 for x in r)
    async with dbs() as db:
        i=await db.get(Item,uid);assert i.durability==34;assert cudgel266.meta(i)["counts"]["adventure"]==1
    await ok(client,h,r[0].json(),"home")
    # Separate synthetic admissible hero: THAW legitimately requires stronger
    # equipment than the named starter-club fixture above.
    cid,h=await make_hero(client,dbs,roads=8,arm=True)
    thaw=get("THAW");p=route(thaw,choice="X284_THAW_06_3")
    v=await admit(client,dbs,cid,h,thaw);v=await follow(client,h,v,thaw,p[:-1])
    sid,c=p[-1];a=action_for(thaw,sid,c)
    r=await asyncio.gather(*(command(client,h,v["revision"],a) for _ in range(2)))
    assert all(x.status_code==200 for x in r)
    v=r[0].json()
    assert any(x.get("code")=="cold_blood" and x["delta"]==1 for x in v["edge"]["decisionResult163"]["changes"])
    raw=await saved(dbs,cid);timer=raw[fate201.CONDITIONS]["curses"]["cold_blood"]
    await ok(client,h,v,"home")
    async with dbs() as db:
        ch=await db.get(Character,cid)
        assert ch.narrative[fate201.CONDITIONS]["curses"]["cold_blood"]==timer
        assert curse202.damage(ch,10)>10

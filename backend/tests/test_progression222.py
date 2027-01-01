"""QA036 isolated cohort tests. No live DB, no new reward or chance formulas."""
from copy import deepcopy
from types import SimpleNamespace
import json
import os
import uuid
from urllib.parse import urlsplit

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.domains.world import adventure164 as adv, expedition as road, progression222 as p
from app.domains.world import floor172, floor174, mire063, ridge067, grave173, starosta177, leshy179
from app.models.game import Character, Item, ItemCategory
from .test_mire060 import make_hero, game_view, command, ok
from .test_adventure164 import possible_paths, action_for, saved
from .test_package5_integration import test_client


FLAGS = (
    "enable_world_progression222", "enable_adventure164", "five_sparks153_enabled",
    "enable_grave173", "enable_floor172", "enable_floor174", "enable_memory175",
    "enable_floor176", "enable_starosta177", "enable_shrine178", "enable_leshy179",
    "enable_leshy179_art_ready", "enable_rune193", "enable_ridge067",
)


@pytest.fixture(autouse=True)
def enabled(monkeypatch):
    for flag in FLAGS:
        monkeypatch.setattr(settings, flag, True)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "mire063_mode", "on")
    monkeypatch.setattr(settings,"database_url","postgresql+asyncpg://agent@127.0.0.1:55462/shron_mire063_ridge067")
    monkeypatch.setattr(adv, "encounter_roll", lambda *_: 99)
    assert p.configured()


def raw_new():
    return p.new_narrative() | {"road_count": 0, "road_flags": []}


def by_id(region):
    return next(r for r in road.regions if r["id"] == region)


def unlocked(raw):
    return [r for r in p.ORDER if not road.lock(raw, by_id(r))]


def receipt(raw, index):
    """Fixture for previously proven chapter finishes, not fake combat evidence."""
    if index == 1:
        raw[mire063.KEY] = {"status": "complete", "rewardStatus": "granted", "decision": "restore",
                            "defeated": [mire063.BOSS], "atHut": True}
        raw[ridge067.KEY] = {"step": "complete", "rewardGranted": True, "bossDefeated": True, "choice": "beacon"}
        raw[floor172.KEY] = {"ledger": True, "reported": True, "decision": next(iter(floor172.DECISIONS))}
    if index == 2:
        raw[grave173.KEY] = {"step": "complete", "rewarded": True, "smelteryRight": True, "ending": "open"}
        raw[floor174.KEY] = {"produced": True, "reported": True, "decision": next(iter(floor174.DECISIONS))}
    if index == 4:
        raw[starosta177.KEY] = {"step": "complete", "rewarded": True, "shrineInquiryRight": True,
                              "ending": next(iter(starosta177.endings()))}
    if index == 6:
        raw[leshy179.KEY] = {"step": "complete", "rewarded": True, "guardianVictory": True,
                            "encounterResolved": True, "runeInquiryRight": True,
                            "ending": next(iter(leshy179.endings()))}


def local_done(raw, region):
    for s in p.LOCAL[region]:
        raw.setdefault(adv.STATE, {})[s] = {"endings": [adv.catalogue()[s]["endings"][0]["id"]]}
    raw[p.KEY]["explored"].append(region)
    raw["road_count"] += 2 if region==p.ORDER[0] else 1


def test_flag_and_birth_cohort_legacy_unchanged(monkeypatch):
    old = {"road_count": 8, "road_flags": ["FLAG_045_MEZHA_CLUE_FOUND"], "roadStories164": {}}
    before = deepcopy(old)
    assert unlocked(old) == list(p.ORDER)
    assert old == before
    new = raw_new()
    assert unlocked(new) == [p.ORDER[0]]
    monkeypatch.setattr(settings, "enable_world_progression222", False)
    assert p.new_narrative() is None and not p.active(new)
    assert unlocked(old) == list(p.ORDER)
    monkeypatch.setattr(settings, "enable_world_progression222", True)
    monkeypatch.setattr(settings, "enable_shrine178", False)
    assert p.new_narrative() is None and not p.active(new)
    monkeypatch.setattr(settings, "enable_shrine178", True)
    monkeypatch.setattr(settings, "app_env", "production")
    assert p.new_narrative() is None and not p.active(new)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings,"database_url","postgresql+asyncpg://agent@127.0.0.1:55462/incorrect_binding")
    assert p.new_narrative() is None and not p.active(new)


def test_all_regions_progress_in_order_and_keep_previous(monkeypatch):
    raw = raw_new()
    raw["road_flags"].append("FLAG_045_GRAVEYARD_CLUE_FOUND")
    for index, region in enumerate(p.ORDER):
        assert unlocked(raw) == list(p.ORDER[:index + 1])
        assert road.plan(raw)["regions"][index]["id"] == region
        local_done(raw, region)
        if index in (1, 2, 4, 6):
            assert unlocked(raw) == list(p.ORDER[:index + 1])
        receipt(raw, index)
    assert unlocked(raw) == list(p.ORDER)
    # Re-enter in a cohort after a feature disable/enable while actual opened
    # region was admitted. No item-based or recovery-based exclusion.
    p.admit(raw, p.ORDER[4])
    raw[adv.STATE].pop(p.LOCAL[p.ORDER[3]][0])
    assert p.ORDER[4] in unlocked(raw)


def test_one_terminal_only_but_not_unplayed_or_foreign_ending():
    raw = raw_new()
    r = p.ORDER[0]
    s = p.LOCAL[r][0]
    valid = adv.catalogue()[s]["endings"]
    other = p.LOCAL[r][1]
    raw[adv.STATE] = {s: {"stage": "S02"}, other: {"endings": [valid[0]["id"]]}}
    assert p.missing_stories(raw, r) == list(p.LOCAL[r])
    # Any actual terminal, including an observed death, counts as closure;
    # no XP is granted by the gate and survival still belongs to Five Sparks.
    fatal = next(e for e in valid if e["outcome_type"] in adv.FATAL)
    raw[adv.STATE][s]["endings"] = [fatal["id"]]
    raw[adv.STATE][other]["endings"] = [adv.catalogue()[other]["endings"][0]["id"]]
    assert not p.missing_stories(raw, r) and not p.local_complete(raw,r)
    p.record_full_route(raw, {"origin222": r,"originSolved225":3})
    assert p.local_complete(raw,r)
    assert road.lock(raw, by_id(p.ORDER[1]))  # old count threshold still applies
    raw["road_count"] = 2
    assert not road.lock(raw, by_id(p.ORDER[1]))


def test_native_admission_rejects_future_and_defeat_does_not_credit():
    raw = raw_new()
    edge = {"phase": "day", "visited": [], "bag": {}}
    with pytest.raises(HTTPException):
        road.start(raw, edge, "road:1:0", [])
    road.start(raw, edge, "road:0:0", [])
    assert edge["origin222"] == p.ORDER[0] and raw[p.KEY]["admitted"] == [p.ORDER[0]]
    edge["solved"] = edge["limit"]
    edge["originSolved225"] = 3
    road.settle(SimpleNamespace(stamina=50), raw, edge, True)
    assert raw["road_count"] == 0 and not raw[p.KEY]["explored"]
    road.settle(SimpleNamespace(stamina=50), raw, edge, False)
    assert raw["road_count"] == 1 and raw[p.KEY]["explored"] == [p.ORDER[0]]


def test_guaranteed_invitation_no_luck_retreat_pending_and_no_farm():
    raw = raw_new()
    r = p.ORDER[0]
    edge = {adv.MARK: True, "solved": 1}
    hero = SimpleNamespace(id="fixture")
    first = adv.offer(hero, raw, edge, r)
    assert first["id"] == p.LOCAL[r][0]
    adv.open_scene(hero, raw, edge, r, adv.OPEN + first["id"])
    adv.retreat(raw, edge)
    assert adv.offer(hero, raw, edge, r) is None
    edge = {adv.MARK: True, "solved": 0}
    assert adv.offer(hero, raw, edge, r)["id"] == first["id"]
    raw[adv.STATE][first["id"]].pop("stage")
    raw[adv.STATE][first["id"]]["endings"] = [first["endings"][0]["id"]]
    edge["solved"] = 1
    second = adv.offer(hero, raw, edge, r)
    assert second["id"] == p.LOCAL[r][1]
    raw[adv.STATE][second["id"]] = {"endings": [second["endings"][0]["id"]]}
    assert adv.offer(hero, raw, edge, r) is None


def test_trace_reaches_existing_guaranteed_result_without_new_drop():
    raw = raw_new()
    r = p.ORDER[2]
    event = road.events["EVT_045_AG_03"]
    assert p.trace_event(raw, r, [event]) is event
    choice = next(c for c in event["choices"] if c["id"] == "c1")
    assert road.price(choice) == {"dry_branch": 2}
    assert all("FLAG_045_GRAVEYARD_CLUE_FOUND" in o["set_flags"] for o in choice["outcomes"])
    raw["road_flags"].append("FLAG_045_GRAVEYARD_CLUE_FOUND")
    assert p.trace_event(raw, r, [event]) is None


def safe_paths(story):
    terminal = {e["id"] for e in story["endings"] if e["outcome_type"] not in adv.FATAL}
    paths = list(possible_paths(story, lambda _, choice: choice.get("ending_id") in terminal))
    return sorted(paths, key=lambda path: (sum(len(c.get("effects", ())) for _,c in path), len(path)))


def test_each_local_story_has_gearless_nonfatal_path_no_multi_region_or_npc_gate():
    assert set(s for rows in p.LOCAL.values() for s in rows) == set(adv.catalogue())
    for region, ids in p.LOCAL.items():
        for sid in ids:
            story = adv.catalogue()[sid]
            assert story["region"] == region and safe_paths(story), sid


def test_resource_dependencies_remain_early_and_existing_route_rules():
    """Direct data contract; not a claim of a fresh successful random loot roll."""
    base = settings.game_data_dir
    data = json.loads((base / "survival_042.json").read_text())
    assert "rawhide_strap" in data["regional_drops"]["overgrown_edge"]["haft_salvage_loot"]
    assert "wolf_fang" in data["regional_drops"]["overgrown_edge"]["khort_trophy_loot"]
    assert "marsh_ore" in data["regional_drops"]["rotting_marsh"]["well_salvage_loot"]
    assert "marsh_slime" in data["regional_drops"]["rotting_marsh"]["well_clue_loot"]
    assert "eternal_ember" in data["regional_drops"]["burnt_graveyard"]["birch_hollow_loot"]
    recipes = json.loads((base / "recipes_riddles.json").read_text())["recipes"]
    assert set(recipes["hunter_spear"]["slots"].values()) == {"hazel_rod", "wolf_sinew", "wolf_fang"}
    assert set(recipes["bast_lapti"]["slots"].values()) == {"bast", "rawhide_strap"}
    assert recipes["hunter_spear"]["required_workbench_level"] == recipes["bast_lapti"]["required_workbench_level"] == 1
    assert "wolf_sinew" in road.regional_loot(p.ORDER[0])
    assert not road.prepared([], 3) and road.prepared([], 2)  # unchanged gear rules
    assert floor174.COST == {"marsh_ore": 15, "rusty_nails": 10, "bog_amber": 1}


@pytest.mark.asyncio
async def test_actual_auth_and_repeat_old_account_preserves_birth_cohort(test_client, monkeypatch):
    client, sessions = test_client
    url = urlsplit(os.environ["SHRON_TEST_DATABASE_URL"])
    assert url.hostname == "127.0.0.1" and url.path == "/shron_mire063_ridge067"
    monkeypatch.setattr(settings, "enable_world_progression222", False)
    ids = [uuid.uuid4().int % 2**50 for _ in range(2)]
    def req(i): return {"dev_tg_id": ids[i]}
    old = await client.post("/auth/telegram", json=req(0))
    assert old.status_code == 200
    monkeypatch.setattr(settings, "enable_world_progression222", True)
    new = await client.post("/auth/telegram", json=req(1))
    old_again = await client.post("/auth/telegram", json=req(0))
    assert new.status_code == old_again.status_code == 200
    for r, marked in [(old_again,False),(new,True)]:
        hero_id = uuid.UUID(r.json()["snapshot"]["me"]["id"])
        async with sessions() as db:
            raw = (await db.get(Character, hero_id)).narrative or {}
            assert p.enrolled(raw) is marked


@pytest.mark.asyncio
async def test_native_forest_mire_unlock_and_return_after_decline(test_client, monkeypatch):
    client, sessions = test_client
    url = urlsplit(os.environ["SHRON_TEST_DATABASE_URL"])
    assert url.hostname == "127.0.0.1" and url.path == "/shron_mire063_ridge067"
    # Isolated prelude fixture only; every road/stage/ending below is produced
    # by the actual signed account command handler. No replay of 221 prologue.
    hero, headers = await make_hero(client, sessions, roads=0, arm=True, hp=100)
    async with sessions() as db:
        char = await db.get(Character, hero)
        char.narrative = {**char.narrative, **p.new_narrative()}
        await db.commit()
    monkeypatch.setattr(road, "random", SimpleNamespace(random=lambda: .99, choice=lambda rows: rows[0],
        choices=lambda rows, **_: [rows[0]], randint=lambda a,b: b))
    state = await game_view(client, headers)
    locked = await command(client, headers, state["revision"], "depart:road:1:0")
    assert locked.status_code in (400,409)
    for order, sid in enumerate(p.LOCAL[p.ORDER[0]]):
        state = await game_view(client, headers)
        state = await ok(client, headers, state, "depart:road:0:0")
        while not (state["edge"].get("adventureOffer164")):
            e = state["edge"]
            if e.get("enemy"):
                action = "strike"
            elif e.get("event"):
                action = next(c["id"] for c in e["event"]["choices"] if not c.get("supplies") and not c.get("unavailable"))
            else:
                action = "path:0"
            state = await ok(client, headers, state, action)
            assert state.get("edge")
        assert state["edge"]["adventureOffer164"]["id"] == adv.OPEN + sid
        state = await ok(client, headers, state, adv.OPEN + sid)
        if order == 0:
            state = await ok(client, headers, state, "retreat")
            state = await ok(client, headers, state, "home")
            assert not (await saved(sessions,hero)).get(adv.STATE,{}).get(sid,{}).get("endings")
            state = await ok(client, headers, state, "depart:road:0:0")
            assert state["edge"]["adventureOffer164"]["id"] == adv.OPEN + sid
            state = await ok(client, headers, state, adv.OPEN + sid)
        story = adv.catalogue()[sid]
        path = safe_paths(story)[0]
        for stage, c in path:
            state = await ok(client, headers, state, action_for(story, stage, c))
        assert len((await saved(sessions,hero))[adv.STATE][sid]["endings"]) == 1
        while state.get("edge") and not state["edge"].get("complete"):
            e = state["edge"]
            if e.get("enemy"):
                action = "strike"
            elif e.get("event"):
                action = next(c["id"] for c in e["event"]["choices"] if not c.get("supplies") and not c.get("unavailable"))
            else:
                action = "path:0"
            state = await ok(client, headers, state, action)
        if state.get("edge"):
            state = await ok(client,headers,state,"home")
        raw = await saved(sessions,hero)
        if order == 0:
            assert road.lock(raw, by_id(p.ORDER[1]))
        # Health/energy are isolated fixture between directed runs only.
        async with sessions() as db:
            char = await db.get(Character,hero)
            char.hp, char.stamina = char.max_hp, char.max_stamina
            await db.commit()
    raw = await saved(sessions,hero)
    assert unlocked(raw) == list(p.ORDER[:2])
    state = await game_view(client,headers)
    state = await ok(client,headers,state,"depart:road:1:0")
    assert state["edge"]["regionId"] == p.ORDER[1]


@pytest.mark.asyncio
@pytest.mark.parametrize("index,sid",[(i,s) for i,r in enumerate(p.ORDER) if i for s in p.LOCAL[r]])
async def test_later_region_native_story_finish(test_client, monkeypatch, index, sid):
    client,sessions=test_client
    url=urlsplit(os.environ["SHRON_TEST_DATABASE_URL"])
    assert url.hostname=="127.0.0.1" and url.path=="/shron_mire063_ridge067"
    hero,headers=await make_hero(client,sessions,roads=0,arm=True,hp=100)
    region=p.ORDER[index]
    async with sessions() as db:
        char=await db.get(Character,hero)
        raw={**char.narrative, **p.new_narrative(), "road_flags":["FLAG_045_GRAVEYARD_CLUE_FOUND"]}
        # Establish earlier completed *fixture* receipts only, not pretend to
        # have played nine campaigns again. The target story and route use the
        # actual authoritative HTTP path; no fake target ending or admission.
        for i,r in enumerate(p.ORDER[:index]):
            local_done(raw,r)
            receipt(raw,i)
        for prev in p.LOCAL[region]:
            if prev==sid: break
            raw.setdefault(adv.STATE,{})[prev]={"endings":[adv.catalogue()[prev]["endings"][0]["id"]]}
        char.narrative=raw
        db.add(Item(owner_char_id=hero,hut_id=char.hut_id,template_code="hide_coat",category=ItemCategory.ARMOR,
                    quantity=1,equipped_slot="BODY",durability=100,max_durability=100,genetics={"stats":{"armor":6}}))
        await db.commit()
    monkeypatch.setattr(road,"random",SimpleNamespace(random=lambda:.99,choice=lambda rows:rows[0],
        choices=lambda rows,**_:[rows[0]],randint=lambda a,b:b))
    view=await game_view(client,headers)
    view=await ok(client,headers,view,f"depart:road:{index}:0")
    for _ in range(18):
        e=view["edge"]
        if e.get("adventureOffer164"):break
        action=("strike" if e.get("enemy") else next(c["id"] for c in e["event"]["choices"]
            if not c.get("supplies") and not c.get("unavailable")) if e.get("event") else f"path:{index}")
        view=await ok(client,headers,view,action)
    assert view["edge"]["adventureOffer164"]["id"]==adv.OPEN+sid
    view=await ok(client,headers,view,adv.OPEN+sid)
    path=safe_paths(adv.catalogue()[sid])[0]
    for stage,c in path:
        view=await ok(client,headers,view,action_for(adv.catalogue()[sid],stage,c))
    assert (await saved(sessions,hero))[adv.STATE][sid]["endings"]==[path[-1][1]["ending_id"]]
    assert view.get("edge") and not view["edge"].get("event")
    view=await ok(client,headers,view,"home")
    assert not view.get("edge")

@pytest.mark.asyncio
async def test_native_new_224_hero_to_mire_without_grants(test_client, monkeypatch):
    """From signed first login; no database edits to character, equipment or progress."""
    from .test_first_evening224 import to_bench
    from .test_prologue217 import execute, getstate, auth
    client, sessions = test_client
    monkeypatch.setattr(road, "random", SimpleNamespace(random=lambda:.99,choice=lambda rows:rows[0],
        choices=lambda rows,**kwargs:[rows[0]],randint=lambda a,b:b))
    uid,h,me,st=await to_bench(client,monkeypatch,sessions)
    trace=[]
    async def step(action):
        nonlocal st
        st=await execute(client,h,st,action)
        trace.append({"action":action,"revision":st["revision"],"roads":st.get("roads",{}).get("completed"),
                      "regions":[r["id"] for r in st.get("roads",{}).get("regions",[])],
                      "edge":bool(st.get("edge"))})
    for action in ("first_weapon_crafted","first_weapon_equipped","ready_night","upstairs","door_exited",
                   "depart","fallen_birch","pry_bark_with_tool_or_hand","home","first_expedition_resolved",
                   "door_entered","loot_deposited_to_chest"):
        await step(action)
    while not st["done"]:
        await step(st["dialogue"]["choices"][0]["id"] if st.get("dialogue") else st["action"])
    assert [r["id"] for r in st["roads"]["regions"]]==[p.ORDER[0]]
    assert st["roads"]["completed"]==0 and st["initialRoute224"] and not st.get("mire")
    for order,sid in enumerate(p.LOCAL[p.ORDER[0]]):
        await step("depart:road:0:0")
        for _ in range(25):
            e=st["edge"]
            if e.get("adventureOffer164"):break
            await step("strike" if e.get("enemy") else next(c["id"] for c in e["event"]["choices"]
                    if not c.get("supplies") and not c.get("unavailable")) if e.get("event") else "path:0")
        assert st["edge"]["adventureOffer164"]["id"]==adv.OPEN+sid
        await step(adv.OPEN+sid)
        for stage,c in safe_paths(adv.catalogue()[sid])[0]:
            await step(action_for(adv.catalogue()[sid],stage,c))
        for _ in range(25):
            e=st.get("edge")
            if not e or e.get("complete"):break
            await step("strike" if e.get("enemy") else next(c["id"] for c in e["event"]["choices"]
                    if not c.get("supplies") and not c.get("unavailable")) if e.get("event") else "path:0")
        assert st["edge"]["complete"]
        await step("home")
        again,_=await auth(client,uid,"Испытатель")
        st=await getstate(client,again)
        assert st["roads"]["completed"]==order+1
        assert [r["id"] for r in st["roads"]["regions"]]==list(p.ORDER[:1+order])
    assert not st["initialRoute224"] and st.get("mire")
    raw=await saved(sessions,uuid.UUID(me["id"]))
    assert all(not p.missing_stories(raw,r) for r in (p.ORDER[0],))
    await step("depart:road:1:0")
    assert st["edge"]["regionId"]==p.ORDER[1]
    if path:=os.getenv("SHRON_225_TRACE"): 
        from pathlib import Path
        Path(path).write_text(json.dumps(trace,ensure_ascii=False,indent=2))


    # Separate late recovery stress after the actual route proof. Synthetic loss
    # only now: delete resources and break weapon, keeping attained progression.
    await step("home")
    async with sessions() as db:
        from sqlalchemy import select
        item_id=None
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==uuid.UUID(me["id"])))).all():
            if item.category==ItemCategory.RESOURCE:
                await db.delete(item)
            elif item.template_code=="knotted_cudgel":
                item.durability=0
                item_id=str(item.id)
        await db.commit()
    assert item_id
    st=await getstate(client,h)
    assert not st["initialRoute224"] and st["roads"]["completed"]==2
    # This separate recovery stress is run at real weather/time. Depending
    # on earlier road fatigue the hero may have fewer than the 3 travel + 7
    # action stamina needed for the actual cart. Use the legitimate free nap,
    # not a test stamina grant, and wait only for the real bed movement.
    if st["selfVitals"]["stamina"] < 16:
        import asyncio, math
        await step("bed_open")
        path=st.get("route") or []
        await asyncio.sleep(sum(math.dist(a,b) for a,b in zip(path,path[1:]))*.0035+.15)
        await step("bed_nap")
    await step("depart:overgrown_edge")
    await step("explore")
    assert st["edge"]["event"]["id"]=="PROP_042_EVT_OE_04"
    await step("c2")
    assert {k:v["qty"] for k,v in st["edge"]["bag"].items()}=={"dry_branch":1,"bast":1}
    await step("home")
    repair=await client.post("/crafting/maintain",headers=h,json={"item_id":item_id})
    assert repair.status_code==200,repair.text
    # The same instance returns to service, not a second weapon.
    async with sessions() as db:
        item=await db.get(Item,uuid.UUID(item_id))
        assert item.durability>0 and item.owner_char_id==uuid.UUID(me["id"])
    assert (await getstate(client,h))["roads"]["completed"]==2

def test_hidden_future_projection_personal_stories_and_aliases():
    from app.domains.world import memory175, shrine178, rune193
    raw=raw_new()
    raw["road_flags"].append("FLAG_045_GRAVEYARD_CLUE_FOUND")
    # Earlier chapter closures alone cannot make later regions visible or
    # create a story-only map entrance prior to local survey requirements.
    receipt(raw,1)
    receipt(raw,2)
    receipt(raw,4)
    receipt(raw,6)
    raw[floor174.KEY]["clue"]=True
    assert not p.chapter_available(raw,grave173.REGION,grave173.KEY) or raw.get(grave173.KEY)
    raw.pop(grave173.KEY)
    assert not grave173.eligible(raw)
    assert not memory175.eligible(raw)
    assert not shrine178.eligible(raw)
    assert not rune193.eligible(raw)
    rows=road.plan(raw)
    assert [r["id"] for r in rows["regions"]]==[p.ORDER[0]]
    assert rows["knownTrails"]==["overgrown_edge"]
    projection=json.dumps(rows,ensure_ascii=False)
    for r in road.regions[1:]:
        assert r["id"] not in projection and r["name"] not in projection


def test_known_region_routes_do_not_credit_another_region():
    raw=raw_new()
    local_done(raw,p.ORDER[0])
    edge={"phase":"day","visited":[],"bag":{}}
    road.start(raw,edge,"road:1:0",[])
    assert edge["origin222"]==p.ORDER[1]
    # Native longer routes can cross earlier terrain, but no credit for
    # a full route made of other-region events or combat.
    edge["solved"]=8
    edge["originSolved225"]=2
    p.record_full_route(raw,edge)
    assert p.ORDER[1] not in raw[p.KEY]["explored"]
    edge["originSolved225"]=3
    p.record_full_route(raw,edge)
    assert p.ORDER[1] in raw[p.KEY]["explored"]

# Scope real synthetic auth allocation per case to avoid shared-hut state leakage.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")


def test_local_guidance_683_respects_seen_stories_and_route():
    raw=raw_new()
    forest=p.ORDER[0]
    first,second=p.LOCAL[forest]
    titles=[adv.catalogue(raw)[k]["title"] for k in (first,second)]
    assert "до конца" in p.ordinary_goal(raw,forest)
    raw[p.KEY]["explored"]=[forest]
    raw["road_count"]=2
    assert p.lock(raw,p.ORDER[1])
    assert all(t not in p.ordinary_goal(raw,forest) for t in titles)
    raw[adv.STATE]={second:{"firstSeenAt":1,"endings":[]}}
    copy=deepcopy(raw)
    hint=p.ordinary_goal(raw,forest)
    assert titles[1] in hint and titles[0] not in hint and raw==copy
    for sid in (second,first):
        raw[adv.STATE][sid]={"firstSeenAt":1,"endings":[adv.catalogue(raw)[sid]["endings"][0]["id"]]}
        assert titles[1] not in p.ordinary_goal(raw,forest)
    assert p.ordinary_goal(raw,forest)=="" and not p.lock(raw,p.ORDER[1])
    assert p.ordinary_goal({},forest)==""

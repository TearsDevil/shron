"""SHR-DEV-164: real authenticated command path against disposable PostgreSQL.

Source graphs are read from the shipped catalogue; fixture setup admits only
existing completed ordinary routes. Choices, effects, rewards, and endings
are produced by the real authoritative command, never pre-fabricated.
"""
from __future__ import annotations

import asyncio
from collections import deque
from copy import deepcopy
import json
import os
from urllib.parse import urlsplit

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.domains.world import expedition, life153, survival, sparks153
from app.domains.world import adventure164 as adv
from app.models.game import Character, Item, ItemCategory
from .test_mire060 import make_hero, game_view, ok, command, items_by_code
from .test_package5_integration import test_client


@pytest.fixture(autouse=True)
def _enabled(monkeypatch):
    url = os.getenv("SHRON_TEST_DATABASE_URL")
    if url:
        parsed = urlsplit(url)
        assert parsed.hostname in {"localhost", "127.0.0.1", "::1"} and parsed.path != "/postgres", "Disposable loopback QA database only"
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "enable_adventure164", True)
    monkeypatch.setattr(settings, "five_sparks153_enabled", True)
    monkeypatch.setattr(settings, "enable_equipment160", True)
    monkeypatch.setattr(adv, "encounter_roll", lambda *_: 0)


def stories():
    return json.loads((settings.game_data_dir / "road_stories_164.json").read_text())["stories"]


def get_story(code):
    return next(row for row in stories() if row["id"] == code)


def stage_for(story, sid):
    return next(row for row in story["scenes"] if row["id"] == sid)


def action_for(story, step, choice):
    return f"side164:{story['id']}:{step}:{choice['id']}"


def possible_paths(story, target, *, external=frozenset()):
    """BFS across actual accumulated flags; no external requirements by default."""
    queue = deque([(story["start_scene"], frozenset(), [])])
    seen = set()
    while queue:
        sid, flags, path = queue.popleft()
        if (sid, flags) in seen:
            continue
        seen.add((sid, flags))
        for choice in stage_for(story, sid)["choices"]:
            if not set(choice.get("requirements", ())) <= (flags | external):
                continue
            seq = [*path, (sid, choice)]
            if target(sid, choice):
                yield seq
            if choice.get("next_scene"):
                queue.append((choice["next_scene"], flags | frozenset(choice.get("set_flags", ())), seq))


async def seed_trip(sessions, hero, story, *, open_scene=True, sparks=None, preserve=False):
    stamp = life153.now()
    index = next(i for i, region in enumerate(expedition.regions) if region["id"] == story["region"])
    async with sessions() as db:
        char = await db.get(Character, hero)
        raw = deepcopy(char.narrative)
        raw.update(road_count=8, road_turn=max(raw.get("road_turn", 0), 9), journeys=max(raw.get("journeys", 0), 9))
        if sparks is not None:
            raw[sparks153.KEY] = {"version": 1, "sparks": sparks, "updated_at": stamp,
                                  "regen_at": stamp + 48*3600} if sparks < 3 else {"version": 1, "sparks": sparks, "updated_at": stamp}
        # Ordinary region may require traces + gear. Existing real flags and armor
        # are seeded only as prerequisites, not as adventure outcomes.
        any_flags = expedition.regions[index]["any"]
        if any_flags:
            raw["road_flags"] = sorted(set(raw.get("road_flags", ())) | {any_flags[0]})
        char.hp, char.stamina = char.max_hp, char.max_stamina
        items = await survival.inventory(db, char)
        if not any(row.template_code == "hide_coat" for row in items):
            db.add(Item(owner_char_id=char.id, hut_id=char.hut_id, template_code="hide_coat",
                        category=ItemCategory.ARMOR, quantity=1, equipped_slot="BODY", durability=100,
                        max_durability=100, genetics={"stats": {"armor": 6}}))
            await db.flush()
            items = await survival.inventory(db, char)
        edge = dict(area="overgrown_edge", phase="day", visited=[], bag={}, event=None,
                    journey094=dict(hpLost=0, staminaSpent=0, spent={}),
                    stock=survival.stock(items), sick=False)
        life153.start_marker(edge)
        expedition.start(raw, edge, f"road:{index}:0", items)
        native_id = next(expedition.pool(raw, edge, index))["id"]
        edge.update(visited=[native_id], solved=1, notice="")
        if open_scene:
            ledger = raw.setdefault("roadStories164", {})
            if not preserve or story["id"] not in ledger:
                ledger[story["id"]] = dict(stage=story["start_scene"], flags=[], decisions=[], endings=[],
                    rewarded=False, firstSeenAt=stamp, lastSeenAt=stamp)
            row = ledger[story["id"]]
            # Keep completed reward/endings receipts while starting a legitimate
            # alternate replay. Only this fixture bypasses rarity of a repeat.
            if row.get("stage") is None:
                row.update(stage=story["start_scene"], flags=[], decisions=[])
            edge["adventure164"] = {"id": story["id"], "stage": row["stage"]}
        raw["edge"] = edge
        char.narrative = raw
        await db.commit()


async def saved(sessions, hero):
    async with sessions() as db:
        return deepcopy((await db.get(Character, hero)).narrative)


async def make(client, sessions, story, *, sparks=None, open_scene=True):
    hero, headers = await make_hero(client, sessions, roads=8, arm=True)
    await seed_trip(sessions, hero, story, open_scene=open_scene, sparks=sparks)
    return hero, headers, await game_view(client, headers)


async def follow(client, headers, state, story, seq, *, concur_last=False):
    for i, (sid, choice) in enumerate(seq):
        edge = state["edge"]
        assert edge and edge.get("adventure164"), state
        action = action_for(story, sid, choice)
        choices = edge["event"]["choices"]
        assert 0 < len(choices) <= len(stage_for(story, sid)["choices"])
        assert all(set(c) <= {"id", "label", "stamina_cost", "unavailable"} for c in choices)
        assert all(not c.get("unavailable") or c["unavailable"]=="Недоступно" for c in choices)
        admitted = next(c for c in choices if c["id"] == action)
        assert not admitted.get("unavailable"), (sid, choice, admitted)
        if concur_last and i == len(seq)-1:
            rev = state["revision"]
            a, b = await asyncio.gather(*(command(client, headers, rev, action) for _ in range(2)))
            assert a.status_code == b.status_code == 200, (a.text, b.text)
            state = a.json()
            assert state["revision"] == b.json()["revision"] == rev + 1
            assert (state.get("edge") or state.get("returnSummary"))["decisionResult163"] == (b.json().get("edge") or b.json().get("returnSummary"))["decisionResult163"]
        else:
            state = await ok(client, headers, state, action)
        receipt = (state.get("edge") or state.get("returnSummary"))["decisionResult163"]
        assert receipt["choice"] == admitted["label"] and receipt["text"]
        assert (await game_view(client, headers))["revision"] == state["revision"]
    return state


@pytest.mark.asyncio
async def test_real_offer_open_and_continue_without_spoilers_or_replay(test_client):
    client, sessions = test_client
    story = get_story("ADV_164_01_EXTRA_SEAT")
    hero, headers, state = await make(client, sessions, story, open_scene=False)
    before = await saved(sessions, hero)
    offer = state["edge"]["adventureOffer164"]
    assert offer["id"].startswith("side164:open:")
    story = get_story(offer["id"].split(":", 2)[2])
    assert not state.get("chronicleBook", {}).get("adventure164")
    state = await ok(client, headers, state, offer["id"])
    first = state["edge"]
    assert len(first["event"]["choices"]) == 4 and first.get("adventure164")
    assert "END_164" not in json.dumps(first) and "FLAG_164" not in json.dumps(first)
    initial = next(row for row in story["scenes"] if row["id"] == story["start_scene"])
    choice = next(row for row in initial["choices"] if row.get("next_scene") and not row["requirements"])
    # Native route command may not bypass an active scene.
    skip = await command(client, headers, state["revision"], f"path:{before['edge']['region']}")
    assert skip.status_code in {400, 409}
    rev = state["revision"]
    state = await follow(client, headers, state, story, [(initial["id"], choice)], concur_last=True)
    after = await saved(sessions, hero)
    assert after["edge"]["adventure164"]["stage"] == choice["next_scene"]
    assert after["edge"]["solved"] == before["edge"]["solved"]
    assert after["edge"]["visited"] == before["edge"]["visited"]
    loaded = await game_view(client, headers)
    assert loaded["edge"]["event"] == state["edge"]["event"]
    replay = await command(client, headers, rev, action_for(story, initial["id"], choice))
    assert replay.status_code == 200 and replay.json()["revision"] == state["revision"]
    assert await saved(sessions, hero) == after
    assert (await command(client, headers, state["revision"], action_for(story, initial["id"], choice))).status_code in {400, 409}
    # Home is always free and must retain the active stage, not its unplayed outcome.
    state = await ok(client, headers, state, "home")
    assert not state["edge"]
    saved_home = await saved(sessions, hero)
    assert saved_home["roadStories164"][story["id"]]["stage"] == choice["next_scene"]
    assert saved_home["road_count"] == before["road_count"]
    index = before["edge"]["region"]
    state = await ok(client, headers, state, f"depart:road:{index}:0")
    resume = state["edge"]["adventureOffer164"]
    assert resume["id"] == f"side164:open:{story['id']}"
    state = await ok(client, headers, state, resume["id"])
    assert state["edge"]["event"]["title"] == stage_for(story, choice["next_scene"])["title"]
    projection = state["chronicleBook"]["adventure164"]
    assert len(projection) == 1 and projection[0]["id"] == story["id"]
    assert projection[0]["openedEndings"] == 0


@pytest.mark.asyncio
async def test_native_fatal_ending_uses_five_sparks_once(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(life153, "randbelow", lambda _: 0)
    story = get_story("ADV_164_05_LAST_FIRE")
    fatal = {e["id"] for e in story["endings"] if e["outcome_type"].endswith("fatal")}
    path = next(possible_paths(story, lambda _, c: c.get("ending_id") in fatal))
    hero, headers, state = await make(client, sessions, story, sparks=1)
    # Terminal action is concurrently replayed with exactly the same revision.
    state = await follow(client, headers, state, story, path, concur_last=True)
    assert not state["edge"] and state["returnSummary"]["defeated"]
    outcome = state["returnSummary"]["lifeOutcome153"]
    assert outcome["severity"] == "death" and outcome["lost_spark"]
    assert state["sparks153"]["sparks"] == 0 and state["sparks153"]["spirit"]
    after = await saved(sessions, hero)
    assert len(after[life153.REMAINS]) == 1
    assert len(after["roadStories164"][story["id"]]["endings"]) == 1
    assert state["returnSummary"]["decisionResult163"]["text"]
    assert (await command(client, headers, state["revision"], "depart")).status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize("count", [1, 2, 3, 5])
async def test_secret_spark_reward_respects_natural_cap_and_global_claim(test_client, count):
    client, sessions = test_client
    story = get_story("ADV_164_05_LAST_FIRE")
    spark_ending = next(e for e in story["endings"] if (e.get("reward") or {}).get("spark"))
    path = next(possible_paths(story, lambda _, c: c.get("ending_id") == spark_ending["id"]))
    hero, headers, state = await make(client, sessions, story, sparks=count)
    state = await follow(client, headers, state, story, path, concur_last=True)
    assert state["sparks153"]["sparks"] == (count + 1 if count < 3 else count)
    after = await saved(sessions, hero)
    assert after["roadStories164"][story["id"]]["rewarded"]
    assert spark_ending["id"] in after["roadStories164"][story["id"]]["endings"]
    if count >= 3:
        # A capped secret jackpot must still give a real alternative find.
        receipt = (state.get("edge") or state.get("returnSummary"))["decisionResult163"]
        assert any(row["delta"] > 0 and row["kind"] in {"bag", "inventory"} for row in receipt["changes"])
    if state["edge"]:
        state = await ok(client, headers, state, "home")
    settled_stock = await items_by_code(sessions, hero)
    settled_sparks = state["sparks153"]["sparks"]
    # Rare repeat admission simulated by deterministic fresh completed route;
    # the native decision/reward ledger is never reset.
    await seed_trip(sessions, hero, story, preserve=True)
    state = await game_view(client, headers)
    state = await follow(client, headers, state, story, path, concur_last=True)
    assert state["sparks153"]["sparks"] == settled_sparks
    if state["edge"]:
        await ok(client, headers, state, "home")
    assert await items_by_code(sessions, hero) == settled_stock


def conditional_path(prefix):
    """Find a real admitted path whose last decision has the special requirement.

    No fake content: prefix must be playable with no external requirement, so
    only the explicitly tested item/profession is needed for the final command.
    """
    external = {r for story in stories() for scene in story["scenes"]
                for choice in scene["choices"] for r in choice["requirements"] if r.startswith(prefix)}
    for req in sorted(external):
        for story in stories():
            for path in possible_paths(story, lambda _, c: req in c["requirements"], external={req}):
                if len(path) <= 1:
                    continue
                if any(any(not r.startswith("FLAG_") for r in c["requirements"]) for _, c in path[:-1]):
                    continue
                # Tests use real weapons/armor and profession ranks; pick one
                # whose gameplay prerequisite can be supplied within fixture.
                if prefix == "EQUIP_" and req not in {"EQUIP_ARMOR", "EQUIP_WEAPON"}:
                    continue
                return story, req, path
    pytest.fail(f"No reachable {prefix} path in actual adapted content")


@pytest.mark.asyncio
@pytest.mark.parametrize("prefix", ["EQUIP_", "PROFESSION_"])
async def test_server_rechecks_condition_and_rejects_stale_ui(test_client, prefix):
    client, sessions = test_client
    story, req, path = conditional_path(prefix)
    hero, headers, state = await make(client, sessions, story)
    state = await follow(client, headers, state, story, path[:-1])
    step, choice = path[-1]
    act = action_for(story, step, choice)
    if req.startswith("EQUIP_"):
        async with sessions() as db:
            slot = "BODY" if req == "EQUIP_ARMOR" else "MAIN_HAND"
            item = await db.scalar(select(Item).where(Item.owner_char_id == hero, Item.equipped_slot == slot))
            assert item and item.max_durability > 0
            item.durability = 0
            await db.commit()
    else:
        async with sessions() as db:
            char = await db.get(Character, hero)
            char.skills = {}
            char.appearance = {**(char.appearance or {}), "origin": "wanderer"}
            await db.commit()
    before = await saved(sessions, hero)
    stock = await items_by_code(sessions, hero)
    denied = await command(client, headers, state["revision"], act)
    assert denied.status_code in {400, 409}, denied.text
    assert await saved(sessions, hero) == before
    assert await items_by_code(sessions, hero) == stock
    async with sessions() as db:
        if req.startswith("EQUIP_"):
            item = await db.scalar(select(Item).where(Item.owner_char_id == hero, Item.equipped_slot == slot))
            item.durability = item.max_durability
        else:
            char = await db.get(Character, hero)
            profession = adv.PROFESSIONS[req][0]
            char.skills = {f"profession_{profession}": {"exp": 20}}
        char = await db.get(Character, hero)
        raw = deepcopy(char.narrative)
        adv.refresh(await survival.inventory(db, char), raw["edge"])
        char.narrative = raw
        await db.commit()
    refreshed = await game_view(client, headers)
    exposed = next(c for c in refreshed["edge"]["event"]["choices"] if c["id"] == act)
    assert not exposed.get("unavailable"), exposed
    result = await ok(client, headers, refreshed, act)
    assert (result.get("edge") or result.get("returnSummary"))["decisionResult163"]["text"]


@pytest.mark.asyncio
async def test_old_inflight_journey_cannot_acquire_new_story(test_client, monkeypatch):
    client, sessions = test_client
    story = get_story("ADV_164_01_EXTRA_SEAT")
    hero, headers, _ = await make(client, sessions, story, open_scene=False)
    async with sessions() as db:
        char = await db.get(Character, hero)
        raw = deepcopy(char.narrative)
        raw["edge"].pop(adv.MARK, None)
        raw["edge"].pop("adventureGear164", None)
        char.narrative = raw
        await db.commit()
    state = await game_view(client, headers)
    assert not state["edge"].get("adventureOffer164")
    rejected = await command(client, headers, state["revision"], f"side164:open:{story['id']}")
    assert rejected.status_code in {400, 409}
    assert (await game_view(client, headers))["revision"] == state["revision"]
    returned = await ok(client, headers, state, "home")
    assert not returned["edge"] and not (await saved(sessions, hero)).get("roadStories164")
    # Turning the feature OFF forbids fresh offers without damaging ordinary routes.
    monkeypatch.setattr(settings, "enable_adventure164", False)
    await seed_trip(sessions, hero, story, open_scene=False)
    fresh = await game_view(client, headers)
    assert not fresh["edge"].get("adventureOffer164")
    assert (await command(client, headers, fresh["revision"], "home")).status_code == 200


def choices_for(story, *ids):
    pairs = [(scene["id"], c) for scene in story["scenes"] for c in scene["choices"] if c["id"] in ids]
    return [next((sid, c) for sid, c in pairs if c["id"] == cid) for cid in ids]


@pytest.mark.asyncio
async def test_grand_jackpot_gear_and_material_once_alternative_and_hook(test_client):
    client, sessions = test_client
    story = get_story("ADV_164_08_GALLOWS_HOARD")
    target = next(e for e in story["endings"] if e["id"] == "END_164_08_GRAND_JACKPOT")
    path = next(possible_paths(story, lambda _, c: c.get("ending_id") == target["id"]))
    hero, headers, state = await make(client, sessions, story)
    # Genuine preexisting trophy provenance permits the existing epic item;
    # this neither opens a region nor fabricates a trophy reward during story.
    async with sessions() as db:
        char = await db.get(Character, hero)
        for code, enemy in [("hunt_trophy_marsh_light", "bog_wraith"), ("hunt_trophy_mavka_wreath", "mavka")]:
            db.add(Item(hut_id=char.hut_id, owner_char_id=hero, category=ItemCategory.QUEST, template_code=code,
                        quantity=1, genetics={"huntTrophy": enemy}))
        await db.commit()
    initial = await items_by_code(sessions, hero)
    state = await follow(client, headers, state, story, path, concur_last=True)
    assert state["edge"] and not state["edge"].get("adventure164")
    receipt = state["edge"]["decisionResult163"]
    expected = target["reward"]["materials"]
    assert {row["code"]: row["delta"] for row in receipt["changes"] if row["kind"] == "bag"} == expected
    assert any(row["kind"] == "inventory" and row.get("code") == "marsh_crusher" and row["delta"] == 1 for row in receipt["changes"])
    from app.domains.crafting import equipment160
    async with sessions() as db:
        variants = (await db.scalars(select(Item).where(Item.owner_char_id == hero, Item.template_code == "marsh_crusher"))).all()
        assert len(variants) == 1
        item = variants[0]
        assert item.equipped_slot is None and equipment160.metadata(item)["id"] == target["reward"]["gear"]
        assert equipment160.display(item) == "EPIC"
    state = await ok(client, headers, state, "home")
    stock = await items_by_code(sessions, hero)
    for code, qty in expected.items():
        assert stock[code] == initial[code] + qty
    assert stock["hunt_trophy_marsh_light"] == stock["hunt_trophy_mavka_wreath"] == 1
    assert stock["spiked_club"] == initial["spiked_club"]
    saved_home = await saved(sessions, hero)
    hooks = saved_home[adv.DEFER]["echoes"]
    hook = next(row for key, row in hooks.items() if key.endswith("HOOK_164_08_GALLOWS_DEBT"))
    region = next(i for i, row in enumerate(expedition.regions) if row["id"] == story["region"])
    state = await ok(client, headers, state, f"depart:road:{region}:0")
    assert hook["text"] in state["edge"]["notice"]
    assert not (await saved(sessions, hero))[adv.DEFER]["echoes"]
    state = await ok(client, headers, state, "home")
    # Select a different, genuinely reachable finale and verify the quest does
    # not mint its alternative payout after the first jackpot was earned.
    await seed_trip(sessions, hero, story, preserve=True)
    state = await game_view(client, headers)
    alternative = "END_164_08_SOULS_FREED_HAUL"
    second = next(possible_paths(story, lambda _, c: c.get("ending_id") == alternative))
    state = await follow(client, headers, state, story, second)
    journal = next(row for row in state["chronicleBook"]["adventure164"] if row["id"] == story["id"])
    assert journal["openedEndings"] == 2
    if settings.enable_decision_memory196:
        assert "totalEndings" not in journal
    else:
        assert journal["totalEndings"] == len(story["endings"])
    assert {row["id"] for row in journal["endings"]} == {target["id"], alternative}
    assert (await saved(sessions, hero))[adv.DEFER].get("echoes", {}) == {}
    if state["edge"]:
        await ok(client, headers, state, "home")
    assert await items_by_code(sessions, hero) == stock


@pytest.mark.asyncio
async def test_delayed_poison_takes_effect_only_on_next_committed_choice(test_client):
    client, sessions = test_client
    story = get_story("ADV_164_06_HONEY_APIARY")
    hero, headers, state = await make(client, sessions, story)
    state = await follow(client, headers, state, story, choices_for(story, "C01_A", "C02_C"))
    assert not state["edge"]["sick"]
    assert (await saved(sessions, hero))[adv.DEFER]["poison"] is True
    assert not (await game_view(client, headers))["edge"]["sick"]
    state = await follow(client, headers, state, story, choices_for(story, "C05_B"), concur_last=True)
    assert state["edge"]["sick"]
    assert not (await saved(sessions, hero))[adv.DEFER].get("poison")
    assert any(row["kind"] == "status" and row["delta"] == 1 for row in state["edge"]["decisionResult163"]["changes"])
    state = await follow(client, headers, state, story, choices_for(story, "C09_C"))
    assert not state["edge"]["sick"]
    assert any(row["kind"] == "status" and row["delta"] == -1 for row in state["edge"]["decisionResult163"]["changes"])
    assert state["sparks153"]["sparks"] == 5


@pytest.mark.asyncio
async def test_medicine_consumption_and_damage_are_real_receipts(test_client):
    client, sessions = test_client
    story = get_story("ADV_164_07_DEAD_DOUBLE")
    hero, headers, state = await make(client, sessions, story)
    state = await follow(client, headers, state, story, choices_for(story, "C01_B"))
    sid, choice = choices_for(story, "C03_B")[0]
    action = action_for(story, sid, choice)
    denied = await command(client, headers, state["revision"], action)
    assert denied.status_code in {400, 409}
    async with sessions() as db:
        char = await db.get(Character, hero)
        db.add(Item(hut_id=char.hut_id, owner_char_id=hero, category=ItemCategory.CONSUMABLE,
                    template_code="tonic", quantity=1))
        await db.flush()
        raw = deepcopy(char.narrative)
        adv.refresh(await survival.inventory(db, char), raw["edge"])
        char.narrative = raw
        await db.commit()
    state = await game_view(client, headers)
    state = await follow(client, headers, state, story, [(sid, choice)], concur_last=True)
    assert (await items_by_code(sessions, hero))["tonic"] == 0
    assert any(row["kind"] == "inventory" and row.get("code") == "tonic" and row["delta"] == -1
               for row in state["edge"]["decisionResult163"]["changes"])
    # Independently reach another native route where a hit wounds the player
    # but does not extinguish a spark, and body armor actually loses strength.
    hero, headers, state = await make(client, sessions, story)
    hp = state["edge"]["hp"]
    state = await follow(client, headers, state, story, choices_for(story, "C01_D"))
    assert 0 < state["edge"]["hp"] < hp
    assert state["sparks153"]["sparks"] == 5
    assert any(row["kind"] == "hp" and row["delta"] < 0 for row in state["edge"]["decisionResult163"]["changes"])
    state = await follow(client, headers, state, story, choices_for(story, "C05_B"), concur_last=True)
    assert any(row["kind"] == "gear" and row.get("code") == "hide_coat" and row["delta"] == -5
               for row in state["edge"]["decisionResult163"]["changes"])
    async with sessions() as db:
        armor = await db.scalar(select(Item).where(Item.owner_char_id == hero, Item.template_code == "hide_coat"))
        assert armor.durability == 95


@pytest.mark.asyncio
async def test_learned_recipe_uses_native_unlock_and_never_grants_twice(test_client):
    client, sessions = test_client
    story = get_story("ADV_164_01_EXTRA_SEAT")
    target = next(e for e in story["endings"] if e["id"] == "END_164_01_JACKPOT_RECIPE")
    path = next(possible_paths(story, lambda _, c: c.get("ending_id") == target["id"]))
    hero, headers, state = await make(client, sessions, story)
    code = target["reward"]["recipe"]
    async with sessions() as db:
        char = await db.get(Character, hero)
        char.unlocked_recipes = [recipe for recipe in char.unlocked_recipes or [] if recipe != code]
        await db.commit()
    state = await follow(client, headers, state, story, path, concur_last=True)
    receipt = state["edge"]["decisionResult163"]
    assert {row["code"]: row["delta"] for row in receipt["changes"] if row["kind"] == "bag"} == target["reward"]["materials"]
    async with sessions() as db:
        char = await db.get(Character, hero)
        assert char.unlocked_recipes.count(code) == 1
    await ok(client, headers, state, "home")
    await seed_trip(sessions, hero, story, preserve=True)
    state = await game_view(client, headers)
    state = await follow(client, headers, state, story, path, concur_last=True)
    # Authored effects still apply, but final recipe and payout never repeat.
    assert not any(row["kind"] in {"bag", "inventory"} and row["delta"] > 0
                   for row in state["edge"]["decisionResult163"]["changes"])
    async with sessions() as db:
        char = await db.get(Character, hero)
        assert char.unlocked_recipes.count(code) == 1

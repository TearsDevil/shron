from __future__ import annotations

import asyncio
from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.domains.combat import sandbox_061 as combat
from app.domains.world import weather130
from app.models.game import Character, Item
from .test_package5_integration import test_client, fresh_hut_per_test
from ._home_clock229 import fixed_home_clock229,initialized_legacy_home229

PATH = "/v061/combat"
TACTICAL = {"strike": "attack", "heavy": "dodge", "brace": "heavy"}


def test_pure_turns_telegraph_brace_and_tonic():
    start = combat.advance(combat.initial(), "start")
    assert combat.view(start)["enemy"]["intent"]["id"] == "strike"
    assert not next(a for a in combat.view(start)["actions"] if a["id"] == "tonic")["enabled"]
    with pytest.raises(combat.InvalidAction):
        combat.advance(start, "tonic")
    assert start["hp"] == start["loadout"]["hp"] and start["tonics"] == 2

    hit = combat.advance(start, "attack")
    assert hit["hp"] < start["hp"] and hit["enemyHp"] < start["enemyHp"]
    assert hit["intent"] == "heavy"
    dodge = combat.advance(hit, "dodge")
    assert dodge["hp"] == hit["hp"] and dodge["intent"] == "brace"
    light = combat.advance(dodge, "attack")
    strong = combat.advance(dodge, "heavy")
    assert strong["enemyHp"] < light["enemyHp"] and light["pose"] == "defend"

    medic = combat.advance(dodge, "tonic")
    assert medic["tonics"] == 1 and medic["hp"] > dodge["hp"]
    tired = {**dodge, "stamina": 2}
    with pytest.raises(combat.InvalidAction):
        combat.advance(tired, "heavy")
    assert combat.advance(tired, "guard")["stamina"] > 2


def test_equipment_limited_to_equipped_intact_and_consumables_do_not_leak():
    def item(cat, score, *, worn=True, intact=True, qty=1):
        return SimpleNamespace(category=cat, quality_score=score, durability=20 if intact else 0, max_durability=20,
                               equipped_slot="SLOT" if worn else None, quantity=qty)
    gear = [item("WEAPON", 75), item("ARMOR", 51), item("WEAPON", 100, intact=False),
            item("ARMOR", 100, worn=False), item("ARMOR", 100, qty=0), item("CONSUMABLE", 100)]
    loadout = combat.training_loadout(gear)
    assert loadout["power"] == 5 and loadout["armor"] == 3
    started = combat.advance(combat.initial(), "start", loadout)
    assert started["tonics"] == combat.TONICS
    heavy = combat.advance(started, "heavy")
    assert heavy["condition"] == {"weapon": 84, "armor": 93}
    assert combat.view(heavy)["player"]["effects"][0]["id"] == "exposed"
    next_turn = combat.advance(heavy, "dodge")
    assert not combat.view(next_turn)["player"]["effects"]
    weak_start = {**started, "condition": {"weapon": 45, "armor": 40}}
    assert combat.advance(weak_start, "attack")["enemyHp"] > combat.advance(started, "attack")["enemyHp"]
    assert combat.advance(weak_start, "guard")["hp"] < combat.advance(started, "guard")["hp"]


def test_all_six_enemy_poses_and_temporary_cover():
    start = combat.advance(combat.initial(), "start")
    wary = combat.advance(start, "guard")
    assert combat.view(wary)["player"]["effects"][0]["id"] == "covered"
    assert wary["pose"] == "warning"
    swiped = combat.advance(wary, "attack")
    blocked = combat.advance(swiped, "attack")
    strike = combat.advance(start, "attack")
    final_blow = combat.advance({**start, "enemyHp": 1}, "attack")
    assert {start["pose"], wary["pose"], swiped["pose"], blocked["pose"], strike["pose"], final_blow["pose"]} == {
        "idle", "warning", "attack", "defend", "hurt", "defeated",
    }


async def login(client):
    res = await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % (2**51 - 1) + 1})
    assert res.status_code == 200, res.text
    data = res.json()
    return uuid.UUID(data["snapshot"]["me"]["id"]), {"Authorization": f"Bearer {data['access_token']}"}


async def cmd(client, headers, rev, action):
    return await client.post(PATH + "/command", headers=headers, json={"revision": rev, "action": action})


async def read(client, headers, path=PATH):
    res = await client.get(path, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


async def persisted(sessions, character_id):
    async with sessions() as db:
        character = await db.get(Character, character_id)
        inv = (await db.scalars(select(Item).where(Item.owner_char_id == character_id))).all()
        return (dict(character.narrative or {}), character.hp, character.stamina,
                [(str(i.id), i.quantity, i.durability) for i in sorted(inv, key=lambda x: x.id)])


@pytest.mark.asyncio
async def test_feature_rejected_without_flag_and_in_production(test_client, monkeypatch):
    client, _ = test_client
    for environ, enabled in (("development", False), ("production", True), ("staging", True)):
        monkeypatch.setattr(settings, "app_env", environ)
        monkeypatch.setattr(settings, "enable_combat_061", enabled)
        assert (await client.get(PATH)).status_code == 404
        assert (await cmd(client, {}, 0, "start")).status_code == 404
    monkeypatch.setattr(settings, "app_env", "development")
    assert (await client.get(PATH)).status_code in (401, 403)


@pytest.mark.asyncio
async def test_real_route_persistence_concurrency_rewards_and_noncombat_isolation(test_client, monkeypatch, fresh_hut_per_test, fixed_home_clock229):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "enable_combat_061", True)
    # Compare complete story snapshots, but keep the independent cosmetic
    # clock fixed so crossing a wall-clock second does not look like a write.
    air = weather130.Conditions("day", "clear", 300, 123)
    monkeypatch.setattr(weather130, "conditions", lambda: air)
    character_id, headers = await login(client)
    _, other_headers = await login(client)
    # Legacy residents without prior narrative must remain onboarded after
    # adding the isolated combat key. Also exercise using a populated bag.
    async with sessions() as db:
        character = await db.get(Character, character_id)
        character.onboarding_step = 5
        from app.models.game import ItemCategory
        db.add(Item(owner_char_id=character_id, hut_id=character.hut_id, category=ItemCategory.RESOURCE,
                    template_code="dry_branch", quantity=4))
        db.add(Item(owner_char_id=character_id, hut_id=character.hut_id, category=ItemCategory.WEAPON,
                    template_code="knotted_cudgel", quantity=1, quality_score=60, equipped_slot="MAIN_HAND",
                    durability=45, max_durability=50))
        await db.commit()
    real_before, hp_before, stamina_before, inv_before = await persisted(sessions, character_id)
    story_before = await read(client, headers, "/v030/snapshot")
    assert story_before["done"]
    # First admitted legacy snapshot installs QA045's canonical anchor.
    baseline=await persisted(sessions, character_id)
    assert baseline==(initialized_legacy_home229(real_before,fixed_home_clock229,empty_legacy=True),hp_before,stamina_before,inv_before)
    real_before=baseline[0]
    assert (await read(client, headers))["status"] == "ready"
    assert (await cmd(client, headers, 0, "attack")).status_code == 409
    assert (await cmd(client, headers, 99, "start")).status_code == 409
    malformed = await client.post(PATH + "/command", headers=headers, json={"revision": 0, "action": "start", "hp": 999})
    assert malformed.status_code == 422

    async def raced(state, action):
        rev = state["revision"]
        first, retry = await asyncio.gather(*(cmd(client, headers, rev, action) for _ in range(2)))
        assert first.status_code == retry.status_code == 200, (first.text, retry.text)
        applied, replayed = first.json(), retry.json()
        assert sorted([applied.pop("commandApplied"), replayed.pop("commandApplied")]) == [False, True]
        assert applied == replayed == await read(client, headers)
        assert applied["revision"] == rev + 1
        return applied

    state = await raced(await read(client, headers), "start")
    assert state["player"]["condition"] == {"weapon": 90, "armor": None}
    assert (await read(client, other_headers))["status"] == "ready"
    for run in range(2):
        while state["status"] == "active":
            selected = TACTICAL[state["enemy"]["intent"]["id"]]
            allowed = {a["id"]: a["enabled"] for a in state["actions"]}
            state = await raced(state, selected if allowed[selected] else "guard")
        assert state["status"] == "victory"
        assert state["player"]["condition"]["weapon"] < 90
        assert state["reward"] == (combat.REWARD if run == 0 else None)
        if run == 0:
            won = state
            retry = await cmd(client, headers, 0, "start")
            prior = retry.json()
            assert prior.pop("commandApplied") is False
            assert prior == won
            state = await raced(state, "start")

    state = await raced(state, "start")
    state = await raced(state, "retreat")
    assert state["status"] == "retreated" and state["reward"] is None
    raw, hp, stamina, bag = await persisted(sessions, character_id)
    assert raw.pop(combat.KEY)["rewardEarned"] is True
    assert raw == real_before
    assert (hp, stamina, bag) == (hp_before, stamina_before, inv_before)
    story_after=await read(client, headers, "/v030/snapshot")
    assert story_after.pop("serverTime")>story_before.pop("serverTime")
    assert story_after==story_before

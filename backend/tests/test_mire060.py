"""Contract checks for the Mire quest, using only the disposable PostgreSQL fixture."""
from __future__ import annotations

import asyncio
from collections import Counter
import time
import uuid

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.models.game import Character, Hut, Item, ItemCategory
from .test_package5_integration import test_client


def phase(payload):
    if isinstance(payload, dict):
        return payload.get("state") or payload.get("stage") or payload.get("phase")
    return payload


async def make_hero(client, sessions, *, first_night=True, roads=1, arm=False, hp=85):
    login = await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % (2**51 - 1) + 1})
    assert login.status_code == 200, login.text
    data = login.json()
    hero_id = uuid.UUID(data["snapshot"]["me"]["id"])
    async with sessions() as db:
        hero = await db.get(Character, hero_id)
        hero.onboarding_step = 5
        hero.hp = hp
        hero.stamina = hero.max_stamina
        hero.narrative = {
            "version": "0.3.0", "resident": True, "room": "izba",
            "road_count": roads, "position": [185, 765], "revision": 0,
            "rest": int(time.time()),
            "narrative": {
                "chapter_completed": True, "active_stage": 8, "completed_stages": list(range(1, 9)),
                "server_flags": ["first_night_survived"] if first_night else [],
            },
        }
        for code in ("dry_branch", "bast"):
            db.add(Item(owner_char_id=hero_id, hut_id=hero.hut_id, category=ItemCategory.RESOURCE,
                        template_code=code, quantity=5))
        if arm:
            db.add(Item(owner_char_id=hero_id, hut_id=hero.hut_id, category=ItemCategory.WEAPON,
                        template_code="spiked_club", quantity=1, equipped_slot="MAIN_HAND",
                        quality_score=70, durability=50, max_durability=50,
                        genetics={"stats": {"dmg_max": 15}}))
        await db.commit()
    return hero_id, {"Authorization": f"Bearer {data['access_token']}"}


async def command(client, headers, revision, action):
    return await client.post("/v030/command", headers=headers, json={"revision": revision, "action": action})


async def game_view(client, headers):
    res = await client.get("/v030/snapshot", headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


async def ok(client, headers, before, action):
    res = await command(client, headers, before["revision"], action)
    assert res.status_code == 200, (action, res.text)
    after = res.json()
    assert after["revision"] == before["revision"] + 1, (action, after)
    return after


async def items_by_code(sessions, hero_id):
    async with sessions() as db:
        rows = (await db.scalars(select(Item).where(Item.owner_char_id == hero_id))).all()
    counts = Counter()
    for row in rows:
        counts[row.template_code] += row.quantity
    return counts


async def community(sessions, hero_id):
    async with sessions() as db:
        character = await db.get(Character, hero_id)
        hut = await db.get(Hut, character.hut_id)
        flags = hut.world_flags or {}
        return (Counter(hut.shared_storage or {}), flags.get("gifts", {}).get(str(hero_id), 0),
                flags.get("community_rev", 0))


@pytest.mark.asyncio
async def test_mire_requires_first_night_briefing_and_tier_two(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    for first_night, roads in ((False, 1), (True, 0), (True, 1)):
        _, headers = await make_hero(client, sessions, first_night=first_night, roads=roads)
        initial = await game_view(client, headers)
        rev = initial["revision"]
        denied = await command(client, headers, rev, "depart:mire")
        assert denied.status_code == 409, (first_night, roads, denied.text)
        assert (await game_view(client, headers))["revision"] == rev
        if not first_night or roads == 0:
            assert not initial.get("mire")
            answer = await command(client, headers, rev, "mire:brief:cautious")
            assert answer.status_code == 409, answer.text
            assert (await game_view(client, headers))["revision"] == rev
        else:
            assert phase(initial.get("mire")) == "brief"
        if first_night and roads == 1:
            prepared = await ok(client, headers, initial, "mire:brief:cautious")
            assert phase(prepared["mire"]) == "prepare"
            assert not prepared["edge"]
            started = await ok(client, headers, prepared, "depart:mire")
            assert phase(started["edge"]["mire"]) == "approach"
            assert not started.get("mire")
            skipped = await command(client, headers, started["revision"], "mire:force")
            assert skipped.status_code == 409, skipped.text
            assert (await game_view(client, headers))["revision"] == started["revision"]


@pytest.mark.asyncio
@pytest.mark.parametrize(("armed", "hp", "action", "outcome"), [
    (True, 85, "mire:force", "A_FULL"),
    (False, 85, "mire:force", "B_PARTIAL"),
    (False, 85, "mire:retreat", "C_RETREAT"),
    (False, 1, "mire:force", "D_DEFEAT"),
], ids=["full", "partial", "retreat", "defeat"])
async def test_mire_settlement_and_debrief_are_idempotent(test_client, monkeypatch, armed, hp, action, outcome):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    hero_id, headers = await make_hero(client, sessions, arm=armed, hp=hp)
    state = await game_view(client, headers)
    state = await ok(client, headers, state, "mire:brief:daring" if armed else "mire:brief:cautious")
    state = await ok(client, headers, state, "depart:mire")
    assert phase(state["edge"]["mire"]) == "approach"
    state = await ok(client, headers, state, "mire:approach")
    assert phase(state["edge"]["mire"]) == "pile"
    clue_id = "clue_starosta_pile_found"
    assert state["edge"]["event"]["id"] == "EVT_060_MIRE_BOUNDARY_PILE"
    assert state["edge"]["event"]["clueId"] == clue_id
    assert (await game_view(client, headers))["edge"]["event"] == state["edge"]["event"]

    before = await items_by_code(sessions, hero_id)
    stock_before, gifts_before, community_before = await community(sessions, hero_id)
    if outcome == "D_DEFEAT":
        # A lethal decision settles immediately; concurrently replay that
        # exact finishing command instead of inventing a second return step.
        rev = state["revision"]
        finish_action = action
    else:
        state = await ok(client, headers, state, action)
        assert phase(state["edge"]["mire"]) == "return"
        assert (await game_view(client, headers))["edge"]["mire"] == state["edge"]["mire"]
        assert (await items_by_code(sessions, hero_id)) == before
        rev = state["revision"]
        finish_action = "mire:return"

    a, b = await asyncio.gather(*(command(client, headers, rev, finish_action) for _ in range(2)))
    assert a.status_code == b.status_code == 200, (a.text, b.text)
    finished, retry = a.json(), b.json()
    assert finished["revision"] == retry["revision"] == rev + 1
    assert not finished["edge"] and not retry["edge"]
    assert phase(finished["mire"]) == "debrief"
    assert finished["mire"]["outcome"] == outcome
    summary = finished["returnSummary"]
    assert summary == retry["returnSummary"] == finished["mire"]["receipt"]
    assert summary["revision"] == rev + 1
    assert summary["mireOutcome"] == outcome
    assert summary["transactionId"]
    assert summary["credited"] is (outcome in {"A_FULL", "B_PARTIAL"})
    assert finished["roads"]["completed"] == (2 if summary["credited"] else 1)
    assert summary["defeated"] is (outcome == "D_DEFEAT")
    assert summary["injured"] is (outcome in {"B_PARTIAL", "D_DEFEAT"})
    assert summary["lostOnReturn"] == (1 if outcome in {"B_PARTIAL", "D_DEFEAT"} else 0)

    granted = Counter()
    for entry in summary["loot"]:
        assert entry["quantity"] > 0
        granted[entry["code"]] += entry["quantity"]
    expected, donated = {
        "A_FULL": ({"bog_oak": 2, "marsh_slime": 1}, "marsh_slime"),
        "B_PARTIAL": ({"bog_oak": 1}, "bog_oak"),
        "C_RETREAT": ({}, None),
        "D_DEFEAT": ({}, None),
    }[outcome]
    assert granted == expected
    counts = await items_by_code(sessions, hero_id)
    assert counts == before + granted, (outcome, before, granted, counts)
    shared = await community(sessions, hero_id)
    assert finished["mire"]["clue"] is bool(donated)
    assert finished["mire"].get("clueId") == (clue_id if donated else None)
    if donated:
        assert summary["community"] == {"code": donated, "quantity": 1}
        assert shared == (stock_before + Counter({donated: 1}), gifts_before + 1, community_before + 1)
    else:
        assert not summary.get("community")
        assert shared == (stock_before, gifts_before, community_before)
    restored = await game_view(client, headers)
    assert restored["mire"] == finished["mire"]
    assert restored["returnSummary"] == summary
    confirmed = await ok(client, headers, restored, "mire:debrief")
    assert phase(confirmed["mire"]) == ("goal" if donated else "prepare")
    stale = await command(client, headers, rev, finish_action)
    assert stale.status_code == 200
    assert stale.json()["revision"] == confirmed["revision"]
    assert stale.json()["returnSummary"] == summary
    assert await items_by_code(sessions, hero_id) == counts
    assert await community(sessions, hero_id) == shared

    snap = await client.get("/hut/snapshot", headers=headers)
    assert snap.status_code == 200, snap.text
    clue_entries = [entry for entry in snap.json()["me"]["biography_log"] if entry.get("clueId") == clue_id]
    assert len(clue_entries) == bool(donated)


@pytest.mark.asyncio
async def test_mire_many_failed_attempts_cannot_farm_borislav_rewards(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    hero_id, headers = await make_hero(client, sessions)
    view = await game_view(client, headers)
    view = await ok(client, headers, view, "mire:brief:cautious")

    async def standing():
        async with sessions() as db:
            hero = await db.get(Character, hero_id)
            return dict(hero.traits or {}), hero.narrative.get("trust_delta", 0)

    initial_standing = await standing()
    initial_trust = view["trust"]
    async def contribution_log():
        async with sessions() as db:
            hero = await db.get(Character, hero_id)
            hut = await db.get(Hut, hero.hut_id)
            flags = hut.world_flags or {}
            return flags.get("chronicle", []), flags.get("ledger053", [])

    initial_stock = await community(sessions, hero_id)
    initial_items = await items_by_code(sessions, hero_id)
    initial_lines, initial_ledger = await contribution_log()
    transactions = set()
    for attempt, (action, outcome, reply) in enumerate((
        ("mire:retreat", "C_RETREAT", "mire:debrief:ask"),
        ("mire:force", "D_DEFEAT", "mire:debrief"),
        ("mire:retreat", "C_RETREAT", "mire:debrief"),
        ("mire:force", "D_DEFEAT", "mire:debrief:ask"),
    ), start=1):
        # Simulate the passage of recovery time and refill stamina on the
        # disposable fixture. Never alter traits, trust or the quest record.
        async with sessions() as db:
            hero = await db.get(Character, hero_id)
            hero.hp = 1 if outcome == "D_DEFEAT" else hero.max_hp
            hero.stamina = hero.max_stamina
            hero.narrative = {**hero.narrative, "recover_until": 0}
            await db.commit()
        view = await ok(client, headers, view, "depart:mire")
        view = await ok(client, headers, view, "mire:approach")
        view = await ok(client, headers, view, action)
        if outcome == "C_RETREAT":
            view = await ok(client, headers, view, "mire:return")
        assert view["mire"]["outcome"] == outcome
        assert view["mire"]["attempt"] == attempt
        receipt = view["returnSummary"]
        transaction = receipt["transactionId"]
        assert transaction not in transactions
        transactions.add(transaction)
        assert not receipt.get("community")
        debrief_revision = view["revision"]
        one, replay = await asyncio.gather(
            command(client, headers, debrief_revision, reply),
            command(client, headers, debrief_revision, reply),
        )
        assert one.status_code == replay.status_code == 200
        assert one.json()["revision"] == replay.json()["revision"] == debrief_revision + 1
        view = await game_view(client, headers)
        assert view["mire"]["stage"] == "prepare"
        assert view["trust"] == initial_trust
        assert await standing() == initial_standing
        assert await community(sessions, hero_id) == initial_stock
        assert await contribution_log() == (initial_lines, initial_ledger)
        assert await items_by_code(sessions, hero_id) == initial_items

    # A legitimate clear still gives its debrief reward and one contribution.
    # An unarmed, rested hero gets B after forcing the pile.
    async with sessions() as db:
        hero = await db.get(Character, hero_id)
        hero.hp, hero.stamina = hero.max_hp, hero.max_stamina
        hero.narrative = {**hero.narrative, "recover_until": 0}
        await db.commit()
    view = await ok(client, headers, view, "depart:mire")
    view = await ok(client, headers, view, "mire:approach")
    view = await ok(client, headers, view, "mire:force")
    return_revision = view["revision"]
    a, b = await asyncio.gather(*(
        command(client, headers, return_revision, "mire:return") for _ in range(2)
    ))
    assert a.status_code == b.status_code == 200
    view = a.json()
    assert view["mire"]["outcome"] == "B_PARTIAL"
    assert b.json()["returnSummary"] == view["returnSummary"]
    assert view["returnSummary"]["community"] == {"code": "bog_oak", "quantity": 1}
    stock, gifts, rev = initial_stock
    assert await community(sessions, hero_id) == (stock + Counter({"bog_oak": 1}), gifts + 1, rev + 1)
    assert await items_by_code(sessions, hero_id) == initial_items + Counter({"bog_oak": 1})
    lines, ledger = await contribution_log()
    assert lines[0].endswith(" · вклад с осевшей гати")
    assert lines[1:] == initial_lines[:11]
    assert ledger == [{"line": lines[0], "delta": {"bog_oak": 1}}, *initial_ledger[:19]]
    confirmed = await ok(client, headers, view, "mire:debrief:ask")
    assert view["trust"] == initial_trust
    assert confirmed["trust"] == initial_trust + 1
    assert confirmed["mire"]["stage"] == "goal"
    initial_traits, initial_delta = initial_standing
    assert await standing() == ({**initial_traits, "SEER": initial_traits.get("SEER", 0) + 1}, initial_delta + 1)
    stale_return = await command(client, headers, return_revision, "mire:return")
    assert stale_return.json()["returnSummary"] == view["returnSummary"]
    assert await community(sessions, hero_id) == (stock + Counter({"bog_oak": 1}), gifts + 1, rev + 1)
    assert await contribution_log() == (lines, ledger)

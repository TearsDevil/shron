"""Targeted acceptance test for the separate emergency build."""
from collections import Counter
from pathlib import Path

import pytest
from sqlalchemy import text

from app.core.config import settings
from app.domains.world import mire060
from .test_mire060 import (
    command, community, game_view, items_by_code, make_hero, ok, test_client,
)

SQL = Path(__file__).resolve().parents[2] / "qa" / "mire060_rollback_gate.sql"


@pytest.mark.asyncio
async def test_mire_drain_blocks_new_but_finishes_all_active_phases(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")

    async def prepared(*, arm=False):
        hero, headers = await make_hero(client, sessions, arm=arm)
        start = await game_view(client, headers)
        return hero, headers, await ok(client, headers, start, "mire:brief:cautious")

    async def gate():
        # Use the shipped read-only preflight query, not separately invented predicates.
        sql = SQL.read_text().split(";")[1].strip()
        async with sessions() as db:
            await db.execute(text("SET TRANSACTION READ ONLY"))
            return tuple((await db.execute(text(sql))).one())

    blocked_hero, blocked_headers, blocked_view = await prepared()
    before = await gate()
    actors = []
    # Seed as accepted 0.6.0; restore the emergency build's default before testing.
    with monkeypatch.context() as normal:
        normal.setattr(mire060, "DEPARTURES_PAUSED", False)
        for phase in ("approach", "pile", "return"):
            hero, headers, state = await prepared(arm=True)
            state = await ok(client, headers, state, "depart:mire")
            if phase != "approach":
                state = await ok(client, headers, state, "mire:approach")
            if phase == "return":
                state = await ok(client, headers, state, "mire:force")
            assert state["edge"]["mire"] == phase
            actors.append((hero, headers, phase, state))

    assert (await client.get("/health")).json()["mire_departures_paused"] is True
    assert (await gate())[:2] == (before[0] + 3, before[1])
    assert not (await gate())[2]
    items = await items_by_code(sessions, blocked_hero)
    denied = await command(client, blocked_headers, blocked_view["revision"], "depart:mire")
    assert denied.status_code == 409 and "временно закрыты" in denied.text
    assert (await game_view(client, blocked_headers))["revision"] == blocked_view["revision"]
    assert (await items_by_code(sessions, blocked_hero)) == items
    ordinary = await ok(client, blocked_headers, blocked_view, "depart:road:0:0")
    assert ordinary["edge"].get("mire") is None
    await ok(client, blocked_headers, ordinary, "home")

    for i, (hero, headers, phase, state) in enumerate(actors):
        assert (await game_view(client, headers))["edge"]["mire"] == phase
        stock, gifts, rev = await community(sessions, hero)
        items = await items_by_code(sessions, hero)
        if phase == "approach":
            state = await ok(client, headers, state, "mire:approach")
        if phase != "return":
            state = await ok(client, headers, state, "mire:force")
        finished = await ok(client, headers, state, "mire:return")
        assert finished["mire"]["outcome"] == "A_FULL" and not finished["edge"]
        assert (await gate())[:2] == (before[0] + 2 - i, before[1] + 1)
        assert not (await gate())[2]
        replay = await command(client, headers, state["revision"], "mire:return")
        assert replay.json()["returnSummary"] == finished["returnSummary"]
        assert await items_by_code(sessions, hero) == items + Counter({"bog_oak": 2, "marsh_slime": 1})
        assert await community(sessions, hero) == (stock + Counter({"marsh_slime": 1}), gifts + 1, rev + 1)
        await ok(client, headers, finished, "mire:debrief")
    assert await gate() == before

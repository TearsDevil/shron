"""Operational pause refuses new admissions, not reenrollments or settlement."""
import asyncio

import pytest

from app.core.config import Settings, settings
from app.domains.world import hunt087
from app.models.game import Character
from .test_hunt087 import actor, get, go, local, send
from .test_package5_integration import test_client
from .test_ridge067_integration import isolated

FOE = "slope_wolf"


def test_pause_flag_uses_explicit_runtime_env(monkeypatch):
    monkeypatch.setenv("HUNT087_ACCEPT_NEW", "false")
    assert Settings(_env_file=None).hunt087_accept_new is False
    monkeypatch.delenv("HUNT087_ACCEPT_NEW")
    assert Settings(_env_file=None).hunt087_accept_new is True


@pytest.mark.asyncio
async def test_paused_hunts_reject_concurrent_starts_without_changes(local, monkeypatch):
    client, sessions = local
    who, h = await actor(client, sessions)
    before = await get(client,h)
    monkeypatch.setattr(settings, "hunt087_accept_new", False)
    fresh = Settings(_env_file=None, hunt087_accept_new=False)
    assert fresh.hunt087_accept_new is False
    state = await get(client,h)
    assert state["regions"] == before["regions"] and state["acceptingNew"] is False
    assert "приостановлены" in state["blocked"]
    health = await client.get("/health")
    assert health.status_code == 200 and health.json()["hunt087_accept_new"] is False
    results = await asyncio.gather(*(send(client,h,state,"start",enemyId=FOE) for _ in range(2)))
    assert all(r.status_code == 409 and "приостановлены" in r.json()["detail"] for r in results)
    after = await get(client,h)
    assert (after["status"],after["revision"],after["remaining"]) == ("idle",0,before["remaining"])
    async with sessions() as db:
        row=await db.get(Character,who)
        assert hunt087.KEY not in row.narrative
    monkeypatch.setattr(settings,"hunt087_accept_new",True)
    assert (await go(client,h,after,"start",enemyId=FOE))["status"] == "tracks"


@pytest.mark.asyncio
async def test_saved_tracks_and_active_continue_while_paused_and_replays_do_not_restart(local, monkeypatch):
    client, sessions = local
    monkeypatch.setattr(settings, "hunt087_accept_new", True)
    who, h = await actor(client,sessions)
    original = await get(client,h)
    assert original["acceptingNew"] is True
    tracks = await go(client,h,original,"start",enemyId=FOE)
    # A new command while the flag is false reads already-persisted tracks with no cache.
    monkeypatch.setattr(settings, "hunt087_accept_new", False)
    restored = await get(client,h)
    assert not restored["acceptingNew"] and restored["status"] == "tracks"
    assert restored["revision"] == tracks["revision"] and len(restored["approaches"]) == 4
    old_start = await send(client,h,original,"start",enemyId=FOE)
    assert old_start.status_code == 200 and not old_start.json()["applied"]
    active = await go(client,h,restored,"ambush")
    async with sessions() as db:
        row=await db.get(Character,who)
        assert row.narrative[hunt087.KEY]["status"] == "active"
    # Independent request/session recreates the active view and submits a real action.
    active_after = await get(client,h)
    assert not active_after["acceptingNew"] and active_after["combat"] == {
        **active["combat"], "commandApplied":False
    }
    for _ in range(12):
        if active_after["status"] != "active":
            break
        prev = active_after
        active_after = await go(client,h,active_after,"heavy" if active_after["combat"]["player"]["stamina"] >= 10 else "cover")
    assert active_after["status"] == "victory", active_after
    replay = await send(client,h,prev,"heavy")
    assert replay.status_code == 200 and replay.json()["receipt"] == active_after["receipt"]
    assert not replay.json()["applied"]
    idle = await go(client,h,active_after,"dismiss")
    assert idle["status"] == "idle" and idle["remaining"] == tracks["remaining"]
    assert (await send(client,h,idle,"start",enemyId=FOE)).status_code == 409

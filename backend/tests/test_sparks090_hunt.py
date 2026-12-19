"""Contract tests at the actual hunt transport and disposable PostgreSQL boundary."""
import asyncio
from copy import deepcopy
from datetime import UTC, datetime

import pytest
from httpx import ASGITransport, AsyncClient

from app.api import hunt_087
from app.core.config import Settings, settings
from app.domains.combat import ridge_067 as ridge_fight
from app.domains.world import hunt087, hunt_trophies088, mire063, ridge067, sparks090
from app.main import app
from app.models.game import Character, CharacterStatus
from .test_hunt087 import PATH, actor, get, go, hunt_response, local, send
from .test_mire060 import items_by_code
from .test_package5_integration import test_client
from .test_ridge067_integration import isolated

pytestmark = pytest.mark.asyncio
FOE = "boundary_guard"
MIDNIGHT = int(datetime(2032, 1, 25, 21, 0, tzinfo=UTC).timestamp())


@pytest.fixture
def shadow(local, monkeypatch):
    stamp = [MIDNIGHT - 1]
    monkeypatch.setattr(settings, "sparks090_shadow_enabled", True)
    monkeypatch.setattr(hunt_087, "randbelow", lambda _: 25)
    monkeypatch.setattr(sparks090, "server_now", lambda: stamp[0])
    calendar = hunt087.day
    monkeypatch.setattr(hunt087, "day", lambda: calendar(datetime.fromtimestamp(stamp[0], UTC)))
    return *local, stamp


async def saved(sessions, who):
    async with sessions() as db:
        row = await db.get(Character, who)
        return deepcopy(row.narrative)


async def prepare_next(client, sessions, who, headers, current):
    # Test fixture only: restore ordinary HP/stamina and end the legacy game's
    # short recovery without sleeping. Do not edit the shadow experiment.
    idle = await go(client, headers, current, "dismiss")
    async with sessions() as db:
        row = await db.get(Character, who)
        row.narrative = {k: v for k, v in row.narrative.items() if k != "recover_until"}
        row.hp, row.stamina, row.has_chill = 7, row.max_stamina, False
        await db.commit()
    return idle


async def low_hp_combat(client, headers, state=None):
    if state is None:
        state = await get(client, headers)
    track = await go(client, headers, state, "start", enemyId=FOE)
    fight = await go(client, headers, track, "quick")
    assert fight["status"] == "active" and fight["combat"]["player"]["hp"] == 3
    return fight


async def finish_defeat(client, headers, state):
    for _ in range(6):
        if state["status"] != "active":
            break
        prior = state
        state = await go(client, headers, state, "attack")
    assert state["status"] == "defeat", state
    assert state["receipt"] == {"loot": []}
    return prior, state


async def reconnect(headers):
    # Fresh HTTP client and request-scoped DB session, no command on reload.
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        return await get(client, headers)


def terminal(view):
    projection = view["shadow090"]
    assert projection["last"] is not None, projection
    return projection["last"]


async def test_old_saves_default_to_five_lazily_and_shadow_is_off_by_default(shadow, monkeypatch):
    client, sessions, _ = shadow
    who, headers = await actor(client, sessions, hp=7)
    before = await saved(sessions, who)
    monkeypatch.delenv("SPARKS090_SHADOW_ENABLED", raising=False)
    assert Settings(_env_file=None).sparks090_shadow_enabled is False
    monkeypatch.setattr(settings, "sparks090_shadow_enabled", False)
    assert "shadow090" not in await get(client, headers)
    monkeypatch.setattr(settings, "sparks090_shadow_enabled", True)
    opened = await get(client, headers)
    assert opened["shadow090"]["sparks"] == 5
    assert opened["shadow090"]["spirit"] is False
    assert opened["shadow090"]["last"] is None
    assert await saved(sessions, who) == before
    for name in ("RENDER", "RENDER_SERVICE_ID", "RENDER_GIT_COMMIT"):
        with monkeypatch.context() as context:
            context.setenv(name, "deny-test")
            assert "shadow090" not in await get(client, headers)
    with monkeypatch.context() as context:
        context.setattr(settings, "app_env", "production")
        assert "shadow090" not in await get(client, headers)
    assert sparks090.KEY not in (await saved(sessions, who))


@pytest.mark.parametrize("enabled_at_start", [False, True])
async def test_hunt_is_not_backfilled_after_flag_change(shadow, monkeypatch, enabled_at_start):
    client, sessions, _ = shadow
    who, headers = await actor(client, sessions, hp=7)
    monkeypatch.setattr(settings, "sparks090_shadow_enabled", enabled_at_start)
    fight = await low_hp_combat(client, headers)
    monkeypatch.setattr(settings, "sparks090_shadow_enabled", not enabled_at_start)
    before = await reconnect(headers)
    assert before["combat"]["player"]["hp"] == 3
    _, outcome = await finish_defeat(client, headers, fight)
    if enabled_at_start:
        assert "shadow090" not in outcome
    monkeypatch.setattr(settings, "sparks090_shadow_enabled", True)
    reopened = await reconnect(headers)
    assert reopened["shadow090"]["sparks"] == 5
    assert reopened["shadow090"]["last"] is None
    assert sparks090.KEY not in (await saved(sessions, who))


async def test_real_defeats_protected_first_then_spirit_without_real_block(shadow):
    client, sessions, stamp = shadow
    who, headers = await actor(client, sessions, hp=7)
    inventory_before = await items_by_code(sessions, who)
    initial = await saved(sessions, who)
    state = None
    for count, expected in enumerate((5, 4, 3, 2, 1, 0)):
        fight = await low_hp_combat(client, headers, state)
        prior, defeat = await finish_defeat(client, headers, fight)
        assert defeat["shadow090"]["sparks"] == expected
        assert terminal(defeat)["outcome"] == "defeat"
        assert terminal(defeat)["reason"] == "combat_hp_zero"
        assert terminal(defeat)["protected"] is not bool(count)
        assert terminal(defeat)["debit"] is bool(count)
        assert defeat["shadow090"]["spirit"] is (expected == 0)
        committed = await saved(sessions, who)
        assert committed[sparks090.KEY]["sparks"] == expected
        replay = await send(client, headers, prior, "attack")
        assert replay.status_code == 200 and not replay.json()["applied"]
        assert replay.json()["shadow090"] == defeat["shadow090"]
        assert (await reconnect(headers))["shadow090"] == defeat["shadow090"]
        assert await saved(sessions, who) == committed
        state = await prepare_next(client, sessions, who, headers, defeat)
    ready = stamp[0] + 86400
    assert defeat["shadow090"]["readyAt"] == ready
    assert state["remaining"] == 4
    # Moscow day rollover replenishes only the live quota, not shadow sparks.
    stamp[0] = MIDNIGHT
    opened = await reconnect(headers)
    assert opened["remaining"] == 10 and opened["shadow090"]["sparks"] == 0
    track = await go(client, headers, opened, "start", enemyId=FOE)
    assert track["status"] == "tracks", "modeled spirit must not block live actions"
    retreated = await go(client, headers, track, "abort")
    assert terminal(retreated)["outcome"] == "retreat"
    assert terminal(retreated)["debit"] is False
    assert retreated["shadow090"]["readyAt"] == ready
    assert retreated["shadow090"]["sparks"] == 0
    stamp[0] = ready - 1
    assert (await reconnect(headers))["shadow090"]["sparks"] == 0
    stamp[0] = ready
    stored_before_read = await saved(sessions, who)
    recovered = await reconnect(headers)
    assert recovered["shadow090"]["sparks"] == 1
    assert recovered["shadow090"]["spirit"] is False
    assert recovered["shadow090"]["readyAt"] is None
    assert await saved(sessions, who) == stored_before_read
    assert await items_by_code(sessions, who) == inventory_before
    assert {k:stored_before_read[k] for k in (mire063.KEY,ridge067.KEY)} == {
        k:initial[k] for k in (mire063.KEY,ridge067.KEY)
    }
    assert (await reconnect(headers))["shadow090"] == recovered["shadow090"]
    idle = await go(client, headers, retreated, "dismiss")
    next_track = await go(client, headers, idle, "start", enemyId=FOE)
    race = await asyncio.gather(*(send(client, headers, next_track, "abort") for _ in range(2)))
    assert all(r.status_code == 200 and r.json()["shadow090"]["sparks"] == 1 for r in race)
    assert sum(r.json()["applied"] for r in race) == 1
    persisted = (await saved(sessions, who))[sparks090.KEY]
    assert persisted["sparks"] == 1 and persisted["freeRestored"] == 1


async def test_double_final_commands_claim_a_single_debit_and_survive_reconnect(shadow):
    client, sessions, _ = shadow
    who, headers = await actor(client, sessions, hp=7)
    _, protected = await finish_defeat(client, headers, await low_hp_combat(client, headers))
    state = await prepare_next(client, sessions, who, headers, protected)
    fight = await low_hp_combat(client, headers, state)
    for _ in range(6):
        responses = await asyncio.gather(*(send(client, headers, fight, "attack") for _ in range(3)))
        assert all(r.status_code == 200 for r in responses)
        views = [r.json() for r in responses]
        assert sum(v["applied"] for v in views) == 1
        assert len({v["revision"] for v in views}) == 1
        fight = next(v for v in views if v["applied"])
        if fight["status"] == "defeat":
            break
    assert fight["status"] == "defeat" and fight["shadow090"]["sparks"] == 4
    assert all(v["shadow090"] == fight["shadow090"] for v in views)
    assert terminal(fight)["debit"] is True
    again = await reconnect(headers)
    assert again["shadow090"] == fight["shadow090"] and not again["applied"]
    async with sessions() as db:
        row = await db.get(Character, who)
        assert row.narrative[sparks090.KEY]["sparks"] == 4
        # These are canonical defeat effects; no spirit status or real death.
        assert row.hp == 1 and row.has_chill and row.status == CharacterStatus.IDLE


async def test_failed_settlement_does_not_commit_and_lost_response_does_not_repeat(shadow, monkeypatch):
    client, sessions, _ = shadow
    who, headers = await actor(client, sessions, hp=7)
    _, first = await finish_defeat(client, headers, await low_hp_combat(client, headers))
    state = await prepare_next(client, sessions, who, headers, first)
    fight = await low_hp_combat(client, headers, state)
    # The next legitimate action is lethal with this seeded track and HP.
    before = await saved(sessions, who)

    async def broken(*args, **kwargs):
        raise RuntimeError("intentional integration-test fault")

    async with AsyncClient(transport=ASGITransport(app=app, raise_app_exceptions=False),
                           base_url="http://testserver") as faulty:
        with monkeypatch.context() as context:
            context.setattr(hunt_trophies088, "settle", broken)
            failure = await send(faulty, headers, fight, "attack")
            assert failure.status_code == 500, failure.text
        assert await saved(sessions, who) == before
        assert (await reconnect(headers))["status"] == "active"
        illegal = await client.post(PATH+"/command", headers=headers, json={
            "revision": fight["revision"], "action": "attack", "outcome": "defeat", "sparks": 0,
        })
        assert illegal.status_code == 422
        assert await saved(sessions, who) == before
        with monkeypatch.context() as context:
            # Broadcast is deliberately outside the existing transaction.
            context.setattr(hunt_087.ws_manager, "broadcast_hut", broken)
            lost = await send(faulty, headers, fight, "attack")
            assert lost.status_code == 500, lost.text
    recorded = await reconnect(headers)
    assert recorded["status"] == "defeat" and recorded["shadow090"]["sparks"] == 4
    assert terminal(recorded)["debit"] is True
    replay = await send(client, headers, fight, "attack")
    assert replay.status_code == 200 and not replay.json()["applied"]
    assert replay.json()["shadow090"] == recorded["shadow090"]
    assert (await saved(sessions, who))[sparks090.KEY]["sparks"] == 4



async def test_no_contact_retreat_and_nonlethal_defeat_are_not_deaths(shadow, monkeypatch):
    client, sessions, _ = shadow
    who, headers = await actor(client, sessions, hp=100)
    monkeypatch.setattr(hunt_087, "randbelow", lambda _: 10)
    idle = await get(client, headers)
    track = await go(client, headers, idle, "start", enemyId=FOE)
    found = await go(client, headers, track, "cautious")
    assert found["status"] == "found" and terminal(found)["outcome"] == "no_contact"
    assert terminal(found)["reason"] == "trail_found" and terminal(found)["debit"] is False
    idle = await go(client, headers, found, "dismiss")
    track = await go(client, headers, idle, "start", enemyId=FOE)
    retreat = await go(client, headers, track, "abort")
    assert terminal(retreat)["outcome"] == "retreat" and terminal(retreat)["debit"] is False
    assert (await saved(sessions, who))[sparks090.KEY]["safeCompleted"] is False
    idle = await go(client, headers, retreat, "dismiss")
    monkeypatch.setattr(hunt_087, "randbelow", lambda _: 99)
    track = await go(client, headers, idle, "start", enemyId=FOE)
    active = await go(client, headers, track, "cautious")
    assert active["status"] == "active"
    # Shorten the actual engine's move limit on the isolated process only.
    monkeypatch.setattr(ridge_fight, "_MAX_TURNS", 1)
    defeat = await go(client, headers, active, "guard")
    assert defeat["status"] == "defeat" and defeat["combat"]["player"]["hp"] > 0
    assert terminal(defeat)["reason"] == "nonlethal_defeat"
    assert terminal(defeat)["lethal"] is False and terminal(defeat)["debit"] is False
    assert defeat["shadow090"]["sparks"] == 5



@pytest.mark.parametrize("fail_observer", [False, True])
async def test_real_victory_keeps_canonical_loot_even_if_shadow_fails(shadow, monkeypatch, fail_observer):
    client, sessions, _ = shadow
    who, headers = await actor(client, sessions)
    before = await items_by_code(sessions, who)
    monkeypatch.setattr(hunt_087, "randbelow", lambda _: 99)
    track = await go(client, headers, await get(client, headers), "start", enemyId=FOE)
    state = await go(client, headers, track, "ambush")

    if fail_observer:
        def broken(*args, **kwargs):
            raise ValueError("isolated shadow computation fault")
        monkeypatch.setattr(sparks090, "hunt_result", broken)

    for _ in range(25):
        if state["status"] != "active":
            break
        state = await go(client, headers, state, hunt_response(state, FOE))
    assert state["status"] == "victory", state
    assert state["receipt"]["loot"] == hunt087.cap_receipt(FOE, "victory")
    resource = hunt087.REWARDS[FOE][0]
    assert (await items_by_code(sessions, who))[resource] == before[resource] + 1
    assert state["shadow090"]["sparks"] == 5
    persisted = await saved(sessions, who)
    if fail_observer:
        assert state["shadow090"]["last"] is None and sparks090.KEY not in persisted
    else:
        assert terminal(state)["outcome"] == "victory" and terminal(state)["debit"] is False
        assert persisted[sparks090.KEY]["safeCompleted"] is True

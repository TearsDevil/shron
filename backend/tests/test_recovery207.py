"""Directed recovery regressions: one server clock, no timer replay, no extra life."""
from types import SimpleNamespace
import pytest
from app.domains.world import sparks153 as sparks, survival
from app.models.game import CharacterStatus

NOW = 2_000_000_000
H = 3600


def hero():
    return SimpleNamespace(hp=10, max_hp=100, stamina=10, max_stamina=100, status=CharacterStatus.IDLE)


def test_rest_elapsed_is_never_paid_twice_on_clock_rollback():
    char = hero()
    raw = {"rest": NOW}
    survival.rest(char, raw, NOW+30)
    assert (char.hp, char.stamina) == (11, 13)
    survival.rest(char, raw, NOW-100, extra=10)
    assert (char.hp, char.stamina) == (11, 13)
    assert raw["rest"] == NOW+30
    survival.rest(char, raw, NOW+30)
    assert (char.hp, char.stamina) == (11, 13)
    survival.rest(char, raw, NOW+60)
    assert (char.hp, char.stamina) == (12, 16)


def test_recovery_uses_same_authoritative_clock():
    char = hero()
    raw = {"rest": NOW, "recover_until": NOW+120}
    survival.rest(char, raw, NOW+119)
    assert char.hp == 13 and char.stamina == 21
    assert raw["recover_until"] == NOW+120
    survival.rest(char, raw, NOW+120)
    assert (char.hp, char.stamina) == (50, 50)
    assert "recover_until" not in raw
    survival.rest(char, raw, NOW+120)
    assert (char.hp, char.stamina) == (50, 50)


@pytest.mark.parametrize("count", range(6))
def test_sparks_timers_from_zero_to_five(count):
    raw = {}
    for i in range(5-count):
        raw, result = sparks.resolve_defeat(raw, now=NOW, outcome_id=f"boss:{i}",
                                           encounter="boss", roll=99)
        assert result["applied"]
    before = sparks.public(raw, now=NOW)
    assert before["sparks"] == count
    assert before["naturalRegenCap"] == 3 and before["naturalRegenHours"] == 48
    assert before["returnHours"] == 24 and before["minimumReturnHours"] == 12
    projected = sparks.public(raw, now=NOW+96*H)
    assert projected["sparks"] == (max(3,count) if count else 0)
    assert projected["regenAt"] is None
    if not count:
        assert before["returnAt"] == NOW+24*H
        assert not sparks.resurrect(raw, now=NOW+24*H-1)[1]["applied"]
        revived, outcome = sparks.resurrect(raw, now=NOW+24*H)
        assert outcome["state"]["sparks"] == 1
        assert sparks.public(revived, now=NOW+72*H)["sparks"] == 2
    else:
        assert before["returnAt"] is None


def test_legacy_stale_regen_timer_is_not_displayed_at_cap():
    for count in (0,3,4,5):
        original = {sparks.KEY:{"sparks":count,"regen_at":NOW+1}}
        assert sparks.public(original,now=NOW)["regenAt"] is None
        assert original[sparks.KEY]["regen_at"] == NOW+1

import asyncio
import time
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character, Hut
from tests.test_mire060 import make_hero, command, game_view
from tests.test_package5_integration import test_client


@pytest.mark.asyncio
@pytest.mark.parametrize("warm,expected_energy", [(False,16),(True,17)])
async def test_open_bed_settles_elapsed_rest_once_across_duplicate_clients(test_client,warm,expected_energy):
    client, sessions = test_client
    hero_id, headers = await make_hero(client, sessions, hp=10)
    async with sessions() as db:
        char = await db.get(Character, hero_id)
        char.stamina = 10
        house = await db.get(Hut,char.hut_id)
        house.world_flags = {"stove044":{"until":int(time.time())+3600,"fires":1}} if warm else {}
        char.narrative = {**char.narrative, "position": list(LIVING_IZBA_NAVMESH.waypoints["wp_bed"]),
                          "rest": int(time.time())-60, "rest_s":0, "rest_h":0}
        await db.commit()
    start = await game_view(client,headers)
    replies = await asyncio.gather(*(command(client,headers,start["revision"],"bed_open") for _ in range(2)))
    assert all(r.status_code == 200 for r in replies), [r.text for r in replies]
    assert all(r.json()["revision"] == start["revision"]+1 for r in replies)
    for _ in range(2):
        reopened = (await client.get("/hut/snapshot",headers=headers)).json()["me"]
        assert reopened["hp"] == 12 and reopened["stamina"] == expected_energy

# Native auth keeps neighbors within this test but never reuses a prior test's hut.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")

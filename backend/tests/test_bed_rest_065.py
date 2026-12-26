"""Rest is timed server-side; retries and trips cannot grant a second recovery."""
import asyncio
import time

import pytest

from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character, Hut
from .test_mire060 import command, game_view, make_hero
from .test_package5_integration import test_client


@pytest.mark.asyncio
async def test_bed_sleep_cooldown_and_duplicate_collection(test_client):
    client, sessions = test_client
    hero_id, headers = await make_hero(client, sessions, hp=31)
    start = await game_view(client, headers)
    too_far = await command(client, headers, start["revision"], "bed_nap")
    assert too_far.status_code == 409
    async with sessions() as db:
        char = await db.get(Character, hero_id)
        char.stamina = 11
        char.narrative = {**char.narrative, "position": list(LIVING_IZBA_NAVMESH.waypoints["wp_bed"])}
        house = await db.get(Hut, char.hut_id)
        phase = house.phase
        await db.commit()

    first,duplicate = await asyncio.gather(*(command(client, headers, start["revision"], "bed_nap") for _ in range(2)))
    assert first.status_code == duplicate.status_code == 200
    assert first.json()["revision"] == duplicate.json()["revision"] == start["revision"] + 1
    active = await game_view(client, headers)
    assert 295 <= active["bedRest"]["cooldown"] <= 300
    assert (await command(client, headers, active["revision"], "bed_sleep")).status_code == 409
    async with sessions() as db:
        char = await db.get(Character, hero_id)
        assert (char.hp, char.stamina) == (41, 31)
        assert (await db.get(Hut, char.hut_id)).phase == phase
        char.narrative = {**char.narrative, "bed_cooldown_until": int(time.time()) - 1}
        await db.commit()

    sleep = await command(client, headers, active["revision"], "bed_sleep")
    assert sleep.status_code == 200
    while_asleep = await game_view(client, headers)
    assert while_asleep["bedRest"]["sleepSeconds"] >= 295
    assert (await command(client, headers, while_asleep["revision"], "bed_collect")).status_code == 409
    async with sessions() as db:
        char = await db.get(Character, hero_id)
        assert (char.hp, char.stamina) == (41, 31)
        char.narrative = {**char.narrative, "bed_sleep_until": int(time.time()) - 1}
        await db.commit()
    c1,c2 = await asyncio.gather(*(command(client, headers, while_asleep["revision"], "bed_collect") for _ in range(2)))
    assert c1.status_code == c2.status_code == 200
    assert c1.json()["revision"] == c2.json()["revision"]
    assert c1.json()["bedRest"]["sleepUntil"] == 0
    assert (await command(client, headers, c1.json()["revision"], "bed_collect")).status_code == 409
    async with sessions() as db:
        char = await db.get(Character, hero_id)
        assert (char.hp,char.stamina) == (char.max_hp,char.max_stamina)
        assert (await db.get(Hut, char.hut_id)).phase == phase


@pytest.mark.asyncio
async def test_bed_sleep_interrupted_by_outing(test_client):
    client, sessions = test_client
    hero_id, headers = await make_hero(client, sessions, hp=34)
    async with sessions() as db:
        char = await db.get(Character, hero_id)
        char.narrative = {**char.narrative, "position": list(LIVING_IZBA_NAVMESH.waypoints["wp_bed"])}
        await db.commit()
    initial = await game_view(client, headers)
    sleep = await command(client, headers, initial["revision"], "bed_sleep")
    assert sleep.status_code == 200
    depart = await command(client, headers, sleep.json()["revision"], "depart")
    assert depart.status_code == 200, depart.text
    blocked = await command(client, headers, depart.json()["revision"], "bed_collect")
    assert blocked.status_code == 409
    home = await command(client, headers, depart.json()["revision"], "home")
    assert home.status_code == 200, home.text
    assert home.json()["bedRest"]["interrupted"] and not home.json()["bedRest"]["sleepUntil"]

# Native auth keeps neighbors within this test but never reuses a prior test's hut.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")

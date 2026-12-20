"""Public atmosphere and zero-cost roadside encounters, no long-clock or live DB runs."""
from copy import deepcopy
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.routers import shron_030_router
from app.domains.world import asides129, expedition, survival, weather130 as world

REGION = "REG_045_BLACKWOODS"


def air(weather="fog", part="night", slot=2_000_009):
    return world.Conditions(part, weather, 720, slot)


def test_conditions_boundaries_stability_and_all_weather():
    def stamp(hour):
        return datetime.fromisoformat(f"2026-12-20T{hour}+03:00").timestamp()

    for hour, part in [("04:59:59", "night"), ("05:00:00", "dawn"), ("08:00:00", "day"),
                       ("18:00:00", "dusk"), ("22:00:00", "night")]:
        conditions = world.conditions(stamp(hour))
        assert conditions.part == part
        assert 1 <= conditions.refresh_in <= world.SLOT
    assert world.conditions(stamp("04:59:59")).refresh_in == 1
    a = world.conditions(stamp("05:01:00"))
    b = world.conditions(stamp("05:02:00"))
    assert (a.part, a.weather, a.slot) == (b.part, b.weather, b.slot)
    assert a.refresh_in == b.refresh_in + 60
    assert {world.conditions(stamp("08:00:00") + i * world.SLOT).weather for i in range(600)} == set(world.WEATHERS)


def test_read_only_world_route_no_session_and_no_stale_cache(monkeypatch):
    monkeypatch.setattr(world, "conditions", lambda: air())
    app = FastAPI()
    app.include_router(shron_030_router.router)
    with TestClient(app) as client:
        r = client.get("/v030/world")
        assert r.status_code == 200 and r.json() == {"part": "night", "weather": "fog", "refreshIn": 720, "slot": 2_000_009}
        assert r.headers["cache-control"] == "no-store"
        assert client.post("/v030/world", json={"part": "day"}).status_code == 405


def road(**overrides):
    n = next(i for i, area in enumerate(expedition.regions) if area["id"] == REGION)
    edge = dict(region=n, mode=0, area="overgrown_edge", choices123=True, progress122=True,
                asides129=True, weather130=True, solved=1, limit=3, routes=[n], camps=0,
                visited=["visited"], notice="До встречи", sick=False, phase="day", bleed=False,
                curse=0, wounds=0, bag={"bast": {"qty": 2}}, stock={}, gear=[], supplies=[],
                journey094={"hpLost": 3, "staminaSpent": 4, "spent": {"tonic": 1}})
    edge.update(overrides)
    return edge


def test_weather_gates_do_not_touch_old_trips_normal_paths_or_prior_stories():
    assert not world.offer({}, road(weather130=False), REGION, air())
    assert not world.offer({}, road(foe=1), REGION, air())
    assert not world.offer({}, road(sick=True), REGION, air())
    assert not world.offer({}, road(sideScene123="prior"), REGION, air())
    assert not world.offer({}, road(roadAsideScene129="prior"), REGION, air())
    assert not world.offer({}, road(), REGION, air("clear", "day"))
    assert world.offer({}, road(), REGION, air("fog", "day"))["id"] == "fog_cairn"
    assert world.offer({}, road(), REGION, air())["id"] == "night_watch"
    assert world.offer({}, road(), REGION, air(slot=2_000_068))["id"] == "night_marks"
    for weather in ("rain", "fog", "wind", "storm"):
        assert world.offer({}, road(), REGION, air(weather, "day"))["weather"] == weather
    slots = [slot for slot in range(200_000, 205_000) if world.offer({}, road(), REGION, air("clear", "night", slot))]
    assert 400 < len(slots) < 600


@pytest.mark.asyncio
async def test_real_survival_advance_keeps_balances_and_pins_choice_through_weather_transition(monkeypatch):
    db = AsyncMock()
    monkeypatch.setattr(survival, "inventory", AsyncMock(return_value=[]))
    monkeypatch.setattr(survival, "grant_item_to_character", AsyncMock(side_effect=AssertionError("not loot")))
    selected = air()
    monkeypatch.setattr(world, "conditions", lambda: selected)
    edge = road()
    char = SimpleNamespace(narrative={"edge": deepcopy(edge), "road_flags": ["EXISTING"], "revision": 15},
                           hp=90, max_hp=90, stamina=30, biography_log=[], skills={}, appearance={})
    view = survival.present(char, deepcopy(char.narrative["edge"]))
    assert view["weatherScene130"] == dict(id="weather130:open:night_watch", name="Окликнуть ночного сторожа",
                                            part="night", weather="fog", slot=2_000_009)
    assert view["paths"] and view["aside129"]
    selected = air("rain", "dawn")
    with pytest.raises(HTTPException):
        await survival.advance(db, char, view["weatherScene130"]["id"])
    assert db.commit.await_count == 0
    selected = air()
    await survival.advance(db, char, view["weatherScene130"]["id"])
    selected = air("clear", "day")
    after = survival.present(char, deepcopy(char.narrative["edge"]))["event"]
    assert after["id"] == "EVT_130_NIGHT_WATCH"
    action = "weather130:night_watch:fog"
    assert action in [c["id"] for c in after["choices"]]
    with pytest.raises(HTTPException):
        await survival.advance(db, char, asides129.OPEN)
    with pytest.raises(HTTPException):
        await survival.advance(db, char, "weather130:night_marks:read")
    await survival.advance(db, char, action)
    with pytest.raises(HTTPException):
        await survival.advance(db, char, action)
    assert db.commit.await_count == 2
    assert char.narrative["revision"] == 17 and char.narrative["road_flags"] == ["EXISTING"]
    assert char.narrative[world.STATE] == {"night_watch": "fog"}
    assert (char.hp, char.stamina) == (90, 30)
    for k in ("bag", "solved", "visited", "journey094", "phase"):
        assert char.narrative["edge"][k] == edge[k]
    assert len(char.biography_log) == 1
    assert not survival.grant_item_to_character.await_count


def test_conditional_choice_and_expired_open_scene_are_not_recoverable():
    edge = road()
    scene = world.stories["night_watch"]
    world.open_scene(edge, REGION, scene, air("clear"))
    assert "weather130:night_watch:fog" not in [c["id"] for c in world.present(scene, edge)["choices"]]
    assert not world.current({}, edge, "REG_045_ROTTEN_MIRE")
    edge["visited"].append("after-roll-back")
    assert not world.current({}, edge, REGION)

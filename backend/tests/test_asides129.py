"""Short checks for optional zero-impact roadside scenes."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.domains.world import asides129 as asides, choices123, expedition as road, survival


def edge_for(scene, **options):
    n = next(i for i, r in enumerate(road.regions) if r["id"] == scene["region"])
    return dict(dict(region=n, mode=0, area="overgrown_edge", choices123=True, progress122=True,
                     camp=False, solved=1, limit=3, routes=[n], camps=0, visited=["visited"],
                     notice="", sick=False, phase="day", bleed=False, curse=0, wounds=0,
                     bag={}, stock={}, gear=[], supplies=[]), **options)


def player(raw=None):
    return SimpleNamespace(narrative=raw or {}, hp=90, max_hp=90, stamina=30,
                           biography_log=[], skills={}, appearance={})


def test_catalogue_three_safe_events_with_distinct_endings():
    root = Path(__file__).resolve().parents[2]
    art_source = (root / "frontend/src/ui/Travel081.tsx").read_text()
    assert len(asides.by_id) == len(asides.by_region) == len(asides.stories) == 3
    assert set(asides.by_region) <= {r["id"] for r in road.regions}
    for scene in asides.stories:
        assert len(scene["choices"]) == 3
        assert len({c["result"] for c in scene["choices"]}) == 3
        assert len({c["id"] for c in scene["choices"]}) == 3
        assert all(set(c) == {"id", "label", "result"} for c in scene["choices"])
        assert all(len(asides.action_id(scene, c)) <= 64 for c in scene["choices"])
        if art := scene.get("art"):
            assert art + ":" in art_source
        if background := scene.get("background"):
            assert (root / f"frontend/public/assets/042/bg_{background}.webp").is_file()


@pytest.mark.asyncio
@pytest.mark.parametrize("scene", asides.stories, ids=lambda c: c["id"])
@pytest.mark.parametrize("choice_index", [0, 1, 2])
async def test_real_route_transactions_offer_reconnect_and_commit_only_story(monkeypatch, scene, choice_index):
    db = AsyncMock()
    gain = AsyncMock(side_effect=AssertionError("No loot may be granted"))
    monkeypatch.setattr(road.core, "inventory", AsyncMock(return_value=[]))
    monkeypatch.setattr(road.core, "grant_item_to_character", gain)
    before_edge = edge_for(scene, asides129=True, bag={"bast": {"qty": 2}},
                          journey094={"hpLost": 3, "staminaSpent": 4, "spent": {"tonic": 1}}, notice="Предыдущий исход")
    char = player({"edge": deepcopy(before_edge), "road_flags": ["EXISTING"], "road_count": 8, "revision": 15})
    snapshot = survival.present(char, deepcopy(char.narrative["edge"]))
    assert snapshot["aside129"]["id"] == asides.OPEN
    if scene["region"] in choices123.by_region:
        assert snapshot["sideStory"]["id"] == choices123.OPEN, "must not steal an existing optional event"
    assert snapshot["paths"], "normal movement remains available without opening the scene"

    await survival.advance(db, char, asides.OPEN)
    char = player(deepcopy(char.narrative))
    opened = survival.present(char, deepcopy(char.narrative["edge"]))
    assert opened["event"]["id"] == "EVT_129_" + scene["id"].upper()
    assert opened["notice"] == ""  # A previous encounter result never follows us in.
    assert all(c["stamina_cost"] == 0 for c in opened["event"]["choices"])
    with pytest.raises(HTTPException):
        await survival.advance(db, char, choices123.OPEN)
    with pytest.raises(HTTPException):
        await survival.advance(db, char, "aside129:forged")
    assert char.narrative["revision"] == 16

    c = scene["choices"][choice_index]
    await survival.advance(db, char, asides.action_id(scene, c))
    with pytest.raises(HTTPException):
        await survival.advance(db, char, asides.action_id(scene, c))
    assert db.commit.await_count == 2
    assert char.narrative["revision"] == 17
    assert char.narrative[asides.STATE] == {scene["id"]: c["id"]}
    assert char.narrative["road_flags"] == ["EXISTING"] and char.narrative["road_count"] == 8
    assert char.stamina == 30 and char.hp == 90
    after = char.narrative["edge"]
    for k in ("bag", "solved", "visited", "journey094"):
        assert after[k] == before_edge[k]
    assert after["notice"] == c["result"]
    assert len(char.biography_log) == 1
    assert c["result"] in char.biography_log[0]["text"]
    assert not gain.await_count
    assert not asides.offer(char.narrative, edge_for(scene, asides129=True), scene["region"])


@pytest.mark.asyncio
async def test_old_trips_real_story_hazards_and_abandon(monkeypatch):
    scene = asides.stories[0]
    db = AsyncMock()
    char = player()
    monkeypatch.setattr(road.core, "inventory", AsyncMock(return_value=[]))
    for override in ({}, {"asides129": True, "solved": 0}, {"asides129": True, "foe": 1},
                     {"asides129": True, "sideScene123": "charcoal_whistle"}, {"asides129": True, "bleed": True},
                     {"asides129": True, "stop": True}):
        with pytest.raises(HTTPException):
            await road.advance(db, char, char.narrative, edge_for(scene, **override), asides.OPEN)
    e = edge_for(scene, asides129=True)
    await road.advance(db, char, char.narrative, e, asides.OPEN)
    await road.advance(db, char, char.narrative, e, "retreat")
    assert not e.get(asides.SCENE) and not char.narrative
    assert asides.offer(char.narrative, edge_for(scene, asides129=True), scene["region"]) == scene

    # A player may have changed region on a rollback that ignored the scene.
    changed = edge_for(asides.stories[1], asides129=True, roadAsideScene129=scene["id"])
    await road.advance(db, char, char.narrative, changed, choices123.OPEN)
    assert not changed.get(asides.SCENE)
    assert changed.get(choices123.SCENE) == choices123.by_region[asides.stories[1]["region"]]["id"]

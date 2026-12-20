from copy import deepcopy
from pathlib import Path
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.domains.world import choices123 as story, expedition as road, survival
from app.models.game import ItemCategory
from app.domains.crafting import mastery


def edge_for(chain, **options):
    n = next(i for i, r in enumerate(road.regions) if r["id"] == chain["region"])
    return dict(dict(region=n, mode=0, area="overgrown_edge", choices123=True, progress122=True,
                     camp=False, solved=1, limit=3, routes=[n], camps=0, visited=["old"],
                     notice="", sick=False, phase="day", bleed=False, curse=0, wounds=0,
                     bag={}, stock={}, gear=[], supplies=[]), **options)


def player(raw=None, **options):
    return SimpleNamespace(**(dict(narrative=raw if raw is not None else {}, hp=90, max_hp=90,
                                   stamina=30, biography_log=[], skills={}, appearance={}) | options))


def test_catalogue_stable_exact_counts_no_unknown_refs():
    entries = story.branches
    root = Path(__file__).resolve().parents[2]
    region_ids = {r["id"] for r in road.regions}
    origins = {o["id"] for o in json.loads((settings.game_data_dir / "origins.json").read_text())["backgrounds"]}
    assert len(entries) == len(story.by_id) == len(story.by_region) == 5
    assert sum(len(c["scenes"]) for c in entries) == 15
    assert sum(len(e["choices"]) for c in entries for e in c["scenes"]) == 46
    assert {c["region"] for c in entries} <= region_ids
    art_source = (root / "frontend/src/ui/Travel081.tsx").read_text()
    delayed_links = 0
    actions = set()
    for chain in entries:
        assert len(chain["scenes"]) == 3
        previous = set()
        for stage, scene in enumerate(chain["scenes"]):
            if bg := scene.get("background"):
                assert (root / f"frontend/public/assets/042/bg_{bg}.webp").is_file()
            if art := scene.get("art"):
                assert f"{art}:" in art_source
            # One zero-effort fallback is always available, even when injured.
            assert any(not c.get("requires") and not c.get("stamina") for c in scene["choices"])
            assert sum(not c.get("requires") for c in scene["choices"]) >= 2
            assert len({c["id"] for c in scene["choices"]}) == len(scene["choices"])
            for c in scene["choices"]:
                action = story.action_id(chain, stage, c)
                assert len(action) <= 64 and action not in actions
                actions.add(action)
                req = c.get("requires", {})
                assert set(c) <= {"id", "label", "result", "stamina", "requires", "echo"}
                assert set(req) <= {"origin", "profession", "previous", "item", "min_hp_percent"}
                assert 0 <= c.get("stamina", 0) <= 6
                assert not req.get("origin") or req["origin"] in origins
                assert not req.get("profession") or req["profession"] in mastery.rules["names"]
                if "previous" in req:
                    assert req["previous"] in previous
                    delayed_links += 1
                if stage < 2:
                    assert c["echo"]
            previous = {c["id"] for c in scene["choices"]}
    assert delayed_links >= 5


@pytest.mark.asyncio
@pytest.mark.parametrize("chain", story.branches, ids=lambda c: c["id"])
async def test_three_distinct_trips_spend_once_resume_and_never_advance_canon(monkeypatch, chain):
    raw = {"road_flags": ["EXISTING"], "road_count": 8}
    char = player(raw)
    monkeypatch.setattr(road.core, "inventory", AsyncMock(return_value=[]))
    for stage in range(3):
        e = edge_for(chain, bag={"bast": {"qty": 2}})
        assert road.present(char, e)["sideStory"]["id"] == story.OPEN
        await road.advance(None, char, raw, e, story.OPEN)
        assert not e.get("encounter") and not e.get("scene122")
        snap = survival.present(char, deepcopy(e))
        assert not stage or snap["event"]["sign"] == raw[story.STATE][chain["id"]]["echo"]
        chosen = next(c for c in chain["scenes"][stage]["choices"] if not c.get("requires"))
        action = story.action_id(chain, stage, chosen)
        before = char.stamina
        with pytest.raises(HTTPException):
            await road.advance(None, char, raw, e, "path:" + str(e["region"]))
        await road.advance(None, char, raw, e, action)
        with pytest.raises(HTTPException):
            await road.advance(None, char, raw, e, action)
        assert char.stamina == before - chosen.get("stamina", 0)
        assert e["solved"] == 1 and e["visited"] == ["old"] and e["bag"] == {"bast": {"qty": 2}}
        assert "sideStory" not in road.present(char, e)
        assert raw["road_flags"] == ["EXISTING"] and raw["road_count"] == 8
    assert len(char.biography_log) == 3
    assert story.latest(raw) == chosen["result"]
    assert story.offer(raw, edge_for(chain), chain["region"]) is None


@pytest.mark.asyncio
async def test_gate_off_old_trip_and_retreat_does_not_consume_scene(monkeypatch):
    chain = story.branches[0]
    char = player()
    monkeypatch.setattr(road.core, "inventory", AsyncMock(return_value=[]))
    for override in (dict(choices123=False), dict(solved=0), dict(foe=10)):
        with pytest.raises(HTTPException):
            await road.advance(None, char, char.narrative, edge_for(chain, **override), story.OPEN)
    edge = edge_for(chain)
    await road.advance(None, char, char.narrative, edge, story.OPEN)
    await road.advance(None, char, char.narrative, edge, "retreat")
    assert not edge.get(story.SCENE) and not char.narrative
    assert story.offer(char.narrative, edge_for(chain), chain["region"]) == chain


@pytest.mark.asyncio
async def test_eligibility_rechecked_in_authoritative_command(monkeypatch):
    chain = story.by_id["counterweight_oath"]
    raw = {story.STATE: {chain["id"]: {"stage": 1, "last": "guard"}}}
    char = player(raw, hp=44)
    spear = SimpleNamespace(template_code="hunter_spear", equipped_slot="MAIN_HAND", durability=12,
                            max_durability=50, quantity=1, category=ItemCategory.WEAPON, genetics={})
    monkeypatch.setattr(road.core, "inventory", AsyncMock(return_value=[spear]))
    e = edge_for(chain)
    await road.advance(None, char, raw, e, story.OPEN)
    action = f"side123:{chain['id']}:1:brace"
    with pytest.raises(HTTPException):
        await road.advance(None, char, raw, e, action)
    char.hp = 60
    e["bleed"] = True
    with pytest.raises(HTTPException):
        await road.advance(None, char, raw, e, action)
    e["bleed"] = False
    spear.durability = 0
    with pytest.raises(HTTPException):
        await road.advance(None, char, raw, e, action)
    spear.durability = 1
    char.stamina = 2
    with pytest.raises(HTTPException):
        await road.advance(None, char, raw, e, action)
    char.stamina = 3
    await road.advance(None, char, raw, e, action)
    assert char.stamina == 0 and spear.durability == 1


def test_choice_links_origin_profession_and_current_trip_must_match():
    char = player(appearance={"origin": "fisherman"}, skills={"profession_hunter": {"exp": 8}})
    assert story.eligible(char, {}, {}, {"requires": {"origin": "fisherman", "profession": "hunter"}}, [])
    assert not story.eligible(char, {}, {}, {"requires": {"origin": "wanderer"}}, [])
    assert not story.eligible(char, {}, {}, {"requires": {"previous": "read_water"}}, [])
    assert story.eligible(char, {}, {"last": "read_water"}, {"requires": {"previous": "read_water"}}, [])
    active = edge_for(story.branches[0], sideScene123=story.branches[1]["id"])
    assert story.current({}, active, story.branches[0]["region"]) is None

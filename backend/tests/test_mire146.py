from copy import deepcopy
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.domains.world import expedition, mire063, mire146 as lore
from app.domains.world.chronicle097 import public_chronicle


def visit(raw, region=lore.REGION, *, enabled=True):
    edge = {"mire146": enabled, "solved": 0, "visited": [], "bag": {},
            "sick": False, "fee": 0, "wounds": 0, "notice": "", "region": 1}
    lore.begin(raw, edge, region)
    return edge


def act(raw, edge, action):
    lore.act(raw, edge, lore.REGION, action)


def test_all_62_entries_are_distinct_and_playable():
    assert (len(lore.EVENTS), len(lore.QUESTS), len(lore.POINTS)) == (40, 10, 12)
    assert len(lore.content["quests"]) == 10 and len(lore.content["points"]) == 12
    assert set(lore.AT) <= lore.POINTS.keys() and len(lore.AT) == 10
    for row in [*lore.EVENTS.values(), *lore.QUESTS.values()]:
        assert len(row["options"]) == 2
        for field in ("label", "result", "followup"):
            assert len({c[field].strip() for c in row["options"]}) == 2
        assert all(c.get("point") is None or c["point"] in lore.POINTS for c in row["options"])
    for key in lore.EVENTS:
        for i in ("0", "1"):
            raw = {}
            edge = visit(raw)
            edge[lore.TRIP]["event"] = key
            act(raw, edge, lore.OPEN)
            session = lore.current(raw, edge, lore.REGION)
            assert session and len(lore.present(raw, session)["choices"]) == 2
            act(raw, edge, lore.ANSWER + i)
            future = visit(raw)
            act(raw, future, lore.PREFIX + "memory")
            act(raw, future, lore.ANSWER + "0")
            assert lore.collection(raw)["records"][0]["followup"]


def test_all_ten_quests_discover_start_and_finish_without_story_progress():
    for quest in lore.QUESTS.values():
        for i in ("0","1"):
            raw = {}
            edge = visit(raw)
            point = quest["point"]
            edge[lore.TRIP]["point"] = point
            act(raw, edge, lore.SURVEY)
            act(raw, edge, lore.ANSWER + "0")
            assert lore.collection(raw)["points"][0]["id"] == point
            act(raw, edge, lore.POINT + point)
            act(raw, edge, lore.ANSWER + i)
            assert not lore.collection(raw)["quests"][0]["done"]
            with pytest.raises(HTTPException):
                act(raw, edge, lore.POINT + point)
            # Old clients can close a visit halfway and newer clients resume via that same map mark.
            returning = visit(raw)
            act(raw, returning, lore.POINT + point)
            act(raw, returning, "retreat")
            returning = visit(raw)
            act(raw, returning, lore.POINT + point)
            assert quest["options"][int(i)]["followup"] in lore.present(raw,lore.current(raw,returning,lore.REGION))["description"]
            act(raw, returning, lore.ANSWER + "0")
            assert lore.collection(raw)["quests"][0]["done"]
            assert raw.keys() == {lore.STATE}


def test_serialized_progress_is_read_only_and_cannot_replay_or_bypass_other_events():
    raw = {}
    edge = visit(raw)
    edge["encounter"] = "old-event"
    assert lore.offer(raw, edge, lore.REGION) is None
    with pytest.raises(HTTPException):
        act(raw, edge, lore.OPEN)
    edge.pop("encounter")
    act(raw, edge, lore.OPEN)
    recovered = deepcopy(edge)
    assert lore.present(raw,lore.current(raw,edge,lore.REGION)) == lore.present(raw,lore.current(raw,recovered,lore.REGION))
    act(raw, recovered, lore.ANSWER + "0")
    saved = deepcopy(raw)
    with pytest.raises(HTTPException):
        act(raw, recovered, lore.ANSWER + "1")
    assert raw == saved
    assert public_chronicle(raw,{})["mire146"]["records"]
    assert raw == saved
    assert recovered["solved"] == 0 and not recovered["bag"] and not recovered["visited"]


def test_completed_gatekeeper_and_existing_routes_untouched():
    story = {"status": "complete", "rewardStatus": "granted", "readyForNext": True,
             "defeated": [mire063.BOSS], "decision": "restore"}
    raw = {mire063.KEY: deepcopy(story), "road_count": 1}
    # The same ordinary Mire road which already was unlocked remains available.
    edge = {"routes": list(range(len(expedition.regions))), "bag": {}, "visited": [], "stock": {},
            "gear": [], "supplies": [], "phase": "day", "sick": False}
    before = raw["road_count"]
    expedition.start(raw, edge, "road:1:0", [])
    act(raw, edge, lore.OPEN)
    act(raw, edge, lore.ANSWER + "1")
    assert raw[mire063.KEY] == story and raw["road_count"] == before
    assert not edge["bag"] and edge["solved"] == 0
    assert "mire146" not in public_chronicle({mire063.KEY:story},{})


def test_legacy_and_other_region_unchanged_roundtrip_and_rotation():
    raw = {}
    assert lore.offer(raw, visit(raw, enabled=False), lore.REGION) is None
    other = visit(raw, "REG_045_BLACKWOODS")
    assert lore.TRIP not in other and not raw
    rolled = set()
    for _ in range(12):
        edge = visit(raw)
        event = edge[lore.TRIP]["event"]
        assert event not in rolled
        rolled.add(event)
        act(raw, edge, lore.OPEN)
        act(raw, edge, "retreat")
        act(raw, edge, lore.SURVEY)
        act(raw, edge, lore.ANSWER + "0")
    assert len(lore.collection(raw)["points"]) == 12
    assert len(rolled) == 12

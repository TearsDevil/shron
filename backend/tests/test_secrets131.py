from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.domains.world import expedition, secrets131 as secrets, survival
from app.domains.world.weather130 import Conditions
from tests.test_weather130 import air, road

DAY = Conditions("day", "clear", 60, 1)


def hero(**params):
    fields = dict(narrative={}, hp=80, max_hp=90, stamina=24, max_stamina=45,
                  biography_log=[], skills={}, appearance={})
    return SimpleNamespace(**(fields | params))


def test_catalogue_live_regions_distinct_puzzles_and_flat_economy():
    assert len(secrets.chains) == len(secrets.by_region) == 5
    assert len(secrets.by_id) == 15
    underlying_regions = {r["id"] for r in expedition.regions}
    rewards = []
    kinds = set()
    for chain in secrets.chains:
        assert chain["region"] in underlying_regions
        assert len(chain["stages"]) == 3
        assert sum("riddle" in stage for stage in chain["stages"]) == 1
        for stage in chain["stages"]:
            assert all(stage[key] for key in ("title", "trace", "description", "history"))
            assert " · " not in stage["title"] and len(stage["title"]) <= 64
            for hint in stage.get("shortcuts", []):
                assert len(set(hint) - {"hint"}) == 1 and hint["hint"]
                kinds.update(set(hint) - {"hint"})
            if p := stage.get("riddle"):
                ids = {c["id"] for c in p["choices"]}
                assert len(p["choices"]) == len(ids) == 3
                assert p["answer"] in ids
            if reward := stage.get("reward"):
                assert stage is chain["stages"][-1]
                assert reward in survival.materials
                rewards.append(reward)
    assert kinds == {"weather", "part", "profession", "origin", "item"}
    assert 3 <= len(rewards) <= 5


def test_no_hidden_facts_in_projection_and_old_road_unmodified():
    char = hero()
    assert secrets.collection(char.narrative) == []
    edge = road(secrets131=True)
    view = expedition.present(char, deepcopy(edge), air=DAY)
    region = expedition.regions[edge["region"]]["id"]
    chain = secrets.by_region[region]
    assert view["secret131"] == {"id": secrets.opening(chain["stages"][0]), "name": chain["stages"][0]["trace"]}
    assert "secretGear131" not in view
    assert "event" not in view
    assert all(stage["title"] not in str(view) for stage in chain["stages"])
    assert view["paths"] == expedition.present(char, road(), air=DAY)["paths"]
    assert "secret131" not in expedition.present(char, road(), air=DAY)
    for reason in ("foe", "encounter", "sideScene123", "roadAsideScene129", "roadWeatherScene130", "stop", "sick", "bleed"):
        assert not secrets.offer(char, {}, road(secrets131=True, **{reason: True}), region, DAY)


def test_all_routes_reachable_in_clear_day_and_context_alternatives():
    char = hero()
    for chain in secrets.chains:
        raw = {}
        edge = road(secrets131=True)
        for stage in chain["stages"]:
            assert secrets.offer(char, raw, edge, chain["region"], DAY)[0] is stage
            raw.setdefault(secrets.STATE, []).append(stage["id"])
        assert secrets.offer(char, raw, edge, chain["region"], DAY) is None

    for chain in secrets.chains:
        for index, stage in enumerate(chain["stages"]):
            raw = {"road_count": 1, secrets.STATE: [s["id"] for s in chain["stages"][:index]]}
            for clue in stage.get("shortcuts", []):
                sample = hero()
                edge = road(secrets131=True, solved=0, visited=[])
                sample.appearance = {"origin": clue.get("origin")}
                if job := clue.get("profession"):
                    sample.skills = {"profession_" + job: {"exp": 999}}
                if code := clue.get("item"):
                    edge["secretGear131"] = [code]
                local_air = air(clue.get("weather", "clear"), clue.get("part", "day"))
                assert secrets.offer(sample, raw, edge, chain["region"], local_air)[1]


@pytest.mark.asyncio
async def test_real_road_flow_wrong_answer_resume_one_reward_and_retreat(monkeypatch):
    region = next(r for r, c in secrets.by_region.items() if "riddle" in c["stages"][-1] and "reward" in c["stages"][-1])
    stages = secrets.by_region[region]["stages"]
    stage = stages[-1]
    n = next(i for i, row in enumerate(expedition.regions) if row["id"] == region)
    edge = road(secrets131=True, region=n, solved=3, bag={})
    raw = {"edge": edge, "revision": 15, "road_flags": ["EXISTING"],
           secrets.STATE: [past["id"] for past in stages[:2]]}
    char = hero(narrative=deepcopy(raw))
    db = AsyncMock()
    monkeypatch.setattr(survival, "inventory", AsyncMock(return_value=[]))
    monkeypatch.setattr(survival, "grant_item_to_character", AsyncMock())

    async def send(action):
        await survival.advance(db, char, action)
        return char.narrative["edge"]

    def projected():
        return survival.present(char, deepcopy(char.narrative["edge"]), air=DAY)

    a = secrets.opening(stage)
    correct = secrets.action_id(stage, stage["riddle"]["answer"])
    wrong = secrets.action_id(stage, next(c["id"] for c in stage["riddle"]["choices"] if c["id"] != stage["riddle"]["answer"]))
    with pytest.raises(HTTPException):
        await send(correct)
    await send(a)
    with pytest.raises(HTTPException):
        await send("weather130:open:fog_cairn")
    await send("retreat")
    assert projected()["secret131"]["id"] == a
    await send(a)
    await send(wrong)
    assert "Не сходится" in projected()["event"]["sign"]
    assert not char.narrative["edge"]["bag"]
    char = hero(narrative=deepcopy(char.narrative))  # restart / new session
    assert projected()["event"]["id"].startswith("EVT_131_")
    done = await send(correct)
    assert done["bag"][stage["reward"]]["qty"] == 1
    assert not survival.grant_item_to_character.await_count  # existing home settlement owns the grant
    final_revision = char.narrative["revision"]
    with pytest.raises(HTTPException):
        await send(correct)
    with pytest.raises(HTTPException):
        await send(a)
    assert char.narrative["revision"] == final_revision
    assert char.narrative["road_flags"] == ["EXISTING"]
    assert projected().get("event") is None
    assert projected().get("secret131") is None
    assert secrets.collection(char.narrative)[-1]["history"] == stage["history"]
    assert (char.hp, char.stamina) == (80, 24)
    assert done["journey094"] == edge["journey094"]

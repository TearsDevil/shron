"""One real itinerary: resolve a roadside story, then weather and a secret."""
from copy import deepcopy
from unittest.mock import AsyncMock

import pytest

from app.domains.world import asides129, expedition, secrets131, survival, weather130
from tests.test_asides129 import player
from tests.test_weather130 import REGION, air, road


@pytest.mark.asyncio
async def test_successive_scenes_clear_only_previous_result(monkeypatch):
    db = AsyncMock()
    char = player({"edge": road(secrets131=True, notice="Последняя реплика предыдущего путника"),
                   "revision": 15, "road_count": 8})
    monkeypatch.setattr(survival, "inventory", AsyncMock(return_value=[]))
    monkeypatch.setattr(weather130, "conditions", air)

    def view():
        return survival.present(char, deepcopy(char.narrative["edge"]))

    async def send(action):
        await survival.advance(db, char, action)
        return view()

    assert view()["notice"] == "Последняя реплика предыдущего путника"
    scene = asides129.by_region[REGION]
    choice = scene["choices"][0]
    aside = await send(view()["aside129"]["id"])
    assert aside["event"]["id"].startswith("EVT_129_") and not aside["notice"]
    # Reconnect with an old save that already contained an active event and a
    # stale result: sanitize the projection without mutating that save.
    saved = deepcopy(char.narrative)
    char.narrative["edge"]["notice"] = "Устаревший текст"
    assert not view()["notice"]
    assert char.narrative["edge"]["notice"] == "Устаревший текст"
    char.narrative = saved
    aftermath = await send(asides129.action_id(scene, choice))
    assert aftermath["notice"] == choice["result"] and not aftermath.get("event")

    weather = await send(aftermath["weatherScene130"]["id"])
    assert weather["event"]["id"].startswith("EVT_130_") and not weather["notice"]
    next_road = await send(weather["event"]["choices"][0]["id"])
    assert next_road["notice"] and not next_road.get("event")
    secret = await send(next_road["secret131"]["id"])
    assert secret["event"]["id"].startswith("EVT_131_") and not secret["notice"]
    final = await send("retreat")
    assert final["notice"] and not final.get("event")
    assert final["bag"] == {"bast": {"qty": 2}}
    assert db.commit.await_count == 6

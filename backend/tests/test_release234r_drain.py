"""Safety containment: stop *new* 234 offers, drain saved content in 0.9.2.

This is the compatible rollback direction, not a binary downgrade to 0.9.1.
"""
import pytest
from copy import deepcopy
from app.core.config import settings
from app.domains.world import adventure164 as adv, content232 as c
from app.models.game import Character
from .test_content232 import (test_client, fresh_hut_per_test, enable, catalog,
    PROFILES, direct_fixture, game_view, ok, command)

@pytest.mark.asyncio
async def test_234_admitted_story_drains_with_admission_disabled(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    # Only a directed starting admission; every actual choice is native.
    story=catalog()[c.key("CUCKOO")]
    hero,h,state=await direct_fixture(client,sessions,story,PROFILES[0])
    state=await ok(client,h,state,"side164:ADV_232_CUCKOO:1:CUCKOO_1_1")
    assert state["edge"]["adventure164"]["stage"]=="2"
    expected=deepcopy(state["edge"]["decisionResult163"])
    monkeypatch.setattr(settings,"enable_road_content232",False)
    restored=await game_view(client,h)
    assert restored["edge"]["adventure164"]["stage"]=="2"
    assert restored["edge"]["decisionResult163"]==expected
    # Any already admitted choice can complete with the original effects.
    while state["edge"].get("adventure164"):
        action=state["edge"]["event"]["choices"][0]["id"]
        state=await ok(client,h,state,action)
    receipt=state["edge"]["decisionResult163"]
    assert receipt["endingId"] and receipt["text"]
    async with sessions() as db:
        char=await db.get(Character,hero)
        row=char.narrative[adv.STATE][story["id"]]
        assert row["endings"]==[receipt["endingId"]] and row["rewarded"] and not row.get("stage")
    assert (await command(client,h,state["revision"],action)).status_code==409
    assert (await game_view(client,h))["edge"]["decisionResult163"]==receipt

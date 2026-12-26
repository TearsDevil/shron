"""QA041/042: context and observational source hints before choosing."""
from copy import deepcopy
from app.domains.world import choices123 as choices, expedition as road, survival
from .test_choices123 import edge_for, player
import pytest
from unittest.mock import AsyncMock

def test_pine_first_visit_is_observation_not_forecast_and_readonly():
    chain=choices.by_id["charcoal_whistle"]
    char=player(raw={})
    edge=edge_for(chain,solved=0,visited=["EVT_045_R1A_BW_01"],encounter="EVT_045_R1A_BW_01")
    original=deepcopy(char.narrative)
    event=survival.present(char,edge)["event"]
    assert event["id"]=="EVT_045_R1A_BW_01"
    assert event["sign"]=="У трещины ощутимо тепло, капли вязко тянутся с коры. Свежие борозды уходят в густой ельник."
    assert "сосна" in event["description"] and "сухая кора" in event["description"]
    assert all(x not in (event["description"]+" "+event["sign"]).lower() for x in ["обжигает кожу","засаду","ранение","неизбежен"])
    assert [c["id"] for c in event["choices"]]==["c1","c2","c3"]
    assert all("probability" not in c and "risk" not in c and "outcomes" not in c for c in event["choices"])
    assert char.narrative==original and not char.biography_log

@pytest.mark.asyncio
async def test_whistle_context_previous_choice_stays_fact_not_future(monkeypatch):
    chain=choices.by_id["charcoal_whistle"]
    raw={};char=player(raw)
    monkeypatch.setattr(road.core,"inventory",AsyncMock(return_value=[]))
    edge=edge_for(chain)
    await road.advance(None,char,raw,edge,choices.OPEN)
    first=survival.present(char,edge)["event"]
    assert "угольной ямы Чернолесья" in first["description"]
    assert "Ярком зовут" in first["description"] and "Сестру жду" in first["description"]
    assert "свистни трижды" in first["description"].lower()
    assert "засад" not in first["description"].lower() and first.get("sign") is None
    assert {c["id"] for c in first["choices"]}=={"side123:charcoal_whistle:0:whistle","side123:charcoal_whistle:0:silence"}
    before=char.stamina
    await road.advance(None,char,raw,edge,"side123:charcoal_whistle:0:silence")
    assert char.stamina==before-3 and raw[choices.STATE]["charcoal_whistle"]["stage"]==1
    assert len(char.biography_log)==1
    # Another real road state, not impossible teleported continuation.
    later=edge_for(chain)
    await road.advance(None,char,raw,later,choices.OPEN)
    second=survival.present(char,later)["event"]
    assert "На новой вылазке" in second["description"]
    assert "Один проход ещё свободен" in second["sign"]
    assert any(c["id"].endswith(":take_free_path") for c in second["choices"])
    assert not any(c["id"].endswith(":side_trail") for c in second["choices"])

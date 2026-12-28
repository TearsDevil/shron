"""Directed native pricing regression for committed curse states."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app.domains.world import expedition, survival
from app.models.game import ItemCategory
from .test_curse202 import hero


@pytest.mark.parametrize("sick,fever,temporary", [(False,0,0),(True,.25,1)])
def test_quote_is_exact_and_zero_preserved(sick,fever,temporary):
    edge={"sick":sick,"fever":fever,"curse":temporary}
    clear=hero()
    thirsty=hero("ash_thirst")
    assert expedition.step_cost(edge,thirsty)==expedition.step_cost(edge,clear)+1
    assert survival.explore_cost(thirsty)==4
    option={"action_cost":{"stamina":4}}
    assert survival.cost(edge,option,thirsty)==survival.cost(edge,option,clear)+1
    assert survival.cost({"sick":False},{"action_cost":{"stamina":0}},thirsty)==0
    assert survival.cost(edge,option,clear)==survival.cost(edge,option)


@pytest.mark.asyncio
async def test_long_road_curse_rejects_before_wear_or_scene():
    ch=hero("ash_thirst"); ch.stamina=2
    raw=deepcopy(ch.narrative)
    boots=SimpleNamespace(template_code="bast_lapti",category=ItemCategory.ARMOR,
        equipped_slot="BOOTS",quantity=1,durability=20,max_durability=20,genetics={})
    edge=dict(area="overgrown_edge",region=0,mode=0,limit=3,solved=0,camps=0,wounds=0,
        bleed=False,curse=0,sick=False,phase="day",visited=[],bag={},stock={},notice="",
        routes=[0],gear=[],supplies=[])
    assert expedition.present(ch,edge)["step"]==3
    with pytest.raises(HTTPException) as exc:
        await expedition.advance(None,ch,raw,edge,"path:0",items=[boots])
    assert exc.value.status_code==409
    assert ch.stamina==2 and boots.durability==20 and edge["visited"]==[] and edge["bag"]=={}

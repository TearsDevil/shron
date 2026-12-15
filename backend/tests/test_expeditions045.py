from app.domains.world import expedition as x
from app.domains.world import survival
import pytest
from fastapi import HTTPException
from types import SimpleNamespace


def test_links_and_choices():
    assert len(x.events)==80 and len(x.kit)==25
    for r in x.regions:
        assert sum(e["region_id"]==r["id"] for e in x.events.values())==10
    for event in x.events.values():
        for c in event["choices"]:
            assert set(x.price(c)) <= survival.materials.keys()
            assert abs(sum(o["probability"] for o in c["outcomes"])-1)<1e-6
            for o in c["outcomes"]:
                assert all(x.cfg["loot"][k] in survival.materials for k in o.get("loot_gain",[]))
                assert not o.get("injury") or o["injury"] in x.cfg["wounds"]


@pytest.mark.parametrize("phase",["day","night"])
def test_starter_routes(phase):
    raw={}
    edge=dict(phase=phase,visited=[])
    x.start(raw,edge,"road:0:0",[])
    assert len(list(x.pool(raw,edge,0)))>=3
    assert x.destinations(raw,edge)==[0]
    for n in (1,2,3,4,5,6,7):
        with pytest.raises(HTTPException):
            x.start(raw,edge,f"road:{n}:0",[])
    raw["road_count"]=8
    assert x.lock(raw,x.regions[6])
    assert not x.prepared([],4)
    edge["solved"]=edge["limit"]
    assert not x.destinations(raw,edge)


def test_delayed_once():
    raw={"road_flags":["FLAG_045_SAVED_MIRE_TRAVELER"]}
    edge={"solved":3,"limit":3,"bag":{}}
    char=SimpleNamespace(stamina=50)
    for _ in range(5):
        x.settle(char,raw,edge,False)
    assert raw["road_count"]==5 and edge["bag"]["bog_amber"]["qty"]==1
    x.settle(char,raw,edge,True)
    assert raw["road_count"]==5

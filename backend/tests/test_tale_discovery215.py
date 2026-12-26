from copy import deepcopy
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app.core.config import settings
from app.domains.world import asides129, tale_discovery215 as d

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for name in ("enable_fate201","enable_fate201_new_tales","enable_fate209","enable_fate212","enable_fate215_discovery"):
        monkeypatch.setattr(settings,name,True)

CHAR=SimpleNamespace(hp=100)
WOOD="REG_045_BLACKWOODS"
MIRE="REG_045_ROTTEN_MIRE"
GRAVE="REG_045_ABANDONED_GRAVEYARD"
def edge(**kw):return dict(asides129=True,solved=1,**kw)

def test_unknown_neutral_and_old_history():
    assert d.selected_story({},{"run":None,"archives":{}}) is None
    with pytest.raises(HTTPException) as e:d.selected_story({},{"run":None},d.FERRY)
    assert e.value.status_code==404
    raw={"fate201Presence":{"story":d.FERRY,"saved":{d.MAP:True}}}
    assert d.known_ids(raw)==[d.FERRY,d.MAP]
    state={"run":{"id":"legacy","stage":"S01"},"_taleArchive209":{d.FUNERAL:{"stage":None}}}
    assert d.known_ids(raw,state)==list(d.ORDER)
    assert d.selected_story(raw,{"run":{"story":d.MAP}})==d.MAP
    assert d.known_ids({"fate201Presence":{"saved":[d.WOLF]}})==[d.WOLF]

def test_one_aside_round_and_refusal_then_rotation():
    raw={"journeys":0};road=edge()
    scene=asides129.offer(raw,road,WOOD,CHAR)
    assert scene["story"]==d.WOLF
    for _ in range(4):assert asides129.offer(raw,road,WOOD,CHAR)==scene
    asides129.opened(raw,scene)
    assert d.known_ids(raw)==[]
    road.update(roadAsideScene129=scene["id"],asideUsed129=True)
    view=asides129.present(asides129.current(raw,road,WOOD),raw,road)
    assert d.WOLF not in str(view) and "Люди в волчьих шкурах" not in str(view)
    assert all(c["stamina_cost"]==0 for c in view["choices"])
    asides129.choose(raw,road,scene,d.action_id(scene,scene["choices"][1]),CHAR)
    assert d.known_ids(raw)==[] and road["asideUsed129"]
    assert d.offer(raw,road,WOOD,CHAR) is None
    raw["journeys"]=1
    assert d.offer(raw,edge(),WOOD,CHAR)["story"]==d.MAP

def test_hear_only_persistent_discovery_all_four_no_reward():
    raw={"journeys":0}
    for region,expected in [(WOOD,d.WOLF),(WOOD,d.MAP),(MIRE,d.FERRY),(GRAVE,d.FUNERAL)]:
        road=edge(bag={"bast":{"qty":2}},stock={"wood":1})
        original_bag=deepcopy(road["bag"])
        s=d.offer(raw,road,region,CHAR)
        assert s and s["story"]==expected
        road.update(roadAsideScene129=s["id"],asideUsed129=True)
        assert d.current(raw,road,region)==s
        asides129.choose(raw,road,s,d.action_id(s,s["choices"][0]),CHAR)
        assert road["bag"]==original_bag and road["solved"]==1 and CHAR.hp==100
        assert expected in d.known_ids(raw)
        before=deepcopy(raw)
        with pytest.raises(HTTPException):asides129.choose(raw,road,s,d.action_id(s,s["choices"][0]),CHAR)
        assert raw==before
        raw["journeys"]+=1
    assert d.known_ids(raw)==list(d.ORDER)
    assert raw[d.KEY]=={"version":1,"known":list(d.ORDER)}
    assert d.selected_story(raw,{})==d.WOLF
    for r in (WOOD,MIRE,GRAVE):assert d.offer(raw,edge(),r,CHAR) is None

def test_no_active_danger_or_unmatched_offer():
    for k in ("foe","encounter","scene047","scene122","stop","sideScene123","roadWeatherScene130","roadSecretScene131","mireScene146","adventure164"):
        assert d.offer({},edge(**{k:True}),WOOD,CHAR) is None
    assert d.offer({},{"asides129":True,"solved":0},WOOD,CHAR) is None
    assert d.offer({},edge(),"REG_045_ROOT_RIFT",CHAR) is None
    scene=d.offer({},edge(),WOOD,CHAR)
    assert d.current({},edge(roadAsideScene129=scene["id"]),MIRE) is None

def test_flags_off_and_dead_no_living_portrait(monkeypatch):
    monkeypatch.setattr(settings,"enable_fate215_discovery",False)
    assert d.offer({},edge(),WOOD,CHAR) is None
    assert d.selected_story({}, {},d.MAP)==d.MAP
    monkeypatch.setattr(settings,"enable_fate215_discovery",True)
    monkeypatch.setattr(settings,"enable_fate201_new_tales",False)
    assert d.offer({},edge(),WOOD,CHAR) is None
    monkeypatch.setattr(settings,"enable_fate201_new_tales",True)
    monkeypatch.setattr(settings,"enable_fate212",False)
    assert d.offer({"journeys":1},edge(),WOOD,CHAR)["story"]==d.WOLF
    assert d.offer({},edge(),GRAVE,CHAR) is None
    monkeypatch.setattr(settings,"enable_fate212",True)
    alive=d.offer({},edge(),GRAVE,CHAR)
    assert d.present(alive,{})["portrait"]=="felix214/portrait.webp"
    dead={"felix212":{"dead":True},"journeys":1}
    assert d.offer(dead,edge(),WOOD,CHAR)["story"]==d.WOLF
    memorial=d.offer(dead,edge(),GRAVE,CHAR)
    assert memorial==d.MEMORIAL and "portrait" not in d.present(memorial,dead)
    assert d.current(dead,edge(roadAsideScene129=alive["id"]),GRAVE) is None

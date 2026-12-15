from copy import deepcopy
import json
import pytest
from fastapi import HTTPException
from app.domains.world import expedition as x, saga


def test_all_branches_and_repeat_guard():
    assert len(saga.scenes)==75 and len(saga.chains)==12 and len(saga.endings)==39
    reached=set()
    for chain in saga.chains.values():
        states=[{}]
        for step in chain["stages"]:
            if step["event_ref"]=="EVT_045_RM_01":
                states=[{"road_flags":["FLAG_045_SAVED_MIRE_TRAVELER"],"rescue_turn":0}]
                continue
            event=saga.scenes[step["event_ref"]]
            assert event["region_id"]==step["region_id"]
            spawn=event["spawn_conditions"]
            phase=next(p for p in spawn["time_of_day"] if p in ("day","night"))
            nxt={}
            for state in states:
                state["road_turn"]=max(state.get("road_turn",0),spawn.get("min_completed_expeditions",0),
                                       saga.cursor(state,chain)[1]+step["min_expedition_offset"])
                assert saga.ready(state,event,event["region_id"],phase),event["id"]
                assert not saga.ready(state,event,"unknown",phase)
                options=list(saga.choices(state,event))
                assert options,event["id"]
                for c in options:
                    assert x.price(c).keys()<=x.core.materials.keys()
                    assert abs(sum(o["probability"] for o in c["outcomes"])-1)<1e-6
                    for outcome in c["outcomes"]:
                        if outcome["probability"]<=0: continue
                        raw=deepcopy(state)
                        assert all(x.cfg["loot"][k] in x.core.materials for k in outcome.get("loot_gain",[]))
                        saga.apply(raw,event,c,outcome)
                        saved=json.dumps(raw,sort_keys=True)
                        with pytest.raises(HTTPException):
                            saga.apply(raw,event,c,outcome)
                        assert json.dumps(raw,sort_keys=True)==saved
                        if outcome.get("ending_id"):
                            reached.add(outcome["ending_id"])
                            assert saga.current(raw,chain) is None
                            assert raw["fate"]["complete"][chain["id"]]==outcome["ending_id"]
                        key=(tuple(raw["road_flags"]),tuple(raw["fate"]["items"]))
                        nxt[key]=json.loads(saved)
            states=list(nxt.values())
    assert reached==saga.endings.keys()


def test_modifiers_are_bounded_and_expire():
    raw={"road_turn":4,"fate":{"effects":{str(n):{"kind":"ambush","scope":"all_regions",
           "amount":.06,"until":5} for n in range(20)}}}
    assert saga.bonus(raw,"wood","ambush")==.06
    raw["road_turn"]=5
    assert saga.bonus(raw,"wood","ambush")==0
    assert not list(saga.offer({},None,"day"))
    assert not list(saga.offer({"road_turn":50,"road_flags":["FLAG_045_LEFT_TRAVELER"]},"REG_045_BLACKWOODS","day")) or all(
        e["id"]!="EVT_045_R1A_CHN01_S2" for e in saga.offer({"road_turn":50,"road_flags":["FLAG_045_LEFT_TRAVELER"]},"REG_045_BLACKWOODS","day"))


def test_pending_scene_old_reader_and_resume():
    key="EVT_045_R1B_CHN03_S1"
    edge={"encounter":key,"visited":[key],"foe":9}
    x.store_scene(edge)
    assert not edge.get("encounter") and edge["foe"]==9
    resumed=json.loads(json.dumps(edge))
    x.restore_scene(resumed)
    assert resumed["encounter"]==key and resumed["foe"]==9
    edge["visited"].append("other")
    x.restore_scene(edge)
    assert not edge.get("encounter")

import copy
from app.domains.combat import duo157 as d


def pair(hp=76, attack=17, armor=7):
    return [dict(id=str(i),name=str(i),hp=hp,maxHp=76,stamina=56,maxStamina=56,
                 attack=attack,armor=armor,attackCost=7,aidCharges=1,aidPower=16)
            for i in range(2)]


def new(seed=2, **kwargs):
    return d.initial(d.BOSS,pair(**kwargs),seed=seed,balance159=True)


def test_persisted_version_and_old_session():
    old=d.initial(d.BOSS,pair(),seed=2)
    old["intent"]="heavy"
    new_state=new()
    new_state["intent"]="heavy"
    assert "balance159" not in old
    assert "balance159" not in d.initial("bog_wraith",pair(),balance159=True)
    old_next=d.turn(old,["attack","attack"])
    actual=d.turn(new_state,["attack","attack"])
    assert old_next["enemyHp"]<138 and actual["enemyHp"]==138
    assert actual["balance159"]==1 and new_state["round"]==1
    assert all(h["hp"]<76 and h["stamina"]==49 for h in actual["heroes"])
    assert len([e for e in actual["events"] if e["type"]=="stagger"])==2


def test_preannounced_cover_and_distraction_protect_attacker():
    state=new()
    state["intent"]="heavy"
    for tactic in ("cover","distract"):
        actual=d.turn(state,[tactic,"attack"])
        assert actual["heroes"][1]["hp"]==76
        assert actual["heroes"][0]["hp"]<76
        assert actual["enemyHp"]<138
        assert not any(e["type"]=="stagger" for e in actual["events"])
    assert "Замах" in d.tactical_hint(state,0)


def test_second_phase_guard_and_cost():
    state=new()
    state.update(enemyHp=92,phase=2,intent="brace")
    both=d.turn(state,["attack","attack"])
    tactics=d.turn(state,["distract","attack"])
    assert tactics["enemyHp"] < both["enemyHp"]
    assert d.action_cost(state,0,"attack")==7
    state["heroes"][0]["stamina"]=6
    assert "attack" not in d.available(state,0)
    assert "defend" in d.available(state,0)

def test_retreat_and_old_serialized_state():
    original=new(hp=2)
    original["intent"]="heavy"
    outcome=d.turn(original,["retreat","retreat"])
    assert outcome["status"]=="retreated"
    assert not any(h["defeated"] or h["down"] for h in outcome["heroes"])
    assert [h["hp"] for h in outcome["heroes"]]==[2,2]
    restored=copy.deepcopy(original)
    assert d.turn(restored,["attack","attack"])==d.turn(original,["attack","attack"])

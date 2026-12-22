import pytest
from app.domains.combat import duo157 as d


def pair(hp=76, attack=14, armor=4):
    return [dict(id=str(i), name=str(i), hp=hp, maxHp=76, stamina=56,
                 maxStamina=56, attack=attack, armor=armor, aidCharges=1, aidPower=16)
            for i in range(2)]


def test_native_foes():
    assert d.initial(d.BOSS, pair(), seed=2)["enemyHp"] == 138
    assert d.initial("bog_wraith", pair())["enemyHp"] == 85


def test_inputs_unchanged_and_retreat_safe():
    heroes = pair()
    state = d.initial(d.BOSS, heroes, seed=2)
    result = d.turn(state, ["retreat", "retreat"])
    assert result["status"] == "retreated"
    assert state["round"] == 1 and "down" not in heroes[0]
    assert all(not h["defeated"] for h in result["heroes"])


def test_missing_action_not_implicitly_resolved():
    with pytest.raises(ValueError):
        d.turn(d.initial(d.BOSS, pair()), ["attack", None])


def test_cover_redirects():
    s = d.initial("bog_wraith", pair())
    s["intent"] = "strike"
    assert d.turn(s, ["attack", "cover"])["heroes"][0]["hp"] == 76


def test_distract_has_real_tradeoff():
    s = d.initial("bog_wraith", pair())
    s["intent"] = "strike"
    r = d.turn(s, ["distract", "attack"])
    assert r["heroes"][0]["hp"] < r["heroes"][1]["hp"]
    assert s["enemyHp"] - r["enemyHp"] > 14


def test_rescue_once_per_recipient():
    s = d.initial("bog_wraith", pair())
    s["heroes"][0].update(hp=0, down=True, downRound=0)
    r = d.turn(s, [None, "aid"])
    assert r["heroes"][0]["hp"] == 16 and r["heroes"][0]["rescued"]
    assert r["heroes"][1]["aidUsed"] == 1
    r["heroes"][0].update(hp=0, down=True, downRound=1)
    r["heroes"][1]["aidCharges"] = 2
    assert "aid" not in d.available(r, 1)


def test_phases_cannot_be_skipped():
    s = d.initial(d.BOSS, pair(attack=200), seed=1)
    for hp, phase in [(92, 2), (44, 3), (0, 3)]:
        s = d.turn(s, ["attack", "attack"])
        assert (s["enemyHp"], s["phase"]) == (hp, phase)
    assert s["status"] == "victory"


def test_down_hero_has_grace_then_other_continues():
    s = d.initial("bog_wraith", pair())
    s["intent"] = "heavy"
    s["heroes"][0]["hp"] = 1
    r = d.turn(s, ["attack", "defend"])
    assert r["heroes"][0]["down"] and not r["heroes"][0]["defeated"]
    r = d.turn(r, [None, "defend"])
    assert r["status"] == "active" and r["heroes"][0]["defeated"]

import json

import pytest

from app.core.config import settings
from app.domains.world import hunt_trophies088, sparks153 as sparks

HOUR = 3600
NOW = 1_798_000_000


def defeat(raw=None, *, ident="combat:1", encounter="normal", roll=0, now=NOW, **kwargs):
    return sparks.resolve_defeat(raw, outcome_id=ident, encounter=encounter, roll=roll, now=now, **kwargs)


def lose(count):
    raw = {"unrelated": {"preserved": True}}
    for i in range(count):
        raw, result = defeat(raw, ident=f"boss:{i}", encounter="boss", roll=99)
        assert result["severity"] == "death" and result["lost_spark"]
    return raw


def test_legacy_read_and_terminal_protections_do_not_mutate():
    legacy = {"unrelated": True}
    assert sparks.KEY not in legacy and sparks.public(legacy, now=NOW)["sparks"] == 5
    for extra in ({"tutorial": True}, {"encounter": "retreat"}):
        raw, result = defeat(legacy, deep_wound=True, **extra)
        assert raw == legacy and result["reason"] == "protected" and not result["lost_spark"]
    assert sparks.KEY not in legacy


@pytest.mark.parametrize(("encounter", "boundary"), [("normal", 25), ("elite", 60), ("boss", 100), ("story", 35)])
def test_risk_bands(encounter, boundary):
    _, death = defeat(encounter=encounter, roll=boundary - 1)
    assert death["severity"] == "death" and death["state"]["sparks"] == 4
    if boundary < 100:
        _, safe = defeat(encounter=encounter, roll=boundary)
        assert safe["severity"] == "heavy_wound" and safe["state"]["sparks"] == 5


def test_heavy_wound_is_persisted_expires_and_cannot_double_charge():
    hurt, result = defeat(roll=25)
    assert result["state"]["heavyWoundUntil"] == NOW + 24 * HOUR
    unchanged, duplicate = defeat(hurt, roll=0)
    assert unchanged == hurt and duplicate["reason"] == "duplicate" and not duplicate["lost_spark"]
    saved, dead = defeat(hurt, ident="combat:2", roll=99, now=NOW + HOUR)
    assert dead["severity"] == "death" and dead["state"]["heavyWoundUntil"] is None
    again, duplicate = defeat(saved, ident="combat:2")
    assert again == saved and duplicate["state"]["sparks"] == 4 and not duplicate["lost_spark"]
    _, healed = defeat(hurt, ident="combat:2", roll=99, now=NOW + 24 * HOUR)
    assert healed["severity"] == "wound" and healed["state"]["sparks"] == 5
    assert defeat(roll=99, deep_wound=True)[1]["lost_spark"]


def test_natural_regeneration_is_time_based_and_stops_at_three():
    saved = lose(4)
    assert sparks.public(saved, now=NOW + 47 * HOUR)["sparks"] == 1
    assert sparks.public(saved, now=NOW + 48 * HOUR)["sparks"] == 2
    assert sparks.public(saved, now=NOW + 48 * HOUR)["sparks"] == 2
    assert sparks.public(saved, now=NOW + 96 * HOUR)["regenAt"] is None
    assert sparks.public(saved, now=NOW + 900 * HOUR)["sparks"] == 3
    assert saved[sparks.KEY]["sparks"] == 1
    assert saved["unrelated"] == {"preserved": True}


def test_spirit_wait_and_actions_are_bounded_and_resurrection_is_idempotent():
    saved = lose(5)
    assert sparks.public(saved, now=NOW)["returnAt"] == NOW + 24 * HOUR
    unchanged, spirit_defeat = defeat(saved, ident="combat:21", encounter="boss")
    assert unchanged == saved and spirit_defeat["reason"] == "spirit"
    assert sparks.public(saved, now=NOW + 4 * 48 * HOUR)["sparks"] == 0
    assert sparks.resurrect(saved, now=NOW + 24 * HOUR)[1]["state"]["sparks"] == 1
    for index, action in enumerate(("hearth", "gather", "help", "prepare"), 1):
        saved, result = sparks.spirit_action(saved, action=action, now=NOW)
        assert result["applied"] and result["state"]["returnAt"] == NOW + (24 - index * 3) * HOUR
        again, repeat = sparks.spirit_action(saved, action=action, now=NOW)
        assert again == saved and repeat["reason"] == "duplicate"
    assert sparks.resurrect(saved, now=NOW + 12 * HOUR - 1)[1]["reason"] == "too_early"
    revived, result = sparks.resurrect(saved, now=NOW + 12 * HOUR)
    assert result["applied"] and result["state"]["regenAt"] == NOW + 60 * HOUR
    assert result["state"]["sparks"] == 1 and not result["state"]["spirit"]
    again, repeat = sparks.resurrect(revived, now=NOW + 12 * HOUR)
    assert again == revived and not repeat["applied"]
    assert sparks.public(revived, now=NOW - 30)["now"] == NOW + 12 * HOUR


def test_rituals_are_exact_next_spark_and_cost_existing_items():
    materials = json.loads((settings.game_data_dir / "materials_genes.json").read_text())["materials"]
    ids = set(materials) | {t.code for t in hunt_trophies088.TROPHIES.values()}
    for target in (4, 5):
        assert sparks.ritual_cost(target)
        assert sparks.ritual_cost(target).keys() <= ids
    saved = lose(2)
    assert not sparks.ritual(saved, now=NOW, target=5)[1]["applied"]
    four, result = sparks.ritual(saved, now=NOW, target=4)
    assert result["cost"] == sparks.ritual_cost(4) and result["state"]["sparks"] == 4
    assert not sparks.ritual(four, now=NOW, target=4)[1]["applied"]
    five, result = sparks.ritual(four, now=NOW, target=5)
    assert result["cost"] == sparks.ritual_cost(5) and result["state"]["sparks"] == 5
    assert not sparks.ritual(five, now=NOW, target=5)[1]["applied"]


def test_loot_loss_bounds_are_deterministic():
    assert sparks.wear_percent() == 8
    assert sparks.loot_fraction(0) == 0.20
    assert sparks.loot_fraction(99) == 0.40
    assert sorted(sparks.loot_fraction(i) for i in range(100)) == [sparks.loot_fraction(i) for i in range(100)]
    with pytest.raises(ValueError):
        sparks.loot_fraction(100)

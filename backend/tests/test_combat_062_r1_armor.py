from copy import deepcopy

import pytest

from app.domains.combat import gear_062 as gear, sandbox_061 as battle
from .test_combat_062 import profile_item


@pytest.mark.parametrize("percent, expected", [(0, 0), (1, 2), (39, 2), (64, 2), (65, 4), (100, 4)])
def test_per_piece_cutoff(percent, expected):
    stats = gear.build_loadout([])
    stats["armor"] = [{"condition":100, "protection":4, "code":"hide_coat", "slot":"BODY"}]
    condition = {"weapon":None, "armor":percent, "armorPieces":{"BODY":percent}}
    armor = gear.show(stats, condition)["armor"][0]
    assert (armor["initialCondition"], armor["condition"], armor["contribution"]) == (100, percent, expected)
    assert gear.effective(stats, condition)[1] == expected


def test_broken_armor_never_weakens_other_pieces_and_legacy_wear_becomes_per_slot():
    stats = gear.build_loadout([profile_item("hide_coat", "ARMOR", "BODY"),
                                profile_item("bark_buckler", "ARMOR", "OFF_HAND", durability=20)])
    # Persisted 062 state has no per-slot map and old gear rows lacked slot names.
    for piece in stats["armor"]:
        piece.pop("slot")
    legacy_condition = {"weapon":None, "armor":0}
    goals = gear.armor_pieces(stats, legacy_condition)
    assert [(p["initialCondition"],p["condition"],p["contribution"]) for p in goals] == [(100,60,1),(40,0,0)]
    state = battle.advance(battle.initial(), "start", stats)
    state["condition"] = legacy_condition
    original = deepcopy(state)
    nxt = battle.advance(state,"guard")
    assert state == original  # no permanent inventory wear and no mutation of prior view
    assert nxt["condition"]["armorPieces"] == {"hide_coat:0":53,"bark_buckler:1":0}
    assert gear.effective(stats,nxt["condition"])[1] == 1
    healthy = {"weapon":None,"armor":0,"armorPieces":{"hide_coat:0":100,"bark_buckler:1":0}}
    assert gear.effective(stats, healthy)[1] == 2

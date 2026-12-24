import copy
import json
import pytest
from app.domains.combat.visual186 import combat_kit186
from app.models.game import CharacterGender
from tests.test_visual182 import hero, item, kit_rows, data_files

@pytest.mark.parametrize("preset", [
    "preset_m_wanderer_0", "preset_m_hunter_0", "preset_m_guardsman_0", "preset_m_fisherman_0",
    "preset_f_scout_0", "preset_f_fisher_0", "preset_f_herbalist_0", "preset_f_craftsman_0", "preset_f_leatherworker_0",
])
def test_exact_native_gear_and_no_mutation(preset):
    c=hero(preset, CharacterGender.FEMALE if preset.startswith("preset_f_") else CharacterGender.MALE)
    rows=kit_rows(); before=copy.deepcopy(rows)
    kit=combat_kit186(c,rows,rows[0].id,10)
    assert kit["weapon"]=={"code":"iron_cleaver","condition":25}
    assert kit["shield"]["code"]=="bark_buckler"
    assert {a["code"] for a in kit["armor"]}=={"hide_coat","marsh_boots"}
    assert len(kit["visualAccessories"])==5
    assert "must-not-leak" not in json.dumps(kit)
    assert rows==before

def test_unknown_broken_and_replaced_tracked_weapon():
    rows=kit_rows()
    c=hero()
    assert combat_kit186(c,rows,"old-id",20) is None
    assert combat_kit186(c,rows,None,20) is None
    assert combat_kit186(c,rows,rows[0].id,None) is None
    assert combat_kit186(c,rows,rows[0].id,float("nan")) is None
    rows[0].durability=0
    assert combat_kit186(c,rows,rows[0].id,0)["weapon"]["condition"]==0
    rows[0].template_code="unknown_weapon"
    rows[0].durability=20
    assert combat_kit186(c,rows,rows[0].id,20)["weapon"]["code"]=="unknown_weapon"
    rows.append(item("hunter_spear","MAIN_HAND","WEAPON"))
    assert combat_kit186(c,rows,rows[0].id,20) is None

def test_empty_current_inventory_and_wrong_gender():
    assert combat_kit186(hero(),[],None,None)=={"weapon":None,"shield":None,"armor":[],"visualAccessories":[]}
    assert combat_kit186(hero("preset_f_scout_0"),[],None,None) is None
    tool=item("iron_pick_axe","MAIN_HAND","TOOL")
    assert "wardrobeProps" not in combat_kit186(hero(),[tool],None,None)

def test_mire_percentage_and_broken_weapon_projection():
    rows=kit_rows()
    c=hero()
    # Mire condition is already a percentage, unlike native Ridge durability.
    assert combat_kit186(c, rows, rows[0].id, 10, percent=True)["weapon"]["condition"]==10
    assert combat_kit186(c, rows, rows[0].id, 99, percent=True)["weapon"]["condition"]==50
    assert combat_kit186(c, rows, rows[0].id, 0, percent=True)["weapon"]["condition"]==0

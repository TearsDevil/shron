from pathlib import Path
from types import SimpleNamespace

import pytest

from app.domains.combat.appearance_120 import combat_appearance
from app.models.game import CharacterGender


@pytest.fixture(autouse=True)
def catalogue(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "game_data_dir", Path(__file__).resolve().parents[2] / "game_data")


@pytest.mark.parametrize("preset", ["preset_f_scout_0", "preset_f_herbalist_0",
                                  "preset_f_craftsman_0", "preset_f_fisher_0"])
def test_projects_exact_saved_look(preset):
    save = {"preset": preset, "origin": "independent", "customized": True, "private": "unused"}
    char = SimpleNamespace(gender=CharacterGender.FEMALE, appearance=save)
    assert combat_appearance(char) == {"model": "female", "preset": preset}
    assert char.appearance == save


@pytest.mark.parametrize("save", [None, {}, [], {"preset": ["preset_f_scout_0"]},
                                 {"preset": "preset_m_wanderer_0"}, {"preset": "prototype"}])
def test_old_or_mismatched_saves_do_not_get_an_invented_look(save):
    char = SimpleNamespace(gender=CharacterGender.FEMALE, appearance=save)
    assert combat_appearance(char) == {"model": "female"}


def test_male_look_still_uses_canonical_id():
    char = SimpleNamespace(gender=CharacterGender.MALE, appearance={"preset": "preset_m_wanderer_0"})
    assert combat_appearance(char) == {"model": "male", "preset": "preset_m_wanderer_0"}


def test_legacy_projection_without_an_appearance_field():
    char = SimpleNamespace(gender=CharacterGender.FEMALE)
    assert combat_appearance(char) == {"model": "female"}

@pytest.mark.parametrize("preset", ["preset_f_fisher_0", "preset_f_herbalist_0"])
def test_fisher_late_render_kit_only_read_only(monkeypatch,preset):
    from app.domains.combat.appearance_120 import ridge_render_kit
    from app.domains.combat import gear_062
    hero = SimpleNamespace(gender=CharacterGender.FEMALE, appearance={"preset": preset})
    monkeypatch.setattr(gear_062, "build_loadout", lambda items: {"armor": []})
    state = {"weaponCondition": 0}
    def tracked_weapon(items, item_id):
        return None
    assert ridge_render_kit(hero, [], state, tracked_weapon, bell_model=True) is None
    assert ridge_render_kit(hero, [], state, tracked_weapon, bell_model=True, visual_accessories=True) == {
        "armor": [], "weapon": None, "shield": None, "visualAccessories": []
    }
    assert state == {"weaponCondition": 0}
    assert hero.appearance == {"preset": preset}


@pytest.mark.parametrize(("code", "slot", "category", "name"), [
    ("smith_hammer", "BELT", "TOOL", "Молот мастера"),
    ("amber_ward_talisman", "NECK", "ARMOR", "Янтарный оберег межи"),
    ("forest_snare", "TRAP", "TOOL", "Лесной силок"),
])
def test_181_exact_visual_only_projection(code, slot, category, name):
    from copy import deepcopy
    from app.domains.combat.appearance_120 import visual_accessories179d
    from app.models.game import ItemCategory
    item = SimpleNamespace(template_code=code, equipped_slot=slot, category=ItemCategory(category),
                           quantity=1, durability=80, max_durability=100, genetics={"custom_name": name})
    original = deepcopy(item)
    assert visual_accessories179d([item]) == [{"code": code, "slot": slot, "name": name, "condition": 80}]
    assert item == original
    for key, value in [("equipped_slot", None), ("equipped_slot", "MAIN_HAND"),
                       ("category", ItemCategory.ARMOR if category=="TOOL" else ItemCategory.TOOL),
                       ("quantity", 2), ("durability", 0), ("max_durability", 0),
                       ("genetics", {"equipment160": "variant"}), ("genetics", {"custom_name": "variant"})]:
        wrong = deepcopy(item)
        setattr(wrong, key, value)
        assert visual_accessories179d([wrong]) == []
    competing = deepcopy(item)
    competing.template_code = "unknown"
    competing.durability = 0
    assert visual_accessories179d([item, competing]) == []
    competing.quantity = 0
    assert visual_accessories179d([item, competing]) == visual_accessories179d([item])
    assert item == original


def test_181_belt_hammer_and_whetstone_never_coexist():
    from app.domains.combat.appearance_120 import visual_accessories179d
    from app.models.game import ItemCategory
    hammer = SimpleNamespace(template_code="smith_hammer", equipped_slot="BELT", category=ItemCategory.TOOL,
                            quantity=1, durability=100, max_durability=100, genetics={})
    stone = SimpleNamespace(template_code="whetstone_strap", equipped_slot="BELT", category=ItemCategory.ARMOR,
                            quantity=1, durability=100, max_durability=100, genetics={})
    assert visual_accessories179d([hammer, stone]) == []
    assert visual_accessories179d([hammer])[0]["code"] == "smith_hammer"
    assert visual_accessories179d([stone])[0]["code"] == "whetstone_strap"

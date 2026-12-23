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

def test_fisher_late_render_kit_only_read_only(monkeypatch):
    from app.domains.combat.appearance_120 import ridge_render_kit
    from app.domains.combat import gear_062
    hero = SimpleNamespace(gender=CharacterGender.FEMALE, appearance={"preset": "preset_f_fisher_0"})
    monkeypatch.setattr(gear_062, "build_loadout", lambda items: {"armor": []})
    state = {"weaponCondition": 0}
    def tracked_weapon(items, item_id):
        return None
    assert ridge_render_kit(hero, [], state, tracked_weapon, bell_model=True) is None
    assert ridge_render_kit(hero, [], state, tracked_weapon, bell_model=True, visual_accessories=True) == {
        "armor": [], "weapon": None, "shield": None, "visualAccessories": []
    }
    assert state == {"weaponCondition": 0}
    assert hero.appearance == {"preset": "preset_f_fisher_0"}

"""World visuals are a strict read-only projection of the actual worn kit."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.domains.world.visual182 import world_kit182
from app.models.game import CharacterGender, ItemCategory


@pytest.fixture(autouse=True)
def data_files(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "game_data_dir", Path(__file__).resolve().parents[2] / "game_data")


def hero(preset="preset_m_wanderer_0", gender=CharacterGender.MALE):
    return SimpleNamespace(appearance={"preset": preset}, gender=gender)


def item(code, slot, category, *, name=None, durability=20, maximum=40, quantity=1, variant=None):
    return SimpleNamespace(id="must-not-leak", template_code=code, equipped_slot=slot,
                           category=ItemCategory(category), quantity=quantity, durability=durability,
                           max_durability=maximum, genetics={
                               **({"custom_name": name} if name else {}),
                               **({"equipment160": variant} if variant else {}),
                           })


def kit_rows():
    return [
        item("iron_cleaver", "MAIN_HAND", "WEAPON", name="Меч", variant="160_watch_cleaver"),
        item("bark_buckler", "OFF_HAND", "ARMOR", name="Щит"),
        item("hide_coat", "BODY", "ARMOR", name="Куртка ходока"),
        item("marsh_boots", "FEET", "ARMOR", name="Болотные сапоги"),
        item("ridge_wind_cloak", "CLOAK", "TOOL", name="Ветровая накидка"), # legacy read-only normalization
        item("smith_hammer", "BELT", "TOOL", name="Молот мастера"),
        item("amber_ward_talisman", "NECK", "ARMOR", name="Янтарный оберег межи"),
        item("forest_snare", "TRAP", "TOOL", name="Лесной силок"),
        item("rawhide_satchel", "BACK", "ARMOR", name="Укреплённая перемётная сума"),
        item("hunter_spear", None, "WEAPON"),
    ]


@pytest.mark.parametrize(("preset", "gender"), [
    ("preset_m_wanderer_0", CharacterGender.MALE),
    ("preset_f_scout_0", CharacterGender.FEMALE),
    ("preset_m_hunter_0", CharacterGender.MALE),
    ("preset_f_fisher_0", CharacterGender.FEMALE),
    ("preset_f_herbalist_0", CharacterGender.FEMALE),
    ("preset_m_guardsman_0", CharacterGender.MALE),
    ("preset_m_fisherman_0", CharacterGender.MALE),
    ("preset_f_craftsman_0", CharacterGender.FEMALE),
    ("preset_f_leatherworker_0", CharacterGender.FEMALE),
])
def test_exact_identity_and_current_slots(preset, gender):
    rows = kit_rows()
    before = copy.deepcopy(rows)
    kit = world_kit182(hero(preset, gender), rows)
    assert kit["weapon"] == {"code": "iron_cleaver", "condition": 50}
    assert kit["shield"] == {"code": "bark_buckler", "condition": 50}
    assert {a["code"] for a in kit["armor"]} == {"hide_coat", "marsh_boots"}
    assert {a["code"] for a in kit["visualAccessories"]} == {
        "ridge_wind_cloak", "smith_hammer", "amber_ward_talisman", "forest_snare", "rawhide_satchel"}
    assert "genes" not in json.dumps(kit)
    assert "must-not-leak" not in json.dumps(kit)
    assert "hunter_spear" not in json.dumps(kit)
    assert rows == before


@pytest.mark.parametrize(("preset", "gender"), [
    ("preset_m_hunter_0", CharacterGender.FEMALE),
    ("preset_f_scout_0", CharacterGender.MALE),
    ("preset_m_guardsman_0", CharacterGender.FEMALE),
    ("preset_m_fisherman_0", CharacterGender.FEMALE),
    ("preset_f_craftsman_0", CharacterGender.MALE),
    ("preset_f_leatherworker_0", CharacterGender.MALE),
    ("unknown", CharacterGender.MALE),
    (None, CharacterGender.FEMALE),
])
def test_exact_only_and_no_garment_guess(preset, gender):
    assert world_kit182(hero(preset, gender), kit_rows()) is None


def test_broken_duplicate_wrong_slot_or_rare_not_visually_invented():
    rows = kit_rows()
    rows[0].durability = 0
    rows[1].quantity = 2
    rows[2].genetics["equipment160"] = "160_road_coat"
    rows[4].equipped_slot = "MAIN_HAND"
    # FEET and BOOTS compete physically even when second item broken.
    rows.append(item("bast_lapti", "BOOTS", "ARMOR", durability=0, name="Крепкие онучи и лапти"))
    # Duplicate BELT suppresses both hammer and whetstone.
    rows.append(item("whetstone_strap", "BELT", "ARMOR", durability=0, name="Точильный ремень с костью"))
    rows[6].genetics["equipment160"] = "160_frost_ward"
    rows[7].category = ItemCategory.WEAPON
    kit = world_kit182(hero(), rows)
    assert kit["weapon"] is None and kit["shield"] is None
    assert not kit["armor"]
    assert [x["code"] for x in kit["visualAccessories"]] == ["rawhide_satchel"]


def test_ordinary_tools_are_lowered_not_guessed_and_empty_is_authoritative():
    empty = world_kit182(hero(), [])
    assert empty == {"weapon": None, "shield": None, "armor": [], "visualAccessories": []}
    rows = [
        item("bone_fishing_rod", "MAIN_HAND", "TOOL"),
        item("hearth_torch", "OFF_HAND", "TOOL"),
        item("smith_hammer", None, "TOOL"),
    ]
    kit = world_kit182(hero(), rows)
    assert kit["wardrobeProps"] == {
        "main": {"code": "bone_fishing_rod", "condition": 50},
        "off": {"code": "hearth_torch", "condition": 50},
    }

def test_observer_never_receives_durability_or_inventory_ids():
    rows = kit_rows()
    full = world_kit182(hero(), rows)
    public = world_kit182(hero(), rows, public=True)
    assert full["weapon"]["condition"] == 50
    assert public["weapon"]["code"] == full["weapon"]["code"]
    assert all(piece["condition"] == 1 for piece in
               [public["weapon"], public["shield"], *public["armor"], *public["visualAccessories"]])
    assert "must-not-leak" not in json.dumps(public)


@pytest.mark.parametrize(("slot", "category", "durability", "visible"), [
    ("MAIN_HAND", "WEAPON", 20, True),
    ("MAIN_HAND", "WEAPON", 0, False),
    (None, "WEAPON", 20, False),
    ("OFF_HAND", "WEAPON", 20, False),
    ("MAIN_HAND", "TOOL", 20, False),
])
def test_ember_brand_actual_worn_versus_bag_or_broken(slot, category, durability, visible):
    rows = [item("ember_brand", slot, category, durability=durability)]
    before = copy.deepcopy(rows)
    kit = world_kit182(hero("preset_f_herbalist_0", CharacterGender.FEMALE), rows)
    assert kit["weapon"] == ({"code": "ember_brand", "condition": 50} if visible else None)
    assert rows == before


def test_all_nine_historical_exact_identity_and_avatar_metadata():
    path = Path(__file__).resolve().parents[2] / "game_data" / "characters_030.json"
    rows = json.loads(path.read_text())["starter_presets"]
    assert len(rows) == len({r["id"] for r in rows}) == len({r["portrait_url"] for r in rows}) == 9
    assert set(r["id"] for r in rows) == __import__("app.domains.world.visual182", fromlist=["RIGS"]).RIGS
    from app.domains.combat.appearance_120 import combat_appearance
    for r in rows:
        gender = CharacterGender.MALE if r["gender"] == "M" else CharacterGender.FEMALE
        actual = hero(r["id"], gender)
        actual.avatar_variant = 3
        original = copy.deepcopy(actual)
        assert combat_appearance(actual)["preset"] == r["id"]
        assert r["avatar_url"] == r["portrait_url"]
        assert world_kit182(actual, kit_rows())
        assert actual == original

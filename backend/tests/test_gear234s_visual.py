"""QA064: native craft naming must not hide genuine equipped layers."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json

import pytest
import yaml

from app.core.config import settings
from app.domains.combat.appearance_120 import visual_accessories179d
from app.domains.combat.visual186 import combat_kit186
from app.domains.combat import gear_062
from app.domains.world.visual182 import rare_overlay_armor187, world_kit182
from app.models.game import CharacterGender, ItemCategory, ItemRarity

ROOT = Path(__file__).resolve().parents[2]
MODELS = (
    ("m", "wanderer"), ("f", "scout"), ("m", "hunter"), ("f", "fisher"),
    ("f", "herbalist"), ("m", "guardsman"), ("m", "fisherman"),
    ("f", "craftsman"), ("f", "leatherworker"),
)
FIT = {
    "rawhide_satchel": "BACK", "hide_coat": "BODY", "marsh_boots": "BOOTS",
    "whetstone_strap": "BELT", "amber_ward_talisman": "NECK", "forest_snare": "TRAP",
    "knotted_cudgel": "MAIN_HAND", "bark_buckler": "OFF_HAND",
}
RECIPES = json.loads((ROOT / "game_data/recipes_riddles.json").read_text())["recipes"]
TIERS = yaml.safe_load((ROOT / "game_data/balance_formulas.yaml").read_text())["crafting"]["rarity_tiers"]


def crafted(code, tier="FINE"):
    rec = RECIPES[code]
    return SimpleNamespace(
        id=code, template_code=code, rarity=ItemRarity(tier),
        category=ItemCategory(rec["category"]), equipped_slot=FIT[code], quantity=1,
        durability=48, max_durability=60, quality_score=80,
        genetics={"custom_name": f'{TIERS[tier]["label"]}: {rec["name"]}',
                  "materials": list(rec["slots"].values()), "stats": rec["base_stats"],
                  "perks": [], "active_skill": None},
    )


@pytest.mark.parametrize("gender,model", MODELS)
@pytest.mark.parametrize("tier", TIERS)
def test_worn_crafted_layers_all_models_and_quality_tiers(monkeypatch, gender, model, tier):
    monkeypatch.setattr(settings, "game_data_dir", ROOT / "game_data")
    char = SimpleNamespace(gender=CharacterGender.MALE if gender == "m" else CharacterGender.FEMALE,
                           appearance={"preset": f"preset_{gender}_{model}_0"})
    rows = [crafted(code, tier) for code in FIT]
    old = deepcopy(rows)
    kit = world_kit182(char, rows)
    assert {x["code"]: x["name"] for x in kit["visualAccessories"]} == {
        code: RECIPES[code]["name"] for code in ("rawhide_satchel", "whetstone_strap", "amber_ward_talisman", "forest_snare")
    }
    assert {x["code"]: x["name"] for x in kit["armor"]} == {
        code: RECIPES[code]["name"] for code in ("hide_coat", "marsh_boots")
    }
    assert kit["weapon"]["code"] == "knotted_cudgel" and kit["shield"]["code"] == "bark_buckler"
    combat = combat_kit186(char, rows, "knotted_cudgel", 48)
    assert combat["visualAccessories"] == kit["visualAccessories"]
    assert combat["armor"] == kit["armor"]
    projected = rare_overlay_armor187(gear_062.build_loadout(rows)["armor"], rows)
    assert {x["code"]: x["name"] for x in projected if x["slot"] in ("BODY", "BOOTS")} == {
        code: RECIPES[code]["name"] for code in ("hide_coat", "marsh_boots")
    }
    assert rows == old


def test_invalid_crafted_names_variants_and_slots_not_drawn():
    row = crafted("rawhide_satchel")
    normal = visual_accessories179d([row])
    assert normal[0]["code"] == "rawhide_satchel"
    row.max_durability, row.durability = 200, 1
    assert visual_accessories179d([row])[0]["condition"] == 1
    for mutate in (
        lambda x: x.genetics.update(custom_name="Обычное: " + RECIPES[x.template_code]["name"]),
        lambda x: x.genetics.update(custom_name=x.genetics["custom_name"] + " (неизвестная)"),
        lambda x: x.genetics.update(equipment160="not_a_real_visual_variant"),
        lambda x: setattr(x, "equipped_slot", None),
        lambda x: setattr(x, "durability", 0),
        lambda x: setattr(x, "quantity", 2),
        lambda x: setattr(x, "category", ItemCategory.TOOL),
    ):
        invalid = deepcopy(row); mutate(invalid)
        assert visual_accessories179d([invalid]) == []
    assert visual_accessories179d([row, deepcopy(row)]) == []


# Exercise the actual recipe service, not just a projected fabricated name.
from uuid import UUID, uuid4
from sqlalchemy import select
from app.models.game import Character, HutRoom, Item
from tests.test_package5_integration import test_client


async def test_real_craft_bag_equip_unequip_and_reload(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    response = await client.post("/auth/telegram", json={"dev_tg_id": uuid4().int % 2**51})
    assert response.status_code == 200
    auth = response.json()
    headers = {"Authorization": "Bearer " + auth["access_token"]}
    hero = UUID(auth["snapshot"]["me"]["id"])
    ids = {}
    async with sessions() as db:
        char = await db.get(Character, hero)
        char.onboarding_step = 5
        char.customization_completed = True
        char.gender = CharacterGender.MALE
        char.appearance = {"preset": "preset_m_wanderer_0"}
        char.narrative = {"resident": True, "revision": 0}
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id == char.hut_id, HutRoom.room_code == "cellar_1"))
        room.is_unlocked = True
        for code in ("rawhide_strap", "bast", "wolf_sinew"):
            row = await db.scalar(select(Item).where(Item.owner_char_id == hero, Item.template_code == code))
            if row is None:
                row = Item(owner_char_id=hero, hut_id=char.hut_id, category=ItemCategory.RESOURCE, template_code=code)
                db.add(row)
            row.quantity = 5
            await db.flush()
            ids[code] = str(row.id)
        await db.commit()
    book = (await client.get("/crafting/book", headers=headers)).json()
    result = await client.post("/crafting/craft", headers=headers, json={
        "version": book["inventory_version"], "base_item_id": ids["rawhide_strap"],
        "binding_item_id": ids["bast"], "working_part_item_id": ids["wolf_sinew"],
    })
    assert result.status_code == 200, result.text
    item = result.json()["result"]["item"]
    assert item["template_code"] == "rawhide_satchel" and item["genetics"]["custom_name"].endswith(": " + RECIPES["rawhide_satchel"]["name"])
    bag_id = UUID(item["id"])
    for enabled in (True, False, True):
        response = await client.post("/crafting/equip", headers=headers, json={"item_id": item["id"], "equip": enabled})
        assert response.status_code == 200, response.text
        async with sessions() as db:
            char = await db.get(Character, hero)
            row = await db.get(Item, bag_id)
            gear = world_kit182(char, [row])["visualAccessories"]
            assert row.equipped_slot == ("BACK" if enabled else None)
            assert [a["code"] for a in gear] == (["rawhide_satchel"] if enabled else [])
            assert row.genetics == item["genetics"]
            # A real observer must see the same canonical craft, while the
            # bounded visual projection omits private rarity/condition/UUID.
            from app.domains.hut.service import equipped_resident_items
            projection = (await equipped_resident_items(db,[hero]))[hero]
            peer = world_kit182(char,projection.visual_rows,public=True)
            assert [a["code"] for a in peer["visualAccessories"]] == (["rawhide_satchel"] if enabled else [])
            assert all(a["condition"] == 1 and set(a)=={"code","name","slot","condition"} for a in peer["visualAccessories"])
            assert all(set(a)=={"slot","template_code"} for a in projection.public)
            # A mismatched custom label remains excluded; rarity is not trusted
            # from a supplied display name or observer packet.
            if enabled:
                observed = next(a for a in projection.visual_rows if a.template_code=="rawhide_satchel")
                assert observed.rarity == row.rarity
                observed.genetics["custom_name"] = "Неизвестная вещь"
                assert not world_kit182(char,projection.visual_rows,public=True)["visualAccessories"]

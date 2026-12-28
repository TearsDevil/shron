"""Project only the saved, canonical character look into combat receipts."""
import json
from functools import lru_cache

from app.core.config import settings


@lru_cache(maxsize=4)
def _catalog(path):
    entries = json.loads((path / "characters_030.json").read_text(encoding="utf-8"))
    return {entry["id"]: entry["gender"] for entry in entries["starter_presets"]}


def combat_appearance(char):
    gender = getattr(char, "gender", None)
    marker_value = getattr(gender, "value", None)
    if marker_value not in ("MALE", "FEMALE"):
        return {}  # old/non-character views do not identify a model
    from app.domains.world import curse202
    look=curse202.appearance(char)
    model = look["gender"].lower()
    result = {"model": model}
    appearance = look["appearance"]
    preset = (appearance if isinstance(appearance, dict) else {}).get("preset")
    marker = {"male": "M", "female": "F"}.get(model)
    if marker and isinstance(preset, str) and _catalog(settings.game_data_dir).get(preset) == marker:
        result["preset"] = preset
    return result


def appearance_view211a(char, *, private=False):
    """Only the verified exact preset travels to visual consumers.

    Old JSON is not rewritten, and its other fields remain available to the
    authenticated player. Missing/contradictory identities require selection.
    """
    from app.domains.world import curse202
    look = curse202.appearance(char)
    raw = look["appearance"]
    if not isinstance(raw, dict):
        return {}
    result = dict(raw) if private and not look["changed"] else {
        k: v for k, v in raw.items()
        if k in {"customized", "hairstyle", "clothing", "headgear"} and type(v) in (str, bool)
    }
    result.pop("preset", None)
    if preset := combat_appearance(char).get("preset"):
        result["preset"] = preset
    return result


def allowed_preset211a(char, preset):
    gender = getattr(getattr(char, "gender", None), "value", None)
    marker = {"MALE": "M", "FEMALE": "F"}.get(gender)
    return bool(marker and isinstance(preset, str) and _catalog(settings.game_data_dir).get(preset) == marker)


def legacy_reselection211a(char):
    """No new-player shortcut; only a genuinely unresolved old identity."""
    from app.domains.world import curse202, fate201
    raw = getattr(char, "narrative", None) or {}
    if curse202.appearance(char)["changed"] or fate201.away(raw):
        return False
    return (not combat_appearance(char).get("preset") and
            bool(char.customization_completed or char.onboarding_step >= 5 or raw.get("resident")))


# Independent fitted accessory vocabulary. CLOAK remains deliberately absent
# from gear_062 combat formulas; BELT/BACK keep their native non-protective
# semantics. This helper only describes actual equipped inventory rows.
VISUAL_ACCESSORIES179D = {
    "CLOAK": ("ridge_wind_cloak", "Ветровая накидка"),
    "BELT": ("whetstone_strap", "Точильный ремень с костью"),
    "BACK": ("rawhide_satchel", "Укреплённая перемётная сума"),
}


# 181: alternate BELT tool and new NECK / TRAP slots. Pure visual projection,
# no mutation of equipped slots, combat loadout, durability, or item statistics.
VISUAL_ACCESSORIES181 = {
    "smith_hammer": ("BELT", "Молот мастера", "TOOL"),
    "amber_ward_talisman": ("NECK", "Янтарный оберег межи", "ARMOR"),
    "forest_snare": ("TRAP", "Лесной силок", "TOOL"),
}

# Only read-only presentation of exact existing 160 variants. No inferred
# rarity from a name and no changes to real NECK stats/slot semantics.
WARD_VARIANTS188 = {
    "160_bark_ward": ("bark_sign", "Берестяной знак очага", "UNCOMMON"),
    "160_frost_ward": ("amber_ward_talisman", "Оберег последней оттепели", "RELIC"),
}

# The crafting service deliberately prefixes the recipe name with a quality
# tier. This changes the inventory label, not the physical template. Accept
# only the exact persisted rarity/name pair (no arbitrary suffix/variant).
_CRAFT_TIER_LABELS179D = {
    "TRASH": "Хлам", "COMMON": "Обычное", "FINE": "Добротное",
    "ENCHANTED": "Заговорённое", "MYTHIC": "Мифическое",
}


# Only known canonical physical silhouettes while individual fitted art is
# absent. Names/rarity must match authored variants; never infer from a custom
# label or permit unknown IDs. This is read-only and not a combat stat source.
# The same approved base rig files are reused for all nine heroes.
BASE_SILHOUETTES252 = {
    "160_night_cord_belt": ("whetstone_strap", "Пояс с обугленной тетивой", "RARE"),
    "160_night_moon_coat": ("hide_coat", "Кафтан из серебристых лоскутов", "RARE"),
    "160_night_resin_ward": ("bark_sign", "Лекарский знак на смоле", "RARE"),
    "160_night_moss_boots": ("bast_lapti", "Лапти с мягким лекарским мхом", "RARE"),
    "160_quiet_step": ("bast_lapti", "Лапти «Не буди»", "RARE"),
    "160_second_voice": ("bark_sign", "Знак «Второй голос»", "RARE"),
    "160_gate_knocker": ("spiked_club", "Колотушка привратника", "RARE"),
    "160_last_thaw": ("amber_ward_talisman", "Оберег «До первой капели»", "EPIC"),
    "160_third_rooster": ("bark_buckler", "Щит «Третьи петухи»", "EPIC"),
    "160_reed_coat": ("hide_coat", "Кафтан «Брод без имени»", "EPIC"),
    "250_axe": ("iron_cleaver", "Тесак «Вдовья доля»", "RELIC"),
    "250_shield": ("bark_buckler", "Щит «Седьмой стук»", "RELIC"),
    "250_boots": ("marsh_boots", "Сапоги «Без рассвета»", "RELIC"),
    "250_ward": ("amber_ward_talisman", "Оберег «Тёплое место»", "RELIC"),
}


def base_silhouette252(item):
    genetics = getattr(item, "genetics", None)
    if not isinstance(genetics, dict):
        return False
    variant = genetics.get("equipment160")
    spec = BASE_SILHOUETTES252.get(variant) if isinstance(variant, str) else None
    meta = genetics.get("equipment160Meta")
    if not (spec and isinstance(meta, dict) and (item.template_code, genetics.get("custom_name"), meta.get("rarity")) == spec):
        return False
    # A full private item can validate its actual relic binding. In the narrow
    # public visual query only the canonical base/name/rarity are projected;
    # neither identity nor relic state is exposed to observers.
    if variant.startswith("250_") and getattr(item, "owner_char_id", None):
        from app.domains.world import relic252
        if relic252.state(item) is None:
            return False
    return True


def standard_visual_name179d(item, name):
    genetics = item.genetics
    if not isinstance(genetics, dict):
        return False
    if genetics.get("equipment160"):
        return base_silhouette252(item)
    custom = genetics.get("custom_name")
    if not custom:
        return (genetics.get("name") or item.template_code) in (name, item.template_code)
    if custom == name:
        return True
    rarity = getattr(item, "rarity", None)
    prefix = _CRAFT_TIER_LABELS179D.get(getattr(rarity, "value", rarity))
    return bool(prefix and custom == f"{prefix}: {name}")


def visual_accessories179d(items):
    from app.domains.combat import gear_062
    from app.models.game import ItemCategory

    result = []
    known = {code: (slot, name, "ARMOR") for slot, (code, name) in VISUAL_ACCESSORIES179D.items()} | VISUAL_ACCESSORIES181 | {
        "bark_sign": ("NECK", "Берестяной знак", "ARMOR"),
    }
    for slot in dict.fromkeys(spec[0] for spec in known.values()):
        # Count any occupied row, not only recognized accessories. Ambiguous
        # or migrated duplicate slots must not make two items appear fitted.
        rows = [item for item in items if item.equipped_slot == slot and item.quantity > 0]
        if len(rows) != 1:
            continue
        item = rows[0]
        code = item.template_code
        spec = known.get(code)
        if spec is None or spec[0] != slot:
            continue
        _, name, category = spec
        genetics = item.genetics
        if (item.category != ItemCategory(category) or item.quantity != 1
                or not isinstance(genetics, dict)
                or item.max_durability <= 0 or item.durability <= 0):
            continue
        variant = genetics.get("equipment160")
        if variant:
            fitted = WARD_VARIANTS188.get(variant) if isinstance(variant, str) else None
            meta = genetics.get("equipment160Meta")
            if fitted:
                if (slot != "NECK" or fitted[0] != code
                        or not isinstance(meta, dict) or meta.get("rarity") != fitted[2]
                        or genetics.get("custom_name") != fitted[1]):
                    continue
                code, name = variant, fitted[1]
            elif not base_silhouette252(item):
                continue
            # Known variants without a fitted overlay use the canonical code
            # plus canonical name (the frontend's exact rig/name gate).
        elif not standard_visual_name179d(item, name):
            continue
        pct = max(1, gear_062.condition(item))  # a sound item below 1% still exists
        if pct > 0:
            result.append({"code": code, "name": name, "slot": slot, "condition": pct})
    return result


def ridge_render_kit(char, items, state, tracked_weapon, *, bell_model=False, visual_accessories=False):
    """Wardrobe metadata only; never influence a turn or use a client-supplied item."""
    identity = combat_appearance(char)
    if identity.get("preset") != "preset_f_scout_0" and not (
        bell_model and (identity.get("model") == "male" or
                        (visual_accessories and identity.get("preset") in {"preset_f_fisher_0", "preset_f_herbalist_0", "preset_f_craftsman_0", "preset_f_leatherworker_0"}))
    ):
        return None
    from app.domains.combat import gear_062
    loadout = gear_062.build_loadout(items)
    actual = tracked_weapon(items, state.get("weaponItemId"))
    condition = state.get("weaponCondition")
    if actual is None and (condition or 0) > 0:
        return None  # old checkpoint does not identify a trustworthy weapon
    weapon = gear_062.projected(actual, "Оружие") if actual else None
    if weapon is not None:
        weapon["condition"] = min(max(0, condition or 0), weapon["condition"])
    armor = loadout["armor"]
    shield = next((piece for piece in armor if piece["code"] == "bark_buckler"
                   and piece["slot"] == "OFF_HAND"), None)
    from app.domains.world.visual182 import rare_overlay_armor187
    from app.domains.world.visual189 import project_prop189
    result = {"weapon": project_prop189(weapon, items, "MAIN_HAND", require_name=True), "armor": rare_overlay_armor187(armor, items), "shield": project_prop189(shield, items, "OFF_HAND", require_name=True)}
    if visual_accessories:
        result["visualAccessories"] = visual_accessories179d(items)
    return result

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
    model = marker_value.lower()
    result = {"model": model}
    appearance = getattr(char, "appearance", None)
    preset = (appearance if isinstance(appearance, dict) else {}).get("preset")
    marker = {"male": "M", "female": "F"}.get(model)
    if marker and isinstance(preset, str) and _catalog(settings.game_data_dir).get(preset) == marker:
        result["preset"] = preset
    return result


def ridge_render_kit(char, items, state, tracked_weapon, *, bell_model=False):
    """Wardrobe metadata only; never influence a turn or use a client-supplied item."""
    identity = combat_appearance(char)
    if identity.get("preset") != "preset_f_scout_0" and not (bell_model and identity.get("model") == "male"):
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
    return {"weapon": weapon, "armor": armor, "shield": shield}

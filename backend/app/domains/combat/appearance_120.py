"""Project only the saved, canonical character look into combat receipts."""
import json
from functools import lru_cache

from app.core.config import settings


@lru_cache(maxsize=4)
def _catalog(path):
    entries = json.loads((path / "characters_030.json").read_text(encoding="utf-8"))
    return {entry["id"]: entry["gender"] for entry in entries["starter_presets"]}


def combat_appearance(char):
    model = char.gender.value.lower()
    result = {"model": model}
    appearance = getattr(char, "appearance", None)
    preset = (appearance if isinstance(appearance, dict) else {}).get("preset")
    marker = {"male": "M", "female": "F"}.get(model)
    if marker and isinstance(preset, str) and _catalog(settings.game_data_dir).get(preset) == marker:
        result["preset"] = preset
    return result

"""Existing consumables usable only in a dedicated local test database."""
from __future__ import annotations

CATALOG = {
    "field_wrap": ("Лыковая повязка", "heal", 16),
    "tonic": ("Знахарский настой", "heal", 24),
    "trail_ration": ("Паёк дозорного", "stamina", 25),
    "dried_catch": ("Вяленый улов", "stamina", 18),
    "antivenom": ("Отвар от яда", "antidote", 0),
}


def candidate(item):
    return item.category == "CONSUMABLE" and item.template_code in CATALOG and item.quantity > 0


def describe(item, selected=0):
    name, effect, _amount = CATALOG[item.template_code]
    return {"id": str(item.id), "code": item.template_code, "name": name, "quantity": item.quantity,
            "selected": selected, "effect": effect, "enabled": True}


def reason(state, code):
    if state.get("rules") != 62 or state["status"] != "active" or code not in CATALOG:
        return "Припас сейчас недоступен"
    _name, effect, _amount = CATALOG[code]
    if effect == "heal" and state["hp"] >= state["loadout"]["hp"]:
        return "Здоровье уже полное"
    if effect == "stamina" and state["stamina"] >= state["loadout"]["stamina"]:
        return "Силы уже полные"
    if effect == "antidote" and not state.get("poison"):
        return "Герой не отравлен"
    return None


def apply(state, code):
    name, effect, amount = CATALOG[code]
    if effect == "antidote":
        state["poison"] = 0
        return name + " снял отравление"
    key = "hp" if effect == "heal" else "stamina"
    restored = min(amount, state["loadout"][key] - state[key])
    state[key] += restored
    if code == "field_wrap":
        state["effect"] = "covered"
        return f"Повязка: +{restored} здоровья, защита на следующий ход"
    return ("Восстановлено здоровья: " if effect == "heal" else "Восстановлено сил: ") + str(restored)

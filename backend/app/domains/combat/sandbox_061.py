"""Deterministic, isolated training battle. No game inventory or quest writes."""
from __future__ import annotations

from copy import deepcopy

KEY = "_combat061"
TURN_LIMIT = 30
ENEMY_HP = 110
TONICS = 2
REWARD = {"code": "combat061_training_mark", "name": "Знак учебного боя", "quantity": 1}
ACTION_IDS = ("start", "attack", "heavy", "guard", "dodge", "tonic", "retreat")
ACTIVE = ACTION_IDS[1:]
COST = {"start": 0, "attack": 7, "heavy": 22, "guard": 0, "dodge": 12, "tonic": 0, "retreat": 0}
NAMES = {"start": "Начать бой", "attack": "Удар", "heavy": "Сильный удар",
         "guard": "Защита", "dodge": "Уклонение", "tonic": "Выпить настой", "retreat": "Отступить"}
INTENTS = ("strike", "heavy", "brace")
TELEGRAPH = {"strike": "Обычный удар", "heavy": "Сильный замах", "brace": "Готовит защиту"}
BASE_LOADOUT = {"power": 0, "armor": 0, "hp": 90, "stamina": 60, "weaponCondition": None, "armorCondition": None}
EFFECTS = {"exposed": "Открыт под следующий удар", "covered": "Прикрыт на следующий ход"}


class InvalidAction(ValueError):
    """The request cannot advance the current turn."""


def training_loadout(items):
    """Snapshot only: ordinary equipment is never modified or consumed."""
    equipped = [i for i in items if i.equipped_slot and i.durability > 0 and i.quantity > 0]
    weapon = max((i for i in equipped if i.category == "WEAPON"),
                 key=lambda i: (i.quality_score, i.durability), default=None)
    armor = max((i for i in equipped if i.category == "ARMOR"),
                key=lambda i: (i.quality_score, i.durability), default=None)
    condition = lambda item: max(1, min(100, 100 * item.durability // max(1, item.max_durability)))
    return {**BASE_LOADOUT,
            "power": max(0, min(5, weapon.quality_score // 15)) if weapon else 0,
            "armor": max(0, min(5, armor.quality_score // 17)) if armor else 0,
            "weaponCondition": condition(weapon) if weapon else None,
            "armorCondition": condition(armor) if armor else None}


def initial(loadout=None):
    loadout = dict(loadout or BASE_LOADOUT)
    return {"revision": 0, "status": "ready", "round": 0, "hp": loadout["hp"],
            "stamina": loadout["stamina"], "tonics": TONICS, "enemyHp": ENEMY_HP,
            "intent": "strike", "pose": "idle", "lastEvent": None, "rewardEarned": False,
            "reward": None, "loadout": loadout, "effect": None,
            "condition": {"weapon": loadout.get("weaponCondition"), "armor": loadout.get("armorCondition")}}


def reason(state, action):
    if action not in (ACTIVE if state["status"] == "active" else ("start",)):
        return "Сейчас это действие недоступно"
    if COST[action] > state["stamina"]:
        return "Не хватает сил: защитись, чтобы восстановиться"
    if action == "tonic":
        if not state["tonics"]:
            return "Настои закончились"
        if state["hp"] >= state["loadout"]["hp"]:
            return "Здоровье уже полное"
    return None


def condition_bonus(base, percent):
    if percent is None or percent >= 65:
        return base
    return base // 2 if percent else 0


def view(state):
    effect = state.get("effect")
    return {"revision": state["revision"], "status": state["status"], "round": state["round"],
            "player": {"hp": state["hp"], "maxHp": state["loadout"]["hp"],
                       "stamina": state["stamina"], "maxStamina": state["loadout"]["stamina"],
                       "tonics": state["tonics"],
                       "effects": [{"id": effect, "label": EFFECTS[effect], "turnsRemaining": 1}] if effect else [],
                       "condition": deepcopy(state.get("condition") or {"weapon": None, "armor": None})},
            "enemy": {"name": "Гатейник", "hp": state["enemyHp"], "maxHp": ENEMY_HP,
                      "pose": state["pose"], "intent": {"id": state["intent"], "label": TELEGRAPH[state["intent"]]}},
            "actions": [{"id": a, "label": NAMES[a], "cost": COST[a], "enabled": (why := reason(state, a)) is None,
                         **({"reason": why} if why else {})}
                        for a in (ACTIVE if state["status"] == "active" else ("start",))],
            "lastEvent": state["lastEvent"], "reward": deepcopy(state["reward"])}


def advance(state, action, loadout=None):
    """Return one new state. A failed action never mutates its input."""
    why = reason(state, action)
    if why:
        raise InvalidAction(why)
    nxt = deepcopy(state)
    nxt["revision"] += 1
    if action == "start":
        fresh = initial(loadout)
        fresh.update(revision=nxt["revision"], status="active", round=1,
                     rewardEarned=nxt["rewardEarned"], lastEvent="Гатейник преградил путь. Следи за его замахом.")
        return fresh
    if action == "retreat":
        nxt.update(status="retreated", pose="idle", effect=None, lastEvent="Ты отступил. Награды за этот бой нет.")
        return nxt

    intent = state["intent"]
    stats = state["loadout"]
    condition = nxt.setdefault("condition", {"weapon": None, "armor": None})
    power = condition_bonus(stats["power"], condition["weapon"])
    armor = condition_bonus(stats["armor"], condition["armor"])
    old_effect = state.get("effect")
    nxt["effect"] = {"heavy": "exposed", "guard": "covered"}.get(action)
    enrage = state["enemyHp"] <= ENEMY_HP * .4
    nxt["stamina"] -= COST[action]
    dealt = 0
    received = 0
    action_note = ""
    if action == "attack":
        dealt = 11 + power
        if intent == "brace":
            dealt //= 2
            action_note = "Гатейник прикрылся"
    elif action == "heavy":
        # The long wind-up is a poor trade against a telegraphed heavy strike.
        dealt = (31 if intent == "brace" else 17 if intent == "strike" else 12) + power
        if intent == "brace":
            action_note = "Ты пробил защиту"
    elif action == "tonic":
        recovered = min(28, stats["hp"] - nxt["hp"])
        nxt["hp"] += recovered
        nxt["tonics"] -= 1
        action_note = f"Настой вернул {recovered} здоровья"

    if dealt and condition["weapon"] is not None:
        condition["weapon"] = max(0, condition["weapon"] - (16 if action == "heavy" else 8))
    nxt["enemyHp"] = max(0, nxt["enemyHp"] - dealt)
    if not nxt["enemyHp"]:
        nxt.update(status="victory", pose="defeated", effect=None)
        if not nxt["rewardEarned"]:
            nxt["rewardEarned"] = True
            nxt["reward"] = dict(REWARD)
        nxt["lastEvent"] = "Гатейник повержен." + (" Получен знак учебного боя." if nxt["reward"] else "")
        return nxt

    pose = "hurt" if dealt else "idle"
    if intent == "brace":
        pose = "hurt" if action == "heavy" else "defend"
    else:
        raw = (29 if intent == "heavy" else 15) + (4 if enrage else 0)
        if action == "heavy" and intent == "heavy":
            raw += 6
        if old_effect == "exposed":
            raw += 4
        elif old_effect == "covered":
            raw -= 4
        if action == "dodge":
            action_note = "Ты ушёл из-под удара"
        else:
            if action == "guard":
                raw //= 3
                action_note = "Ты сдержал удар"
            received = max(1, raw - armor)
            nxt["hp"] = max(0, nxt["hp"] - received)
            if condition["armor"] is not None:
                condition["armor"] = max(0, condition["armor"] - (12 if intent == "heavy" else 7))
        if not dealt or (received and intent == "heavy"):
            pose = "attack"

    if not nxt["hp"]:
        nxt.update(status="defeat", pose="attack", effect=None, lastEvent="Ты проиграл. Герой и настоящие припасы не пострадали.")
        return nxt
    if nxt["round"] >= TURN_LIMIT:
        nxt.update(status="retreated", pose="idle", effect=None, lastEvent="Учебный бой завершён по лимиту ходов.")
        return nxt
    nxt["round"] += 1
    nxt["intent"] = INTENTS[(nxt["round"] - 1) % len(INTENTS)]
    nxt["stamina"] = min(stats["stamina"], nxt["stamina"] + (18 if action == "guard" else 5))
    nxt["pose"] = "warning" if action in {"guard", "dodge"} and nxt["intent"] == "heavy" else pose
    parts = [piece for piece in (action_note, f"Урон Гатейнику: {dealt}" if dealt else "",
                                f"Получено урона: {received}" if received else "") if piece]
    nxt["lastEvent"] = " · ".join(parts) or "Гатейник выжидает."
    return nxt

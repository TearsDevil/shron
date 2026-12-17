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
BASE_LOADOUT = {"power": 0, "armor": 0, "hp": 90, "stamina": 60}


class InvalidAction(ValueError):
    """The request cannot advance the current turn."""


def training_loadout(items):
    """Snapshot only: ordinary equipment is never modified or consumed."""
    equipped = [i for i in items if i.equipped_slot and i.durability > 0 and i.quantity > 0]
    weapon = max((i.quality_score for i in equipped if i.category == "WEAPON"), default=0)
    armor = max((i.quality_score for i in equipped if i.category == "ARMOR"), default=0)
    return {**BASE_LOADOUT, "power": max(0, min(5, weapon // 15)), "armor": max(0, min(5, armor // 17))}


def initial(loadout=None):
    loadout = dict(loadout or BASE_LOADOUT)
    return {"revision": 0, "status": "ready", "round": 0, "hp": loadout["hp"],
            "stamina": loadout["stamina"], "tonics": TONICS, "enemyHp": ENEMY_HP,
            "intent": "strike", "pose": "idle", "lastEvent": None, "rewardEarned": False,
            "reward": None, "loadout": loadout}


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


def view(state):
    return {"revision": state["revision"], "status": state["status"], "round": state["round"],
            "player": {"hp": state["hp"], "maxHp": state["loadout"]["hp"],
                       "stamina": state["stamina"], "maxStamina": state["loadout"]["stamina"],
                       "tonics": state["tonics"]},
            "enemy": {"name": "Костяной Дозорный", "hp": state["enemyHp"], "maxHp": ENEMY_HP,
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
                     rewardEarned=nxt["rewardEarned"], lastEvent="Дозорный преградил путь. Следи за его замахом.")
        return fresh
    if action == "retreat":
        nxt.update(status="retreated", pose="idle", lastEvent="Ты отступил. Награды за этот бой нет.")
        return nxt

    intent = state["intent"]
    stats = state["loadout"]
    enrage = state["enemyHp"] <= ENEMY_HP * .4
    nxt["stamina"] -= COST[action]
    dealt = 0
    received = 0
    action_note = ""
    if action == "attack":
        dealt = 11 + stats["power"]
        if intent == "brace":
            dealt //= 2
            action_note = "Дозорный прикрылся"
    elif action == "heavy":
        # The long wind-up is a poor trade against a telegraphed heavy strike.
        dealt = (31 if intent == "brace" else 17 if intent == "strike" else 12) + stats["power"]
        if intent == "brace":
            action_note = "Ты пробил защиту"
    elif action == "tonic":
        recovered = min(28, stats["hp"] - nxt["hp"])
        nxt["hp"] += recovered
        nxt["tonics"] -= 1
        action_note = f"Настой вернул {recovered} здоровья"

    nxt["enemyHp"] = max(0, nxt["enemyHp"] - dealt)
    if not nxt["enemyHp"]:
        nxt.update(status="victory", pose="defeated")
        if not nxt["rewardEarned"]:
            nxt["rewardEarned"] = True
            nxt["reward"] = dict(REWARD)
        nxt["lastEvent"] = "Дозорный повержен." + (" Получен знак учебного боя." if nxt["reward"] else "")
        return nxt

    pose = "hurt" if dealt else "idle"
    if intent == "brace":
        pose = "hurt" if action == "heavy" else "defend"
    else:
        raw = (29 if intent == "heavy" else 15) + (4 if enrage else 0)
        if action == "heavy" and intent == "heavy":
            raw += 6
        if action == "dodge":
            action_note = "Ты ушёл из-под удара"
        else:
            if action == "guard":
                raw //= 3
                action_note = "Ты сдержал удар"
            received = max(1, raw - stats["armor"])
            nxt["hp"] = max(0, nxt["hp"] - received)
        if not dealt or (received and intent == "heavy"):
            pose = "attack"

    if not nxt["hp"]:
        nxt.update(status="defeat", pose="attack", lastEvent="Ты проиграл. Герой и настоящие припасы не пострадали.")
        return nxt
    if nxt["round"] >= TURN_LIMIT:
        nxt.update(status="retreated", pose="idle", lastEvent="Учебный бой завершён по лимиту ходов.")
        return nxt
    nxt["round"] += 1
    nxt["intent"] = INTENTS[(nxt["round"] - 1) % len(INTENTS)]
    nxt["stamina"] = min(stats["stamina"], nxt["stamina"] + (18 if action == "guard" else 5))
    nxt["pose"] = "warning" if pose == "idle" and nxt["intent"] == "heavy" else pose
    parts = [piece for piece in (action_note, f"Урон дозорному: {dealt}" if dealt else "",
                                f"Получено урона: {received}" if received else "") if piece]
    nxt["lastEvent"] = " · ".join(parts) or "Дозорный выжидает."
    return nxt

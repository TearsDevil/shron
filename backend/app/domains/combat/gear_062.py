"""Read-only projection of existing equipped items into the closed test arena."""
from __future__ import annotations

import math

WEAPONS = {
    "knotted_cudgel": ("Суковатая дубина", "blunt", 3),
    "spiked_club": ("Окованная палица", "blunt", 5),
    "marsh_crusher": ("Костолом Топи", "blunt", 7),
    "ember_brand": ("Клеймёный головёшковый посох", "blunt", 4),
    "hunter_spear": ("Копьё межи", "pierce", 3),
    "polearm_pike": ("Окованный рогатинник", "pierce", 6),
    "iron_cleaver": ("Кузнечный тесак", "slash", 4),
}
ARMOR = {
    "bast_lapti": ("Крепкие онучи и лапти", 1, 1),
    "whetstone_strap": ("Точильный ремень с костью", 1, 0),
    "rawhide_satchel": ("Укреплённая перемётная сума", 2, 0),
    "bark_buckler": ("Окованный щиток", 4, 3),
    "amber_ward_talisman": ("Янтарный оберег межи", 1, 1),
    "bark_sign": ("Берестяной знак", 1, 0),
    "hide_coat": ("Куртка ходока", 4, 2),
    "marsh_boots": ("Болотные сапоги", 2, 1),
}
DOCTYPE = {
    "pressure": {"id": "pressure", "label": "Натиск", "note": "Сильный замах опасен. Быстрая рубка полезна вне защиты.",
                 "pattern": ("strike", "heavy", "brace"), "hp": 110, "strike": 15, "heavy": 29},
    "bulwark": {"id": "bulwark", "label": "Заслон", "note": "Копьё проходит щит. Берегись контратаки; брешь открывают защита и уклонение.",
                "pattern": ("brace", "strike", "brace", "heavy"), "hp": 126, "strike": 19, "heavy": 26},
}


def doctrines():
    return [{k: d[k] for k in ("id", "label", "note")} for d in DOCTYPE.values()]


def bounded(value, hi):
    return min(hi, max(0, int(value))) if type(value) in (float, int) and math.isfinite(value) else 0


def condition(item):
    return min(100, max(0, 100 * item.durability // max(1, item.max_durability)))


def projected(item, fallback):
    return {"code": item.template_code, "name": (item.genetics or {}).get("custom_name") or fallback,
            "quality": bounded(item.quality_score, 100), "condition": condition(item)}


def build_loadout(items):
    def item_quality(item):
        return (condition(item) > 0, bounded(item.quality_score, 100), condition(item), str(item.id))
    equipped = {}
    for item in items:
        if not item.equipped_slot or item.quantity < 1:
            continue
        slot = item.equipped_slot
        if slot not in equipped or item_quality(item) > item_quality(equipped[slot]):
            equipped[slot] = item
    items = list(equipped.values())
    weapon = max((i for i in items if i.category == "WEAPON"), key=item_quality, default=None)
    armor = [i for i in items if i.category == "ARMOR"]
    weap_name, damage_type, weight = WEAPONS.get(weapon.template_code, ("Учебное оружие", "blunt", 3)) if weapon else ("", "blunt", 0)
    armor_rows = []
    defense = 0
    pieces_weight = weight
    for item in armor:
        name, load, protection = ARMOR.get(item.template_code, ("Снаряжение", 2, 1))
        stat = (item.genetics or {}).get("stats") or {}
        # Carry-only gear is not treated as protective even if imported stats disagree.
        points = min(5, protection + (bounded(stat.get("armor", 0), 6) // 3)) if protection else 0
        pct = condition(item)
        armor_rows.append({**projected(item, name), "slot": item.equipped_slot,
                           "protection": points, "weight": load})
        defense += points if pct > 0 else 0
        pieces_weight += load
    effective_type = damage_type if not weapon or condition(weapon) else "blunt"
    power = (bounded(weapon.quality_score, 100) // 15 +
             bounded((weapon.genetics or {}).get("stats", {}).get("dmg_max", 0), 40) // 14) if weapon and condition(weapon) else 0
    profile = "quick" if pieces_weight <= 4 else "balanced" if pieces_weight <= 8 else "heavy"
    # No equipment is the lightweight training default, not an infinite-energy build.
    stamina = {"quick": 60, "balanced": 58, "heavy": 53}[profile]
    initiative = {"quick": 8, "balanced": 5, "heavy": 2}[profile]
    costs = {"attack": 7, "heavy": 22, "dodge": 12}
    if profile == "balanced":
        costs.update(heavy=23, dodge=13)
    elif profile == "heavy":
        costs.update(attack=8, heavy=25, dodge=17)
    protective = [r for r in armor_rows if r["protection"]]
    armor_condition = min((r["condition"] for r in protective if r["condition"] > 0),
                          default=0 if protective else None)
    return {"rules": 62, "profile": profile, "damageType": effective_type, "power": min(8, power),
            "armorPoints": min(10, defense), "weight": pieces_weight, "initiative": initiative,
            "weapon": projected(weapon, weap_name) if weapon else None, "armor": armor_rows,
            "weaponCondition": condition(weapon) if weapon else None, "armorCondition": armor_condition,
            "hp": 90, "stamina": stamina, "costs": costs}


def condition_bonus(stat, pct):
    return stat if pct is None or pct >= 65 else stat // 2 if pct else 0


def armor_pieces(loadout, condition_snapshot):
    # Old combat062 stored only the minimum, initially snapshotted across intact
    # protective pieces. Reconstruct uniform wear already incurred once and
    # project it onto each piece's own starting condition. GET does not write it.
    previous = condition_snapshot.get("armorPieces", {})
    initial_min = loadout.get("armorCondition")
    old_min = condition_snapshot.get("armor")
    legacy_wear = max(0, initial_min - old_min) if initial_min is not None and old_min is not None else 0
    pieces = []
    for index, original in enumerate(loadout["armor"]):
        slot = original.get("slot") or f"{original['code']}:{index}"
        initial = original["condition"]
        current = previous.get(slot, max(0, initial - legacy_wear) if original["protection"] else initial)
        pieces.append({**original, "slot": slot, "initialCondition": initial, "condition": current,
                       "contribution": condition_bonus(original["protection"], current)})
    return pieces


def armor_wear(loadout, condition_snapshot, amount):
    pieces = armor_pieces(loadout, condition_snapshot)
    current = condition_snapshot["armorPieces"] = {}
    changes = []
    for piece in pieces:
        before = piece["condition"]
        after = max(0, before - amount) if piece["protection"] else before
        current[piece["slot"]] = after
        if after != before:
            changes.append({"slot": piece["slot"], "code": piece["code"], "before": before, "after": after})
    protective = [current[p["slot"]] for p in pieces if p["protection"]]
    # Legacy summary indicator; independent protection does not use this minimum.
    condition_snapshot["armor"] = min((p for p in protective if p > 0), default=0 if protective else None)
    return changes


def effective(loadout, condition_snapshot):
    weapon = condition_snapshot.get("weapon")
    defense = min(10, sum(piece["contribution"] for piece in armor_pieces(loadout, condition_snapshot)))
    return (condition_bonus(loadout["power"], weapon), defense,
            loadout["damageType"] if weapon is None or weapon > 0 else "blunt")


def show(loadout, condition_snapshot):
    power, defense, damage_type = effective(loadout, condition_snapshot)
    weapon=loadout["weapon"]
    if weapon is not None:
        weapon = {**weapon, "initialCondition": weapon["condition"], "condition": condition_snapshot.get("weapon")}
    armor=armor_pieces(loadout, condition_snapshot)
    shield=next((piece for piece in armor if piece.get("slot")=="OFF_HAND" and piece.get("code")=="bark_buckler"), None)
    return {k: loadout[k] for k in ("profile", "weight", "initiative")} | {
        "weapon": weapon, "armor": armor, "shield": shield,
        "damageType": damage_type, "attack": 11 + power, "defense": defense, "costs": loadout["costs"],
    }

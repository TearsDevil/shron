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
    "tikh_gate_hook": ("Крюк мельничного затвора", "pierce", 6),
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
    "tikh_dry_boots": ("Сапоги сухого хода", 2, 1),
    "tikh_sluice_ward": ("Оберег переклички", 1, 0),
}
# Existing catalogue defaults for genuinely equipped legacy rows without genetics.
# 160 gear variants retain their canonical template and supply real stats.
BASE_STATS = {
    "knotted_cudgel": {"dmg_max": 9}, "spiked_club": {"dmg_max": 16},
    "marsh_crusher": {"dmg_max": 20}, "ember_brand": {"dmg_max": 24},
    "hunter_spear": {"dmg_max": 15}, "polearm_pike": {"dmg_max": 18},
    "iron_cleaver": {"dmg_max": 26}, "bast_lapti": {"armor": 2, "stamina_save_pct": 10},
    "whetstone_strap": {"wear_reduction_pct": 15, "armor": 1},
    "rawhide_satchel": {"armor": 1}, "bark_buckler": {"armor": 5, "block_chance_pct": 12},
    "amber_ward_talisman": {"morok_resist_pct": 25, "chill_resist_pct": 15},
    "bark_sign": {"morok_resist_pct": 12}, "hide_coat": {"armor": 5},
    "marsh_boots": {"armor": 4, "stamina_save_pct": 15},
}
TRAIT_CAPS = {"stamina_save_pct": 20, "wear_reduction_pct": 20,
              "morok_resist_pct": 35, "chill_resist_pct": 35, "block_chance_pct": 25}
PROTECTIVE_SLOTS = frozenset(("BODY", "HEAD", "BOOTS", "FEET", "OFF_HAND"))
VERSION = 160


# 250A fixed recipes carry the full, authored set of properties. The old
# canonical fallback is for incomplete legacy items, not an extra bonus on
# top of a new fixed variant (notably buckler block and talisman chill).
FIXED_STATS_250A = {
    "160_quiet_step": "bast_lapti", "160_second_voice": "bark_sign",
    "160_gate_knocker": "spiked_club", "160_last_thaw": "amber_ward_talisman",
    "160_third_rooster": "bark_buckler", "160_reed_coat": "hide_coat",
}


def stats_for(item):
    from app.domains.world import relic252
    exact=relic252.exact_stats(item)
    if exact is not None:return exact
    genetics = item.genetics or {}
    stats = genetics.get("stats")
    if FIXED_STATS_250A.get(genetics.get("equipment160")) == item.template_code and isinstance(stats, dict) and stats:
        return dict(stats)
    from app.domains.crafting import cudgel266
    return cudgel266.stats_with_trait(item,{**BASE_STATS.get(item.template_code, {}), **(stats if isinstance(stats, dict) else {})})


def traits_for(item):
    stats = stats_for(item)
    return {key: bounded(stats.get(key), cap) for key, cap in TRAIT_CAPS.items()}


def is_versioned(loadout):
    return loadout.get("gearRevision") == VERSION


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


def build_loadout(items, *, gear160=False, preparation166=False, trait169=False):
    from . import traits169
    from app.domains.world import relic252
    if not relic252.enabled():items=[i for i in items if not relic252.code_of(i)]
    def item_quality(item):
        return (condition(item) > 0, bounded(item.quality_score, 100), condition(item), str(item.id))
    equipped = {}
    for item in items:
        if item.template_code == "ridge_wind_cloak" or not item.equipped_slot or item.quantity < 1:
            continue
        slot = item.equipped_slot
        if slot not in equipped or item_quality(item) > item_quality(equipped[slot]):
            equipped[slot] = item
    items = list(equipped.values())
    weapon = max((i for i in items if i.category == "WEAPON"), key=item_quality, default=None)
    armor = [i for i in items if i.category == "ARMOR" and i.template_code not in {"ridge_wind_cloak","story_buffy_swallow"}]
    weap_name, damage_type, weight = WEAPONS.get(weapon.template_code, ("Оружие" if gear160 else "Учебное оружие", "blunt", 3)) if weapon else ("", "blunt", 0)
    armor_rows = []
    defense = 0
    pieces_weight = weight
    for item in armor:
        name, load, protection = ARMOR.get(item.template_code, ("Снаряжение", 2, 0 if gear160 else 1))
        stat = stats_for(item) if gear160 else (item.genetics or {}).get("stats") or {}
        # Carry-only gear is not treated as protective even if imported stats disagree.
        points = min(5, protection + (bounded(stat.get("armor", 0), 6) // 3)) if protection else 0
        pct = condition(item)
        if gear160:
            # Bags, tool belts and neck wards are not plates or shields.
            # An unfamiliar but genuinely protective equipped piece may use its explicit armour stat.
            points = min(6, protection + bounded(stat.get("armor", 0), 12) // 3) if item.equipped_slot in PROTECTIVE_SLOTS else 0
        armor_rows.append({**projected(item, name), "slot": item.equipped_slot,
                           "protection": points, "weight": load,
                           **({"traits": traits_for(item)} if gear160 else {}),
                           **({"trait169": code} if trait169 and gear160 and (code := traits169.item_code(item)) else {})})
        defense += points if pct > 0 else 0
        pieces_weight += load
    effective_type = damage_type if not weapon or condition(weapon) else "blunt"
    power = (bounded(weapon.quality_score, 100) // 15 +
             bounded((stats_for(weapon) if relic252.code_of(weapon) else (weapon.genetics or {}).get("stats", {})).get("dmg_max", 0), 40) // 14) if weapon and condition(weapon) else 0
    if gear160 and weapon and condition(weapon):
        power = bounded(weapon.quality_score, 100) // 15 + bounded(stats_for(weapon).get("dmg_max", 0), 35) // 5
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
    return {"rules": 62, "profile": profile, "damageType": effective_type, "power": min(10 if gear160 else 8, power),
            "armorPoints": min(10, defense), "weight": pieces_weight, "initiative": initiative,
            "weapon": ({**projected(weapon, weap_name),
                        **({"trait169": code} if trait169 and gear160 and (code := traits169.item_code(weapon)) else {})}) if weapon else None, "armor": armor_rows,
            "weaponCondition": condition(weapon) if weapon else None, "armorCondition": armor_condition,
            "hp": 90, "stamina": stamina, "costs": costs,
            **({"gearRevision": VERSION, "weaponMaxDurability": max(1, weapon.max_durability) if weapon else None,
                "weaponTraits": traits_for(weapon) if weapon else {}} if gear160 else {}),
            **({"preparation166": True} if gear160 and preparation166 else {}),
            **({"trait169": True} if gear160 and trait169 else {})}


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
            loadout["damageType"] if (weapon is None or weapon > 0) and (not is_versioned(loadout) or weapon) else "blunt")


def show(loadout, condition_snapshot, *, boss166=False):
    power, defense, damage_type = effective(loadout, condition_snapshot)
    if boss166 and loadout.get("preparation166"):
        defense = boss_body_armor166(loadout, condition_snapshot)
    weapon=loadout["weapon"]
    if weapon is not None:
        weapon = {**weapon, "initialCondition": weapon["condition"], "condition": condition_snapshot.get("weapon")}
    armor=armor_pieces(loadout, condition_snapshot)
    shield=next((piece for piece in armor if piece.get("slot")=="OFF_HAND" and piece.get("code")=="bark_buckler"), None)
    return {k: loadout[k] for k in ("profile", "weight", "initiative")} | {
        "weapon": weapon, "armor": armor, "shield": shield,
        "damageType": damage_type, "attack": scale_damage(loadout, condition_snapshot, 11 + power), "defense": defense,
        "costs": {action: stamina_cost(loadout, condition_snapshot, cost) for action,cost in loadout["costs"].items()}
                 if is_versioned(loadout) else loadout["costs"],
    }

def initial_condition(loadout):
    return {"weapon": loadout.get("weaponCondition"), "armor": loadout.get("armorCondition")}


def scale_damage(loadout, snapshot, damage):
    """Apply equipment's real power only while serviceable, including all opening bonuses."""
    if not is_versioned(loadout) or damage <= 0:
        return damage
    pct = snapshot.get("weapon")
    if not loadout.get("weapon") or not pct:
        return max(1, damage * 5 // 11)
    # A worn blade or cracked haft cannot land the same blow as a repaired one.
    return max(1, damage * (100 if pct >= 65 else 95 if pct >= 35 else 85) // 100)


def boss_body_armor166(loadout, snapshot):
    """The shield is a deliberate guard, not a second passive body plate."""
    return min(10, sum(p["contribution"] for p in armor_pieces(loadout, snapshot) if p["slot"] != "OFF_HAND"))


def boss_damage166(loadout, snapshot, damage, *, guarded=False):
    """Two armoured bosses: a serviceable weapon and a genuine opening matter.

    This is an outgoing damage modifier, not a second power bonus. The
    ordinary 160 damage/condition calculation still applies once upstream.
    No rarity tiers, random rolls or changes to enemy health.
    """
    if damage <= 0 or not loadout.get("preparation166"):
        return damage
    _, _, damage_type = effective(loadout, snapshot)
    resistance = 1 if damage_type == "pierce" else 2
    if guarded:
        resistance += 1
    return max(1, damage - resistance)


def trait(loadout, snapshot, key):
    if not is_versioned(loadout):
        return 0
    values = [condition_bonus(piece.get("traits", {}).get(key, 0), piece["condition"])
              for piece in armor_pieces(loadout, snapshot)]
    if snapshot.get("weapon"):
        values.append(condition_bonus(loadout.get("weaponTraits", {}).get(key, 0), snapshot["weapon"]))
    return min(TRAIT_CAPS[key], sum(values))


def stamina_cost(loadout, snapshot, base):
    if not base:
        return 0
    return max(1, base - (base * trait(loadout, snapshot, "stamina_save_pct") + 50) // 100)


def wear_cost(loadout, snapshot, base):
    if not base:
        return 0
    return max(1, base - (base * trait(loadout, snapshot, "wear_reduction_pct") + 50) // 100)


def shield_condition(loadout, snapshot):
    return next((piece["condition"] for piece in armor_pieces(loadout, snapshot)
                 if piece.get("slot") == "OFF_HAND" and piece.get("code") == "bark_buckler"), 0)


def guard_damage(loadout, snapshot, raw):
    if not is_versioned(loadout):
        return raw // 3
    shield = shield_condition(loadout, snapshot)
    if shield >= 35:
        reduction = 67 + max(0, trait(loadout, snapshot, "block_chance_pct") - 12) // 2
        return raw * (100-reduction) // 100
    return raw * (42 if shield else 55) // 100


def warnings(items, *, boss166=False, equipment160=False):
    kit = build_loadout(items, gear160=True)
    out = []
    def add(code, text, recipe, action):
        row = dict(code=code, label=text, recipeCode=recipe, action=action)
        if action == "repair":
            equipped = max((i for i in items if i.equipped_slot and i.quantity>0 and i.template_code==recipe),
                           key=lambda i:(condition(i)>0,bounded(i.quality_score,100),condition(i),str(i.id)), default=None)
            if equipped:
                row["itemId"] = str(equipped.id)
        out.append(row)
    weapon = kit.get("weapon")
    if not weapon:
        add("weapon_missing", "Без оружия урон очень мал. Смастери дубину.", "knotted_cudgel", "craft")
    elif not weapon["condition"]:
        add("weapon_broken", "Оружие сломано: придётся бить кулаками.", weapon["code"], "repair")
    elif weapon["condition"] < 65:
        add("weapon_worn", "Оружие изношено — урон и прочность ниже.", weapon["code"], "repair")
    armor = [p for p in kit["armor"] if p["slot"] == "BODY" and p["protection"]]
    if not armor:
        add("armor_missing", "Без брони удары опаснее. Подготовь куртку ходока.", "hide_coat", "craft")
    for p in armor:
        if p["condition"] < 35:
            add("armor_broken" if not p["condition"] else "armor_worn",
                "Броня сломана." if not p["condition"] else "Броня сильно изношена.", p["code"], "repair")
    shield = next((p for p in kit["armor"] if p["slot"] == "OFF_HAND" and p["code"] == "bark_buckler"), None)
    if not shield:
        add("shield_missing", "Щит делает защитную стойку надёжнее.", "bark_buckler", "craft")
    elif not shield["condition"]:
        add("armor_broken", "Щит сломан: защита слабее.", shield["code"], "repair")
    if boss166:
        if weapon and weapon["condition"] >= 65 and kit["power"] <= 4 and len(out)<3:
            add("boss_weapon", "Простое оружие быстро изнашивается в долгом бою. Улучшенная дубина или копьё надёжнее.",
                "160_grip_club" if equipment160 else "hunter_spear", "craft")
        if not any(i.quantity > 0 and i.category == "CONSUMABLE" and i.template_code in {"field_wrap","tonic"} for i in items) and len(out)<3:
            add("boss_medicine", "Нет перевязей или настоя. Запасись лечением до схватки.", "field_wrap", "craft")
    return out


def reconcile(loadout, snapshot, recorded, active, items):
    """Never upgrade or repair a snapshotted combat kit during a turn."""
    if not is_versioned(loadout):
        return
    by_id = {str(item.id): item for item in items}
    weapon = by_id.get(recorded.get("weapon"))
    if snapshot.get("weapon") is not None:
        current = condition(weapon) if weapon and recorded.get("weapon") == active.get("weapon") else 0
        snapshot["weapon"] = min(snapshot["weapon"], current)
    pieces = {}
    for piece in armor_pieces(loadout, snapshot):
        slot = piece["slot"]
        row = by_id.get(recorded.get(slot))
        current = condition(row) if row and recorded.get(slot) == active.get(slot) else 0
        pieces[slot] = min(piece["condition"], current)
    if pieces:
        snapshot["armorPieces"] = pieces
        protective = [pieces[p["slot"]] for p in loadout["armor"] if p["protection"]]
        snapshot["armor"] = min((n for n in protective if n > 0), default=0 if protective else None)


def persist_ridge_armor(state, recorded, active, items):
    """Called under locked rows only after a committed eligible command."""
    kit=state.get("gearKit")
    if not kit or not is_versioned(kit):
        return
    by_id={str(row.id):row for row in items}
    for piece in armor_pieces(kit,state["gearCondition"]):
        slot=piece["slot"]
        row=by_id.get(recorded.get(slot))
        if row and piece["protection"] and recorded.get(slot)==active.get(slot):
            row.durability=min(row.durability,(row.max_durability * piece["condition"] + 99)//100)

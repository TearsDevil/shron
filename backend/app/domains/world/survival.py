"""Expeditions after the tutorial. Caller owns the character row lock and commit."""
from copy import deepcopy
import json
import math
import random
import time

from fastapi import HTTPException
from sqlalchemy import select

from app.core.config import settings
from app.models.game import CharacterStatus, Hut, Item, ItemCategory
from app.domains.combat.service import grant_item_to_character

drops = json.loads((settings.game_data_dir / "drops.json").read_text())["tables"]
rules = json.loads((settings.game_data_dir / "survival_042.json").read_text())
areas = dict(rules["areas"])
catalog = {e["id"]: e for e in rules["events"]}
materials = json.loads((settings.game_data_dir / "materials_genes.json").read_text())["materials"]


def check(ok, reason):
    if not ok:
        raise HTTPException(409, reason)


def recovery(raw):
    return max(0, math.ceil(raw.get("recover_until", 0) - time.time()))


def rest(char, raw, now):
    elapsed = max(0, now - raw.get("rest", now))
    strength, raw["rest_s"] = divmod(elapsed + raw.get("rest_s", 0), 10)
    healing, raw["rest_h"] = divmod(elapsed + raw.get("rest_h", 0), 30)
    char.stamina = min(char.max_stamina, char.stamina + strength)
    char.hp = min(char.max_hp, char.hp + healing)
    if raw.get("recover_until") and not recovery(raw):
        char.hp = max(char.hp, char.max_hp // 2)
        char.stamina = max(char.stamina, char.max_stamina // 2)
        raw.pop("recover_until")
    if char.status == CharacterStatus.INFIRMARY and char.hp >= char.max_hp * .6:
        char.status = CharacterStatus.IDLE
    raw["rest"] = now


def pool(raw, edge, stamina):
    flags = set(raw.get("trail_flags", []))
    available = []
    for e in catalog.values():
        spawn = e["spawn_conditions"]
        if e["location"] != edge["area"] or edge["phase"] not in spawn["time_of_day"]:
            continue
        if not set(spawn.get("required_flags", [])) <= flags or flags.intersection(spawn.get("forbidden_flags", [])):
            continue
        if e["id"] in edge["visited"] or stamina < e["stat_requirements"]["min_stamina"]:
            continue
        available.append(e)
    recent = raw.get("recent", [])
    fresh = [e for e in available if not any(e["id"] in trip for trip in recent[-e["repeat_limits"]["cooldown_expeditions"]:])]
    # With a small night pool prefer the least recently visited eligible encounter.
    if fresh:
        return fresh
    for trip in reversed(recent):
        older = [e for e in available if e["id"] not in trip]
        if older:
            available = older
    return available


def cost(edge, choice):
    return choice["action_cost"].get("stamina", 0) + int(edge.get("sick", False))


def warning(choice):
    outcomes = choice["possible_outcomes"]
    worst = max(o.get("wound", {}).get("hp_loss", 0) for o in outcomes)
    risks = []
    if worst:
        risks.append(f"до −{worst} здоровья")
    for key, label in (("poison","яд"), ("gear_wear","износ"), ("gear_break_risk","поломка"),
                       ("loot_loss_ratio","потеря добычи"), ("supplies_loss","потеря сука"),
                       ("stamina_loss","усталость")):
        if any(key in o for o in outcomes):
            risks.append(label)
    return ("Высокий" if worst >= 18 else "Средний" if risks else "Низкий") + " риск" + (" · " + ", ".join(risks) if risks else "")


def present(char, edge):
    event = catalog.get(edge.get("event"))
    visible = {k: edge[k] for k in ("area","visited","bag","notice","sick","stock")}
    visible.update(hp=char.hp, energy=char.stamina, title=areas[edge["area"]],
                   exhausted=len(edge["visited"]) >= 5 or not pool(char.narrative, edge, char.stamina - 3))
    if event:
        visible["event"] = dict(description=event["text"], title=event["title"],
            sign=" · ".join(event["danger_signs"]),
            choices=[dict(id=c["id"], label=c["label"], stamina_cost=cost(edge,c),
                          risk=warning(c), supplies=c["action_cost"].get("supplies", {}))
                     for c in event["choices"]])
    return visible


def lose(bag, ratio):
    lost = 0
    for code, item in list(bag.items()):
        if item["category"] != "RESOURCE":
            continue
        amount = math.ceil(item["qty"] * ratio)
        item["qty"] -= amount
        lost += amount
        if item["qty"] <= 0:
            bag.pop(code)
    return lost


async def finish(db, char, raw, edge, defeated=False):
    now = int(time.time())
    if defeated:
        # Keep at least one unit when more than one was gathered.
        total = sum(x["qty"] for x in edge["bag"].values() if x["category"] == "RESOURCE")
        left = math.ceil(total * rules["loss_ratio"])
        for code, item in list(edge["bag"].items()):
            if item["category"] == "RESOURCE" and left:
                take = min(left, item["qty"])
                left -= take
                item["qty"] -= take
                if not item["qty"]:
                    del edge["bag"][code]
        char.hp = 1
        raw["recover_until"] = now + rules["recovery_seconds"]
    for code, item in edge["bag"].items():
        await grant_item_to_character(db, char.id, char.hut_id, code, item["category"], item["qty"], item["name"])
    if edge["visited"]:
        raw["recent"] = [*raw.get("recent", []), edge["visited"]][-3:]
        raw["journeys"] = raw.get("journeys", 0) + 1
        raw["poison"] = max(edge.get("poison", 0), raw.get("poison", 0) - 1, 0)
    summary = ", ".join(f"{x['name']} ×{x['qty']}" for x in edge["bag"].values()) or "без добычи"
    prefix = "Ранение. Половина сырья потеряна, отдых 2 мин." if defeated else "Возвращение."
    raw.update(edge=None, rest=now, rest_s=0, rest_h=0, receipt=f"{prefix} {summary}")
    char.biography_log = [*char.biography_log, {"ts":str(now),"text":areas[edge["area"]] + ". " + raw["receipt"]}]


async def inventory(db, char):
    return list((await db.scalars(select(Item).where(Item.owner_char_id == char.id)
                                     .order_by(Item.id).with_for_update())).all())


def stock(items):
    return {k:sum(i.quantity for i in items if i.template_code == k and i.category == ItemCategory.RESOURCE)
            for k in ("dry_branch","bast")}


async def consume(db, items, supplies, optional=False):
    counts = stock(items)
    for code, qty in supplies.items():
        check(optional or counts.get(code,0) >= qty, "Проверь припасы в сумке")
        for item in items:
            if item.template_code == code and item.category == ItemCategory.RESOURCE and qty and item.quantity:
                take = min(item.quantity, qty)
                item.quantity -= take
                qty -= take
                if item.quantity == 0:
                    await db.delete(item)


async def resolve(db, char, raw, edge, choice):
    items = await inventory(db, char)
    await consume(db, items, choice["action_cost"].get("supplies", {}))
    gear = [i for i in items if i.equipped_slot and i.durability > 0]
    tags = {i.category.value.lower() for i in gear}
    if any(i.template_code == "bone_fishing_rod" for i in gear):
        tags.add("hook")
    if stock(items)["bast"]:
        tags.add("rope")
    affinity = min(5, max(0, (char.traits or {}).get(choice.get("trait_affinity"), 0)))
    advantage = .04 * affinity + .2 * bool(tags.intersection(choice.get("equipment_synergy", [])))
    advantage -= .2 * (char.hp < char.max_hp / 3) + .1 * (edge["phase"] == "night")
    options = choice["possible_outcomes"]
    weights = [o["chance"] * (1 + advantage if i == 0 else 1) for i,o in enumerate(options)]
    outcome = random.choices(options, weights=weights)[0]
    notes = []
    for code in outcome.get("loot_gain", []):
        item = edge["bag"].setdefault(code, dict(name=materials[code]["name"], category="RESOURCE", qty=0))
        item["qty"] += 1
        notes.append(item["name"] + " +1")
    # Only successful searches can yield a regional building resource.
    if outcome.get("loot_gain"):
        regional = rules["regional_drops"][edge["area"]]
        candidates = [x for table, codes in regional.items() for x in drops[table] if x["template_code"] in codes]
        bonus = random.choice(candidates)
        if random.random() < bonus["chance"]:
            qty = random.randint(bonus["min_qty"],bonus["max_qty"])
            item = edge["bag"].setdefault(bonus["template_code"], dict(name=bonus["name"], category=bonus["category"], qty=0))
            item["qty"] += qty
            notes.append(f"{item['name']} +{qty}")
    if outcome.get("supplies_loss"):
        await consume(db, items, outcome["supplies_loss"], True)
    before = edge["stock"]
    edge["stock"] = stock(items)
    for key, number in edge["stock"].items():
        if before[key] > number:
            notes.append(f"{materials[key]['name']} −{before[key]-number}")
    if outcome.get("loot_loss_ratio"):
        notes.append(f"Потеряно сырья · {lose(edge['bag'], outcome['loot_loss_ratio'])}")
    wear = outcome.get("gear_wear", {})
    slot = wear.get("slot") or outcome.get("gear_break_risk")
    for item in gear:
        if slot in (item.equipped_slot, item.category.value):
            dmg = min(item.durability, wear.get("amount", item.durability))
            item.durability -= dmg
            notes.append(f"Прочность −{dmg}")
            break
    delta = outcome.get("stamina_restore",0) - outcome.get("stamina_loss",0)
    char.stamina = min(char.max_stamina,max(0,char.stamina + delta))
    if delta:
        notes.append(f"Силы {delta:+}")
    if outcome.get("poison"):
        edge["poison"] = max(edge.get("poison",0), outcome["poison"]["duration_expeditions"])
        edge["sick"] = True
        notes.append("Отравление · действия дороже на 1")
    if outcome.get("wound"):
        loss = outcome["wound"]["hp_loss"]
        char.hp -= loss
        notes.append(f"Рана −{loss}")
    flags = set(raw.get("trail_flags", []))
    flags.update(outcome.get("set_flags", []))
    raw["trail_flags"] = sorted(flags)
    if outcome.get("delayed_effect"):
        effect = outcome["delayed_effect"]
        raw["pending"] = {**raw.get("pending",{}), effect["flag"]:raw.get("journeys",0)+effect["in_expeditions"]}
        notes.append("След проявится позже")
    edge.update(event=None, notice=" · ".join(notes) or choice["label"])
    if char.hp <= 0:
        await finish(db,char,raw,edge,True)


async def advance(db, char, action):
    raw = deepcopy(char.narrative or {})
    edge = raw.get("edge")
    now = int(time.time())
    if not edge:
        check(raw.get("room","izba") == "izba", "Поднимись в сруб")
        check(char.status in {CharacterStatus.IDLE,CharacterStatus.INFIRMARY}, "Сначала заверши текущее дело")
        rest(char,raw,now)
        if action != "rest":
            check(not recovery(raw) and char.status == CharacterStatus.IDLE, "Сначала восстановись у печи")
            area = action.removeprefix("depart:")
            house = await db.get(Hut,char.hut_id)
            check(area in list(areas)[:house.season_chapter], "Открой соответствующий этаж")
            flags = set(raw.get("trail_flags", []))
            pending = dict(raw.get("pending", {}))
            for flag, turn in list(pending.items()):
                if raw.get("journeys",0) >= turn:
                    flags.add(flag)
                    del pending[flag]
            raw.update(trail_flags=sorted(flags), pending=pending)
            from app.domains.hut.service import compute_msk_cycle
            phase = compute_msk_cycle()[0].value.lower()
            edge = dict(area=area, phase=phase, visited=[], bag={}, event=None,
                        stock=stock(await inventory(db,char)), sick=bool(raw.get("poison")),
                        notice="По следам можно идти дальше. Возвращение бесплатно.")
            check(pool(raw,edge,char.stamina-3), "Нет доступных следов. Отдохни или выбери другую тропу.")
            raw["edge"] = edge
    elif action == "home":
        await finish(db,char,raw,edge)
    elif action == "retreat" and edge.get("event"):
        edge.update(event=None,notice="Ты обошёл опасное место.")
    elif edge.get("event"):
        event = catalog[edge["event"]]
        choice = next((c for c in event["choices"] if c["id"] == action),None)
        check(choice, "Выбор недоступен")
        amount = cost(edge, choice)
        check(char.stamina >= amount, "Не хватает сил")
        char.stamina -= amount
        await resolve(db,char,raw,edge,choice)
    else:
        check(action == "explore" and len(edge["visited"]) < 5, "Путь закрыт")
        available = pool(raw,edge,char.stamina-3)
        check(available, "Нет доступных следов. Пора домой.")
        char.stamina -= 3
        event = random.choices(available,weights=[e["weight"] for e in available])[0]
        edge["visited"].append(event["id"])
        edge.update(event=event["id"], notice="")
    raw.update(resident=True, revision=raw.get("revision",0)+1)
    char.narrative = raw
    await db.commit()

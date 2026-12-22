"""Pure authoritative turn resolver for two-player Mire encounters."""
from copy import deepcopy

from . import enemies_063, gatekeeper_063 as boss, gear_062 as gear

ACTIONS = ("attack", "defend", "cover", "distract", "aid", "retreat")
COST = {"attack": 9, "defend": 0, "cover": 8, "distract": 9, "aid": 7, "retreat": 0}
BOSS = boss.ID


def initial(foe, heroes, *, seed=None, balance159=False):
    if len(heroes) != 2 or heroes[0]["id"] == heroes[1]["id"]:
        raise ValueError("two different heroes required")
    if foe == BOSS:
        hp, name = boss.HP, boss.NAME
    elif foe == "bog_wraith":
        p = enemies_063.PROFILES[foe]
        hp, name = p["hp"], p["name"]
    else:
        raise ValueError("unsupported opponent")
    state = dict(foe=foe, name=name, enemyHp=hp, enemyMaxHp=hp, phase=1,
                 intent="brace", heroes=deepcopy(heroes), events=[], round=1,
                 status="active", previousTarget=None, phaseTurn=0)
    # Version belongs to the battle, not to the current process configuration.
    # An old active session keeps its original rules even after rollout.
    if foe == BOSS and balance159:
        state["balance159"] = 1
    for h in state["heroes"]:
        if not 0 < h["hp"] <= h["maxHp"] or not 0 <= h["stamina"] <= h["maxStamina"]:
            raise ValueError("invalid hero vitals")
        h.update(down=False, defeated=False, retreated=False, downRound=None,
                 aidUsed=0, rescued=False, threat=0, weaponWear=0, armorWear=0)
    if foe == BOSS:
        boss.seed_new_attempt(state, seed)
    return state


def standing(h):
    return not (h["down"] or h["defeated"] or h["retreated"])


def equipment_condition(hero):
    kit = hero.get("gearKit")
    if not kit or not gear.is_versioned(kit):
        return None
    snapshot = gear.initial_condition(kit)
    if snapshot["weapon"] is not None:
        snapshot["weapon"] = max(0, snapshot["weapon"] - hero.get("weaponWear", 0))
    gear.armor_wear(kit, snapshot, hero.get("armorWear", 0))
    return snapshot


def action_cost(state, position, action):
    hero = state["heroes"][position]
    kit = hero.get("gearKit")
    snap = equipment_condition(hero)
    if snap is not None:
        base = kit["costs"]["attack"] if action == "attack" else COST[action]
        return gear.stamina_cost(kit,snap,base)
    if state.get("balance159") == 1 and action == "attack":
        return max(7, min(9, int(state["heroes"][position].get("attackCost", COST["attack"]))))
    return COST[action]


def available(state, position):
    h = state["heroes"][position]
    other = state["heroes"][1 - position]
    if state["status"] != "active" or not standing(h):
        return []
    return [a for a in ACTIONS if h["stamina"] >= action_cost(state, position, a)
            and (a not in {"cover", "distract"} or standing(other))
            and (a != "aid" or (
                not other["retreated"] and not other["defeated"]
                and (other["down"] or other["hp"] < other["maxHp"])
                and not (other["down"] and other["rescued"])
                and h["aidUsed"] < h.get("aidCharges", 0)
                and h.get("aidPower", 0) > 0))]


def tactical_hint(state, position):
    if state.get("balance159") != 1 or state["status"] != "active":
        return ""
    if state["intent"] == "heavy":
        return "Замах сорвёт удар. Прикрой напарника или защищайся."
    if state["intent"] == "brace" and state["phase"] == 2:
        return "Палица закрывает цель. Отвлеки, пока товарищ бьёт."
    if state["intent"] == "brace":
        return "Передышка: время ударить или восстановить силы."
    if any(e["type"] == "stagger" and e["target"] == position for e in state["events"]):
        return "Твой удар сорван замахом. Следи за намерением."
    return "Береги силы. При ранении можно безопасно отойти."


def turn(state, actions):
    if state["status"] != "active" or len(actions) != 2:
        raise ValueError("invalid turn")
    for i, action in enumerate(actions):
        choices = available(state, i)
        if (choices and action not in choices) or (not choices and action is not None):
            raise ValueError("unavailable action")
    state = deepcopy(state)
    hs, events = state["heroes"], []
    state["events"] = events
    rnd, phase, intent = state["round"], state["phase"], state["intent"]
    is_boss = state["foe"] == BOSS
    revised = is_boss and state.get("balance159") == 1
    staggered = set()

    def event(kind, actor, target, value):
        events.append(dict(type=kind, actor=actor, target=target, value=value))

    for i, (h, action) in enumerate(zip(hs, actions, strict=True)):
        if not action:
            continue
        h["stamina"] -= action_cost(state, i, action)
        h["threat"] = h["threat"] // 2 + {"attack": 6, "defend": 0, "cover": 4,
                                           "distract": 12, "aid": 3, "retreat": 0}[action]
        event(action, i, 1 - i if action in {"aid", "cover"} else "enemy", 0)
        if action == "retreat":
            h["retreated"] = True
        if action == "defend":
            h["stamina"] = min(h["maxStamina"], h["stamina"] + 12)

    for i, action in enumerate(actions):
        if action != "aid":
            continue
        h, other = hs[i], hs[1-i]
        if other["retreated"]:
            h["stamina"] += action_cost(state, i, "aid")
            continue
        power = h["aidPower"]
        h["aidUsed"] += 1
        healed = min(other["maxHp"] - other["hp"], power)
        other["hp"] += healed
        if other["down"]:
            other.update(down=False, downRound=None, rescued=True)
            event("rescue", i, 1-i, healed)
        else:
            event("heal", i, 1-i, healed)

    # Incoming intent is already public; players may draw or redirect it.
    if intent != "brace" and any(standing(h) for h in hs):
        target = max((i for i in range(2) if standing(hs[i])),
                     key=lambda i: (hs[i]["threat"] +
                                    4 * (hs[i]["hp"] * 2 < hs[i]["maxHp"]) -
                                    3 * (i == state["previousTarget"]), -i))
        # A committed cover/diversion on the announced heavy swing makes
        # room for the partner's attack. Both attacking leaves both exposed.
        protection = next((i for i in range(2) if revised and intent == "heavy"
                           and actions[i] in {"cover", "distract"} and standing(hs[i])
                           and actions[1-i] == "attack"), None)
        if protection is not None:
            target = 1 - protection if actions[protection] == "cover" else protection
        state["previousTarget"] = target
        cover = actions[1-target] == "cover" and standing(hs[1-target])
        receiver = 1-target if cover else target
        values = boss.PHASES[phase] if is_boss else enemies_063.PROFILES[state["foe"]]
        base = getattr(values, intent) if is_boss else values[intent]

        def hit(index, raw, *, splash=False):
            h = hs[index]
            kit = h.get("gearKit")
            snap = equipment_condition(h)
            armor = gear.effective(kit,snap)[1] if snap is not None else max(0, h.get("armor", 0) - h["armorWear"] // 4)
            damage = max(1, raw - armor)
            if actions[index] == "defend":
                damage = max(1, gear.guard_damage(kit,snap,damage) if snap is not None else damage * 2 // 5)
            if actions[index] == "distract":
                damage = max(1, damage * 4 // 5)
            if cover and not splash:
                damage = max(1, damage // 2 if snap is not None and gear.shield_condition(kit,snap) else damage * 2 // 3)
            h["hp"] = max(0, h["hp"] - damage)
            if armor:
                h["armorWear"] += gear.wear_cost(kit,snap,6 if intent == "heavy" else 4) if snap is not None else 2 if intent == "heavy" else 1
            event("hurt", "enemy", index, damage)
            if revised and intent == "heavy" and actions[index] == "attack":
                staggered.add(index)
                event("stagger", "enemy", index, 0)
            if not h["hp"]:
                h.update(down=True, downRound=rnd)
                event("down", "enemy", index, 0)
        hit(receiver, base)
        if revised and intent == "heavy" and all(a == "attack" for a in actions) and standing(hs[1-receiver]):
            # Only the reckless double attack takes the full sweep in the last phase; avoidable on the announced heavy turn, no extra RNG.
            hit(1-receiver, base if phase == 3 else base * (3 if phase == 2 else 2) // 4, splash=True)
        elif is_boss and intent == "heavy" and phase == 3 and protection is None and standing(hs[1-receiver]):
            # Two attacking heroes both stay in the sweep; one defensive
            # action breaks exposure. This rule is specific to co-op.
            splash = base * (3 if all(a == "attack" for a in actions) else 2) // 5
            hit(1-receiver, splash, splash=True)

    for i, action in enumerate(actions):
        h = hs[i]
        if action != "attack" or not standing(h) or i in staggered:
            continue
        kit = h.get("gearKit")
        snap = equipment_condition(h)
        damage = 11 + (2 * gear.effective(kit,snap)[0] // 3) if snap is not None else max(2, h.get("attack", 8) - h["weaponWear"] // 4)
        other = actions[1-i]
        if other == "distract" and standing(hs[1-i]):
            damage += max(2, damage // 3)
        if is_boss and phase == 2 and intent == "brace":
            if revised and other == "distract" and standing(hs[1-i]):
                pass  # The partner pulls the guard away.
            else:
                damage = max(1, damage * (1 if revised and other == "attack" else 2) // 3)
        if intent == "brace" and phase != 2:
            damage += 2
        if snap is not None:
            damage = gear.scale_damage(kit,snap,damage)
        floor = {1: 92, 2: 44, 3: 0}[phase] if is_boss else 0
        actual = min(damage, max(0, state["enemyHp"] - floor))
        state["enemyHp"] -= actual
        if snap is None:
            h["weaponWear"] += 1
        elif snap["weapon"] and actual:
            h["weaponWear"] += min(snap["weapon"],gear.wear_cost(kit,snap,5))
        if actual:
            event("damage", i, "enemy", actual)

    survivors = any(standing(h) for h in hs)
    for i, h in enumerate(hs):
        if h["down"] and not h["defeated"] and (
            not survivors or h["downRound"] < rnd or not state["enemyHp"]
        ):
            h["defeated"] = True
            event("defeated", "enemy", i, 0)
        if standing(h) and actions[i] != "defend":
            recovery = (0 if actions[i] == "attack" else 3) if revised else 2 if actions[i] == "attack" and equipment_condition(h) is not None else 5
            h["stamina"] = min(h["maxStamina"], h["stamina"] + recovery)
    if not state["enemyHp"]:
        state["status"] = "victory"
    elif rnd >= 40 and survivors:
        for h in hs:
            if standing(h):
                h["retreated"] = True
        state["status"] = "retreated"
    elif not survivors:
        state["status"] = "retreated" if all(h["retreated"] for h in hs) else "defeat"
    else:
        if is_boss:
            next_phase = boss.number(state["enemyHp"])
            if next_phase != phase:
                event("phase", "enemy", "enemy", next_phase)
            state["phase"] = next_phase
            state["intent"] = boss.next_intent(state, next_phase, previous=intent)
        else:
            pattern = enemies_063.PROFILES[state["foe"]]["pattern"]
            state["phaseTurn"] += 1
            state["intent"] = pattern[state["phaseTurn"] % len(pattern)]
    state["round"] += 1
    return state

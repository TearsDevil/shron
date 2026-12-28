"""Pure authoritative turn resolver for two-player Mire encounters."""
from copy import deepcopy

from app.domains.world import curse202
from . import enemies_063, gatekeeper_063 as boss, gear_062 as gear, leshy179 as leshy, traits169

ACTIONS = ("attack", "defend", "cover", "distract", "aid", "retreat")
COST = {"attack": 9, "defend": 0, "cover": 8, "distract": 9, "aid": 7, "retreat": 0}
BOSS = boss.ID
# Modest extra HP over the pure solo story profile reflects a larger guard angle
# and group synergy, not the unrelated historical 780-HP autonomous raid.
LESHY_HP = 208
LESHY_ACTIONS = (*ACTIONS[:-1], "free", ACTIONS[-1])
LESHY_COST = {**COST, "free": 4}


def leshy_phase(state):
    floor1, floor2 = (2 * state["enemyMaxHp"] // 3, state["enemyMaxHp"] // 3)
    return 1 if state["enemyHp"] > floor1 else 2 if state["enemyHp"] > floor2 else 3


def leshy_intent(state):
    if any(standing(h) and h.get("rooted") for h in state["heroes"]):
        return "leshy_root_crush"
    if state.get("forcedBreath"):
        return "rest"
    return leshy.pattern_intent(state["leshySeed"], state["phase"], state["phaseTurn"])


def action_ids(state):
    return LESHY_ACTIONS if state.get("foe") == leshy.ID else ACTIONS



def initial(foe, heroes, *, seed=None, balance159=False):
    if len(heroes) != 2 or heroes[0]["id"] == heroes[1]["id"]:
        raise ValueError("two different heroes required")
    if foe == BOSS:
        hp, name = boss.HP, boss.NAME
    elif foe == "bog_wraith":
        p = enemies_063.PROFILES[foe]
        hp, name = p["hp"], p["name"]
    elif foe == leshy.ID:
        hp, name = LESHY_HP, leshy.NAME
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
    if foe == leshy.ID:
        state.update(leshy179=1, leshySeed=int(seed or 0) % 12, teamOpening=False)
        for h in state["heroes"]:
            h.update(rooted=False, opening=False, previousGuard=False, revision=0,
                     leshyClues=leshy.clue_set(h.get("leshyClues")))
        state["intent"] = leshy_intent(state)
    return state


def standing(h):
    return not (h["down"] or h["defeated"] or h["retreated"])


def equipment_condition(hero):
    kit = hero.get("gearKit")
    if not kit or not gear.is_versioned(kit):
        return None
    snapshot = gear.initial_condition(kit)
    if snapshot["weapon"] is not None:
        snapshot["weapon"] = max(0, snapshot["weapon"] - hero.get("weaponWear", 0) - hero.get("magicWear",0))
    if hero.get("magicDisarmed"):snapshot["weapon"]=0
    gear.armor_wear(kit, snapshot, hero.get("armorWear", 0))
    return snapshot


def action_cost(state, position, action):
    hero = state["heroes"][position]
    kit = hero.get("gearKit")
    snap = equipment_condition(hero)
    if state.get("foe") == leshy.ID:
        base = kit["costs"]["attack"] if action == "attack" and snap is not None else LESHY_COST[action]
        note = leshy.CLUE_PRACTICE.get(state.get("intent"))
        if action in ("cover", "distract") and note and note[0] == "tactic_foot" and "tactic_foot" in hero.get("leshyClues", ()):
            base = max(1,base-2)
        return -curse202.combat_stamina(hero.get("curse202",()),-(gear.stamina_cost(kit,snap,base) if snap is not None else base))
    if snap is not None:
        base = kit["costs"]["attack"] if action == "attack" else COST[action]
        return -curse202.combat_stamina(hero.get("curse202",()),-gear.stamina_cost(kit,snap,base))
    if state.get("balance159") == 1 and action == "attack":
        return max(7, min(9, int(state["heroes"][position].get("attackCost", COST["attack"]))))
    return COST[action]


def available(state, position):
    h = state["heroes"][position]
    other = state["heroes"][1 - position]
    if state["status"] != "active" or not standing(h):
        return []
    is_leshy = state.get("foe") == leshy.ID
    rooted = is_leshy and h.get("rooted")
    return [a for a in action_ids(state) if h["stamina"] >= action_cost(state, position, a)
            and (not rooted or a in {"attack", "defend", "free", "retreat"})
            and (a != "free" or rooted or (standing(other) and other.get("rooted")))
            and (a not in {"cover", "distract"} or standing(other))
            and (a != "aid" or (
                not other["retreated"] and not other["defeated"]
                and (other["down"] or other["hp"] < other["maxHp"])
                and not (other["down"] and other["rescued"])
                and h["aidUsed"] < h.get("aidCharges", 0)
                and h.get("aidPower", 0) > 0))]


def tactical_hint(state, position):
    if state.get("foe") == leshy.ID and state["status"] == "active":
        h = state["heroes"][position]
        other = state["heroes"][1-position]
        if h.get("rooted") or (standing(other) and other.get("rooted")):
            return "Освободи корни до следующего натиска. Удар по своим корням или помощь напарника освободят пленника."
        intent = state["intent"]
        tip = {
            "leshy_support": "Отвлеки внимание, пока товарищ обходит опору ударом.",
            "leshy_cleave": "Широкий замах. Защита или прикрытие; отвлечение даёт напарнику окно.",
            "leshy_sweep": "Подсечка. Защищайся или прикрой напарника.",
            "leshy_root_grab": "Землю вспучивает. Защищайся; отвлечение не даст корням схватить товарища.",
            "leshy_stomp": "Тяжёлый шаг. Защита или согласованное отвлечение: двойная атака опасна.",
            "leshy_wood_shards": "От летящих щепок прикроет щит, не стой открыто.",
            "leshy_shatter": "Кора трещит перед рывком. Защита или прикрытие; один отвлекает, второй атакует.",
            "leshy_ravage": "Обвал сучьев. Защита или согласованное отвлечение; береги напарника.",
            "leshy_root_crush": "Освободи корни прямо сейчас.",
            "rest": "Передышка: время для совместного удара или восстановления сил.",
        }[intent]
        if state["phase"]==3 and standing(other):
            if intent=="rest" and not state.get("teamOpening"):
                tip = "Передышка, но кора сомкнулась. Отвлеки Лешего или прикрой союзника на следующем замахе, чтобы открыть трещину."
            elif state.get("teamOpening"):
                tip += " Совместная защита оставила трещину открытой."
        if (note := leshy.CLUE_PRACTICE.get(intent)) and note[0] in h.get("leshyClues", ()):
            tip += " " + note[1]
        elif intent == "rest" and "tactic_pause" in h.get("leshyClues", ()):
            tip += " Наблюдения арки позволят сохранить открытую брешь до следующего хода."
        if state.get("forcedBreath"):
            tip += " Лишённый опоры Леший восстанавливает равновесие."
        if h.get("pauseOpening"):
            tip += " Запомненная передышка оставила окно; новый тяжёлый замах всё ещё опасен."
        return tip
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


def turn(state, actions, *, incantation_effects=None,relic_contacts=None):
    effects=incantation_effects or (None,None)
    if len(effects)!=2 or any(e not in (None,"force","guard","quiet","escape","ward","rally","break") for e in effects):raise ValueError("invalid incantation")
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
    is_leshy = state["foe"] == leshy.ID
    # Fresh openings are usable on this turn, prior openings only for the
    # following hit. A missed window cannot stack.
    prior_open = [bool(h.get("opening")) for h in hs] if is_leshy else [False,False]
    prior_roots = [bool(h.get("rooted")) for h in hs] if is_leshy else [False,False]
    cut_roots = set()
    previous_team_opening = bool(state.get("teamOpening"))
    was_forced_breath = bool(state.pop("forcedBreath", False)) if is_leshy else False
    if is_leshy:
        state["teamOpening"] = False
        for h in hs:
            h["opening"] = False
            h["revision"] = rnd
            h.pop(traits169.NOTICE, None)
    revised = is_boss and state.get("balance159") == 1
    staggered = set()

    def event(kind, actor, target, value):
        events.append(dict(type=kind, actor=actor, target=target, value=value))

    for i, (h, action) in enumerate(zip(hs, actions, strict=True)):
        if not action:
            continue
        h["stamina"] -= action_cost(state, i, action)
        h["threat"] = h["threat"] // 2 + {"attack": 6, "defend": 0, "cover": 4,
                                           "distract": 12, "aid": 3, "retreat": 0, "free": 3}[action]
        if action != "free":  # actual root target is resolved below
            event(action, i, 1 - i if action in {"aid", "cover"} else "enemy", 0)
        if action == "retreat":
            h["retreated"] = True
            if is_leshy:
                h["rooted"] = False
        if action == "defend":
            h["stamina"] = min(h["maxStamina"], h["stamina"] + curse202.combat_recovery(h.get("curse202",()),12))

    if is_leshy:
        # Simultaneous liberation happens before the announced root crush.
        # A rooted strike cuts the root, never also the boss; freeing costs
        # stamina and is an alternative even with a broken weapon.
        for i, action in enumerate(actions):
            if action == "free":
                target = 1-i if prior_roots[1-i] and standing(hs[1-i]) else i
                if hs[target].get("rooted"):
                    hs[target]["rooted"] = False
                    event("free", i, target, 0)
                else:
                    # No double cost for two players freeing the same hero.
                    hs[i]["stamina"] = min(hs[i]["maxStamina"], hs[i]["stamina"] + action_cost(state,i,"free"))
            elif action == "attack" and prior_roots[i]:
                cut_roots.add(i)
                if hs[i].get("rooted"):
                    hs[i]["rooted"] = False
                    event("free", i, i, 0)
                    kit, snap = hs[i].get("gearKit"), equipment_condition(hs[i])
                    if snap is not None and snap.get("weapon"):
                        hs[i]["weaponWear"] += min(snap["weapon"], curse202.combat_wear(hs[i].get("curse202",()),gear.wear_cost(kit,snap,3)))
                    elif snap is None:
                        hs[i]["weaponWear"] += 1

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
            if is_leshy:
                other["rooted"] = False
            event("rescue", i, 1-i, healed)
        else:
            event("heal", i, 1-i, healed)

    # Incoming intent is already public; players may draw or redirect it.
    if is_leshy:
        _leshy_reply(state, actions, prior_open, cut_roots, staggered, event,effects,relic_contacts)
    elif intent != "brace" and any(standing(h) for h in hs):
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
            if relic_contacts is not None and snap is not None and raw>0:
                relic_contacts[index]=any(p["slot"]=="OFF_HAND" and p["contribution"]>0 for p in gear.armor_pieces(kit,snap)) or bool(gear.shield_condition(kit,snap) and (actions[index]=="defend" or cover and not splash))
            damage = max(1, raw - armor)
            if actions[index] == "defend":
                damage = max(1, gear.guard_damage(kit,snap,damage) if snap is not None else damage * 2 // 5)
            if actions[index] == "distract":
                damage = max(1, damage * 4 // 5)
            if cover and not splash:
                damage = max(1, damage // 2 if snap is not None and gear.shield_condition(kit,snap) else damage * 2 // 3)
            if effects[index] in ("guard","ward"):damage=max(0,damage-4)
            damage=curse202.combat_damage(h.get("curse202",()),damage)
            h["hp"] = max(0, h["hp"] - damage)
            if armor:
                h["armorWear"] += curse202.combat_wear(h.get("curse202",()),gear.wear_cost(kit,snap,6 if intent == "heavy" else 4) if snap is not None else 2 if intent == "heavy" else 1)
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
        if action != "attack" or not standing(h) or i in staggered or i in cut_roots:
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
        if is_leshy:
            damage = _leshy_damage(state, i, actions, prior_open[i], previous_team_opening, damage, snap)
        if snap is not None:
            damage = gear.scale_damage(kit,snap,damage)
        floor = ({1: 92, 2: 44, 3: 0}[phase] if is_boss else
                 (2 * state["enemyMaxHp"] // 3, state["enemyMaxHp"] // 3, 0)[phase-1] if is_leshy else 0)
        if damage>0 and effects[i]=="force":damage+=3
        elif damage>0 and effects[i]=="break" and (prior_open[i] or previous_team_opening):damage+=5
        actual = min(damage, max(0, state["enemyHp"] - floor))
        state["enemyHp"] -= actual
        if snap is None:
            h["weaponWear"] += 1
        elif snap["weapon"] and actual:
            h["weaponWear"] += min(snap["weapon"],curse202.combat_wear(h.get("curse202",()),gear.wear_cost(kit,snap,4 if is_leshy else 5)))
        if actual:
            event("damage", i, "enemy", actual)

    survivors = any(standing(h) for h in hs)
    for i, h in enumerate(hs):
        if h["down"] and not h["defeated"] and (
            not survivors or h["downRound"] < rnd or not state["enemyHp"]
        ):
            h["defeated"] = True
            event("defeated", "enemy", i, 0)
        if standing(h) and effects[i] in ("quiet","escape","rally") and intent not in ("brace","rest"):h["stamina"]=min(h["maxStamina"],h["stamina"]+(4 if effects[i]=="rally" else 3))
        if standing(h) and actions[i] != "defend":
            recovery = (3 if actions[i] == "attack" and intent == "rest" else 0 if actions[i]=="attack" else 3) if is_leshy else (0 if actions[i] == "attack" else 3) if revised else 2 if actions[i] == "attack" and equipment_condition(h) is not None else 5
            h["stamina"] = min(h["maxStamina"], h["stamina"] + curse202.combat_recovery(h.get("curse202",()),recovery))
    if is_leshy:
        for i,h in enumerate(hs):
            if actions[i] != "attack":
                # Discard stale special-property counter windows; armed
                # guard can only be used by that hero on the immediately next turn.
                if actions[i] != "defend":
                    h.pop(traits169.ARMED,None)
            h["previousGuard"] = actions[i]=="defend" and intent!="rest"
            h["pauseOpening"] = bool(standing(h) and intent=="rest" and "tactic_pause" in h.get("leshyClues",())
                                      and (phase!=3 or previous_team_opening))
            if h["pauseOpening"]:
                h["opening"] = True
            if h.get(traits169.NOTICE):
                event("trait", i, i, 0)
    if not state["enemyHp"]:
        state["status"] = "victory"
    elif rnd >= (52 if is_leshy else 40) and survivors:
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
        elif is_leshy:
            next_phase = leshy_phase(state)
            state["phaseTurn"] += 0 if was_forced_breath else 1
            if next_phase != phase:
                state["phaseTurn"] = 0
                event("phase", "enemy", "enemy", next_phase)
            state["phase"] = next_phase
            state["intent"] = leshy_intent(state)
        else:
            pattern = enemies_063.PROFILES[state["foe"]]["pattern"]
            state["phaseTurn"] += 1
            state["intent"] = pattern[state["phaseTurn"] % len(pattern)]
    state["round"] += 1
    return state



def _leshy_reply(state, actions, prior_open, cut_roots, staggered, event,effects=(None,None),relic_contacts=None):
    """Team resolution of the same public Leshy intents as solo.

    Enemy chooses a real standing hero; root crush specifically pursues a
    captive. All mitigation, equipment wear and property uses are committed
    in the existing duo turn, never sent by the clients.
    """
    hs, intent, phase, rnd = state["heroes"],state["intent"],state["phase"],state["round"]
    if intent == "rest" or not any(standing(h) for h in hs):
        return
    captive = [i for i in range(2) if standing(hs[i]) and hs[i].get("rooted")]
    if intent == "leshy_root_crush" and not captive:
        # A weapon can sever a captive root, but attacking it in the crush
        # trades health and time. Only deliberate freeing opens the way
        # safely. This applies also to two blindly swinging heroes.
        for i in cut_roots:
            h=hs[i]
            kit,snap=h.get("gearKit"),equipment_condition(h)
            armor=gear.boss_body_armor166(kit,snap) if snap is not None else max(0,h.get("armor",0)-h["armorWear"]//4)
            damage=max(1,leshy.INTENTS[intent][2]//2-armor)
            damage=curse202.combat_damage(h.get("curse202",()),damage)
            h["hp"]=max(0,h["hp"]-damage)
            event("hurt","enemy",i,damage)
            if not h["hp"]:
                h.update(down=True,downRound=rnd,rooted=False)
                event("down","enemy",i,0)
        if any(a=="free" for a in actions):
            for i,h in enumerate(hs):
                if standing(h) and i not in cut_roots:
                    h["opening"] = True
            event("opening", "enemy", "enemy", 0)
        return
    targets = captive if intent == "leshy_root_crush" else [i for i in range(2) if standing(hs[i])]
    target = max(targets,key=lambda i:(hs[i]["threat"]+4*(hs[i]["hp"]*2<hs[i]["maxHp"])
                                      -3*(i==state["previousTarget"]),-i))
    state["previousTarget"] = target
    # The partner can consciously redirect a swing or intercept it. No effect
    # if they have already retreated, are down or were rooted at validation.
    cover = actions[1-target]=="cover" and standing(hs[1-target])
    receiver = 1-target if cover else target
    raw = leshy.INTENTS[intent][2]
    heavy = intent in leshy.HEAVY_TELLS
    planned = next((i for i in range(2) if actions[i]=="distract" and standing(hs[i])
                    and actions[1-i]=="attack" and 1-i not in cut_roots),None)
    planned_cover = next((i for i in range(2) if actions[i]=="cover" and standing(hs[i])
                      and actions[1-i]=="attack" and 1-i not in cut_roots),None)
    if planned is not None and intent != "leshy_root_crush":
        receiver = planned
        cover = False
    elif planned_cover is not None and intent != "leshy_root_crush":
        # A guard can stand in the arc while the attacking ally reaches the
        # exposed roots, regardless of whom threat would otherwise select.
        receiver = planned_cover
        cover = True
    def hit(index, damage, *, splash=False):
        h = hs[index]
        kit, snap = h.get("gearKit"), equipment_condition(h)
        armor = gear.boss_body_armor166(kit,snap) if snap is not None else max(0,h.get("armor",0)-h["armorWear"]//4)
        if relic_contacts is not None and snap is not None and damage>0 and gear.shield_condition(kit,snap):
            relic_contacts[index]=actions[index]=="defend" or cover and not splash
        after = max(1,damage-armor)
        correct = False
        if actions[index] == "defend":
            after = max(1,gear.guard_damage(kit,snap,after) if snap is not None else after*2//5)
            correct = True
            if snap is not None:
                traits169.arm_guard(h,kit,snap)
        elif actions[index]=="distract":
            # Drawing a threatening line away is a risk, not invulnerability.
            # Evidence allows earlier shift from the support / swing.
            after = max(1, after*(2 if planned is not None else 3)//4)
            correct = True
        elif cover and not splash:
            after = max(1,after*(2 if snap is not None and gear.shield_condition(kit,snap) else 3)//5)
            correct = True
        if effects[index] in ("guard","ward"):after=max(0,after-4)
        if after and armor:
            h["armorWear"] += curse202.combat_wear(h.get("curse202",()),gear.wear_cost(kit,snap,5 if heavy else 3) if snap is not None else 2 if heavy else 1)
        after=curse202.combat_damage(h.get("curse202",()),after)
        h["hp"] = max(0,h["hp"]-after)
        event("hurt","enemy",index,after)
        if heavy and actions[index]=="attack":
            staggered.add(index)
            event("stagger","enemy",index,0)
        if not h["hp"]:
            h.update(down=True,downRound=rnd,rooted=False)
            event("down","enemy",index,0)
            return
        if correct:
            h["opening"] = True
            event("opening",index,"enemy",0)
        if intent=="leshy_root_grab" and not correct:
            h["rooted"] = True
            event("root","enemy",index,0)
            h["stamina"] = max(0,h["stamina"]-3)
    hit(receiver,raw)
    # A huge arc punishes both reckless attackers; a dedicated protector or
    # diversion interrupts exposure. Later phase has larger reach, not RNG.
    if (heavy or (phase==3 and intent=="leshy_sweep")) and all(a=="attack" for a in actions) and standing(hs[1-receiver]):
        # By phase III the shattered branches rake the whole fighting arc;
        # standing together and blindly swinging exposes both to the sweep.
        hit(1-receiver,raw,splash=True)
    protector = planned if planned is not None else planned_cover
    if protector is not None and standing(hs[protector]) and standing(hs[1-protector]) and intent != "leshy_root_crush":
        hs[1-protector]["opening"] = True
        state["teamOpening"] = True
        event("opening",protector,"enemy",0)
        if (intent=="leshy_support" and actions[protector]=="distract"
                and "tactic_trees" in hs[protector].get("leshyClues",())
                and not state.get("supportInsightSpent")):
            state.update(forcedBreath=True,supportInsightSpent=True)


def _leshy_damage(state,index,actions,prior_open,previous_team_opening,damage,snap):
    """Damage from a real weapon/real windows; no reward for clicking in roots."""
    h, intent = state["heroes"][index],state["intent"]
    kit = h.get("gearKit")
    opening = prior_open or h.get("opening") or intent=="rest"
    closed_bark = False
    if state["phase"]==3 and standing(state["heroes"][1-index]):
        # A short deliberate coordinated counter, not just previous
        # personal defence, keeps damaged roots exposed into the breath.
        # When only one hero remains, the solo opening cadence still works.
        opening = ((intent=="rest" and previous_team_opening)
                   or (actions[1-index] in {"cover","distract"} and state.get("teamOpening"))
                   or (h.get("pauseOpening") and intent not in leshy.HEAVY_TELLS and intent not in ("rest","leshy_root_grab","leshy_root_crush")))
        closed_bark = not opening
    if not opening:
        # The final stance repels uncoordinated impacts even in a breath
        # unless a preceding real cover/diversion cracked the bark.
        damage = 1 if closed_bark else max(1,damage//2) if intent != "leshy_support" else max(1,damage*2//3)
    else:
        damage += 3
    if snap is not None:
        damage=gear.boss_damage166(kit,snap,damage,guarded=not opening)
        damage=traits169.outgoing(h,kit,snap,hit=damage,action="attack",foe=leshy.ID,
            intent=intent,opening=opening,previous_guard=h.get("previousGuard",False),
            enemy_hp=state["enemyHp"],enemy_max=state["enemyMaxHp"],hp=h["hp"],max_hp=h["maxHp"])
    return damage

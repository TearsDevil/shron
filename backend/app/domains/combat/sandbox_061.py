"""Deterministic, isolated training battle. No game inventory or quest writes."""
from __future__ import annotations
from app.domains.combat import hunt_tactics_088 as hunt, traits169, elite226

from copy import deepcopy
from app.domains.world import curse202
from app.domains.combat import enemies_063, gatekeeper_063, gear_062, supplies_062, wear222

KEY = "_combat061"
# Only new native Mire/hunt encounters can opt in; the teaching engine,
# Gatekeeper campaign and older saved battles retain their original rules.
ATTR_VERSION = "attributes225"
ATTR_TURN = "_effectiveAttributes225"

def contextual_attributes(state):
    if (state.get(ATTR_VERSION)==1 and state.get("enemyProfile") in enemies_063.PROFILES
            and gear_062.is_versioned(state.get("loadout") or {})):
        return state.get(ATTR_TURN, {})
    return {}

TURN_LIMIT = 30
ENEMY_HP = 110
TONICS = 2
REWARD = {"code": "combat061_training_mark", "name": "Знак учебного боя", "quantity": 1}
ACTION_IDS = ("start", "attack", "heavy", "guard", "dodge", "tonic", "retreat")
ACTIVE = ACTION_IDS[1:]
COST = {"start": 0, "attack": 7, "heavy": 22, "guard": 0, "dodge": 12, "tonic": 0, "retreat": 0, "use": 0}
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
    armor = max((i for i in equipped if i.category == "ARMOR" and getattr(i,"template_code",None) != "ridge_wind_cloak"),
                key=lambda i: (i.quality_score, i.durability), default=None)
    condition = lambda item: max(1, min(100, 100 * item.durability // max(1, item.max_durability)))
    return {**BASE_LOADOUT,
            "power": max(0, min(5, weapon.quality_score // 15)) if weapon else 0,
            "armor": max(0, min(5, armor.quality_score // 17)) if armor else 0,
            "weaponCondition": condition(weapon) if weapon else None,
            "armorCondition": condition(armor) if armor else None}


def initial(loadout=None, enemy_profile="pressure"):
    loadout = dict(loadout or BASE_LOADOUT)
    rules = loadout.get("rules", 61)
    if rules != 62:
        enemy_profile = "pressure"
    doctrine = (gatekeeper_063.DOCTRINE if enemy_profile == gatekeeper_063.ID else
                enemies_063.PROFILES.get(enemy_profile) or gear_062.DOCTYPE[enemy_profile])
    return {"revision": 0, "status": "ready", "round": 0, "hp": loadout["hp"],
            "stamina": loadout["stamina"], "tonics": TONICS if rules == 61 else 0,
            "enemyHp": doctrine["hp"] if rules == 62 else ENEMY_HP,
            "intent": doctrine["pattern"][0] if rules == 62 else "strike", "pose": "idle",
            "lastEvent": None, "rewardEarned": False, "rules": rules, "enemyProfile": enemy_profile,
            "reward": None, "loadout": loadout, "effect": None, "poison": 0, "selectedSupplies": {}, "turnEvents": [],
            "condition": {"weapon": loadout.get("weaponCondition"), "armor": loadout.get("armorCondition")}}


def action_cost(state, action):
    base = state["loadout"].get("costs", {}).get(action, COST[action])
    if gear_062.is_versioned(state["loadout"]):
        base=gear_062.stamina_cost(state["loadout"], state.get("condition") or {}, base)
    if action == "dodge":
        base=max(1,base-min(2,contextual_attributes(state).get("dexterity",0)//6))
    return -curse202.combat_stamina(state.get("curse202",()),-base)


def action_ids(state):
    if state["status"] != "active":
        return ("start",)
    return tuple(a for a in ACTIVE if a != "tonic") if state.get("rules", 61) == 62 else ACTIVE


def reason(state, action):
    if action not in action_ids(state):
        return "Сейчас это действие недоступно"
    if action_cost(state, action) > state["stamina"]:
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
    effects = [{"id": effect, "label": EFFECTS[effect], "turnsRemaining": 1}] if effect else []
    if state.get("poison", 0) > 0 and state["status"] == "active":
        effects.append({"id": "poisoned", "label": "Отравление", "turnsRemaining": state["poison"]})
    is_062 = state.get("rules", 61) == 62
    key = state.get("enemyProfile", "pressure")
    ordinary = enemies_063.PROFILES.get(key) if is_062 else None
    story = is_062 and key == gatekeeper_063.ID
    options = gear_062.doctrines() + enemies_063.choices()
    profile = None if story else next(p for p in options if p["id"] == key)
    doctrine = gatekeeper_063.DOCTRINE if story else ordinary or gear_062.DOCTYPE[key]
    if state.get("curse", 0) and state["status"] == "active":
        effects.append({"id":"cursed", "label":"Морок: восстановление сил снижено", "turnsRemaining":state["curse"]})
    payload = {"revision": state["revision"], "status": state["status"], "round": state["round"],
            "player": {"hp": state["hp"], "maxHp": state["loadout"]["hp"],
                       "stamina": state["stamina"], "maxStamina": state["loadout"]["stamina"],
                       "tonics": state["tonics"],
                       "effects": effects,
                       "condition": {key: (state.get("condition") or {}).get(key) for key in ("weapon", "armor")}},
            "enemy": {"id": key if ordinary else "gatekeeper", "name": doctrine.get("name","Гатейник"), "hp": state["enemyHp"],
                      "maxHp": doctrine["hp"] if is_062 else ENEMY_HP,
                      "pose": state["pose"], "intent": {"id": state["intent"], "label": doctrine.get("labels", {}).get(state["intent"], TELEGRAPH[state["intent"]])}},
            "actions": [{"id": a, "label": NAMES[a], "cost": action_cost(state,a), "enabled": (why := reason(state, a)) is None,
                         **({"reason": why} if why else {})}
                        for a in action_ids(state)],
            "lastEvent": state["lastEvent"], **({traits169.NOTICE: state[traits169.NOTICE]} if state.get(traits169.NOTICE) else {}), "reward": deepcopy(state["reward"]),
            "turnEvents": deepcopy(state.get("turnEvents", [])), "enemyProfiles": options}
    if story:
        label, hint = gatekeeper_063.telegraph(state)
        payload["enemy"]["intent"]["label"] = label
        payload["enemy"]["phase"] = gatekeeper_063.phase_info(state)
        payload["enemy"]["tacticHint"] = hint
        payload["enemy"]["opening"] = bool(state.get("opening", False) and state["status"] == "active")
        payload["enemyProfiles"] = []
        payload["loadout"] = gear_062.show(state["loadout"], state["condition"], boss166=True)
        if state["loadout"].get("preparation166") and state["intent"] == "heavy":
            payload["enemy"]["tacticHint"] += " Замах сорвёт твою атаку."
    elif is_062:
        if state["status"] == "active":
            openings = state.get("opening", False)
            payload["enemy"]["tacticHint"] = (
                ("Щит смещён: бей сбоку сильным ударом." if gear_062.effective(state["loadout"], state["condition"])[2] == "blunt" else "Щит смещён: открыт бок.") if openings else
                "Под щитом береги силы. Сильный неколющий удар вызовет контратаку." if profile["id"] == "bulwark" and state["intent"] == "brace" else
                ("Уклонись: щит откроет бок." if state.get("flankPrepared") else "Уклонись от замаха; брешь даёт предварительная защита.") if profile["id"] == "bulwark" and state["intent"] == "heavy" else
                "Страж открыт после движения." if state["intent"] == "strike" else
                "Прикройся или уклонись." if state["intent"] == "heavy" else
                "Сильный удар пробивает защиту."
            )
            if ordinary:
                payload["enemy"]["tacticHint"] = ("Брешь открыта на один ход." if openings else
                  ordinary["hints"].get(state["intent"], "Бей, когда выбранный риск оправдан."))
            payload["enemy"]["opening"] = bool(openings)
        payload["loadout"] = gear_062.show(state["loadout"], state["condition"])
        payload["enemy"]["profile"] = profile
    if hunt.live(state, key) or elite226.live(state, key):
        payload["enemy"]["tacticHint"] = hunt.hint(key,state["intent"],bool(state.get("opening")))
        payload["enemy"]["opening"] = bool(state.get("opening"))
    return payload


def _record(state, kind, target, **data):
    events = state["turnEvents"]
    revision = state["revision"]
    events.append({"id": f"{revision}:{len(events)}", "revision": revision, "type": kind, "target": target, **data})


def _movement(state, kind, target, before, after, **data):
    if before != after:
        _record(state, kind, target, amount=abs(after-before), before=before, after=after, **data)


def _set_meter(state, meter, value, kind, target, **data):
    before = state.get(meter, 0)
    if meter=="hp" and target=="player" and kind=="damage":value=max(0,before-curse202.combat_damage(state.get("curse202",()),max(0,before-value)))
    state[meter] = value
    _movement(state, kind, target, before, value, **data)


def _armor_hit(state, stats, condition, amount, *, is_062, source):
    amount=curse202.combat_wear(state.get("curse202",()),amount)
    if is_062:
        for changed in gear_062.armor_wear(stats, condition, gear_062.wear_cost(stats, condition, amount)):
            _movement(state, "wear", "item", changed["before"], changed["after"],
                      source=source, slot=changed["slot"], code=changed["code"])
    elif condition["armor"] is not None:
        before = condition["armor"]
        condition["armor"] = max(0, before - amount)
        _movement(state, "wear", "item", before, condition["armor"], source=source, slot="armor")


def advance(state, action, loadout=None, enemy_profile="pressure", consumable=None, debit=None, *, enemy_seed=None, incantation_effect=None):
    """Return one new state. A failed action never mutates its input."""
    if incantation_effect not in (None,"force","guard","quiet","escape","ward","rally","break"):
        raise InvalidAction("Неизвестный наговор")
    why = supplies_062.reason(state, consumable) if action == "use" else reason(state, action)
    if why:
        raise InvalidAction(why)
    nxt = deepcopy(state)
    nxt.pop(ATTR_TURN, None)
    nxt["revision"] += 1
    nxt["turnEvents"] = []
    nxt.pop(traits169.NOTICE,None)
    nxt.pop(wear222.HIT,None)
    if action == "start":
        name = enemies_063.PROFILES.get(enemy_profile, {}).get("name")
        fresh = initial(loadout, enemy_profile)
        fresh.update(revision=nxt["revision"], status="active", round=1,
                     rewardEarned=nxt["rewardEarned"], lastEvent=(f"Противник: {name}. Следи за намерением." if name else "Гатейник преградил путь. Следи за его замахом."))
        if fresh["enemyProfile"] == gatekeeper_063.ID:
            gatekeeper_063.seed_new_attempt(fresh, enemy_seed)
            if fresh["intent"] == "heavy":
                fresh["pose"] = "warning"
        return fresh
    if action == "retreat":
        notice = "Отступление. Награды за этот бой нет."
        if state.get("rules") == 62:
            notice += " Использованные припасы не возвращаются."
        nxt.update(status="retreated", pose="idle", effect=None, lastEvent=notice)
        return nxt

    intent = state["intent"]
    stats = state["loadout"]
    condition = nxt.setdefault("condition", {"weapon": None, "armor": None})
    is_062 = state.get("rules", 61) == 62
    profile = state.get("enemyProfile", "pressure")
    ordinary = enemies_063.PROFILES.get(profile) if is_062 else None
    name = ordinary["name"] if ordinary else "Гатейник"
    mechanic = ordinary["mechanic"] if ordinary else None
    story = is_062 and profile == gatekeeper_063.ID
    phase_num = gatekeeper_063.number(state["enemyHp"]) if story else None
    phase = gatekeeper_063.PHASES[phase_num] if story else None
    enemy_stats = (gatekeeper_063.DOCTRINE if story else ordinary or gear_062.DOCTYPE[profile]) if is_062 else None
    braced = intent == "brace" and phase_num != 3
    story_open = story and phase_num == 3 and intent == "brace"
    if is_062:
        power, armor, damage_type = gear_062.effective(stats, condition)
        if story and stats.get("preparation166"):
            armor = gear_062.boss_body_armor166(stats, condition)
    else:
        power = condition_bonus(stats["power"], condition["weapon"])
        armor = condition_bonus(stats["armor"], condition["armor"])
        damage_type = "blunt"
    old_effect = state.get("effect")
    flank = bool(is_062 and profile == "bulwark" and state.get("opening") and intent == "brace")
    nxt["opening"] = bool(is_062 and profile == "bulwark" and state.get("flankPrepared") and intent == "heavy" and action == "dodge")
    nxt["flankPrepared"] = bool(is_062 and profile == "bulwark" and intent == "brace" and action == "guard")
    breach = bool(mechanic == "recovery" and state.get("opening"))
    if mechanic == "recovery":
        nxt["opening"] = intent == "heavy" and action == "dodge"
    if story:
        nxt["opening"] = phase_num == 3 and intent == "heavy"
    if state.get("curse"):
        nxt["curse"] = state["curse"] - 1
    nxt["effect"] = {"heavy": "exposed", "guard": "covered"}.get(action)
    enrage = not story and state["enemyHp"] <= (enemy_stats["hp"] if enemy_stats else ENEMY_HP) * .4
    _set_meter(nxt,"stamina",nxt["stamina"]-action_cost(state,action),"stamina","player",source=action)
    dealt = 0
    received = 0
    action_note = ""
    if action == "attack":
        dealt = 11 + power
        if flank and damage_type != "blunt":
            dealt += 4 if damage_type == "slash" else 2
            action_note = "Удар в открытый бок"
        elif intent == "brace" and mechanic == "counter":
            _record(nxt, "dodge", "enemy", amount=dealt, source="hunter")
            dealt, action_note = 0, "Ловчий ушёл от удара"
        elif braced:
            before_brace = dealt
            dealt = dealt - 2 if is_062 and damage_type == "pierce" and (profile == "bulwark" or story) else dealt // 2
            if is_062 and profile == "bulwark" and damage_type == "blunt":
                dealt = max(1, dealt - 2)
            _record(nxt, "block", "enemy", amount=before_brace-dealt, source="brace")
            action_note = f"{name}: защита" if ordinary else "Гатейник прикрылся"
        elif is_062 and damage_type == "slash" and profile == "pressure":
            dealt += 3
        elif phase_num == 1 and intent == "strike" and damage_type == "slash":
            dealt += 6
            action_note = "Быстрая рубка опередила укол"
    elif action == "heavy":
        # The long wind-up is a poor trade against a telegraphed heavy strike.
        dealt = (31 if intent == "brace" else 17 if intent == "strike" else 12) + power
        if phase_num == 1 and intent == "strike":
            dealt = {"pierce": 15, "slash": 10, "blunt": 22}[damage_type] + power
        if flank:
            dealt = {"pierce": 33, "slash": 25, "blunt": 28}[damage_type] + power
            action_note = "Удар в открытый бок"
        elif braced:
            if story:
                dealt = {"pierce": 24, "slash": 16, "blunt": 13}[damage_type] + power
            elif is_062:
                if profile == "bulwark":
                    dealt = {"pierce": 33, "slash": 21, "blunt": 20}[damage_type] + power
                else:
                    dealt = {"pierce": 26, "slash": 23, "blunt": 31}[damage_type] + power
            action_note = "Защита пробита"
    elif action == "use":
        if debit:
            _movement(nxt, "item_debit", "item", debit["before"], debit["after"], code=consumable, source="use")
        old_hp, old_stamina, old_poison = nxt["hp"], nxt["stamina"], nxt.get("poison", 0)
        action_note = supplies_062.apply(nxt, consumable)
        _movement(nxt, "heal", "player", old_hp, nxt["hp"], code=consumable, source="use")
        _movement(nxt, "stamina", "player", old_stamina, nxt["stamina"], code=consumable, source="use")
        _movement(nxt, "poison", "player", old_poison, nxt.get("poison", 0), code=consumable, source="antidote")
    elif action == "tonic":
        recovered = min(28, stats["hp"] - nxt["hp"])
        _set_meter(nxt,"hp",nxt["hp"]+recovered,"heal","player",source="tonic")
        nxt["tonics"] -= 1
        action_note = f"Настой вернул {recovered} здоровья"

    if stats.get(traits169.FLAG):
        nxt["trait169PreviousGuard"]=nxt["revision"] if action=="guard" and intent!="brace" else None
    if action in {"attack", "heavy"} and story_open:
        dealt += {"pierce": 3, "slash": 6, "blunt": 9}[damage_type]
        action_note = "Удар пришёлся на миг, когда Гатейник искал опору"
    if action in {"attack", "heavy"} and breach:
        dealt += 9
        action_note = "Удар пришёлся в брешь после промаха"
    if hunt.live(state, profile) or elite226.live(state, profile):
        dealt, nxt["opening"], hunt_recoil = hunt.rule(profile,intent,action,bool(state.get("opening")),dealt,damage_type)
    else:
        hunt_recoil = 0
    dealt = gear_062.scale_damage(stats, condition, dealt)
    if story and stats.get("preparation166"):
        dealt = gear_062.boss_damage166(stats, condition, dealt, guarded=braced)
        if intent == "heavy" and action in {"attack", "heavy"}:
            dealt = 0  # announced swing interrupts the offensive wind-up
            action_note = "Гатейник сорвал удар замахом. Следовало уклониться или прикрыться."
    dealt = traits169.outgoing(nxt,stats,condition,hit=dealt,action=action,foe=profile,
                              intent=intent,opening=bool(state.get("opening")),previous_guard=(type(state.get("trait169PreviousGuard")) is int and state.get("trait169PreviousGuard")==state["revision"]),
                              enemy_hp=state["enemyHp"],enemy_max=enemy_stats["hp"] if enemy_stats else ENEMY_HP,
                              hp=state["hp"],max_hp=stats["hp"])
    # Same small scale as Keeper/Scribe: actual armed contact only; a
    # failed strike or unusable weapon cannot become a supernatural hit.
    if action in ("attack","heavy") and dealt>0 and condition.get("weapon"):
        dealt+=min(3,contextual_attributes(state).get("strength",0)//6)
    if dealt>0 and action=="heavy":
        if incantation_effect=="force":dealt+=3
        elif incantation_effect=="break" and state.get("opening"):dealt+=5
    _set_meter(nxt,"enemyHp",max(0,nxt["enemyHp"]-dealt),"damage","enemy",source=action)
    if dealt and wear222.KEY in nxt and action in ("attack","heavy"):
        # Persist and charge integer physical units; percentage remains a
        # display/effect threshold, not a second source of inventory debit.
        old_condition=condition["weapon"]
        before,after=wear222.charge(nxt,action)
        if before!=after:
            _record(nxt,"wear","item",before=old_condition,after=condition["weapon"],
                    amount=old_condition-condition["weapon"],source=action,slot="weapon",
                    code=(stats.get("weapon") or {}).get("code"),units222=before-after)
    elif dealt and condition["weapon"] is not None:
        old_condition = condition["weapon"]
        base_wear = 16 if action == "heavy" else 8
        if story and stats.get("preparation166") and stats.get("weaponMaxDurability"):
            # Three actual durability units (six on heavy): a durable crafted
            # haft lasts longer, instead of every weapon losing a fixed percentage.
            max_dur = stats["weaponMaxDurability"]
            base_wear = ((6 if action == "heavy" else 3) * 100 + max_dur - 1) // max_dur
        condition["weapon"] = max(0, old_condition - curse202.combat_wear(state.get("curse202",()),gear_062.wear_cost(stats, condition, base_wear)))
        weapon = stats.get("weapon") or {}
        _movement(nxt,"wear","item",old_condition,condition["weapon"],source=action,slot="weapon",code=weapon.get("code"))
    if not nxt["enemyHp"]:
        nxt.update(status="victory", pose="defeated", effect=None)
        if not ordinary and not story and not nxt["rewardEarned"]:
            nxt["rewardEarned"] = True
            nxt["reward"] = dict(REWARD)
        nxt["lastEvent"] = (f"Победа: {name}." if ordinary else "Гатейник повержен.") + (" Получен знак учебного боя." if nxt["reward"] else "")
        _record(nxt,"victory","enemy")
        return traits169.append_notice(nxt)

    pose = "hurt" if dealt else "idle"
    toxic = 2 if is_062 and nxt.get("poison", 0) else 0
    if toxic:
        _set_meter(nxt,"hp",max(0,nxt["hp"]-toxic),"damage","player",source="poison")
        _set_meter(nxt,"poison",nxt["poison"]-1,"poison","player",source="tick")
    if intent == "brace":
        pose = ("hurt" if dealt else "idle") if story_open else ("hurt" if action == "heavy" else "defend")
        if story and phase_num == 2 and braced and action == "heavy":
            received = max(1, 23 - armor - (4 if old_effect == "covered" else 0))
            _set_meter(nxt, "hp", max(0, nxt["hp"]-received), "damage", "player", source="recoil")
            _armor_hit(nxt, stats, condition, 9, is_062=True, source="recoil")
            pose, action_note = "attack", "Гатейник отбил тяжёлый удар и ответил корневой палицей"
        elif is_062 and profile == "bulwark" and action == "heavy" and damage_type != "pierce" and not flank:
            received = max(1, 34 - armor - (4 if old_effect == "covered" else 0))
            _set_meter(nxt,"hp",max(0,nxt["hp"]-received),"damage","player",source="recoil")
            _armor_hit(nxt, stats, condition, 9, is_062=True, source="recoil")
            pose, action_note = "attack", "Гатейник ответил из-за щита; тяжёлый удар лучше оставить на открытый ход"
        elif mechanic == "counter" and action == "heavy":
            received = max(1, 23 - armor)
            _set_meter(nxt, "hp", max(0, nxt["hp"]-received), "damage", "player", source="counter")
            _armor_hit(nxt, stats, condition, 7, is_062=True, source="counter")
            pose, action_note = "attack", "Ловчий ответил на медленный удар"
    else:
        raw = (getattr(phase, intent) if story else enemy_stats[intent] if enemy_stats else
               29 if intent == "heavy" else 15) + (4 if enrage else 0)
        if is_062 and action == "attack" and not enrage and stats["initiative"] >= 8 and intent == "strike":
            raw -= 2
        if action == "heavy" and intent == "heavy":
            raw += 6
        if old_effect == "exposed":
            raw += 4
        elif old_effect == "covered":
            raw -= 4
        if action == "dodge":
            _record(nxt, "dodge", "player", amount=raw, source="enemy")
            action_note = ("Уход из-под удара открыл брешь" if ordinary or story else
                           "Уход из-под удара открыл бок стража") if nxt["opening"] else "Удалось уйти из-под удара"
            if nxt["opening"] and not story:
                _record(nxt, "opening", "enemy", source="flank", after=1)
        else:
            if action == "guard":
                before_guard = raw
                raw = gear_062.guard_damage(stats, condition, raw)
                _record(nxt, "block", "player", amount=before_guard-raw, source="guard")
                action_note = "Удар сдержан"
                traits169.arm_guard(nxt,stats,condition)
            received = max(1, raw - armor)
            if action=="guard" and incantation_effect in ("guard","ward"):received=max(0,received-4)
            _set_meter(nxt,"hp",max(0,nxt["hp"]-received),"damage","player",source="enemy")
            _armor_hit(nxt, stats, condition, 12 if intent == "heavy" else 7, is_062=is_062, source="enemy")
            if is_062 and profile == "bulwark" and intent == "heavy" and action != "guard":
                _set_meter(nxt,"poison",2,"poison","player",source="enemy")
            if mechanic == "poison" and intent == "heavy" and action != "guard":
                _set_meter(nxt, "poison", 2, "poison", "player", source="enemy")
            if mechanic == "curse" and intent == "heavy":
                drain = 4 if action == "guard" else 13
                drain -= drain * gear_062.trait(stats, condition, "morok_resist_pct") // 100
                drain=traits169.reduction(nxt,stats,condition,"160_bark_ward",drain)
                drain=max(0,drain-min(3,contextual_attributes(state).get("will",0)//6))
                _set_meter(nxt, "stamina", max(0, nxt["stamina"] - drain), "stamina", "player", source="curse")
                if action != "guard":
                    nxt["curse"] = 1
        if not dealt or (received and intent == "heavy"):
            pose = "attack"

    if hunt_recoil and nxt["hp"]:
        _set_meter(nxt,"hp",max(0,nxt["hp"]-max(1,hunt_recoil-armor//2)),"damage","player",source="hunt_counter")
    if not nxt["hp"]:
        notice = ("Поражение. Герой и снаряжение не пострадали; использованные припасы не возвращаются."
                  if is_062 else "Поражение. Герой и настоящие припасы не пострадали.")
        if story:
            notice = "Гатейник удержал шлюз. Отступи в избу, восстановись и попробуй снова: улики сохранены."
        nxt.update(status="defeat", pose="attack", effect=None, lastEvent=notice)
        _record(nxt,"defeat","player")
        return traits169.append_notice(nxt)
    if nxt["round"] >= (gatekeeper_063.TURN_LIMIT if story else TURN_LIMIT):
        nxt.update(status="retreated", pose="idle", effect=None, lastEvent=("Гать скрылась в тумане; бой оставлен позади." if story else "Учебный бой завершён по лимиту ходов."))
        return traits169.append_notice(nxt)
    nxt["round"] += 1
    intents = enemy_stats["pattern"] if enemy_stats else INTENTS
    nxt["intent"] = intents[(nxt["round"] - 1) % len(intents)]
    if elite226.live(nxt, profile):
        nxt["intent"] = elite226.intent(nxt)
    if story:
        new_phase = gatekeeper_063.number(nxt["enemyHp"])
        step = state.get("phaseStep", 0) + 1 if new_phase == phase_num else 0
        nxt["phaseStep"] = step
        phase = gatekeeper_063.PHASES[new_phase]
        # Old in-flight saves have no AI marker and keep the prior schedule.
        if gatekeeper_063.AI_KEY in nxt:
            nxt["intent"] = gatekeeper_063.next_intent(nxt, new_phase, previous=intent)
        else:
            nxt["intent"] = phase.pattern[step % len(phase.pattern)]
        if nxt["opening"]:
            _record(nxt, "opening", "enemy", source="recovery", after=1)
    recovery = 18 if action == "guard" else 5
    if story and stats.get("preparation166") and action == "guard" and intent != "brace":
        recovery = 15  # recovering under the cudgel is less efficient than a safe pause
    if incantation_effect in ("quiet","escape") and action=="dodge" and intent!="brace":recovery+=3
    if incantation_effect=="rally" and action=="guard" and intent!="brace":recovery+=4
    if action=="guard" and intent!="brace":
        recovery+=min(2,contextual_attributes(state).get("endurance",0)//9)
    if state.get("curse"):
        recovery //= 2
    if action=="dodge" and intent!="brace" and nxt["stamina"]+recovery<stats["stamina"] and traits169.activate(nxt,stats,condition,"160_raven_boots"):
        recovery += 2
    recovery=curse202.combat_recovery(state.get("curse202",()),recovery)
    _set_meter(nxt,"stamina",min(stats["stamina"],nxt["stamina"]+recovery),
               "stamina","player",source="recover")
    nxt["pose"] = "warning" if action in {"guard", "dodge"} and nxt["intent"] == "heavy" else pose
    parts = [piece for piece in (action_note, (f"Нанесено урона: {dealt}" if ordinary else f"Урон Гатейнику: {dealt}") if dealt else "",
                                f"Получено урона: {received}" if received else "", f"Отравление: {toxic}" if toxic else "") if piece]
    if story and new_phase != phase_num:
        parts.insert(0, f"Новая фаза: {phase.label}")
    nxt["lastEvent"] = " · ".join(parts) or f"{name} выжидает."
    return traits169.append_notice(nxt)

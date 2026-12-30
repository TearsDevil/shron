"""Dry Ridge battle rules. Pure expedition-local state; no writes or rewards."""
from copy import deepcopy

from .supplies_062 import CATALOG
from . import hunt_tactics_088 as hunt
from . import gear_062 as gear
from . import traits169, leshy179

BOSS = "deaf_bellringer"
LESHY = leshy179.ID
KEEPER = "keeper209"
SCRIBE = "scribe213"
# These profiles are reached only by the admitted native Tikhovodie story.
CITY_SHISHIGA = "city_shishiga268"
CITY_MEASURER = "city_measurer268"
_CITY_PHASES = (
    ("Мера воды", ("city_probe", "thrust", "rest", "city_probe", "feint")),
    ("Мера долга", ("city_chain", "swing", "rest", "city_chain", "brace")),
    ("Последняя мерка", ("city_flood", "rest", "city_chain", "city_flood", "rest")),
)
_SCRIBE_PHASES = (
    ("Чужие имена", ("scribe_mark", "thrust", "rest", "scribe_mark", "feint")),
    ("Печать долга", ("scribe_seal", "swing", "rest", "scribe_seal", "thrust")),
    ("Последняя запись", ("scribe_erase", "rest", "scribe_seal", "scribe_erase", "rest")),
)
_SCRIBE_DEBT = ("scribe_due", "scribe_seal", "rest", "scribe_due", "thrust")
_SCRIBE_PROOF = ("scribe_erase", "rest", "rest", "scribe_erase", "rest")
_KEEPER_PHASES = (
    ("Договор", ("keeper_demand", "thrust", "rest", "keeper_demand", "swing")),
    ("Залог", ("keeper_claim", "swing", "rest", "keeper_claim", "thrust")),
    ("Последний берег", ("keeper_due", "rest", "swing", "keeper_due", "rest")),
)
PROFILES = {
    "slope_wolf": ("Крутовой волк", 42, ("pounce", "circle", "pounce", "rest")),
    "bell_raven": ("Колокольный ворон", 36, ("screech", "dive", "rest", "dive")),
    "boundary_guard": ("Межевой сторож", 54, ("brace", "thrust", "brace", "rest")),
    "frost_wanderer": ("Инеевый странник", 49, ("freeze", "rest", "thrust", "freeze")),
    "lost_watchman": ("Сбитый дозорный", 48, ("thrust", "feint", "feint", "rest")),
    BOSS: ("Глухой Звонарь", 126, ("listen", "swing", "listen", "rest")),
    KEEPER: ("Держатель Весла", 126, _KEEPER_PHASES[0][1]),
    SCRIBE: ("Старый Писарь", 132, _SCRIBE_PHASES[0][1]),
    LESHY: (leshy179.NAME, leshy179.HP, leshy179.PHASES[0][1]),
}
# Story-only profiles never participate in the public Ridge/hunt catalogues.
CITY_PROFILES = {
    CITY_SHISHIGA: ("Шишига Тиховодья", 68, ("pounce", "circle", "rest", "thrust")),
    CITY_MEASURER: ("Мерщик глубины", 108, _CITY_PHASES[0][1]),
}
_ALL_PROFILES = {**PROFILES, **CITY_PROFILES}

_PHASES = (
    ("Поиск по звуку", ("listen", "swing", "listen", "rest")),
    ("Звон над тропой", ("bell", "swing", "bell", "rest")),
    ("Сорванный колокол", ("rampage", "rest", "swing", "rampage", "rest")),
)
_INTENTS = {
    "city_probe": ("Проба глубины", "Мерщик медленно кладёт жердь поперёк кладки.", 16, "flank"),
    "city_chain": ("Натянутая цепь", "Кольца цепи дребезжат, через них выступает вода.", 23, "cover"),
    "city_flood": ("Последняя мерка", "Мерщик поднимает посох, за ним встаёт тёмный вал.", 28, "dodge"),
    "scribe_mark": ("Перо над именем", "Перо скребёт плиту, чернила вытягиваются к ногам.", 16, "flank"),
    "scribe_seal": ("Печать поднимается", "Каменная печать поднимается над столом, из щелей идёт пыль.", 22, "cover"),
    "scribe_due": ("Цепь долга", "Из книги вытягивается тяжёлая железная скоба.", 25, "guard"),
    "scribe_erase": ("Последняя строка", "Писарь резко разворачивает перо к твоей стороне.", 28, "dodge"),
    "keeper_demand": ("Жердь поперёк прохода", "Он медленно перегораживает путь к берегу.", 17, "flank"),
    "keeper_claim": ("Цепь натянулась", "Он подтягивает цепь и заносит жердь.", 22, "cover"),
    "keeper_due": ("Последний взмах", "Он переводит тяжесть на переднюю ногу.", 29, "dodge"),
    "pounce": ("Прыжок со склона", "Укройся от прыжка", 15, "cover"),
    "circle": ("Заходит сбоку", "Смени позицию, пока волк обходит тебя", 8, "flank"),
    "screech": ("Оглушительный крик", "Уйди за камни, чтобы приглушить крик", 7, "cover"),
    "dive": ("Нырок сверху", "Поставь защиту против нырка", 14, "guard"),
    "brace": ("Сомкнутая стойка", "Обойди сбоку: удар спереди слабее", 5, "flank"),
    "thrust": ("Прямой выпад", "Встреть выпад защитой", 13, "guard"),
    "freeze": ("Порыв ледяной пыли", "Останови порыв укрытием", 11, "cover"),
    "feint": ("Обманный замах", "Не стой под ударом: обойди сбоку", 16, "flank"),
    "listen": ("Слушает шаги", "Отвлеки шумом или смени позицию", 14, "lure"),
    "swing": ("Боковой взмах", "Защита принимает удар, обход оставляет его позади", 16, "guard"),
    "bell": ("Готовит звон", "Уйди за камень или отведи удар шумом", 23, "cover"),
    "rampage": ("Удар сорванным колоколом", "Смени угол атаки или спрячься за камнем", 27, "flank"),
    "rest": ("Переводит дух", "Безопасное окно для удара", 0, None),
    **{k: (label, tip, dmg, counters[0] if counters else None)
       for k, (label, tip, dmg, counters) in leshy179.INTENTS.items() if k != "rest"},
}
_LABELS = {
    "attack": "Ударить", "heavy": "Усиленный удар", "guard": "Защититься", "cover": "Укрыться",
    "dodge": "Уклониться", "lure": "Отвлечь шумом", "flank": "Обойти сбоку", "retreat": "Отступить",
}
_COST = {"attack": 3, "heavy": 10, "guard": 0, "cover": 0, "lure": 2, "flank": 4, "retreat": 0}
_HEALS = {key: (CATALOG[key][0], CATALOG[key][2]) for key in ("field_wrap", "tonic")}
_DODGE_INTENTS = frozenset(("pounce", "dive", "thrust", "swing"))
_ROUTES = ("main", "shelter", "ledge")
_MAX_TURNS = 30
# Scoped to new chapter-two story encounters; never retrofit an active battle.
STORY_BALANCE = 153
_STORY_TELLS = {
    "slope_wolf": ("pounce", "Дождись приземления: удар в прыжке слабее, укрытие откроет брешь."),
    "bell_raven": ("dive", "В нырке трудно попасть. Защита откроет брешь."),
    "boundary_guard": ("brace", "Лобовой удар почти бесполезен. Обход откроет брешь."),
    "frost_wanderer": ("freeze", "В ледяной пыли удар слабее. Укрытие сохранит силы и откроет брешь."),
    "lost_watchman": ("feint", "Не бей на ложном замахе: обход откроет брешь."),
}


def _story_tell(state, foe, intent):
    entry = _STORY_TELLS.get(foe)
    return entry[1] if state.get("combatBalance") == STORY_BALANCE and entry and intent == entry[0] else None


def start(foe_id, *, hp, stamina=40, route="main", seed=0, style="balanced", supplies=None, weapon_condition=None, combat_balance=None, gear_loadout=None, leshy_clues=()):
    if foe_id not in _ALL_PROFILES or route not in _ROUTES or style not in ("quick", "balanced", "heavy"):
        raise ValueError("Неизвестный боевой профиль, маршрут или стиль")
    if type(hp) is not int or hp <= 0 or type(stamina) is not int or stamina <= 0 or type(seed) is not int:
        raise ValueError("Недопустимое начальное состояние боя")
    if weapon_condition is not None and (type(weapon_condition) is not int or weapon_condition < 0):
        raise ValueError("Недопустимая прочность оружия")
    kit = {} if supplies is None else supplies
    if not isinstance(kit, dict) or any(k not in _HEALS or type(n) is not int or n < 0 for k, n in kit.items()) or sum(kit.values()) > 3:
        raise ValueError("Недопустимый набор припасов")
    max_hp = _ALL_PROFILES[foe_id][1]
    # New boss has no training-kit/phantom damage path. Existing opponents still
    # accept old unversioned snapshots exactly as before.
    if foe_id in (LESHY, KEEPER, SCRIBE, CITY_MEASURER):
        if not (gear_loadout and gear.is_versioned(gear_loadout)):
            gear_loadout = gear.build_loadout([], gear160=True, preparation166=True)
            weapon_condition = 0
        # Always bind raw condition to the actual versioned kit for this new
        # fight, including simulation/direct callers with no explicit raw value.
        if weapon_condition is None:
            weapon_condition = (gear_loadout.get("weaponMaxDurability") or 0) * (gear_loadout.get("weaponCondition") or 0) // 100
    return {"foe": foe_id, "enemyHp": max_hp, "hp": hp, "maxHp": hp, "stamina": stamina, "maxStamina": stamina,
            "status": "active", "revision": 0, "phase": 1, "phaseTurn": 0, "seed": seed % 12,
            "route": route, "style": style, "weaponCondition": weapon_condition, "readableGuard": True,
            **({"gearKit":deepcopy(gear_loadout), "gearCondition":gear.initial_condition(gear_loadout)}
               if gear_loadout and gear.is_versioned(gear_loadout) else {}),
            **({"combatBalance": STORY_BALANCE} if combat_balance == STORY_BALANCE else {}), "supplies": dict(kit), "opening": False, "noise": 0, "lastEvent": None,
            **({"leshyClues":leshy179.clue_set(leshy_clues), "rooted":False, "rootTurns":0, "openingFrom":None, "leshyRules":179} if foe_id == LESHY else {})}


def _intent(state):
    profile = state["foe"]
    if profile == LESHY:
        return leshy179.intent(state)
    if profile == SCRIBE:
        phase=state["phase"]
        facts=state.get("scribeFacts") or {}
        pattern=_SCRIBE_PHASES[phase-1][1]
        if phase==2 and facts.get("debt"):
            pattern=_SCRIBE_DEBT
        elif phase==3 and facts.get("proof"):
            pattern=_SCRIBE_PROOF
        elif phase==1 and facts.get("betrayed"):
            pattern=("scribe_mark","feint","rest","scribe_mark","thrust")
    elif profile == KEEPER:
        pattern = _KEEPER_PHASES[state["phase"] - 1][1]
    elif profile == CITY_MEASURER:
        pattern = _CITY_PHASES[state["phase"] - 1][1]
    elif profile != BOSS:
        pattern = _ALL_PROFILES[profile][2]
    else:
        pattern = _PHASES[state["phase"] - 1][1]
    offset = (state["seed"] + (state["route"] == "ledge")) % len(pattern)
    return pattern[(offset + state["phaseTurn"]) % len(pattern)]


def _cost(state, action):
    base = {"quick": 3, "balanced": 5, "heavy": 7}[state["style"]] if action == "dodge" else _COST.get(action, 0)
    if state["foe"] == LESHY:
        tell = _intent(state)
        if state.get("rooted") and action == "flank":
            base = 8
        if action in ("dodge", "flank") and tell in leshy179.HEAVY_TELLS and "tactic_foot" in state.get("leshyClues", ()):
            base = max(1, base - 2)
    if state["foe"] in (KEEPER,SCRIBE,CITY_MEASURER,CITY_SHISHIGA) and action in ("dodge","flank"):
        attrs=state.get("cityAttributes" if state["foe"] in (CITY_MEASURER,CITY_SHISHIGA) else "keeperAttributes" if state["foe"]==KEEPER else "scribeAttributes",{})
        base=max(1,base-min(2,attrs.get("dexterity",0)//6))
    if kit := state.get("gearKit"):
        if action in ("attack", "heavy"):
            base = (kit["costs"][action] + 1) // 2
        return gear.stamina_cost(kit, state["gearCondition"], base)
    return base


def _enabled(state, action):
    if state["status"] != "active":
        return False
    if state["foe"] == LESHY and state.get("rooted"):
        if action in ("dodge", "cover", "lure") or (action == "heavy" and not state.get("gearCondition",{}).get("weapon")):
            return False
    if action in _HEALS:
        return state.get("supplies", {}).get(action, 0) > 0 and state["hp"] < state["maxHp"]
    return state["stamina"] >= _cost(state, action)


def view(state):
    foe = state["foe"]
    name, hp, _ = _ALL_PROFILES[foe]
    intent_id = _intent(state)
    label, tip, _, _ = _INTENTS[intent_id]
    phase = state["phase"]
    if foe == LESHY:
        label, tip, _, counters = leshy179.INTENTS[intent_id]
        if clue := leshy179.CLUE_PRACTICE.get(intent_id):
            if clue[0] in state.get("leshyClues", ()):
                tip += " " + clue[1]
        if intent_id == "rest" and "tactic_pause" in state.get("leshyClues", ()):
            tip += " Запомненная пауза оставит брешь ещё на следующий ход; учитывай новый замах."
        if state.get("forcedBreath"):
            tip += " Лишённый опоры Леший вынужден восстановить равновесие."
        if state["opening"] and not state.get("rooted"):
            tip += " Брешь открыта на этот ход. Не игнорируй встречный замах."
        if state.get("rooted") and not state.get("gearCondition",{}).get("weapon"):
            tip = "Корни ограничивают движение. Обход освобождает ногу; без исправного оружия рубка не поможет."
    if hunt.live(state, foe):
        tip = hunt.hint(foe, intent_id, state["opening"])
    if foe == BOSS and (state.get("gearKit") or {}).get("preparation166"):
        if state["opening"] and intent_id != "rest":
            tip += " Брешь позволяет ударить, но не защищает от ответного удара."
        elif intent_id in ("bell", "rampage"):
            tip += " Звон сорвёт неподготовленный удар."
    if foe == BOSS and state.get("readableGuard") and not state["opening"] and intent_id != "rest":
        tip += " Усиленный удар сейчас встретит стойку. Дождись передышки или открой брешь."
    story_tell = _story_tell(state, foe, intent_id)
    if story_tell:
        tip = "Используй брешь: в этот ход удар сильнее, не теряй момент." if state["opening"] else story_tell
    if intent_id in _DODGE_INTENTS:
        tip += " Можно уклониться, если хватит сил."
    labels = {**_LABELS, **{key: label for key, (label, _) in _HEALS.items()
                          if state.get("supplies", {}).get(key, 0) > 0}}
    if foe == LESHY and state.get("rooted"):
        labels.update(flank="Освободить ногу", heavy="Разрушить корень", guard="Перетерпеть сжатие", attack="Ударить (корни мешают)")
    return {"revision": state["revision"], "status": state["status"],
            "enemy": {"id": foe, "name": name, "hp": state["enemyHp"], "maxHp": hp,
                      "phase": {"number": phase, "label": (_PHASES if foe == BOSS else _KEEPER_PHASES if foe == KEEPER else _SCRIBE_PHASES if foe == SCRIBE else _CITY_PHASES if foe == CITY_MEASURER else leshy179.PHASES)[phase-1][0]} if foe in (BOSS, LESHY, KEEPER, SCRIBE, CITY_MEASURER) else None,
                      "intent": {"id": intent_id, "label": label, "tip": tip},
                      **({"barkDamaged": phase == 3} if foe == LESHY else {})},
            "player": {**{k: state[k] for k in ("hp", "maxHp", "stamina", "maxStamina")},
                       "weaponCondition": state.get("weaponCondition"), **({"rooted":bool(state.get("rooted"))} if foe == LESHY else {})},
            "route": state["route"], "noise": state["noise"], "opening": state["opening"], "lastEvent": state["lastEvent"],
            **({traits169.NOTICE:state[traits169.NOTICE]} if state.get(traits169.NOTICE) else {}),
            **({"loadout":gear.show(state["gearKit"],state["gearCondition"],boss166=foe in (BOSS, LESHY, KEEPER, SCRIBE, CITY_MEASURER))} if state.get("gearKit") else {}),
            "actions": [{"id": k, "label": label, "enabled": _enabled(state, k), "cost": _cost(state, k)} for k, label in labels.items()]}


def advance(state, action, *, bell_visual=None, incantation_effect=None, curse_codes=(), intent_override=None, relic_ash=False, relic_evidence=None):
    from app.domains.world import curse202
    # 201 sealed server adapter only; absent on all existing combat calls.
    if incantation_effect not in (None,"force","guard","quiet","escape","ward","rally","break"):
        raise ValueError("Недопустимый наговор")
    if (action not in _LABELS and action not in _HEALS) or not _enabled(state, action):
        raise ValueError("Этот ход недоступен")
    if relic_ash and _cost(state,action)>0 and state["stamina"]<_cost(state,action)+1:
        raise ValueError("Для этого действия не хватает сил из-за зольной жажды")
    actual_intent=_intent(state)
    if intent_override is not None and (state["foe"]!=SCRIBE or action!="guard" or intent_override!="rest" or _INTENTS[actual_intent][2]<=0):
        raise ValueError("Недопустимое изменение хода")
    next_ = deepcopy(state)
    next_["revision"] += 1
    next_.pop(traits169.NOTICE,None)
    assist=next_.pop("scribeAssist",None) if state["foe"]==SCRIBE else None
    if action == "retreat":
        next_.update(status="retreated", lastEvent="Отступление от Капища." if state["foe"] == LESHY else "Отступление от переправы." if state["foe"] == KEEPER else "Отступление от каменной книги." if state["foe"] == SCRIBE else "Отступление от затопленной кладки." if state["foe"] in (CITY_MEASURER,CITY_SHISHIGA) else "Отступление с Гряды.")
        return next_

    intent_id=intent_override or actual_intent
    _, _, incoming, counter = _INTENTS[intent_id]
    foe, phase = state["foe"], state["phase"]
    route = state["route"]
    attack = action in ("attack", "heavy")
    reaction = action == counter or intent_id in (
        {"flank": ("listen", "swing"), "lure": ("bell",), "cover": ("rampage",)}.get(action, ()) if foe == BOSS else ()
    )
    reaction = reaction or (action == "dodge" and intent_id in _DODGE_INTENTS)
    if foe==SCRIBE and assist in {"help","recovery","sacrifice"} and action=="guard":
        reaction=True  # real NPC creates a defensive window, never strikes for hero
    # Knowing the spare winch lets a working shield safely brace once against
    # the chain. No benefit on another tell, without a shield, or on repeats.
    city_winch = (foe == CITY_MEASURER and intent_id == "city_chain" and
                  action == "guard" and state.get("citySpareWinch") is True and
                  not state.get("citySpareWinchSpent") and state.get("gearKit") and
                  gear.shield_condition(state["gearKit"], state["gearCondition"]))
    if city_winch:
        reaction = True
        next_["citySpareWinchSpent"] = True
    is_leshy = foe == LESHY
    rooted = is_leshy and state.get("rooted")
    if is_leshy:
        _, _, incoming, counters = leshy179.INTENTS[intent_id]
        # Correct positional responses, not attacks without preparation.
        reaction = action in counters
        if (intent_id in ("leshy_cleave", "leshy_shatter") and action == "guard"
                and "tactic_foot" in state.get("leshyClues", ())
                and state.get("gearKit") and gear.shield_condition(state["gearKit"],state["gearCondition"])):
            reaction = True  # known direction lets an intact shield create a real opening
        if rooted and action == "heavy":
            reaction = bool(state.get("gearCondition",{}).get("weapon"))
        if rooted:
            attack = False  # effort is spent cutting the roots, never body damage
    # A powerful move against a visibly braced guard is a bad trade; good openings work unarmed.
    condition = state.get("weaponCondition")
    # Keep pre-069 saved fights identical when condition is unknown.
    bonus = {"quick": 0, "balanced": 1, "heavy": 2}[state["style"]] if condition != 0 else 0
    kit = state.get("gearKit")
    kit_condition = next_.get("gearCondition")
    if kit:
        power, armor, damage_type = gear.effective(kit, kit_condition)
        if foe in (BOSS, LESHY, KEEPER, SCRIBE, CITY_MEASURER) and kit.get("preparation166"):
            armor = gear.boss_body_armor166(kit, kit_condition)
        # Keep the original damage scale near the starter weapon; prepared
        # weapons contribute bounded true power rather than the old style bonus.
        bonus = max(0, power - 3)
    hit = ((12 if action == "attack" else 21) + bonus) if attack else 0
    wear = min(condition, curse202.combat_wear(curse_codes,1 if action == "attack" else 2)) if attack and condition else 0
    if wear:
        next_["weaponCondition"] = condition - wear
    if attack and state["opening"]:
        hit += 11
    elif attack and intent_id == "brace":
        hit //= 3
    elif attack and _story_tell(state, foe, intent_id):
        # The recorded stance makes the foe hard to reach, not a larger HP pool.
        # An opening replaces the penalty, even if the next tell is another threat.
        hit = max(1, hit // 2)
    if foe == BOSS and state.get("readableGuard") and action == "heavy" and not state["opening"] and intent_id != "rest":
        hit = min(hit, 9)
    if attack and intent_id == "rest":
        hit += 5
    if is_leshy:
        # New tactical boss uses the same actual gear power/condition and costs
        # as previous fights. An intact bark guard absorbs blind attacks.
        if attack:
            hit = (6 if action == "attack" else 11) + power
            if state["opening"]:
                hit += 5
            elif intent_id == "rest":
                hit += 2
            elif intent_id in leshy179.HEAVY_TELLS or intent_id == "leshy_root_grab":
                hit = 0  # visible wind-up interrupts a blind strike
            else:
                hit = hit // (3 if action == "heavy" else 2)
        else:
            hit = 0
        # Heavy root escape wears the weapon as a real strike into wood.
        if rooted and action == "heavy" and reaction and condition:
            wear = min(condition, curse202.combat_wear(curse_codes,2))
            next_["weaponCondition"] = condition - wear
    if reaction and action in ("flank", "lure") and not is_leshy and foe not in (KEEPER,SCRIBE,CITY_MEASURER):
        hit = 6 + (2 if route == "ledge" and action == "flank" else 0)

    if ((foe == KEEPER and intent_id.startswith("keeper_")) or (foe==SCRIBE and intent_id.startswith("scribe_")) or (foe==CITY_MEASURER and intent_id.startswith("city_"))) and attack and not state["opening"]:
        hit=0  # a disclosed heavy wind-up interrupts blind strikes
    # A shield only witnesses the reply when its actual defensive calculation
    # participates. Guarding a real intent may block ALL hp damage.
    shield_guard = bool(kit and action == "guard" and incoming > 0 and gear.shield_condition(kit,kit_condition))
    if reaction:
        if is_leshy and action == "guard":
            incoming = gear.guard_damage(kit, kit_condition, incoming)
        elif kit and action == "guard" and not gear.shield_condition(kit,kit_condition):
            incoming = (incoming + 3) // 4
        else:
            incoming = 0
    elif action in ("cover", "guard"):
        incoming = gear.guard_damage(kit,kit_condition,incoming) if kit and action=="guard" else (incoming + 2) // 3
        if action == "cover":
            incoming = max(0, incoming - (3 if route == "shelter" else 1))
    elif state["opening"] and (attack or action in _HEALS):
        incoming = (incoming + 1) // 2
        if is_leshy:
            # Opening removes bark, not the next actual attack; the tell must
            # still be respected. The retaliation is moderated only outside
            # the visible heavy wind-up or dangerous root grab.
            incoming = leshy179.INTENTS[intent_id][2] if intent_id in leshy179.HEAVY_TELLS or intent_id == "leshy_root_grab" else incoming
        if foe == BOSS and kit and kit.get("preparation166") and attack:
            incoming = _INTENTS[intent_id][2]
        if foe == CITY_MEASURER and state.get("pressure275") and attack and incoming:
            # Countering opens a shot, but cannot cancel a new wind-up.
            incoming = max(incoming, (4*_INTENTS[intent_id][2]+2)//5 - min(3,state["cityAttributes"]["will"]//3))
    if hunt.live(state, foe):
        hit, tactical_opening, recoil = hunt.rule(foe,intent_id,action,state["opening"],hit,
                                                  damage_type if kit else state.get("huntDamageType") if condition!=0 else "blunt")
        reaction = reaction or tactical_opening
        incoming = max(0, incoming + recoil - (0 if kit else state.get("huntArmor", 0)))
    noise = 2 if action == "heavy" else max(0, state["noise"] - 1)
    if foe == BOSS and intent_id == "listen" and not reaction and action == "heavy":
        incoming += 6 + 2 * state["noise"]
    if kit:
        if foe == BOSS and kit.get("preparation166"):
            # Noise and positioning open a real attack, not phantom weapon damage.
            if reaction and action in ("flank", "lure"):
                hit = 0
            else:
                # The bell's protection absorbs weak hits even after an opening;
                # proper weapon power, rather than a fixed opening bonus, determines impact.
                hit = (6 if action == "attack" else 12) + power + (4 if state["opening"] else 3 if intent_id == "rest" else 0) if attack else 0
                if attack and not state["opening"] and intent_id != "rest" and action == "heavy":
                    hit = min(hit, 9)
                if attack and not state["opening"] and intent_id in ("bell", "rampage"):
                    hit = 0  # the disclosed shock wave interrupts an unprepared attack
        if is_leshy:
            hit = gear.boss_damage166(kit,kit_condition,hit,guarded=not state["opening"] and intent_id!="rest")
        hit = gear.scale_damage(kit,kit_condition,hit)
        if is_leshy and not kit_condition.get("weapon") and hit:
            hit = max(1, hit // 2)
        if foe in (BOSS, KEEPER, SCRIBE, CITY_MEASURER) and not kit_condition.get("weapon") and hit:
            # Unarmed strikes against the bell and armour are particularly weak.
            # Repeated successful cover remains safe but cannot quickly damage the boss.
            hit = max(1, hit // 2)
        hit=traits169.outgoing(next_,kit,kit_condition,hit=hit,action=action,foe=foe,intent=intent_id,
                               opening=state["opening"],previous_guard=(type(state.get("trait169PreviousGuard")) is int and state.get("trait169PreviousGuard")==state["revision"]),
                               enemy_hp=state["enemyHp"],enemy_max=_ALL_PROFILES[foe][1],
                               hp=state["hp"],max_hp=state["maxHp"])
        if kit.get(traits169.FLAG):
            next_["trait169PreviousGuard"]=next_["revision"] if action=="guard" and intent_id!="rest" else None
            if action=="guard" and _INTENTS[intent_id][2]>0:
                traits169.arm_guard(next_,kit,kit_condition)
        if relic_evidence is not None and assist != "sacrifice":
            passive_shield = (incoming > 0 and armor > 0
                              and not (foe in (BOSS, LESHY, KEEPER, SCRIBE, CITY_MEASURER) and kit.get("preparation166"))
                              and any(p["slot"] == "OFF_HAND" and p["contribution"] > 0 for p in gear.armor_pieces(kit,kit_condition)))
            relic_evidence["shield"] = shield_guard or passive_shield
        incoming = max(0,incoming - armor)
        if foe=="slope_wolf" and intent_id=="pounce":
            incoming=traits169.reduction(next_,kit,kit_condition,"160_wolf_coat",incoming,floor=1)
        if assist!="sacrifice" and (incoming or ((is_leshy or foe in (KEEPER,SCRIBE,CITY_MEASURER)) and action == "guard" and _INTENTS[intent_id][2] and gear.shield_condition(kit,kit_condition))):
            gear.armor_wear(kit,kit_condition,curse202.combat_wear(curse_codes,gear.wear_cost(kit,kit_condition,7 if intent_id in ("swing","bell","rampage","pounce","thrust") or (is_leshy and intent_id in leshy179.HEAVY_TELLS) or (foe==SCRIBE and intent_id in ("scribe_due","scribe_erase","scribe_seal")) else 4)))
        if wear:
            max_durability = kit.get("weaponMaxDurability") or 1
            kit_condition["weapon"] = min(kit_condition.get("weapon") or 0, 100*next_["weaponCondition"]//max_durability)
    stamina_delta = {"guard": 7, "cover": 6}.get(action, -_cost(state, action))
    if is_leshy:
        if intent_id in leshy179.HEAVY_TELLS:
            stamina_delta -= 2
        if rooted and not reaction:
            stamina_delta -= 4
        if intent_id == "leshy_root_grab" and not reaction:
            stamina_delta -= 4
    if foe == BOSS and kit and kit.get("preparation166") and intent_id in ("bell", "rampage"):
        # Even a correct move under the ringing bell consumes effort; safe
        # rest/guard windows and real supplies remain available.
        stamina_delta -= 4
    healed = 0
    if action in _HEALS:
        healed = min(_HEALS[action][1], state["maxHp"] - state["hp"])
        next_["supplies"][action] -= 1
    if intent_id == "freeze" and not reaction:
        drain = 4
        if kit:
            drain -= 4 * gear.trait(kit,kit_condition,"chill_resist_pct") // 100
            drain=traits169.reduction(next_,kit,kit_condition,"160_frost_ward",drain)
        stamina_delta -= drain
    if intent_id == "screech" and not reaction:
        stamina_delta -= 3
    if kit and action=="dodge" and reaction and state["stamina"]+stamina_delta < state["maxStamina"] and traits169.activate(next_,kit,kit_condition,"160_raven_boots"):
        stamina_delta += 2
    # Optional bounded effect, after native tactical legality/mitigation but
    # before phase transitions, HP/status and visual receipt. Never turn a blocked
    # native strike into a hit, never add an extra turn, never change baseline.
    if incantation_effect == "force" and action == "heavy" and hit > 0:
        hit += 3
    elif incantation_effect == "guard" and action == "guard" and incoming > 0:
        incoming = max(0, incoming - 4)
    elif incantation_effect == "quiet" and action == "flank":
        noise = max(0, noise - 1)
        if reaction: stamina_delta += 3
    elif incantation_effect == "escape" and action == "flank" and reaction:
        stamina_delta += 3
    elif incantation_effect == "ward" and action == "cover" and incoming > 0:
        incoming = max(0, incoming - 4)
    elif incantation_effect == "rally" and action == "guard" and reaction:
        stamina_delta += 4
    elif incantation_effect == "break" and action == "heavy":
        if rooted and reaction: stamina_delta += 4
        elif state["opening"] and hit > 0: hit += 5
    if foe in (KEEPER,SCRIBE,CITY_MEASURER,CITY_SHISHIGA):
        attrs=state.get("cityAttributes" if foe in (CITY_MEASURER,CITY_SHISHIGA) else "keeperAttributes" if foe==KEEPER else "scribeAttributes") or {}
        if attack and hit>0:hit+=min(3,attrs.get("strength",0)//6)
        if incoming and intent_id in ("keeper_claim","keeper_due","scribe_seal","scribe_due","scribe_erase"):incoming=max(0,incoming-min(3,attrs.get("will",0)//6))
        if action in ("guard","cover") and reaction:stamina_delta+=min(2,attrs.get("endurance",0)//9)
    if foe==SCRIBE and action=="guard":
        if assist=="sacrifice":incoming=0
        elif assist in {"help","recovery"}:incoming=max(0,incoming-4)
        elif assist=="betrayal" and _INTENTS[intent_id][2]>0:
            incoming+=3  # broken defense window from actual companion action
    incoming=curse202.combat_damage(curse_codes,incoming)
    paid_with_recovery=relic_ash and _cost(state,action)>0 and stamina_delta>=0
    stamina_delta=curse202.combat_stamina(curse_codes,stamina_delta)
    if paid_with_recovery:stamina_delta-=1
    if relic_evidence is not None:relic_evidence["axe"] = bool(attack and hit>0 and state["enemyHp"]>0)
    next_.update(enemyHp=max(0, state["enemyHp"] - hit), hp=max(0, state["hp"] + healed - incoming),
                 stamina=max(0, min(state["maxStamina"], state["stamina"] + stamina_delta)),
                 opening=bool(reaction), noise=noise, phaseTurn=state["phaseTurn"] + 1)
    if is_leshy:
        # No direct clue damage bonus. Prior evidence changes available
        # counter windows rather than the weapon's power.
        pause = intent_id == "rest" and "tactic_pause" in state.get("leshyClues", ())
        if pause:
            next_["opening"] = True
        next_["openingFrom"] = intent_id if reaction or pause else None
        if state.get("forcedBreath"):
            next_.pop("forcedBreath", None)
            next_["phaseTurn"] = state["phaseTurn"]
        if (intent_id == "leshy_support" and reaction and "tactic_trees" in state.get("leshyClues", ())
                and not state.get("supportInsightSpent")):
            next_.update(forcedBreath=True, supportInsightSpent=True)

        if intent_id == "leshy_root_grab" and not reaction:
            next_.update(rooted=True, rootTurns=0, opening=False)
        elif rooted:
            turns = state["rootTurns"] + 1
            if reaction or turns >= 2:
                next_.update(rooted=False, rootTurns=0)
            else:
                next_.update(rooted=True, rootTurns=turns, opening=False)
    if foe in (BOSS, LESHY, KEEPER, SCRIBE, CITY_MEASURER) and phase < 3:
        boundary = ((84, 42) if foe in (BOSS, KEEPER) else (88,44) if foe==SCRIBE else (72,36) if foe==CITY_MEASURER else leshy179.BOUNDARIES)[phase - 1]
        if next_["enemyHp"] <= boundary:
            next_.update(enemyHp=boundary, phase=phase + 1, phaseTurn=0)
    build_note=""
    if foe in (CITY_SHISHIGA,CITY_MEASURER) and state.get("build275"):
        from app.domains.world import balance275
        floor=(72,36,0)[phase-1] if foe==CITY_MEASURER else 0
        direct=state["enemyHp"]-next_["enemyHp"]
        build,drain,tick,build_note=balance275.impact(state["build275"],
            connected=bool(state.get("connected275") and attack and wear),
            direct=direct,remaining=next_["enemyHp"]-floor,
            missing=state["maxHp"]-state["hp"],boss=foe==CITY_MEASURER)
        next_["build275"]=build
        if drain:
            healed+=drain
            next_["hp"]=max(0,state["hp"]+healed-incoming)
        if tick:
            next_["enemyHp"]-=tick
            hit+=tick
            if floor and next_["enemyHp"]==floor:
                next_.update(phase=phase+1,phaseTurn=0)
    if bell_visual is not None and foe in (BOSS, LESHY, KEEPER, SCRIBE, CITY_MEASURER):
        # A transient rendering receipt, not a change to combat or saved state.
        bell_visual.update(
            intent=actual_intent, phaseBefore=phase, phaseAfter=next_["phase"],
            **({"cancelledIntent":True} if intent_override else {}),
            reply=incoming > 0,
            opening=bool(reaction), hit=state["enemyHp"] - next_["enemyHp"],
            damage=min(state["hp"] + healed, incoming), healed=healed, weaponWear=wear,
        )
    if next_["hp"] <= 0:
        next_.update(status="defeat", lastEvent="Сил не осталось. Бой окончен.")
    elif next_["enemyHp"] <= 0:
        next_.update(status="victory", lastEvent="Противник повержен.")
    elif next_["revision"] >= (48 if is_leshy or foe in (KEEPER,SCRIBE,CITY_MEASURER) else _MAX_TURNS):
        next_.update(status="retreated" if kit else "defeat", lastEvent="Слишком долгий бой. Пришлось оставить тропу.")
    else:
        dealt=state["enemyHp"]-next_["enemyHp"] if foe in (SCRIBE,CITY_MEASURER) else hit
        notes = ([f"+{healed} здоровья"] if healed else []) + ([f"Противнику −{dealt}"] if dealt else []) + ([f"Тебе −{incoming}"] if incoming else []) + (["Есть брешь"] if reaction else [])
        if city_winch:
            notes.append("Ты удержал щит у запасного ворота; натянувшаяся цепь дала слабину")
        if wear and next_["weaponCondition"] == 0:
            notes.append("Оружие сломано; можно продолжить без него")
        if is_leshy and next_.get("forcedBreath"):
            notes.append("Опора подломилась: Леший восстанавливает равновесие")
        if is_leshy and next_.get("rooted") and not rooted:
            notes.append("Корни схватили ноги")
        elif rooted and not next_.get("rooted"):
            notes.append("Корни отпустили")
        if next_["phase"] != phase:
            notes.append((_PHASES if foe == BOSS else _KEEPER_PHASES if foe == KEEPER else _SCRIBE_PHASES if foe == SCRIBE else _CITY_PHASES if foe == CITY_MEASURER else leshy179.PHASES)[next_["phase"]-1][0])
        next_["lastEvent"] = " · ".join(notes) if notes else "Удалось переждать опасность."
    if build_note:next_["lastEvent"]+=" · "+build_note
    return traits169.append_notice(next_)

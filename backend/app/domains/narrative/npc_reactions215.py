"""Bounded personal dialogue projection from committed fate/road records.

No reward, relationship score, random rolls or new choice is introduced.
Only factual IDs are cached by the native tale save transaction, so the existing
synchronous hut projection can consume past outcomes without another SQL read.
Direct speakers remember only their own witnessed events. Hut residents react
to limited visible signs or explicitly attributed hearsay, never hidden plans.
"""
from __future__ import annotations

import time

from app.core.config import settings

KEY = "npcReactions215"
WOLF = "ADV_200_WOLFSKINS"
FERRY = "ADV_209_FERRY"
FUNERAL = "ADV_212_FUNERAL"
MAP = "ADV_212_MAP"
STORIES = (WOLF, FERRY, FUNERAL, MAP)

# Only unambiguous committed effects. Never copy initial prior_* flags or
# offer/availability flags. Rescue uses the actual metrics, not intentions.
RESCUES = {
    WOLF: {"marena": "wolf_marena", "aksinya": "wolf_aksinya", "fedot": "wolf_fedot", "gordey": "wolf_gordey"},
    MAP: {"map_keeper": "map_keeper", "map_prisoners": "map_prisoners",
          "map_prisoner_one": "map_prisoner_one", "map_exchanged_prisoners": "map_exchanged",
          "map_villagers": "map_villagers"},
}
FLAGS = {
    WOLF: {"companion_saved": "wolf_companion", "witness_saved": "wolf_witness",
           "prison_betrayed_fedot": "wolf_fedot_betrayal"},
    FERRY: {"helped_foma209": "ferry_foma_help", "betrayed_foma_209": "ferry_foma_betrayal",
            "contract_resolved": "ferry_contract", "ulyana_buried": "ferry_ulyana",
            "miron_alliance": "ferry_miron"},
    FUNERAL: {"funeral_buried": "funeral_buried"},
}
ENDINGS = {
    WOLF: {"END_RIOT_SAFE": "wolf_riot"},
    FERRY: {"END_209_22": "ferry_oath_accepted"},
    FUNERAL: {"END_212_F_JUSTICE": "funeral_justice", "END_212_F_MEMORIAL": "funeral_memorial"},
    MAP: {"END_MAP_TRUTH": "map_truth"},
}
# Accepted utterance/action itself (not hypothetical consequences) or a single
# authored unconditional witnessed event. The field stores committed decisions.
WITNESSED_CHOICES = {
    WOLF: {("S04", "C04_C"): "wolf_onisim_threat"},
    FUNERAL: {("F04", "C212F_F04_1"): "funeral_prask_witness",
              ("F04", "C212F_F04_3"): "funeral_prask_witness",
              ("F14", "C212F_F14_1"): "funeral_anna_testimony",
              ("F09", "C212F_F09_1"): "funeral_savel_testimony"},
    FERRY: {("S21", "V3_S21_4"): "ferry_erofey_visited"},
}
HOLDERS = {"stockade", "ferry", "felix_funeral", "felix_map"}
CUSTODY_FACTS = {f"custody_{holder}_{status}" for holder in HOLDERS
                 for status in ("held", "left", "returned", "lost")}
FACTS = frozenset(CUSTODY_FACTS | {"scribe_won", "scribe_felix_witness", "ferry_oath_cleared", "miron_contract"} |
                  {v for group in (RESCUES, FLAGS, ENDINGS, WITNESSED_CHOICES)
                   for mapping in group.values() for v in mapping.values()})
FACT_STORY = {v: story for group in (RESCUES, FLAGS, ENDINGS, WITNESSED_CHOICES)
              for story, mapping in group.items() for v in mapping.values()}
FACT_STORY.update({"scribe_won": MAP, "scribe_felix_witness": MAP, "ferry_oath_cleared": FERRY, "miron_contract": FERRY})
for holder, story in (("stockade", WOLF), ("ferry", FERRY), ("felix_funeral", FUNERAL), ("felix_map", MAP)):
    FACT_STORY.update({f"custody_{holder}_{status}": story for status in ("held", "left", "returned", "lost")})


def obj(value):
    return value if isinstance(value, dict) else {}


def strings(value):
    return {entry for entry in value if isinstance(entry, str)} if isinstance(value, (list, tuple, set)) else set()


def _story_enabled(story):
    return bool(settings.enable_fate201
                and (story != FERRY or settings.enable_fate209)
                and (story not in (FUNERAL, MAP) or settings.enable_fate212))


def run_facts(run):
    run = obj(run)
    story = run.get("story")
    if story not in STORIES:
        return set()
    flags = strings(run.get("flags"))
    rescued = strings(obj(run.get("metrics")).get("rescued"))
    facts = {v for k, v in RESCUES.get(story, {}).items() if k in rescued}
    facts |= {v for k, v in FLAGS.get(story, {}).items() if k in flags}
    facts |= {v for k, v in ENDINGS.get(story, {}).items() if run.get("ending") == k}
    choices = run.get("decisions")
    if isinstance(choices, list):
        pairs = {(d.get("stageId"), d.get("choiceId")) for d in choices if isinstance(d, dict)
                 and isinstance(d.get("stageId"), str) and isinstance(d.get("choiceId"), str)}
        facts |= {v for k, v in WITNESSED_CHOICES.get(story, {}).items() if k in pairs}
        if story == FERRY and "contract_resolved" in flags and any(
                ss == "S37" and cc in {"V3_S37_1","V3_S37_2","V3_S37_3","V3_S37_4","V3_S37_5","V3_S37_7"}
                for ss,cc in pairs):
            facts.add("miron_contract")
    # Unlike a catalogue flag, confirm the native battle result with exact
    # native revisions and HP; this is also valid BEFORE the post-battle finale.
    if story == MAP:
        win, snap = obj(run.get("scribeWin213")), obj(run.get("scribe213Result"))
        start, won, local = win.get("startRevision"), win.get("wonRevision"), snap.get("revision")
        if (win.get("battle") == snap.get("foe") == "scribe213" and snap.get("status") == "victory"
                and type(snap.get("enemyHp")) is int and snap["enemyHp"] == 0
                and type(start) is int and start >= 0 and snap.get("startRevision") == start
                and type(won) is int and won > start and type(local) is int and 0 < local <= won-start):
            facts.add("scribe_won")
            if obj(run.get("scribe213")).get("felixOutcome") in {"help", "recovery"}:
                facts.add("scribe_felix_witness")
    if (story == FERRY and "ferry_oath_cleared209" in flags
            and "dead_grip" in strings(obj(run.get("metrics")).get("cures"))
            and "ferry_erofey_visited" in facts):
        facts.add("ferry_oath_cleared")
    # Hydrated current state contains canonical ledger only; archive normally
    # has no custody. Tombstones mean actually lost, not imagined partial loss.
    for row in obj(run.get("custody")).values():
        row = obj(row)
        holder, status = row.get("holder", "stockade"), row.get("state")
        if holder in HOLDERS and status in {"held", "left", "returned", "lost"}:
            facts.add(f"custody_{holder}_{status}")
    return facts & FACTS


def saved(raw):
    row = obj(obj(raw).get(KEY))
    return (strings(row.get("facts")) & FACTS) if row.get("version") == 1 else set()


def record_tales(raw, state, run):
    """Call only in accepted native save_state (same transaction as receipt).
    Reads archived outcomes for legacy upgrades, never writes their state.
    No extra DB table; at most len(FACTS) stable strings, no actor names/UUIDs.
    """
    if not settings.enable_fate201:
        return
    facts = saved(raw) | run_facts(run) | run_facts(obj(state).get("run"))
    for prior in obj(obj(state).get("archives")).values():
        facts |= run_facts(prior)
    if facts:
        raw[KEY] = {"version": 1, "facts": sorted(facts)}


def visible_facts(raw, run=None, *, now=None):
    if not settings.enable_fate201:
        return set()
    raw = obj(raw)
    facts = {f for f in saved(raw) | run_facts(run)
             if _story_enabled(FACT_STORY[f]) and (f not in {"scribe_won", "scribe_felix_witness"} or settings.enable_fate213)}
    if settings.enable_fate212:
        from app.domains.world import felix212
        history = felix212.read(raw)
        for key, fact in (("rescues", "felix_rescued"), ("betrayals", "felix_betrayed"),
                          ("debts", "felix_debt"), ("grudges", "felix_grudge")):
            if history[key] > 0:
                facts.add(fact)
        if history["dead"]:
            facts.add("felix_dead")
        elif history["trust"] > 0:
            facts.add("felix_trust")
    if settings.enable_fate209:
        if raw.get("ferry209Oath") is True:
            facts.add("ferry_oath_active")
        debt = obj(raw.get("relic209Debt"))
        if (debt.get("status") == "owed" and debt.get("story") == FERRY
                and debt.get("claim") == FERRY + ":relic:209_last_bank_oar" and isinstance(debt.get("itemId"), str)):
            facts.add("ferry_relic_owed")
        if settings.enable_fate210_last_ferry:
            from app.domains.world import last_ferry210
            state = last_ferry210.record(raw)
            if state.get("status") == "owed" and state.get("uses", 0) > 0:
                facts.add("ferry_last_debt")
            if state.get("status") == "idle" and state.get("paid", 0) > 0:
                facts.add("ferry_last_paid")
    if settings.enable_fate212 and settings.enable_fate213:
        claim = obj(raw.get("scribeRelic213"))
        if (claim.get("version") == 1 and claim.get("story") == MAP
                and claim.get("ending") == "END_SCRIBE_BATTLE_WIN"
                and isinstance(claim.get("itemId"), str) and type(claim.get("winRevision")) is int):
            facts.add("scribe_relic")
    # Observable current bodily signs only; expired conditions never leak.
    clock = time.time() if now is None else now
    cs = obj(raw.get("fate201Conditions"))
    step = cs.get("step")
    if type(step) is int:
        for code in ("dead_grip", "mirror_flesh", "mute", "sleepless", "cold_blood", "ash_thirst"):
            row = obj(obj(cs.get("curses")).get(code))
            until_step, until_at = row.get("until_step"), row.get("until_at")
            if type(until_step) is int and type(until_at) is int and until_step > step and until_at > clock:
                facts.add("visible_" + code)
    if "ferry_oath_active" in facts:
        facts.add("visible_dead_grip")
    return facts


# Ordered, stable authored rules. (fact, text, excluded facts). Direct
# local witnesses only; for remote news use attribution, not first-person
# knowledge. One line per speaker per current view, no new menu or action.
DIRECT = {
    WOLF: {
        "Марена": (("wolf_marena", "«Тогда у соломы твоя помощь уберегла меня. Я этого не забыла».", ()),),
        "Аксинья": (("wolf_aksinya", "«Тогда у изгороди мне удалось выбраться благодаря тебе. Помню».", ()),
                    ("wolf_witness", "«У свидетельства теперь есть голос. Я помню наш разговор».", ())),
        "Федот": (("wolf_fedot", "«Когда ворота теснили, благодаря тебе мне удалось выбраться».", ("wolf_fedot_betrayal",)),),
        "Твердята": (("wolf_fedot_betrayal", "«Имя Федота у меня уже записано. Ты ведь помнишь, кто мне его назвал?»", ()),
                     ("custody_stockade_returned", "«Твой узел уже числился в нашей описи. Теперь ты знаешь, как у нас считают вещи».", ()),
                     ("custody_stockade_held", "«Твой узел уже бывал в нашей описи. Не первый раз встречаемся».", ())),
        "Гордей": (("wolf_gordey", "«Помощь за частоколом — твоя заслуга. Такое не забывают».", ()),),
        "Онисим": (("wolf_onisim_threat", "«Ты уже однажды грозил выдать меня. Не повторяй это слово зря».", ()),),
    },
    FERRY: {
        "Фома": (("ferry_foma_help", "«Помню, как ты не бросаешь в беде. У воды это стало ясно».", ("ferry_foma_betrayal",)),),
        "Ерофей": (("ferry_oath_active", "«Рука всё ещё помнит обет. Здесь мы говорим о сделанном, не о несказанном».", ()),
                    ("ferry_oath_cleared", "«Я помню, как мы развязали прежний обет. Береги руку».", ("ferry_oath_active",))),
        "Мирон": (("ferry_relic_visible", "«Узнаю Весло последнего берега. У всякой вещи на этой воде своя цена».", ("ferry_relic_debt_visible",)),
                  ("ferry_relic_debt_visible", "«Весло изрядно поработало. На этой воде цена всегда оставляет след».", ()),
                  ("ferry_miron", "«У нас уже было рукопожатие на этой воде. Я помню».", ()),
                  ("miron_contract", "«Договор мы уже разбирали. Не стану рассказывать его за тебя».", ()),
                  ("ferry_ulyana", "«Ульяну проводили. Об этом лучше помолчать, чем спорить».", ())),
    },
    FUNERAL: {
        "Прасковья": (("funeral_prask_witness", "«Мы уже говорили у скамьи. Слова не переменились».", ()),),
        "Анна": (("funeral_anna_testimony", "«Своё показание при тебе я давала. Подпись всё та же».", ()),),
        "Савел": (("funeral_savel_testimony", "«О тех именах мы с тобой уже говорили. Лист не забыл».", ()),),
        "Феликс": (("funeral_buried", "«После нашей затеи с гробом я бы лучше встретился сидя, чем лёжа».", ("felix_dead",)),),
    },
    MAP: {
        "Хозяйка": (("map_keeper", "«У окна твоя помощь пришлась кстати; я-то это знаю наверняка».", ()),),
    }
}
FELIX = (
    ("felix_betrayed", "«Мне уже довелось побывать в чужих руках по твоей воле. Я это помню».", ("felix_dead",)),
    ("scribe_relic_witness", "«У Писаря было такое перо. Я его тогда видел; дальше решение было за тобой».", ("felix_dead",)),
    ("scribe_felix_witness", "«Когда старый писарь потерял власть, я был рядом. До сих пор помню скрежет пера».", ("felix_dead",)),
    ("felix_debt", "«У нас ещё остался долг. Я про него не забыл».", ("felix_dead",)),
    ("felix_rescued", "«Благодаря тебе мне уже доводилось выбраться из беды. Не думай, что я об этом забыл».", ("felix_dead", "felix_betrayed")),
    ("felix_grudge", "«А прошлый наш разговор я помню не как праздник».", ("felix_dead",)),
    ("felix_trust", "«Мы уже встречались. С тобой хоть можно говорить, не оглядываясь всякий раз».", ("felix_dead", "felix_betrayed", "felix_grudge")),
)
# A distant resident cannot know private confessions, betrayal or the exact
# contract. Limited public stories are hearsay; current symptoms are visible.
RESIDENT = {
    "elder": (
        ("visible_dead_grip", "Борислав замечает твою неподвижную кисть: «Не насилуй руку, если она не слушается».", ()),
        ("visible_cold_blood", "Борислав пододвигает скамью к печи: «Вижу, ты промёрз. Присядь».", ()),
        ("wolf_riot", "«Из Чернолесья несут весть об опустевшем дворе острога. Что было на самом деле, лучше знает тот, кто там стоял».", ()),
        ("wolf_companion", "«Дошёл слух, что из острога выводили людей. Кто помог, не все знают».", ()),
        ("map_prisoners", "«Поговаривают, за лесной оградой освободили узников. Имена пока не называю».", ()),
        ("scribe_felix_witness", "«В лесу, говорят, разбили власть старого писаря. Кто и как — слухи расходятся».", ()),
        ("funeral_justice", "«Из Погоста дошли вести о спорной записи. Похоже, живого человека всё-таки отстояли».", ()),
    ),
    "savvana": (
        ("visible_ash_thirst", "Саввана смотрит на твои пересохшие губы: «Вот ковш. Дыши ровнее».", ()),
        ("visible_sleepless", "«У тебя глаза как после долгого дозора. Не спрашиваю, что снилось».", ()),
        ("ferry_ulyana", "«У воды говорят, Ульяне устроили проводы. Может, наконец перестанут спорить на берегу».", ()),
        ("miron_contract", "«С пристани донесли, что спор о договоре кончился. Слова договора мне не передали».", ()),
        ("map_villagers", "«Из леса дошла весть, что несколько человек вернулись к своим. Хорошо бы это оказалось правдой».", ()),
    ),
    "velta": (
        ("visible_mute", "Вельта подвигает к тебе бересту: «Не надо говорить через силу. Если хочешь, напиши».", ()),
        ("visible_mirror_flesh", "«Узнать знакомого по лицу не всегда получается. Я не стану лезть с расспросами».", ()),
        ("funeral_justice", "«Из Погоста принесли слух о споре вокруг подписи. Запись — ещё не сам человек».", ()),
        ("funeral_memorial", "«У сторожки, говорят, поставили поминальную дощечку. Чужое имя без спроса не прочту».", ()),
        ("map_truth", "«Говорят, у лесной ограды наконец сверили старые имена. Не знаю, чьи именно».", ()),
        ("map_exchanged", "«Слышно, кого-то из узников вывели через обмен. Пусть свидетели сами скажут остальное».", ()),
        ("wolf_witness", "«Из Чернолесья донесли: есть свидетель, готовый говорить. Не буду называть его без согласия».", ()),
    )
}


def _line(rows, facts):
    return next((text for fact, text, excluded in rows if fact in facts and not set(excluded) & facts), "")


def resident_text(raw, who):
    from app.domains.world import life153
    if life153.spirit(raw):
        return ""
    return _line(RESIDENT.get(who, ()), visible_facts(raw))


def tale_text(raw, run, scene, *, char=None, items=()):
    story = obj(run).get("story")
    speaker = obj(scene).get("speaker")
    from app.domains.world import life153
    if life153.spirit(raw) or not _story_enabled(story) or not isinstance(speaker, str):
        return ""
    facts = visible_facts(raw, run)
    # Relic appearance is never inferred from an old award claim alone: the
    # actual equipped item must be in the authoritative available-item list.
    if story == FERRY and speaker == "Мирон" and char is not None:
        from app.domains.world import fate200, relic209
        claim = obj(raw.get("relic209Debt"))
        if any(relic209.authentic(i) and str(i.id) == claim.get("itemId")
               and i.equipped_slot == "MAIN_HAND" for i in fate200.worn_items(char,run,items)):
            facts.add("ferry_relic_visible")
            if "ferry_last_debt" in facts:
                facts.add("ferry_relic_debt_visible")
    if {"scribe_relic","scribe_felix_witness"} <= facts:
        facts.add("scribe_relic_witness")
    # A dead Felix never gets a living greeting, even on stale scene data.
    # Do not let a defeated Scribe apparently speak again, either.
    if speaker == "Феликс":
        if "felix_dead" in facts:
            return ""
        return _line(DIRECT.get(story, {}).get(speaker, ()), facts) or _line(FELIX, facts)
    if speaker == "Старый Писарь" and "scribe_won" in facts:
        return ""
    return _line(DIRECT.get(story, {}).get(speaker, ()), facts)


def road_text(raw, scene):
    """Only live Felix knows his own roadside history. The caller must pass
    an actual selected/current Felix scene, never arbitrary player input."""
    if not settings.enable_fate201 or not settings.enable_fate212 or obj(scene).get("ghost"):
        return ""
    if not str(obj(scene).get("id", "")).startswith("felix212_"):
        return ""
    facts = visible_facts(raw)
    if {"scribe_relic","scribe_felix_witness"} <= facts:
        facts.add("scribe_relic_witness")
    if "felix_dead" in facts:
        return ""
    return _line(FELIX, facts)

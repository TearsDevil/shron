"""Last Hearth campaign read model. All actions keep their existing server gates.

We intentionally derive the next campaign action from native story records rather
than the current activity (hunt, side adventure, calendar, community need, etc.).
No campaign quest flags, progress counters, or rewards are stored separately.
"""
from app.domains.world import expedition, mire060, mire063, ridge067

CHAPTERS = (
    {"id": "hearth", "number": 1, "title": "Последний очаг"},
    {"id": "mire", "number": 2, "title": "Гнилая Топь"},
    {"id": "ridge", "number": 3, "title": "Сухой Кряж"},
)
HEARTH = (
    ("wake", "Пробуждение", "Борислав приютил выжившего у очага."),
    ("stove", "Растопка печи", "Огонь помогает пережить холод."),
    ("key", "Поиски ключа", "Найден ключ старосты от нижнего яруса."),
    ("cellar", "Открытие клети", "Открыт путь в Сырую клеть."),
    ("craft", "Первое ремесло", "Первое оружие подготовлено."),
    ("outside", "Первый выход", "Проверен засов и собран хворост."),
    ("home", "Возвращение", "Хворост укрыт в сундуке."),
    ("night", "Первая ночь", "Первая ночь пережита."),
)
MIRE = (
    ("scout", "Разведка долины", "Завершён поход, ведущий к открытию дороги в Топь."),
    ("brief", "Поручение Борислава", "Получено поручение проверить межевую сваю."),
    ("pile", "Ремень старосты", "Сведения о гати переданы Бориславу."),
    ("patrol", "Следы дозора", "Найден след на настиле."),
    ("backwater", "Метки на шлюзе", "Путь за Болотником пройден и метки прочитаны."),
    ("discovery", "История переправы", "Расследование привело к мёртвому шлюзу."),
    ("keeper", "Победа над Гатейником", "Смотритель больше не преграждает путь."),
    ("report", "Судьба переправы", "Доклад сделан и знак смотрителя получен."),
)
RIDGE = (
    ("brief", "Весть Борислава", "Получено свидетельство о дальнем дозоре."),
    ("depart", "Подъём на Кряж", "Начата экспедиция к сигнальным вешкам."),
    ("marks", "Подлинные вешки", "Найдены парные зарубки дозора."),
    ("witness", "Следы пропавших", "Подтверждён след людей за укрытием."),
    ("ledger", "Записка сигнальщика", "Найден порядок безопасных сигналов."),
    ("bell", "Победа над Звонарём", "Звон у площадки больше не угрожает выжившим."),
    ("choice", "Судьба свидетелей", "Выбран способ помочь людям на Кряже."),
    ("report", "Доклад у очага", "Доклад завершён, расколотое било получено."),
)
WHY = ("Межевой Идол треснул, по долине пошёл Чёрный Мор. "
       "Очаг укрывает выживших; нужно понять, что осталось от прежней защиты долины, "
       "и найти дорогу для живых.")
PROLOGUE_REASONS = (
    "Борислав укрыл тебя от стужи. Узнай, как выжить здесь.",
    "Без тепла не пережить ночь.",
    "Ключ старосты откроет доступ в подземное укрытие.",
    "Под избой находится Сырая клеть.",
    "Снаряжение поможет защищать очаг и исследовать долину.",
    "Запасы и надёжный засов помогут пережить ночь.",
    "Убери припасы в укрытие.",
    "Дождись рассвета у огня.",
)
FIXTURES = {"stove":"Изба · печь","chest":"Изба · сундук","door":"Изба · дверь",
            "south_east":"Изба · поленница","hatch_stand":"Изба · люк",
            "stairs":"Сырая клеть · лестница","workbench":"Сырая клеть · верстак"}


def goal(id_, where, action, why, kind, *, target=None, map_id=None):
    result = dict(id=id_, where=where, action=action, why=why, kind=kind)
    if target:
        result["target"] = target
    if map_id:
        result["mapId"] = map_id
    return result


def _steps(rows, checks, chapter):
    return [dict(id=f"{chapter}:{key}", title=title, summary=summary, done=True, chapter=chapter)
            for (key,title,summary), completed in zip(rows,checks) if completed]


def _clue(title, text):
    return dict(title=title,text=text)


def _hearth_goal(raw, view):
    n = max(1,min(8,view.get("stage",1)))
    reason = PROLOGUE_REASONS[n-1]
    if view.get("presets"):
        return goal("hero", "Начало пути", "Вспомнить, кем ты был", reason, "dialogue")
    if view.get("edge"):
        if (raw.get("edge") or {}).get("key"):
            return goal("return", "Заросшая опушка", "Вернуться с ключом", reason, "trail",target="home",map_id="overgrown_edge")
        return goal("key", "Заросшая опушка", "Отыскать ключ старосты", reason, "trail",map_id="overgrown_edge")
    if view.get("opening142"):
        return goal("approach_stove142","Изба · печь","Подойти к печи",reason,"fixture",target="stove",map_id="shelter")
    if view.get("dialogue"):
        return goal("prologue-dialogue","Изба" if view.get("room")!="cellar_1" else "Сырая клеть",
                    "Ответить на угрозу" if n==8 else "Выслушать Борислава",
                    reason,"dialogue",map_id="shelter")
    if view.get("action")=="depart":
        return goal("depart","Карта · Заросшая опушка","Найти ключ старосты",
                    reason,"map" if view.get("guide142") else "fixture",
                    target="door",map_id="overgrown_edge")
    if view.get("label"):
        return goal(view.get("action","prologue"),FIXTURES.get(view.get("target"),"Изба"),view["label"],
                    reason,"fixture",target=view.get("target"),map_id="shelter")
    return None


def _mire_done(saved):
    return saved.get("status")=="complete" and saved.get("rewardStatus")=="granted"


def _ridge_done(saved):
    return saved.get("step")=="complete" and saved.get("rewardGranted") is True


def _mire_goal(raw, view, prelude, mire, mire_open):
    state = prelude.get("state","brief")
    if not mire and expedition.lock(raw,mire060.REGION):
        return goal("forest","Карта · Чернолесье","Завершить первую разведку",
                    "Вернись после полного маршрута, чтобы открыть дорогу к старой гати.","map",map_id="REG_045_BLACKWOODS"),None
    if not view.get("_campaignMireEligible",True) and not mire:
        return None,"Поручение Борислава пока недоступно: нет подтверждённого доступа к маршруту гати."
    if state=="brief" and not mire:
        return goal("mire_talk","Изба · Борислав","Разузнать о старой гати",
                    "Борислав хочет найти след старосты и выяснить, что случилось с дорогой через воду.","elder",map_id="shelter"),None
    if state in {"prepare","active"} and not mire:
        return goal("mire_legacy","Карта · Гнилая Топь","Осмотреть межевую сваю",
                    "Найди старую зарубку и ремень старосты; вернись с вестью.","map",map_id="REG_045_ROTTEN_MIRE"),None
    if state=="debrief" and not mire:
        return goal("mire_report","Изба · Борислав","Доложить о поездке к свае",
                    "По результату Борислав объяснит, что делать дальше.","elder",map_id="shelter"),None
    if not mire_open:
        return None,"Продолжение расследования сейчас недоступно. Записи и находки сохранены."
    why = "Расследование старой переправы поможет найти, что стало с дозором."
    status = mire.get("status","available")
    episode = mire.get("episode","alarm")
    where = "Гнилая Топь · расследование"
    if status=="report":
        return goal("mire_report","Изба · Борислав","Доложить о судьбе переправы",
                    "Расскажи о принятом решении и получи знак смотрителя.","mire",map_id="shelter"),None
    if status=="pending":
        return goal("mire_claim","Изба · Борислав","Забрать знак смотрителя",
                    "При полной сумке освободи одно место; награда сохранена.","mire",map_id="shelter"),None
    if status=="decision":
        action="Решить судьбу переправы"
    elif status=="return":
        action="Вернуться к Бориславу с вестью"
    elif status=="combat":
        action="Следить за намерением врага и сражаться"
    elif status=="prepare":
        action="Подготовиться к схватке"
    elif status=="aftermath":
        action="Продолжить расследование после боя"
    elif status=="available":
        return goal("mire",where,"Расследовать старую гать",why,"map",map_id="swamp_gate"),None
    elif episode in {"order","sluice"} and not mire.get("discovered"):
        known=set(mire.get("clues",()))
        if mire060.CLUE_ID not in known:
            action="Сверить запись о ремне старосты"
        elif "patrol_track" not in known:
            action="Вернуться к следам дозора"
        elif "sluice_marks" not in known or "bog_wraith" not in mire.get("defeated",()):
            action="Прочитать метки за Болотником"
        else:
            action="Сопоставить свидетельства у шлюза"
    else:
        action=mire063.content()["episodes"].get(episode,{}).get("objective","Продолжить расследование")
    if mire.get("discovered"):
        why="Нужно выяснить судьбу смотрителя и освободить дорогу для живых."
    return goal("mire_resume",where,action,why,"mire",map_id="swamp_gate"),None


def _ridge_goal(raw, ridge, ridge_open):
    if not ridge_open:
        return None,"Дальнейшая дорога сейчас недоступна. Сведения о переправе сохранены."
    step = ridge.get("step","briefing")
    if step=="report":
        return goal("ridge_report","Изба · Борислав","Доложить о Кряже",
                    "Передай найденные сведения и получи трофей.","ridge",map_id="shelter"),None
    if step=="briefing":
        return goal("ridge","Изба · Борислав","Узнать о дальнем дозоре",
                    "Весть после расследования гати может вывести к тем, кто пережил беду.","ridge",map_id="shelter"),None
    if step=="paused":
        action=ridge067.GOALS.get(ridge.get("checkpoint"),"Продолжить по своим следам")
        why="Найденные улики сохранены; продолжи путь после отдыха."
    else:
        action=ridge067.GOALS.get(step,"Продолжить путь")
        why="Выясни судьбу дозора и помоги оставшимся в живых."
    where="Изба · подготовка" if step in {"tracks","supply","paused"} else "Сухой Кряж"
    return goal("ridge_resume",where,action,why,"ridge",map_id="belltower"),None


def project(raw, view, st, *, mire_scope=None, ridge_url=None, ridge_enabled=False, biography=()):
    flags = set(st.server_flags)
    legacy = "legacy_prologue_access171" in flags
    legacy_archive = legacy and (raw.get("version")!="0.3.0" or any(
        isinstance(row,dict) and row.get("event")=="MIGRATED_FROM_020" for row in st.chronicle))
    hearth_checks = [n in st.completed_stages and not legacy_archive for n in range(1,9)]
    prelude = raw.get(mire060.KEY) or {}
    mire = raw.get(mire063.KEY) or {}
    ridge = raw.get(ridge067.KEY) or {}
    # Use the same entry predicates without the presentation-only suppression
    # during an unrelated trip. No unlocking or other mutations are performed.
    home_raw = {**raw, "edge": None, "room": "izba"}
    mire_open = mire063.entry_flags(home_raw, flags, biography, mire_scope)
    ridge_open = (ridge067.entry_flags(home_raw,ridge_url) if ridge_url is not None
                  else ridge067.entry(home_raw,ridge_enabled))
    known = set(mire.get("clues", ()))
    defeated = set(mire.get("defeated", ()))
    ridge_clues = set(ridge.get("clues", ()))
    mire_done = _mire_done(mire)
    ridge_done = _ridge_done(ridge)
    pile_reported = prelude.get("state")=="goal" and (prelude.get("outcome") or (prelude.get("receipt") or {}).get("mireOutcome")) in mire060.SUCCESS_OUTCOMES
    mire_checks = [not expedition.lock(raw,mire060.REGION),
                   bool(prelude.get("state")),
                   pile_reported,
                   "patrol_track" in known,
                   "sluice_marks" in known and "bog_wraith" in defeated,
                   bool(mire.get("discovered")),
                   mire063.BOSS in defeated,
                   mire_done]
    ridge_checks = [ridge.get("step") not in {None,"briefing"},
                    "ascent" in ridge.get("visited",()),
                    "mark_rune" in ridge_clues,
                    "bootprints" in ridge_clues,
                    "watch_ledger" in ridge_clues,
                    ridge.get("bossDefeated") is True,
                    ridge.get("choice") in ridge067.DECISIONS,
                    ridge_done]
    steps = _steps(HEARTH,hearth_checks,1)
    clues = []
    characters = []
    decisions = []
    recap = WHY
    if flags & {"asked_identity","asked_location","asked_rescue","tried_leave_early","prologue_dialogue_done"} or view.get("done"):
        characters.append(_clue("Борислав","Старейшина избы, помогает выжившим и ведёт расследование долины."))
    if "asked_identity" in flags:
        clues.append(_clue("Хранители Межи","Борислав назвался последним учеником межевого знахаря: схрон строили, чтобы удержать подземный разлом."))
    if "asked_rescue" in flags:
        clues.append(_clue("Утраченная память","Борислав нашёл тебя у занесённой тропы. Ты шептал про колокол и шаги в тумане."))
    if "key_riddle_heard" in flags:
        characters.append(_clue("Пропавший староста","Он вёз ключ Сырой клети через Заросшую опушку."))
    if "cellar_key_found" in flags or raw.get("key") and not view.get("done"):
        clues.append(_clue("Ключ старосты","Найден ключ к Сырой клети."))
    decisions.extend(_clue("Выбор у очага",str(row["label"])) for row in st.chronicle
                     if row.get("type")=="DIALOGUE_DECISION" and row.get("label"))
    if not view.get("done"):
        chapter=0
        active=_hearth_goal(raw,view)
        checks=hearth_checks
        blocked=None
        complete=False
    else:
        # Legacy accounts with authoritative completed admission retain access,
        # without inventing conversations, items or undocumented stages.
        recap += (" Первая глава завершена." if st.chapter_completed and not legacy else
                  " Ты уже обосновался в общем срубе; подробности раннего пути не сохранились.")
        old_clue = prelude.get("clue") and (prelude.get("outcome") in mire060.SUCCESS_OUTCOMES)
        if old_clue:
            known.add(mire060.CLUE_ID)
        for code,info in mire063.content()["clues"].items():
            if code in known or code in mire.get("optional",()):
                clues.append(_clue(info["name"],info["text"]))
        if mire.get("discovered") or mire063.BOSS in defeated:
            characters.append(_clue("Гатейник","Смотритель старой гати; его судьба стала частью расследования."))
        if "ferryman_name" in mire.get("optional",()):
            characters.append(_clue("Еремей","Имя смотрителя, которое удалось узнать в Топи."))
        if mire.get("decision") in mire063.DECISIONS:
            item=mire063.content()["decisions"][mire["decision"]]
            decisions.append(_clue(item["label"],item["note"] if mire.get("readyForNext") else item["chronicle"]))
        if "FLAG_045_MEZHA_CLUE_FOUND" in raw.get("road_flags",()):
            clues.append(_clue("След Хранителей на меже","Найден след, отмеченный в записях разведки."))
        if "FLAG_045_GRAVEYARD_CLUE_FOUND" in raw.get("road_flags",()):
            clues.append(_clue("След Хранителей на погосте","Найден след, отмеченный в записях разведки."))
        if "FLAG_045_IDOL_RIFT_TRUTH" in raw.get("road_flags",()):
            clues.append(_clue("Осколок Межевого Идола","Исследование раскола у старого алтаря отмечено в записях разведки."))
        if "FLAG_045_R1D_RIFT_MAP_COPIED" in raw.get("road_flags",()):
            clues.append(_clue("Схема нижних галерей","Скопирована схема ходов со створок разлома."))
        if legacy_archive:
            steps.append(dict(id="1:legacy",title="Ранний путь завершён",summary="Старое сохранение не содержит всех подробностей пролога.",done=True,chapter=1))
        steps.extend(_steps(MIRE,mire_checks,2))
        if ridge067.branch(raw) or ridge_done:
            recap += " Расследование гати привело к дальней дозорной точке."
            for code,info in ridge067.CLUES.items():
                if code in ridge_clues:
                    text = next((note for key,note in ridge067.FIELD_NOTES if key==code),"")
                    clues.append(_clue(info,text))
            if ridge.get("firstDecision") in ridge067.BRANCHES:
                info=ridge067.BRANCHES[ridge["firstDecision"]]
                if info[3] in ridge_clues:
                    clues.append(_clue(info[3],info[1]))
            if ridge.get("bossDefeated") or (ridge.get("battle") or {}).get("foe")=="deaf_bellringer":
                characters.append(_clue("Глухой Звонарь","Источник опасного звона на дальней дозорной точке."))
            if ridge.get("choice") in ridge067.DECISIONS:
                label,text = ridge067.DECISIONS[ridge["choice"]]
                decisions.append(_clue(label,text))
            steps.extend(_steps(RIDGE,ridge_checks,3))
        if not mire_done and not (ridge and not ridge_done and ridge067.branch(raw)):
            chapter=1
            checks=mire_checks
            active,blocked=_mire_goal(raw,{**view,"_campaignMireEligible":mire060.eligible(home_raw,flags)},prelude,mire,mire_open)
            complete=False
        else:
            complete=ridge_done
            if complete or ridge067.branch(raw):
                chapter=2
                checks=ridge_checks
                active,blocked=(None,None) if complete else _ridge_goal(raw,ridge,ridge_open)
            else:
                chapter=1
                checks=mire_checks
                active,blocked=None,"Доклад о гати сохранён, но в старой записи нет отметки об открытии следующего пути."
            if mire_done and not all(mire_checks):
                recap += " Расследование гати завершено; часть подробностей ранней записи не сохранилась."
            if ridge_done and not all(ridge_checks):
                recap += " Часть подробностей похода на Кряж в старой записи отсутствует."
            if complete:
                recap += (" Тропа с Кряжа отмечена, свидетели не забыты. "
                          "Доступная основная кампания завершена. Продолжение истории ещё не открыто.")
        if active and view.get("recover",0)>0:
            blocked="Сначала восстанови силы у очага; сюжетная цель сохранена."
        if active and (view.get("sparks153") or {}).get("spirit"):
            blocked="Сейчас ты в Нави. Вернись к жизни, чтобы продолжить основную историю."
    done_count = len(checks) if (chapter==1 and mire_done or chapter==2 and ridge_done) else sum(checks)
    result=dict(chapter=CHAPTERS[chapter],goal=active,progress={"done":done_count,"total":len(checks)},
                recap=recap,steps=steps,clues=clues,characters=[dict(name=c["title"],text=c["text"]) for c in characters],decisions=decisions,complete=complete)
    if blocked:
        result["blocked"]=blocked
    return result


def native_projection(char, saved, key, *, url):
    """Reuse the same projection in authorized native chapter responses."""
    from app.domains.narrative.repository_030 import restore
    from app.domains.world import life153, survival
    raw = dict(char.narrative or {})
    if not (key == mire063.KEY and saved.get("status") == "locked"):
        raw[key] = saved
    return project(raw, {"done":True,"recover":survival.recovery(raw),
                         "sparks153":life153.public(raw)}, restore(char),
                   mire_scope=mire063.binding_scope(url), ridge_url=url,
                   biography=char.biography_log or [])

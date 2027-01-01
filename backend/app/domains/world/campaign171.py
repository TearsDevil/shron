"""Last Hearth campaign read model. All actions keep their existing server gates.

We intentionally derive the next campaign action from native story records rather
than the current activity (hunt, side adventure, calendar, community need, etc.).
No campaign quest flags, progress counters, or rewards are stored separately.
"""
from app.domains.world import expedition, mire060, mire063, ridge067, floor172, grave173, floor174, memory175, floor176, starosta177, shrine178, leshy179, rune193, first_evening224

CHAPTERS = (
    {"id": "hearth", "number": 1, "title": "Последний очаг"},
    {"id": "mire", "number": 2, "title": "Гнилая Топь"},
    {"id": "ridge", "number": 3, "title": "Сухой Кряж"},
    {"id": "butchery", "number": 2, "title": "Под половицами"},
    {"id": "graveyard", "number": 4, "title": "Железо погоста"},
    {"id": "smeltery", "number": 4, "title": "Дым старого горна"},
    {"id": "memory", "number": 5, "title": "Чужая память"},
    {"id": "herbalist", "number": 5, "title": "Знахарский чулан"},
    {"id": "starosta", "number": 6, "title": "Тот, кто запер двери"},
    {"id": "shrine", "number": 7, "title": "Капище забытых имён"},
    {"id": "leshy", "number": 8, "title": "Леший-Костолом"},
    {"id": "rune", "number": 9, "title": "Ключ без замка"},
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
BUTCHERY = (
    ("briefed", "Рассказ Борислава", "Получено поручение проверить нижний проход."),
    ("marked", "Знак на двери", "Осмотрена дверь второго подземного яруса."),
    ("visited", "Под половицами", "Совершён первый спуск в Мясницкий погреб."),
    ("ledger", "Старая запись", "Прочитана запись в погребе."),
    ("decision", "Судьба записи", "Принято решение о найденной записи."),
    ("reported", "Доклад у очага", "Сведения о погребе переданы Бориславу."),
)
SMELTERY = (
    ("briefed", "Слово Борислава", "Получено поручение исследовать запечатанную плавильню."),
    ("inspected", "Запечатанный проход", "Осмотрен нижний проход в Мясницком погребе."),
    ("marked", "Кузнечное клеймо", "Обнаружен знак на запоре и выяснены условия открытия."),
    ("opened", "Открытый проход", "Подтверждён открытый проход; прежняя общая оплата не повторяется."),
    ("visited", "Первая ступень", "Совершён первый спуск в Старую плавильню."),
    ("surveyed", "Холодный горн", "Осмотрена заброшенная кузница."),
    ("fired", "Дым старого горна", "Подтверждено восстановление горна."),
    ("produced", "Первое железо", "Выполнена настоящая производственная операция."),
    ("clue", "Незаконченный клинок", "Осмотрено кузнечное клеймо."),
    ("decision", "След прошлого", "Принято решение о найденном знаке."),
    ("reported", "Доклад у очага", "Бориславу переданы сведения о плавильне."),
)
WHY = ("На Межевом Идоле найден раскол; причина Чёрного Мора ещё не доказана. "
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


def _steps(rows, checks, chapter, prefix=None):
    return [dict(id=f"{prefix or chapter}:{key}", title=title, summary=summary, done=True, chapter=chapter)
            for (key,title,summary), completed in zip(rows,checks) if completed]


def _clue(title, text):
    return dict(title=title,text=text)


def _hearth_goal(raw, view):
    n = max(1,min(8,view.get("stage",1)))
    reason = PROLOGUE_REASONS[n-1]
    if view.get("presets"):
        if view.get("firstEvening224") and not view.get("intro224Seen"):
            return goal("intro224","Начало пути","Вспомнить спасение","Туман, лесная тропа и голос у огня.","dialogue")
        return goal("hero", "Начало пути", "Вспомнить своё прошлое", reason, "dialogue")
    if view.get("edge"):
        e=raw.get("edge") or {}
        if view["edge"].get("exhausted") and not e.get("event") and not e.get("enemy"):
            return goal("return","Заросшая опушка","Вернуться в избу","Доступные места осмотрены или сил на поиски уже нет. Вернись к огню.","trail",target="home",map_id="overgrown_edge")
        purpose=e.get("purpose224")
        if purpose in ("materials","outing"):
            if e.get("gathered224") and not e.get("event"):
                return goal("return","Заросшая опушка","Вернуться с припасами","Неси находки в избу.","trail",target="home",map_id="overgrown_edge")
            return goal("gather224","Заросшая опушка","Собрать хворост" if purpose=="outing" else "Собрать сук и лыко",
                        "Осмотри валежник или продолжи поиски.","trail",map_id="overgrown_edge")
        if e.get("key"):
            return goal("return", "Заросшая опушка", "Вернуться с ключом", reason, "trail",target="home",map_id="overgrown_edge")
        return goal("key", "Заросшая опушка", "Отыскать ключ старосты", reason, "trail",map_id="overgrown_edge")
    if view.get("opening142"):
        return goal("approach_stove142","Изба · печь","Подойти к печи",reason,"fixture",target="stove",map_id="shelter")
    if view.get("dialogue"):
        if n == 8:
            dawn = raw.get("night_index", 0) >= 2
            return goal("prologue-dialogue", "Изба", "Встретить рассвет" if dawn else "Ответить на ночную тревогу",
                        "Ночь позади: пора решить, с чего начать утро." if dawn else reason, "dialogue", map_id="shelter")
        return goal("prologue-dialogue","Изба" if view.get("room")!="cellar_1" else "Сырая клеть",
                    "Выслушать Борислава", reason,"dialogue",map_id="shelter")
    if n == 8 and raw.get("night_index", 0) >= 3:
        reason = "Ночь позади: проверь очаг и заверши первый день."
    if view.get("action")=="depart":
        if first_evening224.marked(raw):
            if n == 6:
                return goal("depart","Карта · Заросшая опушка","Собрать хворост",reason,
                            "map",target="door",map_id="overgrown_edge")
            if n == 3 and raw.get("key"):
                return goal("depart","Карта · Заросшая опушка","Собрать сук и лыко","Ключ уже при тебе. Запасись материалом для верстака.",
                            "map",target="door",map_id="overgrown_edge")
        if n == 3 and raw.get("visits", 0) > 0 and not raw.get("key"):
            reason = "Борислав советует снова поискать: у телеги, колодца или межевого камня."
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
        from app.domains.world import progression222
        detail = progression222.ordinary_goal(raw, progression222.ORDER[0])
        if detail:
            return goal("forest","Карта · Чернолесье","Продолжить исследование леса",detail,"map",map_id=progression222.ORDER[0]),None
        if first_evening224.initial_route(raw):
            return goal("forest","Карта · Чернолесье","Исследовать лес",
                        "Опушка — начало лесной дороги. Осмотрись, вернись с добытыми припасами и подготовься к следующему пути.","map",map_id="REG_045_BLACKWOODS"),None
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


def _floor_goal(raw, view, state):
    # The book can also be opened from native Mire/Ridge endpoints, where
    # shared room stock is not part of the view. Never invent its status there.
    room = view.get("room") or raw.get("room") or "izba"
    need_borislav = not state.get("briefed") or bool(state.get("decision"))
    why = ("Под избой есть нижние помещения. Сведения из Топи помогут понять, "
           "как прежние хозяева защищали запасы и очаг.")
    if need_borislav:
        if room == "butchery_2":
            return goal("floor172_up", "Мясницкий погреб · лестница", "Подняться в Сырую клеть",
                        "Борислав ждёт в избе.", "floor172",target="up2",map_id="shelter")
        if room == "cellar_1":
            return goal("floor172_up", "Сырая клеть · лестница", "Подняться в избу",
                        "Борислав ждёт у очага.", "floor172",target="stairs",map_id="shelter")
        if state.get("decision"):
            return goal("floor172_report", "Изба · Борислав", "Доложить о находке",
                        "Передай Бориславу сведения и своё решение.", "floor172",target="elder",map_id="shelter")
        return goal("floor172_brief", "Изба · Борислав", "Спросить о нижнем проходе",
                    why,"floor172",target="elder",map_id="shelter")
    if room == "izba":
        return goal("floor172_down", "Изба · люк", "Спуститься в Сырую клеть",
                    "В клети находится вход в нижний погреб.", "floor172",target="hatch_stand",map_id="shelter")
    if room == "cellar_1":
        if not state.get("marked"):
            return goal("floor172_mark", "Сырая клеть · дверь", "Осмотреть нижнюю дверь",
                        "Проверь знак и выясни, что мешает проходу.", "floor172",target="rune_door172",map_id="shelter")
        floor_view=view.get("butchery172") or {}
        if floor_view.get("open") is False:
            return goal("floor172_unlock", "Сырая клеть · дверь", "Проверить припасы для прохода",
                        "Уточни, каких материалов не хватает для расчистки.", "floor172",target="rune_door172",map_id="shelter")
        return goal("floor172_enter", "Сырая клеть · дверь", "Проверить проход в погреб",
                    "Если дверь уже открыта, спустись.", "floor172",target="rune_door172",map_id="shelter")
    if not state.get("ledger"):
        return goal("floor172_ledger", "Мясницкий погреб", "Осмотреть старую запись",
                    "Сохрани сведения о нижнем ярусе.", "floor172",target="ledger172",map_id="shelter")
    return goal("floor172_decide", "Мясницкий погреб", "Решить судьбу найденной записи",
                "Выбери, как распорядиться найденными сведениями.", "floor172",target="ledger172",map_id="shelter")


def _smeltery_goal(raw, view, state):
    room = view.get("room") or raw.get("room") or "izba"
    why = "След Ермила привёл к запечатанной кузнице. Нужно узнать, что осталось от дела Хранителей."
    def step(code, location, target, action, rationale=why):
        return goal("floor174_"+code,location,action,rationale,"floor174",target=target,map_id="shelter")
    if not state.get("briefed") or state.get("decision"):
        if room=="smeltery_3":
            return step("up","Старая плавильня · лестница","up3","Подняться в Мясницкий погреб")
        if room=="butchery_2":
            return step("up","Мясницкий погреб · лестница","up2","Подняться в Сырую клеть")
        if room=="cellar_1":
            return step("up","Сырая клеть · лестница","stairs","Подняться в избу")
        if state.get("decision"):
            message = {
                "share": "Покажи Бориславу рисунок на бересте. Узнает ли он клеймо?",
                "keep": "Клинок остался на наковальне. Расскажи Бориславу о трёх насечках.",
                "question": "Чем знак на клинке похож на отметину у тебя на запястье? Спроси Борислава.",
            }.get(state["decision"], "Расскажи Бориславу о находке в кузнице.")
            return step("report","Изба · Борислав","elder","Доложить о клейме",message)
        return step("brief","Изба · Борислав","elder","Спросить о плавильне")
    if room=="izba":
        return step("down","Изба · люк","hatch_stand","Спуститься в Сырую клеть")
    if room=="cellar_1":
        return step("down","Сырая клеть · дверь","rune_door172","Спуститься в Мясницкий погреб")
    if room=="butchery_2":
        where="Мясницкий погреб · нижний проход"
        if not state.get("inspected"):
            return step("inspect",where,"lower_hatch174","Осмотреть запечатанный проход")
        if not state.get("marked"):
            return step("mark",where,"lower_hatch174","Рассмотреть кузнечное клеймо")
        shared=view.get("smeltery174") or {}
        if shared.get("open") is False:
            return step("unlock",where,"lower_hatch174","Проверить материалы для прохода",
                        "Руду ищи в ближней Топи; гвозди и янтарь есть в находках и у коробейника. Прежние взносы засчитываются.")
        return step("enter",where,"lower_hatch174","Проверить проход в плавильню","Если проход открыт, спустись ниже.")
    if not state.get("surveyed"):
        return step("survey","Старая плавильня · горн","forge174","Осмотреть заброшенную кузницу")
    if not state.get("fired"):
        return step("restore","Старая плавильня · горн","forge174","Восстановить горн",
                    "Узнай, какие припасы нужны. Уже работающий горн повторно разжигать не нужно.")
    if not state.get("produced"):
        return step("produce","Старая плавильня · горн","forge174","Выполнить первую выплавку",
                    "Обработай настоящую руду: используй рецепты горна.")
    if not state.get("clue"):
        return step("clue","Старая плавильня · наковальня","anvil174","Осмотреть незаконченный клинок")
    return step("decide","Старая плавильня · наковальня","anvil174","Решить, что рассказать о клейме")


# Chapter's native room requirement is authoritative. Follow existing
# physical transitions one by one; never use the chapter to teleport.
_MEMORY_ROOMS=("izba","cellar_1","butchery_2","smeltery_3")
_MEMORY_NAMES=("Изба","Сырая клеть","Мясницкий погреб","Старая плавильня")
def _memory_goal(raw,view,active):
    if not active or memory175.away(raw):
        return active
    room=view.get("room") or raw.get("room") or "izba"
    need=active.get("room") or active.get("requiredRoom")
    if need=="field" or (not need and active.get("mapId") not in (None,"shelter")):
        need="izba"
    if room==need or room not in _MEMORY_ROOMS or need not in _MEMORY_ROOMS:
        return active
    i,j=_MEMORY_ROOMS.index(room),_MEMORY_ROOMS.index(need)
    if i<j:
        target=("hatch_stand","rune_door172","lower_hatch174")[i]
        action="Спуститься: "+_MEMORY_NAMES[i+1]
    else:
        target=("stairs","up2","up3")[i-1]
        action="Подняться: "+_MEMORY_NAMES[i-1]
    return goal("memory175_room",_MEMORY_NAMES[i],action,
                "Следующий этап расследования находится в помещении «"+_MEMORY_NAMES[j]+"».",
                "floor174",target=target,map_id="shelter")


def _starosta_goal(raw,view,active):
    if not active or starosta177.away(raw) or shrine178.away(raw) or leshy179.away(raw) or rune193.away(raw):
        return active
    rooms=(*_MEMORY_ROOMS,"herbalist_4")
    names=(*_MEMORY_NAMES,"Знахарский чулан")
    room=view.get("room") or raw.get("room") or "izba"
    need=active.get("room") or active.get("requiredRoom")
    if need=="field" or (not need and active.get("mapId") not in (None,"shelter")):
        need="izba"
    if room==need or room not in rooms or need not in rooms:
        return active
    i,j=rooms.index(room),rooms.index(need)
    if i<j:
        target=("hatch_stand","rune_door172","lower_hatch174","lower_hatch176")[i]
        action="Спуститься: "+names[i+1]
    else:
        target=("stairs","up2","up3","up4")[i-1]
        action="Подняться: "+names[i-1]
    return goal("starosta177_room",names[i],action,
                "Следующий этап расследования находится в помещении «"+names[j]+"».",
                "floor176",target=target,map_id="shelter")

def _herbalist_goal(raw,view,state):
    room=view.get("room") or raw.get("room") or "izba"
    f=view.get("herbalist176") or {}
    why="След с незавершённого клинка ведёт к знахарям. Выясни, что известно о спасении героя."
    def step(code,location,target,action,rationale=why):
        return goal("floor176_"+code,location,action,rationale,"floor176",target=target,map_id="shelter")
    rooms=("izba","cellar_1","butchery_2","smeltery_3","herbalist_4")
    names=("Изба","Сырая клеть","Мясницкий погреб","Старая плавильня","Знахарский чулан")
    if room not in rooms: room="izba"
    i=rooms.index(room)
    if not state["briefed"] or state.get("decision"):
        if i:
            return step("up",names[i],("stairs","up2","up3","up4")[i-1],"Подняться: "+names[i-1])
        return step("report" if state.get("decision") else "brief",names[0]+" · Борислав","elder",
                    "Обсудить найденную запись" if state.get("decision") else "Спросить о лечебном следе")
    if i<3:
        return step("down",names[i],("hatch_stand","rune_door172","lower_hatch174")[i],"Спуститься: "+names[i+1])
    if i==3:
        where="Старая плавильня · нижний проход"
        if not state["inspected"]:
            return step("inspect",where,"lower_hatch176","Осмотреть запечатанный проход")
        if not state["marked"]:
            return step("mark",where,"lower_hatch176","Рассмотреть знахарскую печать")
        if f.get("open") is False:
            if any(row.get("code")=="eternal_ember" and row.get("missing",0)>0 for row in f.get("cost",())):
                return step("credit","Старая плавильня · горн","forge174","Восстановить недостающий зачёт углей",
                            "Используй действующий горн и растопку. Это вклад в открытие, а не бесплатный ресурс.")
            return step("unlock",where,"lower_hatch176","Подготовить материалы для прохода",
                        "Сверь смету. Слизь можно добыть самостоятельно на охоте на Пиявочника.")
        return step("enter",where,"lower_hatch176","Спуститься в Знахарский чулан")
    if not state["surveyed"]:
        return step("survey",names[4]+" · стол","healer","Осмотреть лекарское место")
    if not state["fired"]:
        return step("restore",names[4]+" · котёл","cauldron","Подтвердить первый розжиг")
    if not state["produced"]:
        return step("produce",names[4]+" · лекарские станции","healer","Приготовить первое лекарство")
    if not state["archived"]:
        return step("archive",names[4]+" · полка","shelf","Исследовать архив")
    if not state["clue"]:
        return step("clue",names[4]+" · журнал","ledger","Осмотреть личную запись")
    return step("decide",names[4]+" · журнал","ledger","Решить, что делать с записью")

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
    floor = floor172.personal(raw)
    floor_view = view.get("butchery172") or {}
    # feature flag is the authoritative admission to new scenes; existing
    # chapter data remains visible even when operational access is disabled.
    floor_enabled = floor_view.get("enabled", floor172.enabled())
    floor_eligible = floor172.eligible(raw)
    floor_done = bool(floor.get("reported"))
    floor_checks = [bool(floor.get(key)) for key,_,_ in BUTCHERY]
    floor_active = floor_enabled and floor_eligible and not floor_done
    grave_saved = raw.get(grave173.KEY) or {}
    grave_eligible = grave173.eligible(raw)
    grave_active = bool(grave_eligible and (grave173.enabled() or grave173.away(raw)))
    grave_facts = grave173.campaign_facts(raw) if grave_active or grave_saved else None
    ridge_started = bool(ridge and (ridge.get("step") not in {None,"briefing"} or ridge.get("revision",0)>0))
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
    hearth_rows=HEARTH
    if first_evening224.marked(raw):
        hearth_rows=tuple((key,title,{"outside":"Возвращаясь с хворостом, ты увидел дым над крышей. Теперь знаешь дорогу домой.",
             "home":"Хворост у тебя в рюкзаке. За дверью темнеет — первая ночь близко."}.get(key,summary))
             for key,title,summary in HEARTH)
    steps = _steps(hearth_rows,hearth_checks,1)
    clues = []
    characters = []
    decisions = []
    recap = ("Чёрный Мор застал тебя в дороге. Борислав помог добраться до схрона."
             if "FLAG_045_IDOL_RIFT_TRUTH" not in set(raw.get("road_flags",[])) else WHY)
    memory_relic = None
    destination = None
    if flags & {"asked_identity","asked_location","asked_rescue","tried_leave_early","prologue_dialogue_done"} or view.get("done"):
        characters.append(_clue("Борислав","Старейшина избы, помогает выжившим и ведёт расследование долины."))
    if "asked_identity" in flags:
        clues.append(_clue("Хранители Межи","Борислав назвался последним учеником межевого знахаря: схрон строили, чтобы удержать подземный разлом."))
    if "asked_rescue" in flags:
        clues.append(_clue("Утраченная память","Борислав нашёл тебя у занесённой тропы. В твоём шёпоте слышались слова про колокол и шаги в тумане."))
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
                  " Общий сруб уже стал твоим домом; подробности раннего пути не сохранились.")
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
        if floor.get("briefed"):
            steps.extend(_steps(BUTCHERY,floor_checks,2,prefix="2-floor"))
        if floor.get("marked"):
            clues.append(_clue("Знак на двери", "На старой двери обнаружена тройная межевая насечка Хранителей."))
        if floor.get("ledger"):
            clues.append(_clue("Запись в Мясницком погребе",floor172.LEDGER))
        if floor.get("decision") in floor172.DECISIONS:
            label, report = floor172.DECISIONS[floor["decision"]]
            decisions.append(_clue("Решение о записи",label + (". " + report if floor_done else "")))
        if floor_done:
            recap += " Осмотрен Мясницкий погреб. Старая запись передана Бориславу; способ обращения с ней сохранён."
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
        if grave_facts:
            # Native chapter owns the graph and its earned facts. Projection
            # adds no new story flags and exposes no unseen choices or clues.
            steps.extend(grave_facts.get("steps",()))
            clues.extend(grave_facts.get("clues",()))
            decisions.extend(grave_facts.get("decisions",()))
            characters.extend(_clue(c["name"],c["text"]) for c in grave_facts.get("characters",()))
        if grave_facts and (grave_active or grave_saved) and ridge_done and floor_done:
            chapter=4
            progress=grave_facts["progress"]
            checks=[True]*progress["done"]+[False]*(progress["total"]-progress["done"])
            complete=bool(grave_facts["complete"])
            active=grave_facts.get("goal") if grave_active and not complete else None
            blocked=grave_facts.get("blocked") if grave_active else (None if complete else "Расследование Погоста временно недоступно; сведения сохранены.")
            recap += " " + grave_facts.get("recap", "Сведения с Кряжа и из погреба требуют нового расследования.")
            if active and not grave173.away(raw):
                room=view.get("room") or raw.get("room") or "izba"
                if room in {"cellar_1","butchery_2"}:
                    active=goal("grave173_up", "Мясницкий погреб · лестница" if room=="butchery_2" else "Сырая клеть · лестница",
                                "Подняться в Сырую клеть" if room=="butchery_2" else "Подняться в избу",
                                "Продолжить расследование у очага, не теряя прежние записи.", "fixture",
                                target="up2" if room=="butchery_2" else "stairs",map_id="shelter")
        elif not mire_done and not (ridge and not ridge_done and ridge067.branch(raw)):
            chapter=1
            checks=mire_checks
            active,blocked=_mire_goal(raw,{**view,"_campaignMireEligible":mire060.eligible(home_raw,flags)},prelude,mire,mire_open)
            complete=False
        else:
            complete=ridge_done and not floor_active
            if floor_active and (not ridge_started or ridge_done):
                chapter=3
                checks=floor_checks
                active,blocked=_floor_goal(raw,view,floor),None
                if ridge_done:
                    recap += " Тропа с Кряжа отмечена. Сведения о нижнем погребе ещё предстоит проверить."
                if floor.get("ledger"):
                    recap += " В погребе найдена старая запись."
            elif complete or ridge067.branch(raw):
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
        # Epilogue is personal, never inferred from communal room payment.
        # Retain its known facts after feature disable, without inventing a chapter.
        found_smeltery=floor174.personal(raw)
        has_smeltery=bool(raw.get(floor174.KEY))
        can_smeltery=floor174.eligible(raw)
        smeltery_enabled=(view.get("smeltery174") or {}).get("enabled", floor174.enabled())
        if has_smeltery or (can_smeltery and smeltery_enabled and grave_facts and grave_facts["complete"]):
            smeltery_checks=[bool(found_smeltery.get(key)) for key,_,_ in SMELTERY]
            steps.extend(_steps(SMELTERY,smeltery_checks,4,prefix="4-floor"))
            if found_smeltery.get("marked"):
                clues.append(_clue("Кузнечное клеймо","У прохода найден старый знак мастера."))
            if found_smeltery.get("clue"):
                clues.append(_clue("Незаконченный клинок",floor174.CLUE))
            if found_smeltery.get("decision") in floor174.DECISIONS:
                label,report=floor174.DECISIONS[found_smeltery["decision"]]
                decisions.append(_clue("Решение о клейме",label + (". "+report if found_smeltery.get("reported") else "")))
            if can_smeltery:
                chapter=5
                checks=smeltery_checks
                complete=bool(found_smeltery.get("reported"))
                active=_smeltery_goal(raw,view,found_smeltery) if smeltery_enabled and not complete else None
                blocked=None if smeltery_enabled or complete else "Доступ к плавильне временно отключён. Улики и взносы сохранены."
                recap = recap.replace(" Доступная история завершена; обнаружен запечатанный проход, а не работающий третий этаж.", "")
                recap += " После расследования Погоста получено личное право исследовать плавильню."
                if found_smeltery.get("clue"):
                    recap += " Знак на незавершённом клинке связан со знаком героя."
                if complete:
                    recap += " Дым старого горна: расследование завершено. Следующий ярус физически ещё недоступен."
        # Only the previous personal report admits the new chapter; all prior
        # records stay intact. The catalogue exposes only discovered evidence.
        memory_saved=raw.get(memory175.KEY) or {}
        memory_eligible=memory175.eligible(raw)
        memory_active=bool(memory_eligible and (memory175.enabled() or memory175.away(raw)))
        if memory_saved or (memory_active and found_smeltery.get("reported")):
            facts=memory175.campaign_facts(raw)
            if facts:
                memory_relic = memory175.relic(memory175.state(raw))
                steps.extend(facts.get("steps",()))
                clues.extend(facts.get("clues",()))
                decisions.extend(facts.get("decisions",()))
                characters.extend(_clue(c["name"],c["text"]) for c in facts.get("characters",()))
                if memory_eligible:
                    chapter=6
                    progress=facts["progress"]
                    checks=[True]*progress["done"]+[False]*(progress["total"]-progress["done"])
                    complete=bool(facts["complete"])
                    active=_memory_goal(raw,view,facts.get("goal")) if memory_active and not complete else None
                    blocked=facts.get("blocked") if memory_active else (None if complete else "Расследование временно приостановлено; сведения сохранены.")
                    recap=recap.replace(" Дым старого горна: расследование завершено. Следующий ярус физически ещё недоступен."," Дым старого горна: расследование завершено.")
                    recap+=" "+facts.get("recap","")
        if (floor176.enabled() and floor176.eligible(raw)) or raw.get(floor176.KEY):
            state176=floor176.personal(raw)
            if floor176.eligible(raw):
                chapter=7
                facts176=floor176.campaign_facts(raw)
                progress=facts176["progress"]
                checks=[True]*progress["done"]+[False]*(progress["total"]-progress["done"])
                complete=bool(facts176["complete"])
                active=_herbalist_goal(raw,view,state176) if floor176.enabled() and not complete else None
                blocked=None if floor176.enabled() or complete else "Чулан временно закрыт. Вклады и сведения сохранены."
                steps.extend(facts176.get("steps",[]))
                clues.extend(facts176.get("clues",[]))
                decisions.extend(facts176.get("decisions",[]))
                recap=recap.replace(" Знахарский чулан пока физически закрыт.","")
                recap+=" "+facts176.get("recap","")
        admitted177=starosta177.eligible(raw)
        active177=admitted177 and (starosta177.enabled() or starosta177.away(raw))
        if raw.get(starosta177.KEY) or active177:
            facts177=starosta177.campaign_facts(raw)
            if facts177:
                steps.extend(facts177.get("steps",()))
                clues.extend(facts177.get("clues",()))
                decisions.extend(facts177.get("decisions",()))
                characters.extend(_clue(c["name"],c["text"]) for c in facts177.get("characters",()))
                if facts177.get("relic"):
                    memory_relic=facts177["relic"]
                if admitted177:
                    chapter=8
                    progress=facts177["progress"]
                    checks=[True]*progress["done"]+[False]*(progress["total"]-progress["done"])
                    complete=bool(facts177["complete"])
                    active=_starosta_goal(raw,view,facts177.get("goal")) if active177 and not complete else None
                    blocked=facts177.get("blocked") if active177 else (None if complete else "Расследование приостановлено; сведения сохранены.")
                    recap=recap.replace(" Безопасный проход туда и дальнейшее расследование пока недоступны."," Безопасный проход туда пока недоступен.")
                    recap+=" "+facts177.get("recap","")
        admitted178=shrine178.eligible(raw)
        active178=admitted178 and (shrine178.enabled() or shrine178.away(raw))
        if raw.get(shrine178.KEY) or active178:
            facts178=shrine178.campaign_facts(raw)
            if facts178:
                steps.extend(facts178.get("steps",()))
                clues.extend(facts178.get("clues",()))
                decisions.extend(facts178.get("decisions",()))
                characters.extend(_clue(c["name"],c["text"]) for c in facts178.get("characters",()))
                if admitted178:
                    chapter=9
                    progress=facts178["progress"]
                    checks=[True]*progress["done"]+[False]*(progress["total"]-progress["done"])
                    complete=bool(facts178["complete"])
                    active=_starosta_goal(raw,view,facts178.get("goal")) if active178 and not complete else None
                    blocked=facts178.get("blocked") if active178 else (None if complete else "Исследование приостановлено; сведения сохранены.")
                    recap=recap.replace(starosta177.COMPLETION,"Расследование старосты завершено.")
                    recap+=" "+facts178.get("recap","")
        admitted179=leshy179.eligible(raw)
        active179=admitted179 and (leshy179.enabled() or leshy179.away(raw))
        if raw.get(leshy179.KEY) or active179:
            facts179=leshy179.campaign_facts(raw)
            if facts179:
                steps.extend(facts179.get("steps",()))
                clues.extend(facts179.get("clues",()))
                decisions.extend(facts179.get("decisions",()))
                characters.extend(_clue(c["name"],c["text"]) for c in facts179.get("characters",()))
                if admitted179:
                    chapter=10
                    progress=facts179["progress"]
                    checks=[True]*progress["done"]+[False]*(progress["total"]-progress["done"])
                    complete=bool(facts179["complete"])
                    active=_starosta_goal(raw,view,facts179.get("goal")) if active179 and not complete else None
                    blocked=facts179.get("blocked") if active179 else (None if complete else "Исследование приостановлено; сведения сохранены.")
                    recap=recap.replace(shrine178.COMPLETION,"Копии доставлены к очагу; след найден.")
                    recap+=" "+facts179.get("recap","")
        admitted193=rune193.eligible(raw)
        active193=admitted193 and (rune193.enabled() or rune193.away(raw))
        if raw.get(rune193.KEY) or active193:
            facts193=rune193.campaign_facts(raw)
            if facts193:
                steps.extend(facts193.get("steps",()))
                clues.extend(facts193.get("clues",()))
                decisions.extend(facts193.get("decisions",()))
                characters.extend(_clue(c["name"],c["text"]) for c in facts193.get("characters",()))
                if admitted193:
                    chapter=11
                    progress=facts193["progress"]
                    checks=[True]*progress["done"]+[False]*(progress["total"]-progress["done"])
                    complete=bool(facts193["complete"])
                    active=_starosta_goal(raw,view,facts193.get("goal")) if active193 and not complete else None
                    blocked=facts193.get("blocked") if active193 else (None if complete else "Исследование приостановлено; сведения сохранены.")
                    recap=recap.replace(leshy179.COMPLETION,"Личное испытание завершено.")
                    recap+=" "+facts193.get("recap","")
                    sanctum=view.get("sanctum194") or {}
                    if complete and sanctum.get("enabled") and sanctum.get("eligible"):
                        opened = bool(sanctum.get("open"))
                        inside = opened and view.get("room")=="sanctum_5"
                        seen = opened and raw.get("floor194AltarSeen") is True
                        if seen:
                            action = "Капище открыто" if inside else "Перечитать запись у алтаря"
                            detail = "На камне остались следы двух ладоней. Дальняя арка по-прежнему запечатана."
                            recap += " У алтаря ты узнаёшь знак Межи. За дальней аркой пока нет пути."
                        elif inside:
                            action = "Осмотреть каменный алтарь"
                            detail = "Печать осталась за спиной. Вглядись в потёртый камень перед собой."
                            recap += " Ты в капище. Перед тобой каменный стол."
                        elif opened:
                            action = "Посетить капище"
                            detail = "Проход открыт общиной. Повторный вклад не нужен."
                            recap += " Община открыла капище. Спуск в Знахарском чулане."
                        else:
                            action = "Осмотреть нижнюю печать"
                            detail = "У печати можно узнать об открытии прохода."
                            recap += " У нижней печати Знахарского чулана можно проверить условия открытия."
                        destination = dict(name="Запечатанное капище", action=action,
                            where="Запечатанное капище" if inside else "Знахарский чулан",
                            text=detail)
        if active and view.get("recover",0)>0:
            blocked="Сначала восстанови силы у очага; сюжетная цель сохранена."
        if active and (view.get("sparks153") or {}).get("spirit"):
            blocked="Сейчас ты в Нави. Вернись к жизни, чтобы продолжить основную историю."
    from app.domains.world import progression222
    if view.get("done") and first_evening224.initial_route(raw):
        # The next chapter name is not known simply because training ended.
        # The two actual forest returns finish this initial route; no counter
        # from the future Mire chapter competes with the prologue.
        chapter=0
        roads=raw.get("road_count",0)
        checks=[*hearth_checks,roads>=1,roads>=2]
        # This last marker belongs to the second return AND local discovery.
        # Old profiles retain the two-return rule.
        if roads >= 2 and progression222.active(raw):
            checks[-1] = progression222.local_complete(raw, progression222.ORDER[0])
        if roads>=1:
            steps.append(dict(id="hearth:forest_return",title="Разведка Чернолесья",
                      summary="Первый полный лесной маршрут пройден; припасы принесены домой.",done=True,chapter=1))
    if view.get("done") and active is None and (local:=progression222.next_local_goal(raw)):
        region,detail=local
        name=next(r["name"] for r in expedition.regions if r["id"]==region)
        active=goal("regional_progress225","Карта · "+name,"Продолжить исследование",detail,"map",map_id=region)
        complete=False
        blocked=None
    done_count = len(checks) if (chapter==1 and mire_done or chapter==2 and ridge_done) else sum(checks)
    result=dict(chapter=CHAPTERS[chapter],goal=active,progress={"done":done_count,"total":len(checks)},
                recap=recap,steps=steps,clues=clues,characters=[dict(name=c["title"],text=c["text"]) for c in characters],decisions=decisions,complete=complete)
    if destination:
        result["destination"]=destination
    if blocked:
        result["blocked"]=blocked
    if memory_relic:
        result["relic"]=memory_relic
    from app.domains.world import known227, hearth276
    hearth276.project(raw,view,result)
    result["investigation227"]=known227.investigation(raw,clues,result["characters"],steps,result.get("goal"),biography)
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

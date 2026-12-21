"""Editorial layer for the existing Mire route. No transitions, battle rules or loot."""
from app.domains.world import mire060, mire063

TASKS = (
    ("boots", "Сапоги для трясины", "Поговори с Бориславом. Если есть целая обувь и свет, возьми их к гати."),
    ("causeway", "Осевшая гать", "Найди межевую сваю и вернись к Бориславу с вестью."),
    ("tracks", "Следы волочения", "Прочти след дозора на настиле и осмотри дорогу к заводи."),
    ("backwater", "Голоса заводи", "Доберись до меток за Болотником. Мавку можно выслушать или обойти."),
    ("toll", "Зарубки старосты", "Сопоставь метки и выясни, что связывает смотрителя с переправой."),
    ("rigging", "Оснастка для гати", "Наметь обратный путь по настилу и проверь припасы перед боем."),
    ("keeper", "Зов с мёртвого шлюза", "Подготовься к встрече с Гатейником или отступи в избу, не теряя сведений."),
    ("price", "Цена сухой земли", "Реши судьбу переправы и доложи Бориславу. Трофей выдаётся прежним способом."),
)

EVIDENCE = (
    ("belt", "Обрывок ремня старосты", "Ремень на свае порван, а не срезан. Смотритель держался за переправу до последнего."),
    ("drag", "След дозора", "Глубокая борозда тянется от настила к заводи. Дозор перестал идти строем именно здесь."),
    ("marks", "Метки на шлюзе", "Насечки показывают, где вода поднимается выше настила. Это замеры, а не заклинание."),
    ("toll", "Цена переправы", "Уровень воды поднимался, а приказ не менялся. На другом берегу всё ещё ждали люди."),
    ("signal", "Сигнал у мёртвого шлюза", "Три удара означали, что настил закрыт. Гатейник повторяет старый дозорный сигнал, хотя смены больше нет."),
)

PREP = (
    "Проверь прочность надетого оружия. Сломанное не поможет в схватке.",
    "Если не хватает здоровья или сил, вернись к печи. Улики сохранятся.",
    "На подготовке можно выбрать припасы из рюкзака. Крюки из Мясницкого погреба не требуются.",
)


def exchange(speaker, first, reply, last):
    return [{"speaker": speaker, "text": first},
            {"speaker": "Герой", "text": reply},
            {"speaker": speaker, "text": last}]


DIALOGUES = {
    "alarm": {
        "speaker": "Борислав",
        "turns": exchange("Борислав", "Гать осела. Доски с виду сухие, а одна нога уже может уйти в жижу.",
                          "Как возвращаться, если настил развалится?",
                          "Назад по своим меткам. И слушай воду: на гати она первой подаёт голос."),
        "options": {
            "lore_boots": ("Спросить про обувь", "Целая обувь бережёт ноги. Но не откладывай поиски из-за новой пары."),
            "lore_lantern": ("Спросить, зачем брать свет", "Факел помогает рассмотреть следы и заметить сухой обход. Если его нет, держись знакомого настила."),
        },
    },
    "patrol": {
        "speaker": "Борислав · перед выходом",
        "turns": exchange("Борислав", "Если найдёшь след дозора, сперва посмотри, куда он шёл. Не хватай первое железо, что блеснёт.",
                          "А если след оборвётся?", "Сравни отпечатки на сухих досках и у самой воды. Один след в топи ничего не доказывает."),
        "options": {
            "lore_tracks": ("Сверить борозду со следом дозора", "Борозда идёт поперёк шагов. Дозор заметил что-то у заводи, а не свернул по своей воле."),
            "lore_notch": ("Присмотреться к метке на настиле", "Насечку видно с сухого края. Тот, кто её оставил, знал, что доски разойдутся."),
        },
    },
    "backwater": {
        "speaker": "Голос из камышей",
        "turns": exchange("Голос", "На смену никто не пришёл. Смотритель всё стоит на своём месте.",
                          "Кому он теперь открывает дорогу?", "Тому, кого помнит. Остальным отвечает дерево под корневой палицей."),
        "options": {
            "lore_voice": ("Выслушать издали", "Голос говорит о смене, а не о проклятии. Смотритель всё ещё ждёт дозорных."),
            "lore_shore": ("Сверить берег со следами", "Следы сходятся к гати. От неё обратно по сухому берегу никто не уходил."),
        },
    },
    "order": {
        "speaker": "Герой · над записями",
        "turns": exchange("Герой", "Сюда записывали не только, когда чинить настил. В приказе есть время, до которого никого не пускали.",
                          "А те, кто остался на другом берегу?", "Их слышали. Почему им так и не открыли, в приказе не сказано."),
        "options": {
            "lore_tally": ("Сопоставить дни и отметки воды", "Пока вода прибывала, приказ оставался прежним. Тем, кто остался за гатью, пришлось ждать."),
            "lore_sluice_marks": ("Сверить зарубки с приказом", "В приказе велели ждать рассвета. На свае видно, что к утру настил уже должен был уйти под воду."),
        },
    },
    "report": {
        "speaker": "Борислав · после возвращения",
        "turns": exchange("Борислав", "Казалось, если закрыть гать, Мор не перейдёт. А люди за водой остались ждать.",
                          "Смотритель так и не дождался смены.", "Теперь переправа не его забота. За твоим решением отвечают живые."),
        "options": {},
    },
    "sluice": {
        "speaker": "Еремей",
        "turns": exchange("Гатейник", "На ту сторону не ходят. Три удара слышал?",
                          "Слышал. А кто тебя здесь сменит?", "Некому. Значит, стоять мне."),
        "options": {
            "lore_signal": ("Спросить о трёх ударах", "Когда смена ещё приходила, три удара закрывали настил. Теперь Гатейник подаёт сигнал в пустоту."),
            "lore_watch": ("Спросить, кого он ждёт", "Еремей всё ещё помнит дозор. Только имена и лица у него смешались."),
        },
    },
}


def _dialogue_key(s):
    if s.get("status") in {"report", "pending"} and s.get("atHut", True):
        return "report"
    if s.get("status") != "investigation" or s.get("atHut", True):
        return None
    episode = s.get("episode")
    if episode == "sluice":
        # Until the native option has actually been taken, don't assert a
        # conversation with the boss or that the hero knows his personal name.
        return episode if s.get("discovered") and mire063.heard_keeper(s) else None
    return episode if episode in DIALOGUES else None


def options(s, draining=False):
    key = _dialogue_key(s)
    if not key or draining or (s.get("testimony145") or {}).get(key):
        return ()
    return tuple(DIALOGUES[key]["options"])


def select(s, action, draining=False):
    if action not in options(s, draining):
        raise ValueError("Эта реплика больше недоступна")
    key = _dialogue_key(s)
    answers = dict(s.get("testimony145") or {})
    answers[key] = action
    s["testimony145"] = answers
    mire063.remember(s, "chronicle", DIALOGUES[key]["options"][action][1])


def read_dialogue(s, draining):
    key = _dialogue_key(s)
    if key is None:
        return None
    row = DIALOGUES[key]
    result = {"id": key, "speaker": row["speaker"], "turns": row["turns"],
              "choices": [{"id": a, "label": row["options"][a][0]} for a in options(s, draining)]}
    if answer := row["options"].get((s.get("testimony145") or {}).get(key)):
        result["answer"] = answer[1]
    return result


def last_task(raw, s, prelude):
    if s:
        if s.get("status") in {"decision", "report", "pending", "complete"} or mire063.BOSS in s.get("defeated", ()):
            return 8
        episode = s.get("episode")
        if episode == "backwater":
            return 4
        if episode == "order":
            return 5
        if episode == "sluice":
            if not s.get("discovered"):
                return {"tracks": 3, "backwater": 4, "order": 5}[mire063.order_return(s)]
            if (s.get("activeEnemy") == mire063.BOSS or
                any(e.get("id") == "prepare_boss" for e in s.get("choicesLog", ()))):
                return 7
            return 6
        return 3
    stage = (prelude or {}).get("stage") or (raw.get(mire060.KEY) or {}).get("state")
    return 3 if stage == "goal" else 2 if stage in {"prepare", "debrief"} else 1


def project(raw, s=None, *, prelude=None, draining=False):
    """Derive milestones from native saves; never write on read and never gate a route."""
    if (s is None and not prelude) or (s and s.get("status") == "locked"):
        return None
    s = s or {}
    pos = last_task(raw, s, prelude)
    finished = s.get("status") == "complete" and s.get("rewardStatus") == "granted"
    known = set(s.get("clues", ()))
    old = raw.get(mire060.KEY) or {}
    found = (
        finished or mire060.CLUE_ID in known or old.get("clue") and old.get("outcome") in mire060.SUCCESS_OUTCOMES,
        finished or "patrol_track" in known,
        finished or "sluice_marks" in known,
        finished or "sluice_marks" in known and s.get("episode") in {"order","sluice"},
        finished or bool(s.get("discovered")),
    )
    tasks = []
    current = None
    for i, (id_, title, summary) in enumerate(TASKS, 1):
        status = "complete" if finished or i < pos else "current" if i == pos else "later"
        row = dict(id=id_, number=i, title=title if status != "later" else "Не открыто",
                   summary=summary if status != "later" else "", status=status)
        tasks.append(row)
        if status == "current":
            current = row
    clues = [dict(id=id_, title=title, text=text, found=True) if earned else dict(id=id_, title="Неизвестная улика", found=False)
             for (id_, title, text), earned in zip(EVIDENCE, found)]
    result = {"tasks": tasks, "clues": clues, "completed": finished}
    if current:
        result["current"] = current
    if not finished and pos in {6, 7}:
        result["prepared"] = list(PREP)
    if dialogue := read_dialogue(s, draining):
        result["dialogue"] = dialogue
    if finished:
        # A survivor can read these accounts without replaying or claiming anything.
        result["archive"] = [{"id": k, "speaker": d["speaker"], "turns": d["turns"]} for k,d in DIALOGUES.items()]
    return result


def overview(raw, view):
    """Small projection for the world map, the inn and the general Chronicle."""
    saved = raw.get(mire063.KEY)
    if not (view.get("mireStory") or (saved or {}).get("status") == "complete"):
        saved = None
    prelude = view.get("mire")
    if not saved and not view.get("mireStory") and (prelude or {}).get("stage") == "goal":
        return None  # An OFF rollout must not advertise a new route.
    data = project(raw, saved, prelude=prelude, draining=True)
    if data is not None:
        return {k:v for k,v in data.items() if k != "dialogue"}
    return None

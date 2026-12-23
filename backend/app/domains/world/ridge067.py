"""Private, additive chapter 2 state. No inference from inventory or legacy regions."""

from app.domains.world import grave173
from copy import deepcopy
from ipaddress import ip_address

from app.core.config import settings
from app.domains.world import mire063

KEY = "dry_ridge067"
LOOT = {"take_slate": ("ridge_slate","Сланцевая пластина"),
        "take_felt": ("ridge_watch_felt","Войлок дозорных"),
        "take_bronze": ("ridge_bell_bronze","Звонарная бронза")}
TROPHY = {"code": "ridge_cracked_clapper", "name": "Расколотое било"}
BRANCHES = {
    "restore": ("Дозор ждёт", "Борислав кладёт на стол копию открытого перечня. На краю три зарубки: дальняя дозорная точка ещё могла отвечать.", "Сверить список дозора", "Список с зарубками"),
    "burn": ("Сухая дорога", "Под золой старой гати нашли след сапога к сухому берегу. Борислав просит проверить, куда повели людей, не возвращая старую переправу.", "Взять зарисовку сухого обхода", "След на сухой кромке"),
    "secret": ("Ответ без свидетелей", "Борислав выжидает, пока изба опустеет. Промежутки между тремя ударами совпали с пометкой у дальней дозорной точки.", "Запомнить интервалы стука", "Интервалы трёх ударов"),
}
DECISIONS = {
    "beacon": ("Зажечь безопасный сигнал", "Выжившие узнают путь к укрытию. Имена в дозорном списке остаются закрыты."),
    "silent": ("Отметить тропу без звона", "Дорогу найдут по вешкам; открытый сигнал не выдаст места, где прячутся люди."),
    "witness": ("Вернуться со свидетельством", "Схема пути остаётся у проводников; в летопись попадёт рассказ с согласия свидетелей."),
}
CONSEQUENCES = {
    "restore": "Новая дорога дополняет общинную переправу; общий дозор остаётся.",
    "burn": "Сухая тропа становится основным путём. Сожжённую гать не восстанавливают.",
    "secret": "Проводники получают путь без стёртой приписки и имён свидетелей.",
}


def isolated(url):
    """QA authorization only; never use this to authorize production routes."""
    if not settings.enable_ridge067 or settings.app_env.strip().lower() not in {"development", "test"}:
        return False
    if url.drivername != "postgresql+asyncpg" or url.database != "shron_mire063_ridge067" or url.query:
        return False
    try:
        return ip_address(url.host or "").is_loopback
    except ValueError:
        return False


def branch(raw):
    old = raw.get(mire063.KEY) or {}
    decision = old.get("decision")
    if (decision in BRANCHES and old.get("status") in {"complete", "pending"} and old.get("atHut") is True
            and old.get("readyForNext") is True and mire063.BOSS in old.get("defeated", ())):
        return decision
    return None


def away(raw):
    return bool((raw.get(KEY) or {}).get("away"))


def initial(decision):
    assert decision in BRANCHES
    return dict(v=1, revision=0, step="briefing", firstDecision=decision, away=False,
                clues=[], settled=[], gathered=[], delivered=[], weather=None, visited=[], encounter=None, battle=None,
                choice=None, rewardGranted=False, log=[], checkpoint="ascent", favor=None)


def copy_state(raw):
    saved = raw.get(KEY)
    return deepcopy(saved) if saved else initial(branch(raw))


def entry(raw, enabled):
    if not enabled or raw.get("edge") or grave173.any_away(raw) or not branch(raw):
        return None
    return {"canOpen": True, "mustResume": away(raw)}


def row(id, label, note=None):
    return {"id": id, "label": label, **({"note": note} if note else {})}


SCENES = {
    "briefing": ("Борислав у очага", "Послушай, что стало известно после истории гати."),
    "tracks": ("Знаки сигнальщиков", "Сопоставь первую улику с меткой на старой схеме."),
    "supply": ("Готовься к подъёму", "На гребне короче, но открыто ветру. Под камнями дольше, зато можно согреться."),
    "ascent": ("Первая высота", "Снег чертит направление порывов. Не все отметки на камнях принадлежат дозору."),
    "markers": ("Подлинные вешки", "На двух камнях насечка продолжает старую отметку дозора. Третья ведёт на обрыв."),
    "witness": ("Следы пропавших", "За камнями тесно. Два ряда отпечатков показывают: часть людей пережила ночь."),
    "watch": ("Заброшенный дозор", "В укрытии тетрадь сигнальщика: надорваны страницы, но остался порядок безопасных сигналов."),
    "tower": ("Звонница", "Под башней меняется безопасная сторона площадки. Лицом к звону стоять нельзя."),
    "tower_prep": ("Под колоколом", "С уступа легче обойти удар. За камнем звуковая волна слабее."),
    "battle": ("На площадке", "Следи за намерением и используй укрытие."),
    "decision": ("После звона", "На кряжу остались живые. Реши, как помочь, не перечёркивая судьбу переправы."),
    "return": ("Дорога к очагу", "Свидетельства уже есть. Борислав ждёт доклада."),
    "paused": ("Передышка в избе", "Знания сохранены. Можно вернуться по отмеченной тропе."),
    "report": ("У огня", "Расскажи Бориславу, что нашёл и какой путь оставил людям."),
    "complete": ("Звон умолк", "Тропа отмечена, свидетели не забыты."),
}
GOALS = {
    "briefing": "Поговори с Бориславом", "tracks": "Сопоставь след сигнальщиков",
    "supply": "Проверь припасы и выбери выход", "ascent": "Выбери дорогу по ветру",
    "markers": "Распознай подлинные вешки", "witness": "Проверь следы людей",
    "watch": "Найди запись дозорного", "tower": "Осмотри основание Звонницы",
    "tower_prep": "Займи позицию перед звоном", "battle": "Следи за намерением и безопасной стороной",
    "decision": "Реши, как помочь выжившим", "return": "Вернись к очагу",
    "paused": "Восстанови силы или продолжи от отмеченного места",
    "report": "Доложи Бориславу", "complete": "Путь отмечен",
}
TRACKS = {
    "restore": "Три зарубки совпадают с местом наблюдателя из открытого перечня.",
    "burn": "От обгоревшей кромки тянется сухая тропа; старую переправу не возводят.",
    "secret": "Записка подтверждает паузы между стуками; содержание приписки остаётся тайной.",
}
ENCOUNTERS = [
    ("slope_wolf", "Волк сторожит край тропы"),
    ("bell_raven", "Ворон поднимает тревогу"),
    ("boundary_guard", "Межевой сторож закрывает проход"),
    ("frost_wanderer", "Странник несёт ледяную пыль"),
    ("lost_watchman", "Дозорный идёт на звук"),
]
CLUES = {
    "mark_rune": "Парные зарубки на вешках",
    "bootprints": "Две цепочки следов за укрытием",
    "watch_ledger": "Записка сигнальщика",
}
SUPPLIES = {"slate": "Сланцевая пластина", "felt": "Войлок дозорных", "bronze": "Звонарная бронза"}

FIELD_NOTES = (
    ("mark_rune", "Зарубки старого дозора ведут к укрытиям. Сигнальщики прокладывали путь не для боя, а для отхода."),
    ("bootprints", "Два следа уходят за камни: люди пережидали звон в укрытии, а не бежали по открытому склону."),
    ("watch_ledger", "По записи Звонарь ловит шаги: отвлеки его шумом или зайди сбоку. Звон пережди за камнем, бей в передышку."),
)


def bell_discovery122(s):
    """Write no new flags; a note is visible only after its clue was earned."""
    known = s.get("clues") if isinstance(s, dict) else None
    if not isinstance(known, (list, tuple)):
        return None
    return next((note for key, note in reversed(FIELD_NOTES) if key in known), None)


def objective(s, allowed, *, recovering=False):
    if s["step"] == "paused" and recovering:
        return "Восстанови силы у очага, затем вернись по отмеченной тропе"
    if any(action["id"] == "face" for action in allowed):
        return "Реши, как пройти мимо угрозы. Схватка необязательна"
    return GOALS[s["step"]]


def remember(s, key, item):
    if item not in s[key]:
        s[key].append(item)


def change(s, step):
    s["step"] = step
    remember(s,"visited",step)


def choices(s, weather_actions):
    step = s["step"]
    if step == "briefing":
        return [row("talk", BRANCHES[s["firstDecision"]][2])]
    if step == "tracks":
        return [row("read_signal_track","Сверить метку сигнальщиков")]
    if step == "supply":
        return [row("depart","Выйти на подъём")]
    if step == "paused":
        return [row("resume","Вернуться по своим следам")]
    if step == "report":
        return [row("report","Рассказать Бориславу и забрать трофей")]
    if step == "complete" or step == "battle":
        return []
    out = [row("home","Вернуться в избу")]
    if step == "ascent":
        return weather_actions
    if s.get("encounter") and step not in {"return","decision"}:
        index = [k for k,_ in ENCOUNTERS].index(s["encounter"])
        return [*out, row("face","Принять бой",ENCOUNTERS[index][1]),
                row("avoid","Обойти опасность под камнями",
                    "Не поднимает тревогу, но открытый обход может отнять тепло.")]
    if step == "markers":
        out += [row("check_marks","Сверить две подлинные вешки"), row("take_slate","Поднять сланцевую пластину")]
    elif step == "witness":
        out += [row("trace_tracks","Проследить отпечатки"), row("take_felt","Осмотреть войлок под стеной")]
    elif step == "watch":
        out += [row("read_ledger","Прочесть запись сигнальщика"), row("take_bronze","Поднять обломок бронзы")]
    elif step == "tower":
        out += [row("inspect_tower","Осмотреть основание Звонницы")]
    elif step == "tower_prep":
        out += [row("prepare_boss","Начать бой","Текущая позиция влияет на укрытие и обход.")]
        if s.get("battleApproach") != "shelter":
            out += [row("prepare_shelter","Занять каменное укрытие","Надёжнее против сильного звона.")]
        if s.get("battleApproach") != "ledge":
            out += [row("prepare_ledge","Занять уступ","Лучше для бокового обхода, но меньше укрытия.")]
    elif step == "decision":
        out += [row(key,value[0]) for key,value in DECISIONS.items()]
    return [c for c in out if c["id"] not in s.get("gathered",())]


def notice(s, encounter):
    if encounter not in s.get("settled",[]):
        s["encounter"] = encounter


def runtime_mode(raw, url):
    if isolated(url):
        return "on"
    if mire063.binding_scope(url) != "live":
        return None
    if settings.enable_ridge067_live and settings.ridge067_mode == "on":
        return "on"
    saved = raw.get(KEY)
    # Both OFF and DRAIN fail safe for previously departed players, including
    # paused at home after defeat and completed receipts after a lost response.
    if isinstance(saved, dict) and (saved.get("away") or saved.get("step") in {"paused", "report", "complete"}):
        return "drain"
    return None


def entry_flags(raw, url):
    return entry(raw, runtime_mode(raw, url) is not None)

"""Personal XI–XIII. Enter through the existing locked altar command only."""
from copy import deepcopy
from functools import lru_cache
import json

from app.core.config import settings
from app.domains.world import floor172, floor194, hearth276 as h

KEY = "banks281"
PREFIX = h.PREFIX + "b:"


@lru_cache(maxsize=1)
def book():
    return json.loads((settings.game_data_dir / "banks281.json").read_text(encoding="utf8"))


def enabled(raw):
    return bool(settings.enable_banks281 or raw.get(KEY))


def initial(raw):
    return dict(node="pipe", flags=[h.phase(raw)], trust=0, history=[])


def available(s):
    flags = set(s["flags"])
    if s["trust"] >= 2:
        flags.add("ally")
    choices = book()["nodes"].get(s["node"], {}).get("choices", [])
    return [o for o in choices if all((x[1:] not in flags if x.startswith("!") else x in flags)
                                      for x in o["requires"])]


def outcome(s):
    e = book()["ends"][s["ending"]]
    flags = set(s["flags"])
    extra = []
    if "betrayed" in flags:
        extra.append("Утром Дуня сама снимает с Силана цепь. Векше он возвращает ключ через чужие руки.")
    elif "amends" in flags:
        extra.append("Векша вольна. Она отдала Силану его кружку через Дуню. За одним столом им больше не сидеть.")
    elif "sold" in flags:
        extra.append("Векша выжила. В новой бочке для Силана она оставила дырку ровно в палец. Заткнуть есть чем.")
    elif "bound" in flags:
        extra.append("Дуню сняли с цепи соседи. Силан до сих пор носит в кармане звено, которое пришлось перепилить.")
    elif "promise" in flags:
        extra.append("Первой на верхней площадке записали Дуню. Векша вернула тебе кусочек воска с оттиском её ладони.")
    elif s["trust"] >= 2:
        extra.append("Векша оставляет у корзины две кружки. Теперь к ней можно и без дела.")
    if "frost" in flags:
        extra.append("Силан лишился двух пальцев на ноге. К весне Дуня сшила ему валенок с двойным носком.")
    return " ".join([e["body"], *extra])


def scene(raw, s):
    b = book()
    k = s["node"]
    if k == "done":
        e = b["ends"][s["ending"]]
        return dict(title=e["title"], ch=13, art="river", text=outcome(s) +
                    "\nНа плане ещё две ладони. Куда уходят остальные трубы?")
    n = dict(b["nodes"][k])
    if k == "pipe":
        n["text"] += "\n" + b["calls"][h.phase(raw)]
    if k == "name":
        letter = (h.mail(raw) or "").removeprefix("END_276_")
        n["text"] += "\n" + b["letters"].get(letter, "— Мою руку и сейчас по мизинцу узна́ешь.")
    if k == "terms" and "confide" in s["flags"]:
        n["text"] += "\nТы впервые рассказываешь ему о сапогах. Пахом снимает одну бирку и даёт прочесть имя жены."
    if k == "weir" and "betrayed" in s["flags"]:
        n["text"] += " Силан прикован к вороту. Чтобы его вытащить, придётся сперва унять воду."
    if k == "gift":
        n["text"] = outcome(s) + "\n" + n["text"]
        if "lostbell" in s["flags"]:
            n["text"] += " Колокол ушёл на клинья. Под тряпицей только скобель."
    return n


def panel(char):
    raw = char.narrative
    s = raw.get(KEY) or initial(raw)
    k = s["node"]
    n = scene(raw, s)
    prev = h.ENDS[h.phase(raw)][1] if k == "pipe" else s.get("last")
    return dict(stage="b:" + k, title=n["title"], text=n["text"], previous=prev,
                speaker="Глазами Силана" if n["ch"] == 12 else "У каменного алтаря",
                art286=n["art"], complete=k == "done", errand=None,
                atAltar=floor172.at(char, "wp_altar", floor194.NAV),
                choices=[dict(id=PREFIX+k+":"+o["id"], label=o["label"]) for o in available(s)])


def transition(s, o):
    k = s["node"]
    n = book()["nodes"][k]
    s["flags"] = sorted(set(s["flags"]).union(o["flags"]))
    s["trust"] += o["trust"]
    dest = o["to"]
    result = o["result"]
    if dest in book()["ends"]:
        s["ending"] = dest
        dest = "gift"
    if k == "gift":
        s["gift"] = o["id"]
    if dest == "gift":
        flags = set(s["flags"])
        s["relations"] = dict(
            veksha="разрыв" if flags & {"betrayed", "sold"} else
                   "союз" if s["trust"] >= 2 else "настороженность" if s["trust"] < 0 else "знакомство",
            silan="доверие" if "confide" in flags else "на связи",
            pakhom="уличён" if "exposed" in flags else "у ворота" if s["ending"] == "watch" else "без договора")
    s.update(node=dest, last=result)
    if dest == "gift":
        result += " " + outcome(s)
    s["history"].append(dict(id=k, chapter=n["ch"], title=n["title"], choice=o["label"], text=result))
    return dest


async def choose(db, char, action):
    from app.domains.world import decision_memory196 as memory, wisdom266, xp203, adventure164, relic284
    raw = deepcopy(char.narrative)
    s = raw.setdefault(KEY, initial(raw))
    k = s["node"]
    o = next((x for x in available(s) if action == PREFIX+k+":"+x["id"]), None)
    floor172.require(o is not None, "Этот выбор уже позади или недоступен.")
    dest = transition(s, o)
    row = s["history"][-1]
    if k in ("blade", "bell"):
        history = book()["ends"][s["ending"]]["title"] + ". " + row["text"]
        if "sold" in s["flags"]:
            history += " На металле выцарапано имя выданной бондарки."
        elif "betrayed" in s["flags"]:
            history += " Дуня выковала кольцо из звена, которым держали Силана."
        await relic284.issue(db, char, s, o["id"], history)
    if dest == "gift":
        echo = book()["ends"][s["ending"]]["echo"]
        raw.setdefault(adventure164.DEFER, {}).setdefault("echoes", {})[KEY] = dict(
            due=raw.get("journeys", 0), text=echo)
        wisdom266.mark(raw, "relic284")
    if k == "wax":
        wisdom266.mark(raw, "voice281")
    raw["revision"] = raw.get("revision", 0) + 1
    char.narrative = raw
    if dest in ("raid", "weir", "done"):
        await xp203.award(db, char, "chapter", KEY + "_" + str(row["chapter"]))
    await memory.record(db, char, scope="floor194", location_id=floor194.ROOM,
                        location_label=h.NAMES[-1], story_id="floor194",
                        story_label="Запечатанное капище", stage_id="banks_" + k,
                        stage_label=row["title"], decision_id=o["id"], decision_label=o["label"],
                        result=row["text"], source=f"{action}:{raw['revision']}")


def project(raw, view, campaign):
    s = raw.get(KEY) or initial(raw)
    n = scene(raw, s)
    ch = n["ch"]
    for entry in s["history"]:
        campaign["steps"].append(dict(id=KEY+":"+entry["id"], title=entry["title"],
                                       summary=entry["text"], done=True, chapter=entry["chapter"]))
        campaign["decisions"].append(dict(title=entry["choice"], text=entry["text"]))
    complete = s["node"] == "done"
    # Milestones stay fixed even when the player bypasses a detour.
    step = {"pipe":0, "name":1, "wax":2, "raid":0, "cell":1, "grate":1, "terms":2,
            "weir":0, "snap":1, "pledge":1, "gift":2, "bell":3, "blade":3, "done":4}
    goal = {11:"Найти того, кто принёс воду в ночь Мора.",
            12:"Выяснить, кого силой держат на плотине.",
            13:"Решить судьбу нижней улицы и принять ответ соседей."}[ch]
    campaign.update(chapter=dict(id=KEY, number=ch, title=book()["titles"][str(ch)]),
                    progress=dict(done=step[s["node"]], total=4 if ch == 13 else 3),
                    purpose276="Узнать, кого оставили за дверью и как вернуть людей домой.",
                    complete=complete, goal=None)
    if s["history"]:
        campaign["recap"] += " " + s["history"][-1]["text"]
    if "ending" in s:
        campaign["purpose276"] = "На обороте плана остались две ладони. Куда ведут другие трубы?"
    if complete:
        campaign["recap"] = outcome(s) + " " + s["last"]
        return
    campaign.pop("destination", None)
    if not h.admitted(raw) or not (view.get("sanctum194") or {}).get("open"):
        campaign["blocked"] = "Доступ к капищу приостановлен. Записи сохранены."
        return
    room = view.get("room")
    i = h.ROOMS.index(room) if room in h.ROOMS else 0
    campaign["goal"] = dict(id=KEY, kind=("floor172","floor172","floor172","floor174","floor176","floor176")[i],
                            target=h.DOWN[i] if i < 5 else "altar194", where=h.NAMES[i], mapId="shelter",
                            action="Спуститься ниже · "+h.NAMES[i+1] if i < 5 else "Прислушаться у алтаря", why=goal)
    if (view.get("sparks153") or {}).get("spirit"):
        campaign["blocked"] = "Вернись к жизни, чтобы продолжить."
    elif view.get("recover", 0) > 0:
        campaign["blocked"] = "Сначала восстанови силы у очага."

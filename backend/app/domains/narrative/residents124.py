"""Optional personal relationships. Reads canonical history, never writes it."""

from app.domains.world import grave173
import json
from copy import deepcopy

from app.core.config import settings
from app.domains.world import choices123, hunt087, mire063, ridge067
from app.models.game import CharacterStatus

KEY = "residents124"
PREFIX = "resident124:"
PEOPLE = ("elder", "savvana", "velta")
ROUTES = {"elder": "charcoal_whistle", "savvana": "borrowed_boards", "velta": "mill_impressions"}
PREFER = {"elder": "private", "savvana": "share", "velta": "private"}
GOAL = {
    "elder": "Вернись из обычного похода, разобрав хотя бы одно событие.",
    "savvana": "Заверши историю «Доски на чужой гати» в Гнилой Топи.",
    "velta": "Заверши историю «Долги на бересте» у Затопленной мельницы.",
}
CONTRAST = {
    "elder": "Борислав просит сначала сверять вести у двери, чтобы не вести чужих следом.",
    "savvana": "Саввана хочет, чтобы знак безопасной дороги был виден и незнакомым.",
    "velta": "Вельта просит не оглашать имён без согласия тех, кто дал показания.",
}
CONFLICT = {
    "share": " просит вывешивать предупреждения без имён.",
    "private": " просит оставить разговор у очага.",
}

catalogue = json.loads((settings.game_data_dir / "residents_124.json").read_text(encoding="utf-8"))


def road_history(raw, who):
    return choices123.progress(raw, choices123.by_id[ROUTES[who]])


def known(raw, who):
    return who == "elder" or road_history(raw, who).get("stage", 0) >= 2


def can_talk(char, raw, *, done, room, active):
    return (done and room == "izba" and not active and not raw.get("edge")
            and getattr(char, "status", None) in (CharacterStatus.IDLE, CharacterStatus.INFIRMARY)
            and not any(check(raw) for check in (hunt087.away, mire063.away, ridge067.away, grave173.any_away)))


def saved(raw):
    data = raw.get(KEY, {"version": 1, "people": {}})
    if (not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1
            or not isinstance(data.get("people"), dict)):
        return None
    for who, state in data["people"].items():
        if who not in PEOPLE or not isinstance(state, dict) or state.get("intro") not in ("listen", "reserve"):
            return None
        if state["intro"] == "reserve" and set(state) != {"intro"}:
            return None
        if state["intro"] == "listen" and (type(state.get("accepted_at")) is not int or state["accepted_at"] < 0):
            return None
        if "errand" in state and state["errand"] not in ("share", "private", "mediate"):
            return None
        if "trusted" in state and (state["trusted"] is not True or "errand" not in state):
            return None
    return data


def trust(raw, who, state):
    if state.get("errand") == "mediate":
        return 3
    if "errand" in state:
        return 2 if state["errand"] == PREFER[who] else 1
    # Earned endorsements, not an extra currency and not canonical elder
    # trust that gates the original story.
    return int(state.get("intro") == "listen" or (who != "elder" and road_history(raw, who).get("stage", 0) >= 3))


def phase(raw, who, state):
    if state.get("intro") != "listen":
        return "intro"
    if not state.get("errand"):
        ready = (raw.get("road_turn", 0) > state["accepted_at"] if who == "elder" else
                 road_history(raw, who).get("stage", 0) >= 3)
        return "errand" if ready else "waiting"
    if trust(raw, who, state) >= 2 and not state.get("trusted"):
        return "trusted"
    return "done"


def neighbours(raw, who, people):
    return [other for other in PEOPLE if other != who and known(raw, other)
            and people.get(other, {}).get("intro") == "listen"]


def describe(raw, who, people):
    entries = catalogue[who]
    state = people.get(who, {})
    now = phase(raw, who, state)
    score = trust(raw, who, state)
    relation = "Союзник" if score == 3 else "Доверяет" if score == 2 else "Знакомство" if score else "Осторожность"
    task = (entries["errand"]["title"] + " · завершено" if state.get("errand") else
            GOAL[who] if now == "waiting" else entries["errand"]["title"] if now == "errand" else
            "Поручение отложено" if state.get("intro") == "reserve" else "Есть поручение")
    history = road_history(raw, who)
    others = neighbours(raw, who, people)
    errand = entries["errand"]
    scene = entries.get(now, errand)
    text = scene["text"]
    if now == "waiting":
        text = GOAL[who]
    elif now == "errand":
        text = errand.get("replies", {}).get(history.get("last"), text)
        if others:
            other = next((n for n in others if people[n].get("errand") not in (None, "mediate", PREFER[who])), others[0])
            answer = people[other].get("errand")
            text += " " + (catalogue[other]["name"] + CONFLICT[answer] if answer in CONFLICT else CONTRAST[other])
    elif now == "done" and not state.get("trusted"):
        text = "Мы уже решили, как поступить. Больше я ничего не прошу."
    elif now == "done":
        scene = entries["trusted"]
        text = scene["text"]
    from app.domains.narrative import npc_reactions215
    if reaction := npc_reactions215.resident_text(raw, who):
        text += " " + reaction
    options = []
    if now in ("intro", "errand", "trusted"):
        options = [
            {"id": f"{PREFIX}{who}:{now}:{c['id']}", "label": c["label"]}
            for c in scene["choices"]
            if not (c["id"] == "mediate" and not others)
            and not (c["id"] == "reserve" and state.get("intro") == "reserve")
        ]
    last_mode, last_choice = (("trusted", "listen") if state.get("trusted") else
                              ("errand", state["errand"]) if state.get("errand") else ("intro", state.get("intro")))
    response = next((c["response"] for c in entries[last_mode]["choices"] if c["id"] == last_choice), None)
    return {"id": who, "name": entries["name"], "marker": bool(options) and state.get("intro") != "reserve",
            "relation": relation, "task": task,
            "scene": {"id": f"{who}:{now}", "title": scene["title"], "speaker": entries["name"], "text": text,
                      "status": "available" if options else "completed", "choices": options,
                      **({"response": response} if response else {})}}


def view(raw):
    data = saved(raw)
    if data is None:
        return []
    from app.domains.world import known227
    return [describe(raw, who, data["people"]) for who in PEOPLE if known(raw, who)] + known227.residents(raw)


def relationships(rows):
    return [{key: entry[key] for key in ("name", "relation", "task")} for entry in rows]


def apply(raw, action):
    data = saved(raw)
    if data is None:
        raise ValueError("Эти отношения сохранены другой версией игры")
    parts = action.split(":")
    if len(parts) != 4:
        raise ValueError("Такого ответа сейчас нет")
    _prefix, who, stage, choice = parts
    if (not action.startswith(PREFIX) or who not in PEOPLE or not known(raw, who)
            or not any(c["id"] == action for c in describe(raw, who, data["people"])["scene"]["choices"])):
        raise ValueError("Такого ответа сейчас нет")
    result = deepcopy(data)
    state = result["people"].setdefault(who, {})
    if stage == "intro":
        state["intro"] = choice
        if choice == "listen":
            state["accepted_at"] = raw.get("road_turn", 0)
    elif stage == "errand":
        state["errand"] = choice
    elif stage == "trusted":
        state["trusted"] = True
    return {**raw, KEY: result, "revision": raw.get("revision", 0) + 1}

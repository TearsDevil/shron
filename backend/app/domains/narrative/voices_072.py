"""Optional portraits and a note: no writes outside the chapter's own JSON key."""
from ipaddress import ip_address

from app.domains.narrative.repository_030 import restore
from app.domains.world import mire063, ridge067

KEY = "voices072"
SCENES = {
    "meet_borislav": ("Знакомство в избе", "Я Борислав. Здесь каждый хранит огонь. Остальное узнаешь, когда перестанешь слышать ветер в стенах.",
                      "Если захочешь, запиши пару примет для следующего дозора."),
    "first_workbench": ("Первый верстак", "Проведи ладонью по доске. Старые зарубки оставили люди, которые вернулись с дороги.",
                        "Такая зарубка и есть первая примета для дозора."),
    "first_expedition": ("У порога", "Проверь ремень сумы и запомни, откуда идёт дым. На обратном пути дым лучше карты.",
                         "Вторая примета записана: дым над избой видно от порога."),
    "gatekeeper_warning": ("Перед Гатейником", "Смотри не на воду, а на доски. Если он замер, не спеши шагать туда, где нет опоры.",
                           "Помни: вернуться живым важнее, чем успеть первым."),
    "gatekeeper_return": ("Снова у очага", "Хорошо, что вернулся. Сядь у огня. О том, что случилось на гати, можно сказать позже.",
                          "Стены ещё держат тепло. Теперь можно выдохнуть."),
}
LABELS = {"listen": "Выслушать", "thank": "Поблагодарить", "watch_note": "Взяться за записку дозора", "decline_note": "Не браться за записку"}


def isolated(url, *, enabled, environment):
    if not enabled or environment.strip().lower() not in {"development", "test"}:
        return False
    if url is None or url.drivername != "postgresql+asyncpg" or url.query:
        return False
    if url.database not in {"shron_voices072", "shron_mire063_ridge067"}:
        return False
    try:
        return ip_address(url.host or "").is_loopback
    except ValueError:
        return False


def canonical(character):
    raw = character.narrative or {}
    story = restore(character)
    flags = story.server_flags
    mire = raw.get(mire063.KEY) or {}
    home = not raw.get("edge") and not ridge067.away(raw) and not mire063.away(raw)
    return {
        "meet_borislav": bool(home and (raw.get("narrative") or raw.get("resident")) and (character.customization_completed or raw.get("resident"))),
        "first_workbench": bool(home and ("workbench_inspected" in flags or story.chapter_completed)),
        "first_expedition": bool(home and ("first_weapon_equipped" in flags or story.chapter_completed)),
        "gatekeeper_warning": bool(mire.get("discovered") and mire063.BOSS not in mire.get("defeated", ()) and
                                  not mire.get("atHut", True) and mire.get("status") in {"investigation", "prepare"}),
        "gatekeeper_return": bool(home and mire.get("atHut") is True and mire063.BOSS in mire.get("defeated", ())),
    }


def saved(raw):
    payload = raw.get(KEY)
    empty = {"version": 1, "revision": 0, "heard": {}, "operations": {}}
    if not isinstance(payload, dict) or payload.get("version") != 1:
        return empty
    heard, ops = payload.get("heard"), payload.get("operations")
    if (not isinstance(heard, dict) or not isinstance(ops, dict) or
            any(key not in SCENES or choice not in options(key) for key, choice in heard.items()) or
            len(ops) != len(heard) or type(payload.get("revision")) is not int or payload["revision"] != len(heard)):
        return empty
    if any(not isinstance(receipt, list) or len(receipt) != 3 or type(receipt[0]) is not int or not isinstance(receipt[1], str) or receipt[1] not in heard or
           receipt[2] != heard[receipt[1]] for receipt in ops.values()):
        return empty
    return payload


def options(scene):
    return ("watch_note", "decline_note") if scene == "meet_borislav" else ("listen", "thank")


def view(state, available, *, applied=False):
    heard = state["heard"]
    open_note = heard.get("meet_borislav") == "watch_note"
    done_note = open_note and {"first_workbench", "first_expedition"} <= heard.keys()
    note_status = ("completed" if done_note else "in_progress" if open_note else "declined" if "meet_borislav" in heard
                   else "available" if available.get("meet_borislav") else "locked")
    emotions = ("спокойно", "внимательно", "сдержанно", "настороженно", "с облегчением")
    prompts = ("Почему здесь нельзя гасить огонь?", "Кто оставил эти зарубки?", "Что запомнить у порога?",
               "На что смотреть у гати?", "Я вернулся.")
    return {"version": 1, "revision": state["revision"], "applied": applied,
            "scenes": [{"id": key, "title": title, "speaker": "Борислав",
                        "text": text if key in heard or available.get(key) else "",
                        "lines": [{"speaker": "Герой", "emotion": "тихо", "text": prompts[index]},
                                  {"speaker": "Борислав", "emotion": emotions[index], "text": text}]
                                 if key in heard or available.get(key) else [],
                        "status": "completed" if key in heard else "available" if available.get(key) else "locked",
                        "choices": [{"id": item, "label": LABELS[item]} for item in options(key)] if available.get(key) and key not in heard else [],
                        "selected": heard.get(key), "response": ("Хорошо. Это только для желающих." if heard.get(key)=="decline_note" else response) if key in heard else None}
                       for index, (key, (title, text, response)) in enumerate(SCENES.items())],
            "quest": {"status": note_status,
                      "title": "Записка дозора",
                      "summary": "Обе приметы записаны." if done_note else "Записка не обязательна." if note_status=="declined" else "Выслушай приметы у верстака и у порога.",
                      "clues": [key for key in ("first_workbench", "first_expedition") if open_note and key in heard]}}


def choose(state, available, revision, scene, choice, operation):
    fingerprint = [revision, scene, choice]
    if operation in state["operations"]:
        if state["operations"][operation] != fingerprint:
            raise ValueError("Этот ключ уже использован для другого ответа")
        return state, False
    if revision != state["revision"]:
        return state, False
    if scene not in SCENES or not available.get(scene) or scene in state["heard"] or choice not in options(scene):
        raise ValueError("Этот ответ сейчас недоступен")
    return {**state, "revision": revision + 1, "heard": {**state["heard"], scene: choice},
            "operations": {**state["operations"], operation: fingerprint}}, True

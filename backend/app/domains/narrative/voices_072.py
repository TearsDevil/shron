"""Optional portraits and a note: no writes outside the chapter's own JSON key."""

from app.domains.world import grave173
from ipaddress import ip_address

from app.domains.narrative.repository_030 import restore
from app.domains.world import mire063, ridge067

KEY = "voices072"
WITNESS_SCENE = "ridge_witness_note"
SCENES = {
    "meet_borislav": ("Записка дозора", "Это добровольная записка для тех, кто пойдёт на дозор следом. Узнай две приметы у верстака и у порога. Ночной пост выбирают отдельно, в общине.",
                      "Если захочешь, запиши пару примет для следующего дозора."),
    "first_workbench": ("Первый верстак", "Видишь зарубки? Здесь мастерят снаряжение. Начни с сука и лыка, если нужен простой ударный инструмент.",
                        "Такая зарубка и есть первая примета для дозора."),
    "first_expedition": ("У порога", "У порога проверь суму и припасы. Запомни дым над избой: на обратном пути он лучше карты.",
                         "Вторая примета: дым над избой видно от порога."),
    "gatekeeper_warning": ("Перед Гатейником", "Смотри не на воду, а на доски. Если он замер, не спеши шагать туда, где нет опоры.",
                           "Помни: выжить важнее, чем опередить всех."),
    "gatekeeper_return": ("Снова у очага", "Хорошо, что ты снова здесь. Сядь у огня. О том, что случилось на гати, можно сказать позже.",
                          "Стены ещё держат тепло. Теперь можно выдохнуть."),
    WITNESS_SCENE: ("Письмо на ветру", "В дозорной записи есть имена. Для рассказа о тропе имена не обязательны.",
                    "Пусть люди сами решат, что можно рассказать о них."),
}
LABELS = {"listen": "Выслушать", "thank": "Поблагодарить", "watch_note": "Взяться за записку дозора", "decline_note": "Не браться за записку",
          "with_consent": "Рассказать с согласия свидетелей", "keep_private": "Оставить имена закрытыми"}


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


def live(url, *, enabled, binding_scope, bot_token):
    # The ordinary authenticated story transport is not a QA entry point.
    if not enabled or binding_scope != "live" or not bot_token or bot_token == "123456:LOCAL_TEST_BOT":
        return False
    if url is None or url.drivername != "postgresql+asyncpg" or not url.host:
        return False
    if url.database in {"shron_voices072", "shron_mire063_ridge067"}:
        return False
    if url.host.rstrip(".").lower() == "localhost":
        return False
    try:
        # Remote production Postgres is expected. Refuse numeric loopback
        # and unspecified addresses even with production-labelled variables.
        address = ip_address(url.host)
        address = getattr(address, "ipv4_mapped", None) or address
        return not (address.is_loopback or address.is_unspecified)
    except ValueError:
        return True


def canonical(character, *, ridge_enabled=False):
    raw = character.narrative or {}
    story = restore(character)
    flags = story.server_flags
    mire = raw.get(mire063.KEY) or {}
    home = not raw.get("edge") and not ridge067.away(raw) and not mire063.away(raw) and not grave173.any_away(raw)
    ridge = raw.get(ridge067.KEY) or {}
    witness = bool(ridge_enabled and home and ridge067.branch(raw) and ridge.get("step") in {"report", "complete"}
                   and ridge.get("bossDefeated") is True and "watch_ledger" in ridge.get("clues", ()))
    return {
        WITNESS_SCENE: witness,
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
    if not isinstance(payload, dict) or type(payload.get("version")) is not int or payload["version"] != 1:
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


def writable_saved(raw):
    """Do not overwrite malformed or future-version blocks during mixed-version operation."""
    state = saved(raw)
    if KEY in raw and raw[KEY] != state:
        raise ValueError("Сохранение бесед требует совместимой версии")
    receipts = list(state["operations"].values())
    if (sorted(r[0] for r in receipts) != list(range(state["revision"])) or
            {r[1] for r in receipts} != state["heard"].keys()):
        raise ValueError("Сохранение бесед требует совместимой версии")
    return state


def options(scene):
    if scene == "meet_borislav":
        return "watch_note", "decline_note"
    if scene == WITNESS_SCENE:
        return "with_consent", "keep_private"
    return "listen", "thank"


def gatekeeper_prepared(raw):
    saved = raw.get(mire063.KEY)
    return bool(isinstance(saved, dict) and saved.get("status") == "prepare"
                and saved.get("atHut") is False and saved.get("discovered") is True
                and saved.get("activeEnemy") == mire063.BOSS
                and mire063.BOSS not in (saved.get("defeated") or ()))


def view(state, available, *, applied=False, boss_nearby=False):
    heard = state["heard"]
    open_note = heard.get("meet_borislav") == "watch_note"
    done_note = open_note and {"first_workbench", "first_expedition"} <= heard.keys()
    note_status = ("completed" if done_note else "in_progress" if open_note else "declined" if "meet_borislav" in heard
                   else "available" if available.get("meet_borislav") else "locked")
    emotions = ("спокойно", "внимательно", "сдержанно", "настороженно", "с облегчением", "серьёзно")
    prompts = ("Что пригодится следующему дозору?", "Кто оставил эти зарубки?", "Что запомнить у порога?",
               "На что смотреть у гати?", "Я снова здесь.", "Как рассказать о дозоре и не выдать людей?")
    def scene_lines(key, index, text):
        opening = {"speaker": "Герой", "emotion": "тихо", "text": prompts[index]}
        if key == "gatekeeper_warning" and boss_nearby and available.get(key):
            opening = {"speaker": "Гатейник", "emotion": "гневно",
                       "text": "Чужак на моей гати! За проход придётся ответить."}
        return [opening, {"speaker": "Борислав", "emotion": emotions[index], "text": text}]

    return {"version": 1, "revision": state["revision"], "applied": applied,
            "notes230": completed_notes217({KEY:state}),
            "scenes": [{"id": key, "title": title, "speaker": "Борислав",
                        "text": text if key in heard or available.get(key) else "",
                        "lines": scene_lines(key, index, text) if key in heard or available.get(key) else [],
                        "status": "completed" if key in heard else "available" if available.get(key) else "locked",
                        "choices": [{"id": item, "label": LABELS[item]} for item in options(key)] if available.get(key) and key not in heard else [],
                        "selected": heard.get(key), "response": ("Хорошо. Это только для желающих." if heard.get(key)=="decline_note" else response) if key in heard else None}
                       for index, (key, (title, text, response)) in enumerate(SCENES.items())
                       if key != WITNESS_SCENE or key in heard or available.get(key)],
            "quest": {"status": note_status,
                      "title": "Записка дозора",
                      "summary": "Обе приметы записаны. Записка осталась в летописи." if done_note else
                                 "Записка не обязательна. Ночной пост выбирают отдельно, в общине." if note_status=="declined" else
                                 "Добровольное поручение: узнай приметы у верстака и у порога. Это не назначение на ночной пост.",
                      "clues": [key for key in ("first_workbench", "first_expedition") if open_note and key in heard]}}


def completed_notes217(raw):
    """Known optional prologue note from exact saved choice; no fabricated earlier prose."""
    choice = saved(raw)["heard"].get("meet_borislav")
    if not choice:
        return []
    response = "Хорошо. Это только для желающих." if choice == "decline_note" else SCENES["meet_borislav"][2]
    notes = [{"id": "meet_borislav", "title": "Записка дозора", "choice": LABELS[choice], "response": response}]
    if choice == "watch_note":
        heard = saved(raw)["heard"]
        for key in ("first_workbench","first_expedition"):
            if key in heard:
                title, _, prose = SCENES[key]
                notes.append({"id":key,"title":title,"choice":LABELS[heard[key]],"response":prose})
        if len(notes)==3:
            notes[0]["response"] += " Обе приметы записаны."
    return notes


# Vetted excerpts from CH2_FIELD_DIALOGUES: presentational only, no source effects.
def ridge_notices(raw):
    ridge = raw.get(ridge067.KEY)
    if not isinstance(ridge, dict) or not ridge.get("away") or not ridge067.branch(raw) or ridge.get("battle"):
        return []
    rows = []
    if ridge.get("step") == "markers" and not ridge.get("encounter"):
        rows.append(("ch2_marker_true", "Подлинная вешка", "Герой", "внимательно",
                     "Резьба на вешке свежая. Кто-то всё ещё следит за дорогой к старой звоннице."))
    weather = ridge.get("weather") or {}
    if ridge.get("step") == "ascent" and weather.get("sheltered") is True:
        rows.append(("ch2_shelter_wall", "Под каменной стенкой", "Герой", "тихо",
                     "Каменная стенка прикроет от ветра. Отсюда уже видно звонницу — и слышен тяжёлый гул."))
    if ridge.get("step") == "tower_prep" and ridge067.CLUES.keys() <= set(ridge.get("clues", ())):
        rows.append(("ch2_boss_prefight", "Голос из звонницы", "Глухой Звонарь", "глухо",
                     "Колокол не должен молчать... Я не слышу неба, но я слышу разлом под ногами."))
    return [{"id": key, "title": title, "lines": [{"speaker": who, "emotion": mood, "text": line}]}
            for key, title, who, mood, line in rows]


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

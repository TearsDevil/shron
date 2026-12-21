"""Optional stories on the existing Mire road; no changes to route or battle rules."""
import json
import random

from app.core.config import settings

REGION = "REG_045_ROTTEN_MIRE"
STATE = "mireStories146"
TRIP = "mireVisit146"
SCENE = "mireScene146"
PREFIX = "mire146:"
OPEN = PREFIX + "open"
SURVEY = PREFIX + "survey"
POINT = PREFIX + "point:"
ANSWER = PREFIX + "choose:"
OTHER = ("foe", "encounter", "sideScene123", "roadAsideScene129", "roadWeatherScene130", "roadSecretScene131", "stop")
RNG = random.SystemRandom()  # Independent of the native expedition/ambush dice.
FILE = settings.game_data_dir
EVENTS = {row["id"]: row for row in json.loads((FILE / "mire146_events.json").read_text(encoding="utf-8"))}
content = json.loads((FILE / "mire146_quests.json").read_text(encoding="utf-8"))
POINTS = {row["id"]: row for row in content["points"]}
QUESTS = {row["id"]: row for row in content["quests"]}
AT = {row["point"]: row for row in QUESTS.values()}


def begin(raw, edge, region):
    """Call once when a new ordinary road first reaches the existing Mire region."""
    if region != REGION or not edge.get("mire146") or TRIP in edge:
        return
    state = raw.setdefault(STATE, {})
    visit = state["visit"] = state.get("visit", 0) + 1
    # A resolved story never repeats. Skipped encounters wait at least eight visits.
    seen = state.get("seen", {})
    done = state.get("decisions", {})
    rare_window = visit % 5 == 0
    eligible = [key for key, event in EVENTS.items()
                if key not in done and (event["kind"] == "rare") == rare_window and visit - seen.get(key, -20) > 8]
    if rare_window and not eligible:
        eligible = [key for key, event in EVENTS.items() if key not in done and event["kind"] != "rare"
                    and visit - seen.get(key, -20) > 8]
    unseen = [key for key in eligible if key not in seen]
    pool = unseen or sorted(eligible, key=lambda key: seen.get(key, 0))[:6]
    missing = [key for key in POINTS if key not in state.get("points", {})]
    leads = [key for key in missing if key in AT] or missing
    # Bound one new location and one encounter per expedition, regardless of reloads.
    edge[TRIP] = {"n": visit, "event": RNG.choice(pool) if pool else None,
                  "point": RNG.choice(leads) if leads else None, "touched": []}


def safe(edge, region):
    return region == REGION and bool(edge.get(TRIP)) and not any(edge.get(key) for key in OTHER)


def current(raw, edge, region):
    if not safe(edge, region):
        return None
    mark = edge.get(SCENE) or {}
    kind, key = mark.get("kind"), mark.get("id")
    catalogue = {"event": EVENTS, "survey": POINTS, "quest": QUESTS, "quest_after": QUESTS, "memory": EVENTS}.get(kind, {})
    if key in catalogue:
        return kind, catalogue[key]
    return None


def waits(rows, visit):
    return [(key, row) for key, row in rows.items()
            if "after" in row and not row.get("resolved") and row["due"] <= visit]


def offer(raw, edge, region):
    if not safe(edge, region) or edge.get(SCENE):
        return None
    state, trip = raw.get(STATE, {}), edge[TRIP]
    ready = waits(state.get("decisions", {}), trip["n"])
    ready = [(key, row) for key, row in ready if key not in trip["touched"]]
    points = []
    for key in state.get("points", {}):
        quest = AT.get(key)
        if not quest or key in trip["touched"]:
            continue
        saved = state.get("quests", {}).get(quest["id"])
        if not saved or not saved.get("resolved") and saved["due"] <= trip["n"]:
            points.append(dict(id=POINT + key, title=POINTS[key]["title"]))
    opts = {"points": points}
    if ready:
        opts.update(memory={"id": PREFIX + "memory", "name": "Проверить, чем всё обернулось"})
    if trip["event"] and not trip.get("opened"):
        opts.update(id=OPEN, name="Присмотреться к окрестностям")
    if trip["point"] and trip["point"] not in state.get("points", {}) and not trip.get("surveyed"):
        opts["survey"] = {"id": SURVEY, "name": "Отметить незнакомое место"}
    return opts if any(opts.values()) else None


def display_options(kind, row):
    if kind in {"event", "quest"}:
        return row["options"]
    if kind == "survey":
        return [{"label": "Нанести на карту"}, {"label": "Оставить до другой вылазки"}]
    if kind == "quest_after":
        return [{"label": row["after"]["label"]}, {"label": "Вернуться к этому позже"}]
    return [{"label": "Записать, что изменилось"}, {"label": "Вернуться к этому позже"}]


def present(raw, scene):
    kind, row = scene
    state = raw[STATE]
    if kind == "event":
        prose = row["body"]
    elif kind == "survey":
        prose = row["body"]
    elif kind == "quest":
        prose = row["brief"] + " " + row["stage"]
    elif kind == "quest_after":
        prose = state["quests"][row["id"]]["after"] + " " + row["after"]["prompt"]
    else:
        prose = state["decisions"][row["id"]]["after"]
    return dict(id="EVT_146_" + row["id"].upper() + "_" + kind.upper(), title=row["title"], description=prose,
                choices=[dict(id=ANSWER+str(i), label=option["label"], stamina_cost=0)
                         for i, option in enumerate(display_options(kind,row))])


def act(raw, edge, region, action):
    from app.domains.world import survival

    active = current(raw, edge, region)
    if active:
        if action == "retreat":
            edge.pop(SCENE)
            edge["notice"] = "Ты оставил эту историю до другой вылазки."
            return
        survival.check(action in {ANSWER+"0", ANSWER+"1"}, "Сначала реши, что делать на болотной тропе")
        choose(raw, edge, active, int(action[-1]))
        return
    opts = offer(raw, edge, region) or {}
    state, trip = raw.get(STATE, {}), edge.get(TRIP, {})
    scene = None
    if action == opts.get("id"):
        trip["opened"] = True
        key = trip["event"]
        state.setdefault("seen", {})[key] = trip["n"]
        scene = ("event", key)
    elif action == (opts.get("survey") or {}).get("id"):
        trip["surveyed"] = True
        scene = ("survey", trip["point"])
    elif action == (opts.get("memory") or {}).get("id"):
        key, _ = next((k, row) for k, row in waits(state["decisions"], trip["n"]) if k not in trip["touched"])
        trip["touched"].append(key)
        scene = ("memory", key)
    elif any(action == p["id"] for p in opts.get("points", [])):
        point = action.removeprefix(POINT)
        quest = AT[point]["id"]
        trip["touched"].append(point)
        scene = ("quest_after" if quest in state.get("quests", {}) else "quest", quest)
    survival.check(scene is not None, "На этом месте больше нет следа")
    edge[SCENE] = {"kind": scene[0], "id": scene[1]}
    edge["notice"] = ""


def choose(raw, edge, scene, slot):
    kind, row = scene
    state, trip = raw[STATE], edge[TRIP]
    edge.pop(SCENE)
    key = row["id"]
    if kind in {"event", "quest"}:
        option = row["options"][slot]
        target = "decisions" if kind == "event" else "quests"
        decisions = state.setdefault(target, {})
        # Keep a single durable choice per story.
        if key in decisions:
            edge["notice"] = decisions[key]["result"]
            return
        decisions[key] = {"choice": slot, "result": option["result"], "after": option["followup"],
                          "due": trip["n"] + 1}
        if option.get("point") in POINTS:
            decisions[key]["point"] = option["point"]
        edge["notice"] = option["result"]
    elif kind == "survey" and slot == 0:
        state.setdefault("points", {})[key] = trip["n"]
        edge["notice"] = "Отмечено на карте: " + row["title"] + ". Здесь можно искать местные истории."
    elif kind in {"memory", "quest_after"} and slot == 0:
        saved = state["decisions" if kind == "memory" else "quests"][key]
        saved["resolved"] = True
        edge["notice"] = saved["after"] if kind == "memory" else row["after"]["result"]
        point = saved.get("point")
        if point in POINTS and point not in state.get("points", {}):
            state.setdefault("points", {})[point] = trip["n"]
            edge["notice"] += " На карте: " + POINTS[point]["title"] + "."
    else:
        edge["notice"] = "Ты оставил эту историю до другой вылазки."


def collection(raw):
    state = raw.get(STATE)
    if not state:
        return None
    points = [dict(id=key,title=POINTS[key]["title"],body=POINTS[key]["body"]) for key in state.get("points", {}) if key in POINTS]
    quests = [dict(id=key,title=QUESTS[key]["title"],result=row["result"],done=bool(row.get("resolved")),
                   place=POINTS[QUESTS[key]["point"]]["title"],
                   followup=(row["after"] + " " + QUESTS[key]["after"]["result"]) if row.get("resolved") else None)
              for key, row in state.get("quests", {}).items() if key in QUESTS]
    records = [dict(id=key,title=EVENTS[key]["title"],result=row["result"],
                    followup=row["after"] if row.get("resolved") else None)
               for key, row in state.get("decisions", {}).items() if key in EVENTS]
    return dict(points=points, quests=quests, records=records)

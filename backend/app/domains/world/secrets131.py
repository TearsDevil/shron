"""One-time roadside finds. Existing character transaction owns progress and loot."""
import json

from app.core.config import settings
from app.domains.crafting import mastery, professions132

PREFIX = "secret131:"
OPEN = PREFIX + "open:"
SCENE = "roadSecretScene131"
STATE = "roadSecrets131"

chains = json.loads((settings.game_data_dir / "road_secrets_131.json").read_text(encoding="utf-8"))
by_region = {chain["region"]: chain for chain in chains}
by_id = {stage["id"]: stage for chain in chains for stage in chain["stages"]}


def found(raw):
    return raw.get(STATE) or []


def collection(raw):
    return [dict(id=key, title=by_id[key]["title"], history=by_id[key]["history"])
            for key in found(raw) if key in by_id]


def next_find(raw, region):
    chain = by_region.get(region)
    return next((stage for stage in (chain or {}).get("stages", []) if stage["id"] not in found(raw)), None)


def safe(edge):
    return (edge.get("secrets131") and not edge.get("mire")
            and not any(edge.get(key) for key in ("foe", "encounter", "sideScene123",
                "roadAsideScene129", "roadWeatherScene130", "stop", "sick", "bleed", "curse", "fever", "wounds")))


def approach(char, edge, stage, air):
    if technique := professions132.technique(char, edge, stage):
        return technique["hint"]
    for clue in stage.get("shortcuts", []):
        if (("origin" in clue and (getattr(char, "appearance", None) or {}).get("origin") == clue["origin"])
            or ("profession" in clue and mastery.level(mastery.experience(char, clue["profession"])) >= 2)
            or ("item" in clue and clue["item"] in edge.get("secretGear131", []))
            or clue.get("weather") == air.weather or clue.get("part") == air.part):
            return clue["hint"]
    return ""


def offer(char, raw, edge, region, air):
    if (not safe(edge) or edge.get(SCENE)
            or edge.get("secretSearched131") == len(edge.get("visited", ()))):
        return None
    stage = next_find(raw, region)
    if not stage:
        return None
    hint = approach(char, edge, stage, air)
    # Everyone can find the traces after investigating a normal road scene.
    # Helpful conditions or equipment can spot them on arrival instead.
    if edge.get("solved", 0) > 0 or (raw.get("road_count", 0) > 0 and hint):
        return stage, hint
    return None


def opening(stage):
    return OPEN + stage["id"]


def open_scene(edge, region, stage, hint):
    edge[SCENE] = dict(id=stage["id"], region=region, visited=len(edge.get("visited", ())), hint=hint)
    edge["notice"] = ""


def current(raw, edge, region):
    opened = edge.get(SCENE)
    if (not safe(edge) or not isinstance(opened, dict) or opened.get("region") != region
            or opened.get("visited") != len(edge.get("visited", ()))):
        return None
    stage = next_find(raw, region)
    return stage if stage and stage["id"] == opened.get("id") else None


def available(stage, technique=None):
    if "riddle" in stage:
        return stage["riddle"]["choices"]
    choices = [{"id": "inspect", "label": "Изучить находку"}]
    if technique:
        choices.append({"id": "technique132", "label": technique["label"]})
    return choices


def action_id(stage, answer):
    return PREFIX + stage["id"] + ":" + answer


def present(edge, stage, char=None):
    opened = edge[SCENE]
    prompt = stage.get("riddle", {}).get("prompt")
    description = " ".join(filter(None, (stage["description"], prompt, opened.get("hint"))))
    return dict(id="EVT_131_" + stage["id"].upper(), title=stage["trace"], description=description,
                sign=opened.get("feedback"), choices=[
                    dict(id=action_id(stage, answer["id"]), label=answer["label"], stamina_cost=0)
                    for answer in available(stage, professions132.technique(char, edge, stage))])


def choose(raw, edge, stage, action, char=None):
    from app.domains.world import survival

    technique = professions132.technique(char, edge, stage)
    answer = next((answer for answer in available(stage, technique) if action_id(stage, answer["id"]) == action), None)
    survival.check(answer is not None, "Это действие недоступно")
    if "riddle" in stage and answer["id"] != stage["riddle"]["answer"]:
        edge[SCENE]["feedback"] = "Не сходится. Сверь метки с найденными записями."
        return
    raw[STATE] = [*found(raw), stage["id"]]
    edge["secretSearched131"] = len(edge.get("visited", ()))
    edge.pop(SCENE, None)
    notice = "В летописи: " + stage["title"]
    if reward := stage.get("reward"):
        notice += " · В походную сумку: " + survival.add_material(edge, reward, 1)
    if technique and answer["id"] == "technique132":
        notice = technique["result"] + " " + notice
    if char is not None and (job := professions132.field_job(edge, stage)):
        before = mastery.experience(char, job)
        mastery.train(char, job, professions132.FIELD_XP)
        gained = mastery.experience(char, job) - before
        if gained:
            notice += f" · {mastery.rules['names'][job]} +{gained} опыта"
    from app.domains.world.decision_receipt163 import PROSE
    edge[PROSE] = " ".join(filter(None, (technique["result"] if technique and answer["id"]=="technique132" else "",
                                                  stage["history"])))
    edge["notice"] = notice

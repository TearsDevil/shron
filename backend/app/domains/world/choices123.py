"""Optional stories on ordinary, already-open roads, not canon progression."""
import json

from app.core.config import settings
from app.domains.crafting import mastery


# Never put these IDs in encounter/visited: previous releases can continue
# or leave a trip even with a pending side scene.
STATE = "roadChoices123"
SCENE = "sideScene123"
OPEN = "side123:open"
branches = json.loads((settings.game_data_dir / "road_choices_123.json").read_text(encoding="utf-8"))
by_region = {chain["region"]: chain for chain in branches}
by_id = {chain["id"]: chain for chain in branches}


def progress(raw, chain):
    return (raw.get(STATE) or {}).get(chain["id"], {})


def offer(raw, edge, region):
    if (not edge.get("choices123") or edge.get("sideUsed123") or not edge.get("solved")
            or edge.get("foe") or edge.get("encounter") or edge.get(SCENE) or edge.get("stop")):
        return None
    chain = by_region.get(region)
    if chain and progress(raw, chain).get("stage", 0) < len(chain["scenes"]):
        return chain
    return None


def current(raw, edge, region):
    chain = by_id.get(edge.get(SCENE))
    if not chain or chain["region"] != region:
        return None
    state = progress(raw, chain)
    stage = state.get("stage", 0)
    if 0 <= stage < len(chain["scenes"]):
        return chain, state, stage, chain["scenes"][stage]
    return None


def eligible(char, edge, state, choice, gear):
    req = choice.get("requires", {})
    return (
        ("origin" not in req or (getattr(char, "appearance", None) or {}).get("origin") == req["origin"])
        and ("profession" not in req or mastery.level(mastery.experience(char, req["profession"])) >= 2)
        and ("item" not in req or req["item"] in gear)
        and ("min_hp_percent" not in req or (
            not edge.get("bleed") and not edge.get("sick")
            and char.hp * 100 >= char.max_hp * req["min_hp_percent"]))
        and ("previous" not in req or req["previous"] == state.get("last"))
    )


def action_id(chain, stage, choice):
    return f"side123:{chain['id']}:{stage}:{choice['id']}"


def present(char, edge, opened):
    chain, state, stage, scene = opened
    options = [
        {"id": action_id(chain, stage, choice), "label": choice["label"],
         "stamina_cost": choice.get("stamina", 0)}
        for choice in scene["choices"] if eligible(char, edge, state, choice, edge.get("sideGear123", []))
    ]
    return dict(id=f"EVT_123_{chain['id'].upper()}_{stage + 1}", art=scene.get("art"), background=scene.get("background"),
                title=scene["title"], description=scene["description"],
                sign=state.get("echo"), choices=options)


def choose(char, raw, edge, opened, action, gear):
    from app.domains.world import survival

    chain, state, stage, scene = opened
    selected = next((choice for choice in scene["choices"]
                     if action_id(chain, stage, choice) == action and eligible(char, edge, state, choice, gear)), None)
    survival.check(selected is not None, "Это решение недоступно")
    cost = selected.get("stamina", 0)
    survival.check(char.stamina >= cost, "Не хватает сил")
    char.stamina -= cost
    # The next stage is discovered only on another expedition. The previous
    # decision determines the observed consequence and may open a new choice.
    status = raw.setdefault(STATE, {})
    status[chain["id"]] = dict(stage=stage + 1, last=selected["id"],
                              echo=selected.get("echo", ""), record=selected["result"])
    status["latest"] = chain["id"]
    edge.pop(SCENE, None)
    edge["notice"] = selected["result"]
    return scene["title"], selected["result"]


def latest(raw):
    status = raw.get(STATE) or {}
    key = status.get("latest")
    return (status.get(key) or {}).get("record") if key in by_id else None

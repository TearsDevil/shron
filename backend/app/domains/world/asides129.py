"""Opt-in roadside stories. No costs, rewards, route advancement or RNG."""
import json

from app.core.config import settings

PREFIX = "aside129:"
STATE = "roadAsides129"
SCENE = "roadAsideScene129"
OPEN = PREFIX + "open"
stories = json.loads((settings.game_data_dir / "road_asides_129.json").read_text(encoding="utf-8"))
by_region = {scene["region"]: scene for scene in stories}
by_id = {scene["id"]: scene for scene in stories}


def safe(edge):
    # Never present comic material inside a dangerous or pending story moment.
    return (edge.get("asides129") and edge.get("solved", 0) > 0
            and not any(edge.get(key) for key in
                        ("foe", "encounter", "sideScene123", "stop", "sick", "bleed", "curse", "fever", "wounds")))


def offer(raw, edge, region, char=None):
    from app.domains.world import felix212, tale_discovery215, village316, village317
    if event:=village317.offer(raw,edge,region,char):
        return event
    if event:=village316.offer(raw,edge,region,char):
        return event
    if event:=tale_discovery215.offer(raw,edge,region,char):
        return event
    if event:=felix212.offer(char,raw,edge,region):
        return event
    if not safe(edge) or edge.get(SCENE) or edge.get("asideUsed129"):
        return None
    scene = by_region.get(region)
    return scene if scene and scene["id"] not in (raw.get(STATE) or {}) else None


def current(raw, edge, region):
    from app.domains.world import felix212, tale_discovery215, village316, village317
    if isinstance(edge.get(SCENE),str) and edge[SCENE].startswith(village317.PREFIX):
        return village317.current(raw,edge,region)
    if isinstance(edge.get(SCENE),str) and edge[SCENE].startswith(village316.PREFIX):
        return village316.current(raw,edge,region)
    if isinstance(edge.get(SCENE),str) and edge[SCENE].startswith(tale_discovery215.PREFIX):
        return tale_discovery215.current(raw,edge,region)
    if isinstance(edge.get(SCENE),str) and edge[SCENE].startswith(felix212.PREFIX):
        return felix212.current(raw,edge,region)
    if not safe(edge):
        return None
    scene = by_id.get(edge.get(SCENE))
    return scene if scene and scene["region"] == region and scene["id"] not in (raw.get(STATE) or {}) else None


def action_id(scene, choice):
    return PREFIX + scene["id"] + ":" + choice["id"]


def present(scene,raw=None,edge=None):
    from app.domains.world import felix212, tale_discovery215, village316, village317
    if scene["id"].startswith(village317.PREFIX):
        return village317.present(scene,edge)
    if scene["id"].startswith(village316.PREFIX):
        return village316.present(scene)
    if scene["id"].startswith(tale_discovery215.PREFIX):
        return tale_discovery215.present(scene,raw)
    if scene["id"].startswith(felix212.PREFIX):
        return felix212.present(raw,edge,scene)
    return dict(id="EVT_129_" + scene["id"].upper(),
                title=scene["title"], description=scene["description"],
                art=scene.get("art"), background=scene.get("background"),
                choices=[dict(id=action_id(scene, c), label=c["label"], stamina_cost=0) for c in scene["choices"]])


def choose(raw, edge, scene, action, char=None):
    from app.domains.world import felix212, tale_discovery215, village316, village317
    if scene["id"].startswith(village317.PREFIX):
        return village317.choose(char,raw,edge,scene,action)
    if scene["id"].startswith(village316.PREFIX):
        return village316.choose(raw,edge,scene,action)
    if scene["id"].startswith(tale_discovery215.PREFIX):
        return tale_discovery215.choose(raw,edge,scene,action)
    if scene["id"].startswith(felix212.PREFIX):
        return felix212.choose(char,raw,edge,scene,action)
    from app.domains.world import survival

    choice = next((c for c in scene["choices"] if action_id(scene, c) == action), None)
    survival.check(choice is not None, "Это решение недоступно")
    raw.setdefault(STATE, {})[scene["id"]] = choice["id"]
    edge.pop(SCENE, None)
    edge["notice"] = choice["result"]
    return choice["result"]


def opened(raw,scene):
    from app.domains.world import felix212
    if scene["id"].startswith(felix212.PREFIX):
        felix212.opened(raw,scene)

"""Public atmosphere and optional impressions, separate from the DAY/NIGHT game clock."""
from dataclasses import dataclass
import json
import time

from app.core.config import settings

SLOT = 12 * 60
PARTS = ((0, "night"), (5, "dawn"), (8, "day"), (18, "dusk"), (22, "night"))
WEATHERS = ("clear", "rain", "fog", "wind", "storm")
PREFIX = "weather130:"
OPEN = PREFIX + "open:"
SCENE = "roadWeatherScene130"
STATE = "roadWeather130"
stories = {scene["id"]: scene for scene in json.loads(
    (settings.game_data_dir / "road_weather_130.json").read_text(encoding="utf-8")
)}
by_weather = {scene["weather"]: scene for scene in stories.values() if "weather" in scene}
night_stories = tuple(scene for scene in stories.values() if "weather" not in scene)


@dataclass(frozen=True)
class Conditions:
    part: str
    weather: str
    refresh_in: int
    slot: int

    def public(self):
        return {"part": self.part, "weather": self.weather, "refreshIn": self.refresh_in, "slot": self.slot}


def sample(slot, salt):
    # A stable weather schedule that does not consume any random combat/loot rolls.
    n = ((slot ^ salt) * 0x45D9F3B) & 0xFFFFFFFF
    n = (((n >> 16) ^ n) * 0x45D9F3B) & 0xFFFFFFFF
    return (n >> 16) ^ n


def conditions(now=None):
    minute = int(time.time() if now is None else now)
    slot, elapsed = divmod(minute, SLOT)
    local = (minute + 3 * 3600) % 86400
    part = next(p for h, p in reversed(PARTS) if local >= h * 3600)
    part_change = next((h * 3600 for h, _ in PARTS if h * 3600 > local), 86400)
    roll = sample(slot, 0x270) % 100
    weather = next(w for limit, w in zip((40, 62, 79, 94, 100), WEATHERS) if roll < limit)
    return Conditions(part, weather, min(SLOT - elapsed, part_change - local), slot)


def safe(edge):
    return (edge.get("weather130") and edge.get("solved", 0) > 0
            and not any(edge.get(key) for key in ("foe", "encounter", "sideScene123",
                "roadAsideScene129", "stop", "sick", "bleed", "curse", "fever", "wounds")))


def offer(raw, edge, region, air):
    if not safe(edge) or edge.get(SCENE) or edge.get("weatherUsed130"):
        return None
    visited = raw.get(STATE) or {}
    if air.part == "night":
        region_salt = sum((i + 1) * ord(ch) for i, ch in enumerate(region))
        roll = sample(air.slot, region_salt) % 100
        if roll < 10:
            scene = night_stories[roll // 5]
            if scene["id"] not in visited:
                return scene
    scene = by_weather.get(air.weather)
    return scene if scene and scene["id"] not in visited else None


def current(raw, edge, region):
    opened = edge.get(SCENE)
    if not safe(edge) or not isinstance(opened, dict) or opened.get("region") != region:
        return None
    if opened.get("visited") != len(edge.get("visited", ())):
        return None
    scene = stories.get(opened.get("id"))
    return scene if scene and scene["id"] not in (raw.get(STATE) or {}) else None


def opening(scene):
    return OPEN + scene["id"]


def open_scene(edge, region, scene, air):
    edge.update({SCENE: {"id": scene["id"], "region": region, "weather": air.weather,
                        "visited": len(edge.get("visited", ()))}, "weatherUsed130": True, "notice": ""})


def available(scene, edge):
    return [c for c in scene["choices"] if not c.get("weather") or
            c["weather"] == edge[SCENE]["weather"]]


def choice_id(scene, choice):
    return PREFIX + scene["id"] + ":" + choice["id"]


def present(scene, edge):
    return dict(id="EVT_130_" + scene["id"].upper(),
                title=scene["title"], description=scene["description"],
                art=scene.get("art"), background=scene.get("background"),
                choices=[dict(id=choice_id(scene, c), label=c["label"], stamina_cost=0)
                         for c in available(scene, edge)])


def choose(raw, edge, scene, action):
    from app.domains.world import survival

    choice = next((c for c in available(scene, edge) if choice_id(scene, c) == action), None)
    survival.check(choice is not None, "Это решение недоступно")
    raw.setdefault(STATE, {})[scene["id"]] = choice["id"]
    edge.pop(SCENE, None)
    edge["notice"] = choice["result"]
    return choice["result"]

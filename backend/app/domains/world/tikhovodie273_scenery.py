"""Closed witnessed scenery: visual only, no choices/save keys, never a future-state selector."""
from app.core.config import settings

_PREFIX = "/assets/tikhovodie273-private/scenes/"
_BY_STAGE = {
    "fork": "city_panorama",
    "a": "boat_route",
    "waterline": "boat_route",
    "r1": "boat_route",
    "r_bridge": "boat_route",
    "r2": "boat_route",
    "r4": "boat_route",
    "v1": "outskirts",
    "v4": "outskirts",
    "v_yard": "outskirts",
    "square": "flooded_street",
    "square_clay": "flooded_street",
    "girl": "flooded_street",
    "market": "flooded_street",
    "market_guard": "flooded_street",
    "market_missing": "flooded_street",
    "endNames": "flooded_street",
    "names_prepare": "flooded_street",
    "endNames2": "flooded_street",
    "rest": "inn",
    "rest_story": "inn",
    "rest_exit": "inn",
    "d3": "catacombs",
    "guard_tunnel": "catacombs",
    "road": "catacombs",
    "cat_entry": "catacombs",
    "crawl": "catacombs",
    "cat_listen": "catacombs",
    "cat_cistern": "catacombs",
    "echo": "catacombs",
    "cat_cross": "catacombs",
    "pool": "catacombs",
    "pool_roof": "catacombs",
    "guard_cell": "prison",
    "guard_bargain": "prison",
    "prison_corridor": "prison",
    "cell": "prison",
    "child_promise": "prison",
    "cage": "prison",
    "cage_after": "prison",
    "boss": "measurement_hall",
    "court": "measurement_hall",
    "fight": "measurement_hall",
    "turn": "measurement_hall",
    "court_after": "measurement_hall",
}

_BY_EVENT = {
    "EVT_268_TIKH_02": "boat_route",
    "EVT_268_TIKH_06": "city_gate",
    "EVT_268_TIKH_09": "flooded_street",
}


def _image(name):
    return _PREFIX + name + ".webp" if name else None


def scene(stage):
    """Only an already-present stage ID, never an uncommitted outcome."""
    return _image(_BY_STAGE.get(stage)) if settings.enable_tikhovodie273_art else None


def event(event_id, raw, edge):
    """Regular-region frame is only emitted on a previously authorized trip."""
    from app.domains.world import tikhovodie268_region
    if not settings.enable_tikhovodie273_art or not tikhovodie268_region.admitted(raw, edge):
        return None
    return _image(_BY_EVENT.get(event_id))

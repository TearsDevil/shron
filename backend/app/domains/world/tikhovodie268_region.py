"""Private regular-territory extension of the existing 045 expedition engine.

The ninth region is append-only. Only the actual positive story settlement
may set narrative[KEY]["unlocked"]. No visit, possession or client action
can unlock the city. In-flight admissions are pinned server-side so disabling
the feature never confiscates genuine loot or invalidates the current route.
"""
from app.core.config import settings

KEY = "tikhovodie268"
REGION = "REG_268_TIKHOVODIE"
INDEX = 8
PIN = "tikhRegion268"
MATERIALS = {"tikh_wax", "tikh_iron", "tikh_alder"}
RECIPES = {
    "tikh_gate_hook": "Крюк мельничного затвора",
    "tikh_sluice_ward": "Оберег переклички",
    "tikh_dry_boots": "Сапоги сухого хода",
}
# Genuine solved encounter + successful authored outcome only. The player
# sees the formula when they actually learn it, never as a pre-action hint.
DISCOVERIES = {
    "EVT_268_TIKH_01": "tikh_gate_hook",
    "EVT_268_TIKH_08": "tikh_sluice_ward",
    "EVT_268_TIKH_10": "tikh_dry_boots",
}


def unlocked(raw):
    state = (raw or {}).get(KEY)
    return isinstance(state, dict) and state.get("unlocked") is True


def available(raw):
    return bool(getattr(settings, "enable_tikhovodie268", False) and unlocked(raw))


def admitted(raw, edge):
    """The mark exists only on a server-accepted 045 departure."""
    return unlocked(raw) and (edge or {}).get(PIN) is True


def pin(raw, edge):
    if available(raw):
        edge[PIN] = True


def recipe_known(char, code):
    return code not in RECIPES or (available(char.narrative or {}) and code in (char.unlocked_recipes or []))


def learn_from_outcome(char, raw, edge, event, choice, outcome):
    """A knowledge unlock, not an item or repeatable one-time reward.

    Called from the existing locked 045 resolution, after actual costs/injury.
    A repeated encounter can yield ordinary loot, never another recipe grant.
    """
    if not admitted(raw, edge) or event.get("region_id") != REGION or char.hp <= 0:
        return None
    code = DISCOVERIES.get(event["id"])
    if not code or choice.get("id") != "c1" or not outcome.get("loot_gain"):
        return None
    known = list(char.unlocked_recipes or [])
    if code in known:
        return None
    char.unlocked_recipes = [*known, code]
    return "Освоен чертёж: " + RECIPES[code] + "."

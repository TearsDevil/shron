"""Effective short-Mire access and bounded regional ore prospecting.

Do not rewrite communal chapter counters: only the already paid F2 plus
the actor's own proved entitlement can grant the one legacy short route.
"""
from sqlalchemy import select

from app.core.config import settings
from app.models.game import HutRoom


def legacy_right(raw, butchery_open, onboarding=5):
    from app.domains.world import floor172

    return bool(getattr(settings, "enable_floor174", False) and onboarding >= 5
                and butchery_open and floor172.entitlement(raw))


async def room_open(db, hut_id):
    return bool(await db.scalar(select(HutRoom.is_unlocked).where(
        HutRoom.hut_id == hut_id, HutRoom.room_code == "butchery_2")))


def prospect_right(raw, butchery_open, onboarding=5):
    from app.domains.world import grave173
    return bool(legacy_right(raw, butchery_open, onboarding)
                and grave173.eligible(raw) and grave173.complete(grave173.saved(raw))
                and not grave173.any_away(raw))


def minimum_find(edge):
    """Top up first successful short-Mire gathering to two actual ore.

    Caller invokes only on a real loot-bearing outcome. The pinned trip
    flag and once-per-trip marker survive reconnects and request replay.
    The loot stays in the normal bag (thus normal defeat/loss rules).
    """
    if not edge.get("prospect174") or edge.get("prospected174") or edge.get("area") != "rotting_marsh" or "region" in edge:
        return 0
    edge["prospected174"] = True
    row = edge["bag"].setdefault("marsh_ore", dict(name="Болотная руда", category="RESOURCE", qty=0))
    extra = max(0, 2 - row["qty"])
    row["qty"] += extra
    return extra

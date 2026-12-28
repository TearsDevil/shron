"""A personalized, deliberately coarse map roster on the existing hut socket."""
from __future__ import annotations

from app.domains.world import grave173, memory175, starosta177, shrine178, leshy179, rune193

import asyncio
import json
import logging
import time
import uuid
from functools import lru_cache
from weakref import WeakValueDictionary

from sqlalchemy import select

from app.core.config import settings
from app.models.game import Character, CharacterStatus, Hut
from app.ws.manager import ws_manager

log = logging.getLogger(__name__)
_TRAILS = ("overgrown_edge", "rotting_marsh", "burnt_graveyard", "ancient_sanctum")
_HIDDEN = (None, None, None)
_locks: WeakValueDictionary = WeakValueDictionary()


@lru_cache(maxsize=1)
def _catalog():
    def read(name):
        return json.loads((settings.game_data_dir / name).read_text(encoding="utf-8"))
    origins = {row["id"]: row["name"] for row in read("origins.json")["backgrounds"]}
    presets = {row["id"]: row["gender"] for row in read("characters_030.json")["starter_presets"]}
    return origins, presets


def position(char, *, stamp=None):
    """Only agreed region IDs and confirmed activity, not game state or GPS."""
    from app.domains.world import expedition, hunt087, life153, mire063, ridge067, sparks153
    raw = char.narrative or {}
    if char.onboarding_step < 5:
        return _HIDDEN
    if rune193.away(raw):
        return rune193.REGION, "explore", None
    if leshy179.away(raw):
        return leshy179.REGION, "combat" if leshy179.saved(raw).get("step") == "battle" or (raw.get("_coopBattle157") or {}).get("foe")==leshy179.FOE else "explore", None
    if shrine178.away(raw):
        return shrine178.REGION, "explore", None
    if starosta177.away(raw):
        return starosta177.REGION, "combat" if starosta177.saved(raw).get("step")=="battle" else "explore",None
    if memory175.away(raw):
        return memory175.REGION, "combat" if memory175.saved(raw).get("step")=="battle" else "explore",None
    if grave173.away(raw):
        return grave173.REGION, "combat" if grave173.saved(raw).get("step")=="battle" else "explore",None
    hunt = raw.get(hunt087.KEY) or {}
    if hunt087.away(raw):
        marker = {"mire": "REG_045_ROTTEN_MIRE", "ridge": "belltower"}.get(hunt.get("region"))
        return (marker, "combat" if hunt["status"] == "active" else "explore", None) if marker else _HIDDEN
    if mire063.away(raw):
        return "swamp_gate", "combat" if raw[mire063.KEY].get("status") == "combat" else "explore", None
    if ridge067.away(raw):
        return "belltower", "combat" if raw[ridge067.KEY].get("step") == "battle" else "explore", None
    if edge := raw.get("edge"):
        if "region" in edge:
            idx = edge["region"]
            if type(idx) is not int or not 0 <= idx < len(expedition.regions):
                return _HIDDEN
            marker = expedition.regions[idx]["id"]
        else:
            marker = edge.get("area")
            if marker not in _TRAILS:
                return _HIDDEN
        return marker, "combat" if edge.get("foe") or edge.get("enemy") else "explore", None
    if char.status in (CharacterStatus.EXPEDITION, CharacterStatus.TUNNEL_NIGHT, CharacterStatus.RAID):
        return _HIDDEN
    sparks = (raw.get(sparks153.KEY) or {}) if life153.enabled() else {}
    if sparks.get("sparks") == 0:
        return "shelter", None, None
    stamp = time.time() if stamp is None else stamp
    recover = max(raw.get("recover_until") or 0, (sparks.get("heavy_wound_until") or 0))
    if char.status == CharacterStatus.INFIRMARY:
        return "shelter", "wounded", None
    if recover > stamp:
        return "shelter", "wounded", int(recover)
    if sleep := raw.get("bed_sleep_until"):
        return "shelter", "rest", int(sleep) if sleep > stamp else None
    return "shelter", None, None


def allowed_locations(viewer, season_chapter, url, *, butchery_open=False, smeltery_open=False):
    """Use the recipient's discovery gates before serializing any peer."""
    from app.domains.narrative.repository_030 import restore
    from app.domains.world import expedition, mire063, ridge067, first_evening224, progression222
    if viewer.onboarding_step < 5:
        return set()
    raw = viewer.narrative or {}
    if first_evening224.initial_route(raw):
        return {"shelter","overgrown_edge","REG_045_BLACKWOODS"}
    allowed = {"shelter", *_TRAILS[:season_chapter]}
    if progression222.active(raw):
        allowed.intersection_update({"shelter", *progression222.known_trails(raw)})
    from app.domains.world import ore174, floor176
    if ore174.legacy_right(raw, butchery_open, viewer.onboarding_step):
        allowed.add("rotting_marsh")
    if floor176.legacy_right(raw, smeltery_open, viewer.onboarding_step):
        allowed.add("burnt_graveyard")
    allowed.update(region["id"] for region in expedition.regions if not expedition.lock(raw, region))
    # Keep story markers unknown unless this recipient has actually opened them.
    flags = restore(viewer).server_flags
    scope = mire063.binding_scope(url)
    if mire063.entry_flags(raw, flags, viewer.biography_log or [], scope):
        allowed.add("swamp_gate")
    if ridge067.entry_flags(raw, url):
        allowed.add("belltower")
    if memory175.entry(raw):
        allowed.add(memory175.REGION)
    if rune193.entry(raw):
        allowed.add(rune193.REGION)
    if leshy179.entry(raw):
        allowed.add(leshy179.REGION)
    if shrine178.entry(raw):
        allowed.add(shrine178.REGION)
    if starosta177.entry(raw):
        allowed.add(starosta177.REGION)
    if grave173.entry(raw):
        allowed.add(grave173.REGION)
    return allowed


def public_player(char, where):
    origins, presets = _catalog()
    location, activity, until = where
    appearance = char.appearance if isinstance(char.appearance, dict) else {}
    from app.domains.combat.appearance_120 import combat_appearance
    from app.domains.world import curse202
    gender = curse202.appearance(char)["gender"]
    preset = combat_appearance(char).get("preset")
    origin = appearance.get("origin")
    return {
        "id": str(char.id), "name": char.name,
        "gender": gender, "avatar_variant": char.avatar_variant,
        "appearance": {"preset": preset} if isinstance(preset, str) and presets.get(preset) == {"MALE": "M", "FEMALE": "F"}.get(gender) else {},
        "profession": {"id": origin, "name": origins[origin]} if isinstance(origin, str) and origin in origins else None,
        "activity": activity, "location": location,
        **({"activityUntil": until} if until is not None else {}),
    }


async def publish(db, hut_id, *, force_char=None, session_id=None, only_recipient=False):
    """One bounded batch on state changes; regular heartbeats never query this."""
    if (lock := _locks.get(hut_id)) is None:
        lock = _locks[hut_id] = asyncio.Lock()
    async with lock:
        ids = await ws_manager.get_online_char_ids(hut_id)
        visible = [value for value in ids if not ws_manager.away(hut_id, value)]
        if len(visible) <= 1:
            for char_id in visible:
                if not only_recipient or str(force_char) == char_id:
                    await ws_manager.send_map(hut_id, char_id, [], force_session=session_id if str(force_char) == char_id else None)
            return
        columns = (
            Character.id, Character.name, Character.gender, Character.avatar_variant,
            Character.appearance, Character.narrative, Character.onboarding_step,
            Character.status, Character.biography_log, Hut.season_chapter,
        )
        rows = (await db.execute(select(*columns).join(Hut, Hut.id == Character.hut_id).where(
            Character.hut_id == hut_id, Character.id.in_([uuid.UUID(value) for value in visible]),
        ).order_by(Character.id))).all()
        # A concurrent hidden/close message may have landed during the query.
        current = set(await ws_manager.get_online_char_ids(hut_id))
        rows = [row for row in rows if str(row.id) in current and not ws_manager.away(hut_id, row.id)]
        peers = [(row.id, public_player(row, where)) for row in rows if (where := position(row))[0] is not None]
        from app.domains.world import ore174, floor176
        butchery_open = await ore174.room_open(db, hut_id) if any(
            v.season_chapter < 2 and ore174.legacy_right(v.narrative, True, v.onboarding_step) for v in rows
        ) else False
        smeltery_open = await floor176.room_open(db,hut_id) if any(
            v.season_chapter < 3 and floor176.legacy_right(v.narrative,True,v.onboarding_step) for v in rows
        ) else False
        deliveries = []
        for viewer in rows:
            if only_recipient and viewer.id != force_char:
                continue
            allowed = allowed_locations(viewer, viewer.season_chapter, db.get_bind().url, butchery_open=butchery_open,smeltery_open=smeltery_open)
            payload = [player for char_id, player in peers if char_id != viewer.id and player["location"] in allowed]
            deliveries.append(ws_manager.send_map(
                hut_id, viewer.id, payload,
                force_session=session_id if viewer.id == force_char else None,
            ))
        await asyncio.gather(*deliveries)


async def try_publish(db, hut_id, **kwargs):
    # Presence is an ephemeral read side. Never turn a committed game command
    # into a reported failure because the secondary projection is unavailable.
    try:
        await publish(db, hut_id, **kwargs)
    except Exception:
        log.exception("Could not publish room map presence")

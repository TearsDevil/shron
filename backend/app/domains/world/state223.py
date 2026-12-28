"""One authoritative home clock for the authenticated character.

A projection may settle already-earned elapsed time, under the same character
row lock as gameplay commands. No bed action, loot, XP, currency, claim, random
event or new story revision is produced by a snapshot. Unknown legacy time is
never invented. The house is read without a write lock (lock ordering remains
house -> character -> inventory for shared mutations).
"""
from copy import deepcopy
import math
import threading
import time

from app.models.game import CharacterStatus, Hut


_sample_lock = threading.Lock()
_last_sample = 0


def server_time():
    # Ordering stamp only (not the gameplay clock). One process cannot
    # regress it on a wall-clock adjustment or issue identical samples.
    global _last_sample
    with _sample_lock:
        _last_sample = max(_last_sample + 1, time.time_ns() // 1_000_000)
        return _last_sample


def vitals(char):
    return dict(hp=char.hp, max_hp=char.max_hp, stamina=char.stamina,
                max_stamina=char.max_stamina, has_chill=char.has_chill,
                status=char.status.value)


def at_home(char):
    from app.domains.hut.service import resident_location
    from app.domains.world import fate201, life153

    raw = char.narrative or {}
    if (raw.get("edge") or {}).get("buffyHut245"):
        # Do not settle passive recovery during an authored choice; the
        # indoor conversation owns the same clock boundary as a road scene.
        return False
    if char.onboarding_step < 5 or char.status not in (CharacterStatus.IDLE, CharacterStatus.INFIRMARY):
        return False
    # Exactly the already-admitted modern/legacy resident distinction in v030;
    # do not promote a genuinely unfinished personal prologue.
    from app.domains.narrative.repository_030 import restore
    legacy = not (raw.keys() - {"_combat061","fate201Presence","fate201Conditions"})
    if not (raw.get("resident") or legacy or restore(char).chapter_completed):
        return False
    if (raw.get("_combat061") or {}).get("status") == "active":
        return False
    if fate201.away(raw) or life153.spirit(raw):
        return False
    _, at_home, _ = resident_location(char)
    return at_home


def reset_anchor(raw, now):
    """A real transition/hazard cannot bank elapsed time from before it."""
    old = raw.get("rest", now)
    if type(old) not in (int, float) or not math.isfinite(old):
        old = now
    raw.update(rest=max(old, now), rest_h=0, rest_s=0, warm_fraction=0)


def reset_character_anchor(char, now, *, interrupt_sleep=False):
    from app.domains.world import survival
    raw = deepcopy(char.narrative or {})
    # Do not rewrite an uninitialized legacy/tutorial record just for a
    # scheduled wave. Actual shared residents and known clocks are covered.
    if not raw.get("resident") and "rest" not in raw:
        return
    reset_anchor(raw, now)
    if interrupt_sleep:
        survival.interrupt_bed_sleep(raw)
    char.narrative = raw


async def settle_home(db, char, *, now=None, house=None, force=False):
    """Return whether this invocation changed the locked character.

    The caller owns the row lock and the surrounding transaction; this function
    neither commits nor rolls back. Read snapshots commit only their own changes.
    """
    from app.core.config import settings
    from app.domains.world import survival, coop156
    from app.domains.combat import coop_battle157

    now = int(time.time()) if now is None else now
    original = char.narrative or {}
    relocated = False
    if original.get("bed_sleep_until"):
        from app.domains.world import fate201,life153
        from app.domains.hut.service import resident_location
        # Older clients could start a shared adventure or a legacy road
        # despite sleep. Those persisted reservations win over the obsolete
        # bed marker; discard it without paying recovery or changing progress.
        co = await coop156.actor_live(db,char.id) if settings.enable_coop156 else None
        reserved = ((co and co["status"]=="active" and co["expires_at"]>now)
                    or await coop_battle157.active(db,char.id))
        _, home, travelling = resident_location(char)
        if (reserved or travelling or fate201.away(original) or life153.spirit(original)
                or not home or (original.get("_combat061") or {}).get("status")=="active"
                or (original.get("edge") or {}).get("buffyHut245")):
            disputed=deepcopy(original)
            survival.interrupt_bed_sleep(disputed)
            char.narrative=disputed
            return True
    if not at_home(char):
        return False
    from app.domains.world import relic252
    await relic252.load(db,char)
    # Pre-251 clients could walk to other rooms during a pending sleep.
    # Preserve the exact deadline, restore only the occupied bed position
    # for a living resident at home, and never teleport an active traveller.
    if original.get("bed_sleep_until"):
        from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
        bed = LIVING_IZBA_NAVMESH.waypoints["wp_bed"]
        logical_changed = (original.get("room") != "izba" or tuple(original.get("position") or ()) != tuple(bed))
        if (logical_changed or char.room_location != "izba" or not math.isclose(char.pos_x, bed[0]/540, abs_tol=1e-6)
                or not math.isclose(char.pos_y, bed[1]/960, abs_tol=1e-6)):
            original = {**original, "room":"izba", "position":list(bed), "resident":True,
                        "revision":original.get("revision",0)+int(logical_changed)}
            original.pop("arrive_at",None)
            char.room_location, char.pos_x, char.pos_y = "izba", bed[0]/540, bed[1]/960
            char.narrative = original
            relocated = True
    original_anchor = original.get("rest")
    anchor_known = type(original_anchor) in (int, float) and math.isfinite(original_anchor)
    # At cap there is no unpaid elapsed recovery, but direct damage/departure
    # callers may force a boundary so previously capped time is never banked.
    if (not force and anchor_known and char.hp >= char.max_hp and
            char.stamina >= char.max_stamina and char.status != CharacterStatus.INFIRMARY
            and not original.get("recover_until") and not char.has_chill):
        return False
    # Never settle an active cooperative actor from its home snapshot, even if
    # its status/away markers are from older saves. These are read queries only;
    # invitations and story commands already serialize on character rows.
    if settings.enable_coop156:
        row = await coop156.actor_live(db, char.id)
        if row and row["status"] == "active" and row["expires_at"] > now:
            return False
    if await coop_battle157.active(db, char.id):
        return False
    house = house if house is not None else await db.get(Hut, char.hut_id)
    if house is None or house.id != char.hut_id:
        return False
    flags = house.world_flags or {}
    raw = deepcopy(original)
    # The legacy empty save's native eligibility was proven above; preserve
    # that already-existing admission when its first timestamp is written.
    if not (original.keys() - {"_combat061","fate201Presence","fate201Conditions"}):
        raw["resident"] = True
    if not anchor_known:
        # First accepted clock anchor; retain any native recovery deadline.
        reset_anchor(raw, now)
    before = (char.hp, char.stamina, char.status, char.has_chill)
    survival.rest(char, raw, now, hearth_flags=flags)
    if flags.get("stove044", {}).get("until", 0) > now:
        char.has_chill = False
    after = (char.hp, char.stamina, char.status, char.has_chill)
    if raw != original:
        char.narrative = raw
    return relocated or raw != original or before != after

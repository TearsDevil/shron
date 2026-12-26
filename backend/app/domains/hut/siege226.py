"""Private 226 revision of the existing MSK watch.

All mutation functions run under the *existing* hut row lock. The clock
and wave key remain the scheduler's; no new timed jobs, currencies or
rewards. Orders expire at each cycle, are never inferred from old duty
preferences or presence, and don't spend HP, stamina or equipment while
an account is offline. Daytime material expenditure remains in the
normal community ledger. A raid is still the separate, consented battle.
"""
from __future__ import annotations

from copy import deepcopy
from math import ceil
from typing import Any

from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character, CharacterStatus, Hut, NightDuty

KEY = "night226"
HOURS = (3, 13, 21)
ENEMIES = {3: "Шишига", 13: "Лесной Хорт", 21: "Мавка"}
# The existing doors have a positive recovery floor; there is no passive plunder.
DAMAGE_LIMIT = 12


def enabled() -> bool:
    return settings.enable_siege226


def marked(hut) -> bool:
    return KEY in (hut.world_flags or {})


def fresh(day: int, last=None):
    return {"day": day, "members": {}, "waves": {}, "raids": [], "pendingSabotage": {}, "last": last}


def eligible(char: Character) -> bool:
    from app.domains.hut.service import resident_location
    from app.domains.world import fate201, life153
    room, home, _ = resident_location(char)
    return bool(char.onboarding_step >= 5 and home and room == "izba"
                and char.status == CharacterStatus.IDLE and char.hp > 15
                and not fate201.away(char.narrative) and not life153.spirit(char.narrative))


def summarize(book: dict) -> dict:
    waves = list(book["waves"].values())
    participants = sorted(
        ({**row, "id": cid, "score": sum(w["scores"].get(cid, 0) for w in waves)}
         for cid, row in book["members"].items()
         if row.get("fuel") or row.get("repair") or row.get("given") or row.get("sabotage") or row.get("role") != "SLEEP"
         or any(cid in w["scores"] for w in waves)
         or any(cid in raid["members"] for raid in book["raids"])),
        key=lambda r: r["name"],
    )
    active_waves = [w for w in waves if w["active"]]
    result = (("raids" if book["raids"] else "unattended") if not active_waves else "held" if all(w["held"] for w in active_waves)
              else "strained")
    spent: dict[str, int] = {}
    for row in participants:
        for code, n in row.get("spent", {}).items():
            spent[code] = spent.get(code, 0) + n
    return {"day": book["day"], "result": result, "waves": waves,
            "missingHours": [h for h in HOURS if str(h) not in book["waves"]],
            "participants": participants, "spent": spent,
            "damage": sum(w["damage"] for w in waves),
            "protected": sum(w["held"] for w in active_waves),
            "raids": list(book["raids"])}


def ensure(flags: dict, day: int) -> dict:
    old = flags.get(KEY)
    if old is None:
        book = fresh(day)
    elif old["day"] < day:
        # Keep the most recent report if an entire interval elapsed without
        # any wave, contribution or raid (e.g. the host was suspended).
        book = fresh(day, summarize(old) if old["waves"] or old["members"] or old["raids"] else old.get("last"))
    elif old["day"] == day:
        book = deepcopy(old)
    else:
        raise ValueError("Stale night cycle")
    flags[KEY] = book
    return book


def member(book: dict, char: Character) -> dict:
    return book["members"].setdefault(str(char.id),
        {"name": char.name, "role": "SLEEP", "given": 0, "fuel": 0,
         "repair": 0, "spent": {}})


def designate(flags: dict, day: int, char: Character, role: str):
    row = member(ensure(flags, day), char)
    row["role"] = role


def record_materials(flags: dict, day: int, char: Character, code: str,
                     changes: dict[str, int], repair: int = 0):
    # Count accepted resource transfer descriptively; it is NOT power
    # (otherwise withdrawal and redeposit could create free protection).
    wood = ("dry_branch", "raw_firewood", "wood_chips")
    given = sum(max(0, changes.get(k, 0)) for k in wood) if code in {"deposit_bulk", *wood} else 0
    fuel = code == "fuel" or code.startswith("fuel_") or code == "ignite"
    supply = fuel or code == "mend_stove" or code == "reinforce"
    if not (given or supply):
        return
    row = member(ensure(flags, day), char)
    row["given"] += given
    row["repair"] += repair
    if fuel:
        row["fuel"] += 1
    if supply:
        for name, delta in changes.items():
            if delta < 0:
                row["spent"][name] = row["spent"].get(name, 0) - delta


def record_sabotage(flags: dict, day: int, char: Character, credited: float):
    if credited <= 0:
        return
    book = ensure(flags, day)
    row = member(book, char)
    points = round(credited * 100)
    row["sabotage"] = row.get("sabotage",0) + points
    pending = book.setdefault("pendingSabotage", {})
    pending[str(char.id)] = pending.get(str(char.id), 0) + points


def record_raid(flags: dict, day: int, chars, boss: str, victory: bool):
    book = ensure(flags, day)
    ids = sorted(str(c.id) for c in chars)
    record = {"boss": boss, "victory": victory, "members": ids}
    # A repeat raid can exist as normal encounter but the morning chronicle
    # records a distinct confirmed boss/outcome/roster only once.
    if record not in book["raids"] and len(book["raids"]) < 24:
        book["raids"].append(record)
    for c in chars:
        member(book, c)


def wave(book: dict, *, hour: int, members: dict[str, dict], door: int,
         maximum: int, base: int, rooms: int, power_per_room: int,
         multiplier: float, sabotage: float=0.0) -> dict:
    """Deterministic group-size scaling and bounded property damage.

    'members' contains only actual accepted preparations/available defenders,
    not registered accounts or current websocket presence. No currency issued.
    """
    if hour not in HOURS or str(hour) in book["waves"]:
        return {"skipped": True}
    scores = {cid: max(0, row["power"]) for cid, row in members.items()
              if row["power"] > 0}
    prepared_count = len(scores)
    saboteurs = book.pop("pendingSabotage",{})
    for cid in saboteurs:
        scores.setdefault(cid,0)
    count = len(scores)
    # First active person faces a small threat; each additional active
    # contributor adds diminishing pressure. Existing room progression stays.
    threat = (max(12, ceil((base * .48 + rooms * min(power_per_room, 8)
                          + 17 * (max(1,prepared_count)-1)) * multiplier * (1-min(.5, max(0., sabotage)))))
              if count else 0)
    defense = sum(scores.values())
    held = bool(count and defense >= threat)
    # A strained defense dents, but cannot destroy or loot communal assets.
    floor = max(1, ceil(maximum * .35))
    damage = min(DAMAGE_LIMIT, max(0, door-floor), max(0, threat-defense)) if count else 0
    report = {"hour": hour, "enemy": ENEMIES[hour], "active": count,
              "scores": scores, "defense": defense, "threat": threat,
              "held": held, "damage": damage, "doorBefore": door, "doorAfter": door-damage,
              "sabotage":saboteurs,"sabotagePercent":round(100*min(.5,max(0.,sabotage)))}
    book["waves"][str(hour)] = report
    return report


def role_score(role, char, equipped, duties):
    from app.domains.world import curse202
    from app.models.game import ItemCategory
    skills = char.skills or {}
    if role == "DOOR_TRAPS":
        return duties[role].trap_damage_base + min(12, int(skills.get("housekeeping", {}).get("level", 1))*2)
    if role == "HEARTH_MEDIC":
        return 16 + min(12, int(skills.get("housekeeping", {}).get("level", 1))*2)
    if role != "WATCH_GUARD":
        return 0
    weapon = next((i for i in curse202.suppress_weapon(char,equipped)
                   if i.equipped_slot == "MAIN_HAND" and i.category == ItemCategory.WEAPON and i.durability > 0), None)
    if weapon is None:
        return 18
    stats = (weapon.genetics or {}).get("stats") or {}
    return min(44, 22+int(skills.get("blunt_weapons", {}).get("level", 1))*2
               + min(12, max(0, int(stats.get("dmg_min", 4)))))


async def public(db, hut, char, phase, day):
    if not enabled() and not marked(hut):
        return None
    original = (hut.world_flags or {}).get(KEY) or fresh(day)
    book = original if original["day"] == day else fresh(day, summarize(original))
    previous = book.get("last")
    community = None
    if previous:
        # Aggregate across active huts only, without sharing their participant
        # names/identifiers or protected property data.
        prior_day = previous["day"]
        from sqlalchemy import or_
        root = Hut.world_flags[KEY]
        rows = (await db.scalars(select(root).where(or_(
            root["last"]["day"].as_integer() == prior_day,
            root["day"].as_integer() == prior_day,
        )))).all()
        reports = [r["last"] if (r.get("last") or {}).get("day") == prior_day
                   else summarize(r) for r in rows if isinstance(r,dict)]
        active = [r for r in reports if r["result"] != "unattended"]
        community = {"day": prior_day, "activeHuts": len(active),
                     "watchHuts":sum(any(w["active"] for w in r["waves"]) for r in active),
                     "heldHuts": sum(r["result"] == "held" for r in active),
                     "activePeople": len(set(cid for r in active for w in r["waves"] for cid in w["scores"]) |
                                         set(cid for r in active for raid in r["raids"] for cid in raid["members"])),
                     "raidVictories":sum(sum(raid["victory"] for raid in r["raids"]) for r in active)}
    mine = book["members"].get(str(char.id), {})
    return {"day": day, "role": mine.get("role","SLEEP"), "canPrepare": enabled() and eligible(char),
            "given": mine.get("given",0), "fuel": mine.get("fuel",0), "repair": mine.get("repair",0),
            "waves": list(book["waves"].values()), "morning": previous, "community": community}

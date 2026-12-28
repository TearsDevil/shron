"""Private 226 revision of the existing MSK watch.

All mutation functions run under the *existing* hut row lock. The clock
and wave key remain the scheduler's; no new timed jobs, currencies or
rewards. Orders expire at each cycle, are never inferred from old duty
preferences or presence, and don't spend HP, stamina or equipment while
an account is offline. Daytime material expenditure remains in the
normal community ledger. 230 adds once-only role rewards and optional personal
choices in the same committed wave. A raid is still the separate, consented battle.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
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
                and not (char.narrative or {}).get("bed_sleep_until")
                and not fate201.away(char.narrative) and not life153.spirit(char.narrative))


async def available_for_role(db,char):
    if not eligible(char):return False
    import time
    from app.domains.world import coop156
    from app.domains.combat import coop_battle157
    if settings.enable_coop156:
        run=await coop156.actor_live(db,char.id)
        if run and run["status"]=="active" and run["expires_at"]>int(time.time()):return False
    return not await coop_battle157.active(db,char.id)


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
    # Actual per-wave posts, not the final selected post, determine rewards.
    for row in participants:
        paid = [w.get("personal", {}).get(row["id"]) for w in waves]
        row.update(rewards={}, xp=0, roleWaves={}, practice=0, equipment=[], events=[])
        lines=[line for w in waves for line in w.get("buffy245",{}).get(row["id"],[])]
        if lines:row["buffy245"]=lines
        for one in filter(None, paid):
            role=one["role"]
            row["roleWaves"][role]=row["roleWaves"].get(role,0)+1
            row["xp"] += one.get("xp",0)
            row["practice"] += one.get("practice",0)
            for code,n in one.get("rewards",{}).items():
                row["rewards"][code]=row["rewards"].get(code,0)+n
            if one.get("equipment"): row["equipment"].append(one["equipment"])
            if one.get("event"): row["events"].append(one["event"])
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
    supply = fuel or code in {"mend_stove","reinforce","reinforce_watch_pin"}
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
         multiplier: float, sabotage: float=0.0, population: int=1) -> dict:
    """Deterministic group-size scaling and bounded property damage.

    'members' contains only actual accepted preparations/available defenders,
    not registered accounts or current websocket presence. No currency issued.
    """
    if hour not in HOURS or str(hour) in book["waves"]:
        return {"skipped": True}
    scores = {cid: max(0, row["power"]) for cid, row in members.items()
              if row["power"] > 0}
    saboteurs = book.pop("pendingSabotage",{})
    for cid in saboteurs:
        scores.setdefault(cid,0)
    count = len(scores)
    # The same hut's threat MUST NOT grow when someone accepts a duty.
    # Scale only by trained resident roster and rooms, including sleepers.
    # Cap at the existing community maximum so dormant accounts cannot create
    # unbounded pressure. With the same roster every contribution monotonically
    # reduces (or leaves unchanged) damage versus a night of sleep.
    roster=max(1,min(10,population))
    threat=max(12,ceil((base*.40 + rooms*min(power_per_room,6) + 10*(roster-1))
                         * multiplier*(1-min(.5,max(0.,sabotage)))))
    defense = sum(scores.values())
    held = defense >= threat
    # A strained defense dents, but cannot destroy or loot communal assets.
    floor = max(1, ceil(maximum * .35))
    damage = min(DAMAGE_LIMIT, max(0, door-floor), max(0, threat-defense))
    report = {"hour": hour, "enemy": ENEMIES[hour], "active": count,
              "scores": scores, "defense": defense, "threat": threat,
              "held": held, "damage": damage, "doorBefore": door, "doorAfter": door-damage,
              "population":roster,"sabotage":saboteurs,"sabotagePercent":round(100*min(.5,max(0.,sabotage)))}
    book["waves"][str(hour)] = report
    return report


def role_score(role, char, equipped, duties, *, supplies=(), door=100, maximum=250):
    from app.domains.world import curse202, attributes203
    from app.domains.crafting import mastery,equipment160
    from app.domains.hut.night230 import BONUSES
    from app.models.game import ItemCategory
    skills = char.skills or {}
    def skill(name): return max(1,min(10,int(skills.get(name,{}).get("level",1))))
    def stat(name): return attributes203.excess(char,name)
    equipped=[i for i in curse202.suppress_weapon(char,equipped)
              if i.durability>0 and i.quantity>0 and i.equipped_slot]
    def condition(i): return min(1,max(0,i.durability/max(1,i.max_durability)))
    def rank(name): return max(1,mastery.level(mastery.experience(char,name)))
    special=sum(round(amount*condition(i)) for i in equipped
                if (entry:=BONUSES.get((i.genetics or {}).get('equipment160'))) and entry[0]==role
                and equipment160.canonical((i.genetics or {}).get('equipment160'))==i.template_code
                for _,amount in [entry])
    appropriate_tools={"DOOR_TRAPS":{"smith_hammer","forest_snare","iron_pick_axe"},
                       "HEARTH_MEDIC":{"hearth_torch"}}.get(role,set())
    tools=sum(round(3*condition(i)) for i in equipped if i.category==ItemCategory.TOOL and i.template_code in appropriate_tools)
    if role == "DOOR_TRAPS":
        return min(75,duties[role].trap_damage_base+skill('housekeeping')*2
                   + min(12,stat('intellect')+stat('dexterity'))
                   + min(10,2*(rank('smith')+rank('carpenter')-2))
                   + min(6,tools)+round(4*max(0,min(1,door/max(1,maximum))))+special)
    if role == "HEARTH_MEDIC":
        meds=sum(max(0,i.quantity) for i in supplies if i.category==ItemCategory.CONSUMABLE
                 and i.template_code in {'field_wrap','antivenom','tonic'} and not i.equipped_slot)
        return min(70,16+skill('housekeeping')+min(16,stat('intellect')+stat('will')+stat('charisma'))
                   + min(12,(rank('herbalist')-1)*3)+min(4,tools)+min(4,meds)+special)
    if role != "WATCH_GUARD": return 0
    weapon=next((i for i in equipped if i.equipped_slot=='MAIN_HAND' and i.category==ItemCategory.WEAPON),None)
    armor=sum(round(min(6,int((i.genetics or {}).get('stats',{}).get('armor',0)))*condition(i))
              for i in equipped if i.category==ItemCategory.ARMOR)
    arms=0
    if weapon:
        stats=(weapon.genetics or {}).get('stats') or {}
        arms=round((4+min(14,max(0,int(stats.get('dmg_min',4)))))*(.4+.6*condition(weapon)))
    # Current native catalogue has one actual learned weapon skill, blunt.
    # Do not invent blade/spear mastery or grant blunt training to those arms.
    blunt = weapon and weapon.template_code in {"knotted_cudgel","spiked_club","marsh_crusher"}
    weapon_skill = min(12,skill('blunt_weapons')*2) if blunt else 2
    return min(80,15+weapon_skill+arms+min(10,armor)
               + min(18,stat('strength')+stat('dexterity')+stat('endurance'))
               + min(6,rank('hunter')-1)+special)


async def public(db, hut, char, phase, day, *, clock_paused=False):
    if not enabled() and not marked(hut):
        return None
    original = (hut.world_flags or {}).get(KEY) or fresh(day)
    if (not isinstance(original,dict) or not isinstance(original.get("day"),int)
            or not isinstance(original.get("members"),dict) or not isinstance(original.get("waves"),dict)
            or not isinstance(original.get("raids"),list)):
        # Only a read-side fallback; never mutate malformed stored data.
        original=fresh(day)
    book = original if original["day"] == day else fresh(day,
        summarize(original) if original['waves'] or original['members'] or original['raids'] else original.get('last'))
    previous = book.get("last")
    if previous and previous.get("day",0)>=day: previous=None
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
    from app.models.game import HutPhase
    from app.domains.hut import night230
    from app.core.game_data import game_data_manager
    now=datetime.now(ZoneInfo(settings.tz))
    nightdate=now.date()+timedelta(days=1 if phase==HutPhase.DAY else 0)
    hour=next((h for h in HOURS if str(h) not in book["waves"]),None)
    next_day=day
    if hour is None:
        hour=HOURS[0]; nightdate+=timedelta(days=2); next_day+=1
    when=datetime.combine(nightdate,datetime.min.time(),tzinfo=now.tzinfo).replace(hour=hour)
    # A fully missed night may leave no wave row at all. A new hut created
    # after that night must not receive a false loss report.
    previous_night=now.date()-timedelta(days=1 if phase==HutPhase.DAY else 2)
    created=getattr(hut,'created_at',None)
    missed=None
    if not clock_paused and day>1 and created and created.astimezone(now.tzinfo).date() <= previous_night:
        if not previous or previous.get('day',0)<day-1:
            missed={'day':day-1,'missingHours':list(HOURS)}
        elif previous.get('day')==day-1 and previous.get('missingHours'):
            missed={'day':day-1,'missingHours':previous['missingHours']}
    names={code: game_data_manager.current.get_material(code).name for code in
           night230.MATERIALS | {outcome[2] for row in night230.EVENTS for outcome in row[3:]}}
    names["field_wrap"]="Перевязь"
    # Share communal outcome and contribution, not another actor's pending clue.
    waves=deepcopy(list(book["waves"].values()))
    previous=deepcopy(previous)
    mine_id=str(char.id)
    for wave_row in waves + (previous.get("waves",[]) if previous else []):
        if "personal" in wave_row:
            own=wave_row["personal"].get(mine_id)
            wave_row["personal"]={mine_id:own} if own else {}
        if "buffy245" in wave_row:
            own=wave_row["buffy245"].get(mine_id)
            wave_row["buffy245"]={mine_id:own} if own else {}
    if previous:
        for participant in previous.get("participants",[]):
            if participant["id"] != mine_id:
                for key in ("events","equipment","rewards","practice","xp","buffy245"):
                    participant.pop(key,None)
    return {"day": day, "clockPaused":clock_paused, "nextWave":None if clock_paused else {"day":next_day,"hour":hour,"when":when.isoformat()},
            "rewardNames":names, "missedNight":missed, **night230.public(char),
            "role": mine.get("role","SLEEP"), "canPrepare": enabled() and not clock_paused and eligible(char),
            "given": mine.get("given",0), "fuel": mine.get("fuel",0), "repair": mine.get("repair",0),
            "waves": waves, "morning": previous, "community": community, "rewardsEnabled":settings.enable_night230}

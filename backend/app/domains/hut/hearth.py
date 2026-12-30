"""Pure transitions. The community endpoint owns the hut lock and revision."""
import json
from app.core.config import settings

rules = json.loads((settings.game_data_dir / "hearth_044.json").read_text())
COST = rules["fuel_cost"]
BURN = rules["burn_seconds"]
EMBERS = rules["ember_seconds"]
LIMIT = rules["fires_before_repair"]
BONUS = rules["bonus_percent"]
if not (COST > 0 and 0 < EMBERS < BURN and LIMIT > 0 and 0 < BONUS <= 25):
    raise ValueError("hearth_044")


FUEL = {"fuel": ("dry_branch", COST, "Сухой сук"),
        "fuel_wood": ("raw_firewood", 1, "Дрова"),
        "fuel_chips": ("wood_chips", 3, "Щепа"),
        "fuel_buffy_coal": ("story_buffy_coal",1,"Древесный уголь")}
WEAK_SECONDS = 20 * 60
STRONG_SECONDS = 15 * 60


def sleep_duration(flags, now):
    # The 222 proposal: only heat already committed for this sleep.
    # 300 s warm / 480 s cold; partial warmth interpolates.
    if not settings.enable_stove222:
        return 300
    left = min(300, max(0, (flags or {}).get("stove044", {}).get("until", 0) - now))
    from app.domains.hut.maintenance261 import roof_bonus
    return roof_bonus(flags or {},now,480 - (3 * int(left)) // 5)


def fuel_options(stock):
    codes = FUEL if settings.enable_wood226 else {"fuel": FUEL["fuel"]}
    return [dict(action=action, material=material, qty=qty,
                 available=(stock or {}).get(material, 0), label=label)
            for action, (material, qty, label) in codes.items() if action!="fuel_buffy_coal" or (stock or {}).get(material,0)>0]


def service_limit(flags):
    # An already earned reinforcement continues to work when admissions close.
    return LIMIT + 4 if (flags or {}).get("stove347", {}).get("reinforced") is True else LIMIT

def public(flags, now, stock=None):
    stove = flags.get("stove044", {})
    left = max(0, stove.get("until", 0) - now)
    if left:
        state = "burning" if left > EMBERS else "dying"
    elif stove.get("fires", 0) >= service_limit(flags):
        state = "damaged"
    else:
        state = "prepared" if stove.get("loaded") else "cold"
    intensity = state
    refresh = left - EMBERS if left > EMBERS else left
    if settings.enable_stove222 and state == "burning":
        if left > BURN - STRONG_SECONDS:
            intensity, refresh = "strong", left - (BURN - STRONG_SECONDS)
        elif left > WEAK_SECONDS:
            intensity, refresh = "normal", left - WEAK_SECONDS
        else:
            intensity = "weak"
    result = dict(state=state, seconds=left, bonus=BONUS, cost=COST, refresh=refresh)
    if settings.enable_stove222 or settings.enable_wood226:
        result.update(intensity=intensity, sleepSeconds=sleep_duration(flags, now),
                      sleepThermal=settings.enable_stove222, repairNeeded=stove.get("fires", 0) >= service_limit(flags),
                      firesUntilRepair=max(0, service_limit(flags) - stove.get("fires", 0)), fuelOptions=fuel_options(stock))
    if flags.get("stove347", {}).get("reinforced"):
        result.update(reinforced347=True, firesUntilRepair=max(0, service_limit(flags)-stove.get("fires",0)))
    return result



def first_tutorial_fire226(flags, now):
    """Use the collected tutorial fuel to establish the hut's first heat.

    Caller holds the hut lock and verified a genuinely fresh early community.
    Never extend an already created hearth, even if its fire later goes out.
    """
    if not settings.enable_stove222 or "stove044" in flags:
        return False
    flags.update(stove044={"until":now+BURN,"fires":1,"loaded":False,"tutorial226":True},
                 community_rev=flags.get("community_rev",0)+1,
                 community_note="Первый огонь у очага")
    return True


def change(flags, stock, code, now):
    state = public(flags, now)["state"]
    stove = dict(flags.get("stove044", {}))
    if (state, code) == ("prepared", "ignite"):
        if settings.enable_stove222:
            # Preserve elapsed warmth from recent fires for resting residents
            # who did not poll between relights. 32 full fires span >5 days;
            # ordinary offline recovery reaches its cap well before that.
            history = stove.get("heat226", [])
            previous = stove.get("until", 0)
            if previous:
                history = [*history, previous]
            stove["heat226"] = sorted(set(history))[-32:]
        stove.update(loaded=False, until=now + BURN, fires=stove.get("fires", 0) + 1)
        note = "Огонь разгорелся"
    elif ((state == "cold" and code in FUEL and (code == "fuel" or settings.enable_wood226))
          or (state, code) == ("damaged", "mend_stove")):
        material, required, label = FUEL[code] if state == "cold" else ("dry_branch", 1, "Сухой сук")
        if stock.get(material, 0) < required:
            raise ValueError(f"В общем ларе нужно: {label} · {required}")
        stock[material] -= required
        if state == "cold":
            stove["loaded"] = True
            note = "Растопка уложена"
        else:
            stove["fires"] = 0
            note = "Заменена треснувшая заслонка"
    else:
        raise ValueError("Состояние печи изменилось")
    flags["stove044"] = stove
    return note


def warmth(flags, raw, now):
    # Credit only time actually spent at home during existing fire intervals.
    # Merging intersections prevents duplicate credit after reconnect/re-light.
    stove = flags.get("stove044", {})
    ends = set(stove.get("heat226", [])) if settings.enable_stove222 else set()
    ends.add(stove.get("until", 0))
    anchor = raw.get("rest", now)
    elapsed = 0
    cursor = anchor
    for end in sorted(ends):
        start = max(cursor, end - BURN)
        elapsed += max(0, min(now, end) - start)
        cursor = max(cursor, min(now, end))
    extra, raw["warm_fraction"] = divmod(elapsed * BONUS + raw.get("warm_fraction", 0), 100)
    return extra

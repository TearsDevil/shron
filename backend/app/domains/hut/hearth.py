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


def public(flags, now):
    stove = flags.get("stove044", {})
    left = max(0, stove.get("until", 0) - now)
    if left:
        state = "burning" if left > EMBERS else "dying"
    elif stove.get("fires", 0) >= LIMIT:
        state = "damaged"
    else:
        state = "prepared" if stove.get("loaded") else "cold"
    return dict(state=state, seconds=left, bonus=BONUS, cost=COST,
                refresh=left - EMBERS if left > EMBERS else left)


def change(flags, stock, code, now):
    state = public(flags, now)["state"]
    stove = dict(flags.get("stove044", {}))
    if (state, code) == ("prepared", "ignite"):
        stove.update(loaded=False, until=now + BURN, fires=stove.get("fires", 0) + 1)
        note = "Огонь разгорелся"
    elif (state, code) in {("cold", "fuel"), ("damaged", "mend_stove")}:
        required = COST if state == "cold" else 1
        if stock.get("dry_branch", 0) < required:
            raise ValueError(f"В общем ларе нужно сухих сучьев · {required}")
        stock["dry_branch"] -= required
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
    # Credit only time actually spent at home during the last fire.
    end = flags.get("stove044", {}).get("until", 0)
    start = max(raw.get("rest", now), end - BURN)
    elapsed = max(0, min(now, end) - start)
    extra, raw["warm_fraction"] = divmod(elapsed * BONUS + raw.get("warm_fraction", 0), 100)
    return extra

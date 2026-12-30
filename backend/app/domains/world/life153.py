"""Transactional adapter for real Five Sparks (versioned, additive save keys).

Callers hold the character row lock, validate the encounter/action revision
and persist the narrative in the same transaction as loot and gear writes.
No background scheduler or wall-clock task can spend a spark.
"""
import math
import time
from secrets import randbelow

from fastapi import HTTPException
from sqlalchemy import select

from app.core.config import settings
from app.models.game import Item

MARK = "lifeEligible153"
REMAINS = "_remains153"
RECEIPT = "lifeOutcome153"
EPITAPHS = (
    "Проверил, крепко ли держится земля. Земля не подвела.",
    "Поход за добычей. Добыча вернулась не вся.",
    "Совет у очага был дельный. Жаль, слушал вполуха.",
    "Место хорошее, тихое. Теперь уже точно.",
    "Не оставил долгов. Кредиторы с этим не согласны.",
)


def enabled():
    return settings.five_sparks153_enabled


def now():
    return int(time.time())


def public(raw):
    if not enabled():
        return {"enabled": False}
    from app.domains.world import sparks153
    data = sparks153.public(raw or {}, now=now())
    last = data.get("lastOutcome")
    if last:
        for record in reversed((raw or {}).get(REMAINS, [])):
            if record["id"] == last.get("id"):
                data["lastOutcome"] = {**last, **record}
                break
    return {"enabled": True, **data}


def spirit(raw):
    return enabled() and ((raw or {}).get("sparks153") or {}).get("sparks") == 0


def ensure_alive(raw):
    if spirit(raw):
        raise HTTPException(409, "Дух не может уйти в поход. Возвращение доступно у очага.")


def start_marker(state):
    if enabled():
        state[MARK] = True


def foe_class(enemy, boss=None):
    if boss is not None and enemy == boss:
        return "boss"
    return "elite" if enemy in {"pilot_marsh_hunter", "boundary_guard", "frost_wanderer", "lost_watchman"} else "normal"


def risk_label(label, encounter):
    if not enabled():
        return label
    return label + (" · поражение смертельно" if encounter == "boss" else " · есть риск смерти")


def eligible_material(code, item):
    return (item.get("category") == "RESOURCE" and item.get("qty", 0) > 0
            and not item.get("unique") and not item.get("storyReward")
            and not code.startswith(("hunt_trophy_", "quest_", "story_", "riddle_")))


def take_journey_loot(bag, percent, *, edge=None):
    from app.domains.hut import orders252
    """Integer loss rounded down, never quietly re-price or touch owned stacks."""
    pool = [(code, item) for code, item in sorted(bag.items()) if eligible_material(code, item)]
    total = sum(row["qty"] for _, row in pool)
    upper = total * 40 // 100
    lower = (total * 20 + 99) // 100
    # At one/two units no allowed integer loss exists: keep the player's loot.
    units = min(upper, max(lower, (total * percent + 50) // 100)) if upper >= lower else 0
    ledger = []
    # Spread the loss across materials instead of always stripping the first stack.
    plan = sorted(((code, row, (row["qty"] * units) // max(total, 1),
                    (row["qty"] * units) % max(total, 1)) for code, row in pool),
                  key=lambda p: (-p[3], p[0]))
    extra = units - sum(row[2] for row in plan)
    for position, (code, item, basic, _) in enumerate(plan):
        count = basic + (position < extra)
        count = orders252.protect_loss(edge,code,item,count)
        if count:
            item["qty"] -= count
            ledger.append(dict(code=code, quantity=count, name=item.get("name", code)))
            if item["qty"] == 0:
                del bag[code]
    return ledger



def held_loot(entries):
    """Story finds are still scheduled rows, not possessions."""
    bag = {}
    for _, code, label in entries:
        found = bag.setdefault(code, {"category": "RESOURCE", "qty": 0, "name": label})
        found["qty"] += 1
    return bag


def lost_entry_ids(entries, outcome):
    lost = {row["code"]: row["quantity"] for row in (outcome or {}).get("loot", [])}
    keys = set()
    for key, code, _ in entries:
        if lost.get(code, 0) > 0:
            lost[code] -= 1
            keys.add(key)
    return keys

async def equipped(db, char):
    return (await db.scalars(select(Item).where(
        Item.owner_char_id == char.id, Item.equipped_slot.is_not(None),
        Item.durability > 0,
    ).order_by(Item.id).with_for_update())).all()


async def defeat(db, char, raw, context, *, key, encounter, place, cause, event_id=None,
                 enemy=None, items=None, bag=None, location155=None, deep_wound=False,
                 roll_override=None, loot_roll_override=None, allow_optional_hunt_ferry=False):
    if not enabled() or not context.get(MARK):
        return None
    from app.domains.world import sparks153

    timestamp = now()
    roll = randbelow(100) if roll_override is None else roll_override
    updated, result = sparks153.resolve_defeat(raw, now=timestamp, outcome_id=key,
                                               encounter=encounter, roll=roll, deep_wound=deep_wound)
    if not result.get("applied"):
        return None
    from app.domains.world import last_ferry210
    ferry = None
    fatal = result["lost_spark"]
    from app.domains.world import buffy245_rewards
    echo = buffy245_rewards.rescue(raw,result=result,key=key,encounter=encounter)
    if echo:
        updated, result = sparks153.resolve_defeat(raw, now=timestamp, outcome_id=key,
            encounter=encounter, roll=roll, deep_wound=deep_wound, preserve_by_buffy=True)
        fatal = False
    # Only the ordinary hunt endpoint opts in. A story boss, authored death,
    # ritual payment, other scripted combat or unapproved death cannot use it.
    if fatal and allow_optional_hunt_ferry and key.startswith("hunt:") and encounter in {"normal", "elite"}:
        ferry = await last_ferry210.attempt(db, char, raw, key=key, now=result["state"]["now"])
        if ferry:
            updated, result = sparks153.resolve_defeat(raw, now=timestamp, outcome_id=key,
                encounter=encounter, roll=roll, deep_wound=deep_wound, preserve_by_ferry=True)
    raw.update(updated)
    if fatal and not ferry:
        last_ferry210.on_unrescued_death(raw)
    timestamp = result["state"]["now"]
    outcome = {"id": key, "severity": result["severity"], "lost_spark": result["lost_spark"],
               "time": timestamp, "place": place, "cause": cause, "eventId": event_id}
    if enemy:
        outcome["enemyId"] = enemy
    if fatal:
        loss_percent = round(100 * sparks153.loot_fraction(randbelow(100) if loot_roll_override is None else loot_roll_override))
        outcome.update(loss_percent=loss_percent, loot=take_journey_loot(bag or {}, loss_percent,edge=context), worn=[])
        for item in (items if items is not None else await equipped(db, char)):
            if item.equipped_slot and item.durability > 0 and item.template_code!="story_buffy_swallow":
                loss = max(1, math.ceil(item.max_durability * sparks153.wear_percent() / 100))
                loss = min(loss, item.durability)
                item.durability -= loss
                outcome["worn"].append({"code": item.template_code, "conditionLost": loss})
    if ferry:
        from app.domains.world.relic209 import CODE
        outcome["lastFerry210"] = {k:v for k,v in ferry.items() if k != "itemId"}
        outcome["worn"].append({"code":CODE,"conditionLost":ferry["wear"]})
        raw[sparks153.KEY]["last"]["message"] = ferry["message"]
    if echo:
        outcome["buffyEcho245"] = {"message":buffy245_rewards.ECHO_TEXT}
        raw[sparks153.KEY]["last"]["message"] = buffy245_rewards.ECHO_TEXT
        char.biography_log = [*(char.biography_log or ()), {"ts":str(timestamp), "text":buffy245_rewards.ECHO_TEXT}]
    if result["lost_spark"]:
        epigraph = EPITAPHS[(char.id.int + timestamp + randbelow(100)) % len(EPITAPHS)]
        outcome["epigraph"] = epigraph
        record = {**outcome, "expiresAt": timestamp + 72 * 3600}
        raw[REMAINS] = [*(
            row for row in raw.get(REMAINS, []) if row["expiresAt"] > timestamp
        ), record]
        from app.domains.world import chronicle158, legacy155
        await legacy155.publish_death(db, char, raw, loc=location155, record=record)
        # Only a final real death (not wound, retreat, duplicate or interrupted app).
        await chronicle158.record(db, "death", [char], f"death:{char.id}:{key}")
        char.biography_log = [*(char.biography_log or ()),
            {"ts": str(timestamp), "text": f"{place} · {cause}. Потеряна искра. «{epigraph}»"}]
    raw[sparks153.KEY]["last"] = {**raw[sparks153.KEY]["last"], **outcome}
    return outcome


def city_loss(char, raw, *, attempt: int, step: int, cause: str):
    """Apply a single trusted, authored lethal city outcome in the caller's
    existing revision-checked transaction under the character row lock.

    No legacy death publication, second roll, loot loss, equipment wear or
    memorial here: these would repeat effects already paid by the scene.
    The caller records the actual decision/chronicle once. For terminal
    losses (third or zero sparks), finish(..., city_loss=(attempt, step))
    must be called in the same transaction, without invoking defeat again.
    """
    if not enabled():
        raise HTTPException(409, "Пять искр недоступны.")
    from app.domains.world import sparks153, last_ferry210

    updated, result = sparks153.resolve_city_loss(raw, now=now(), attempt=attempt, step=step)
    terminal = result["city_terminal"]
    response = {"applied": result["applied"], "reason": result["reason"],
                "lost_spark": result["lost_spark"], "losses": result["city_losses"],
                "terminal": terminal, "continue": result["applied"] and not terminal,
                "sparks": result["state"]["sparks"]}
    if not result["applied"]:
        return response
    raw.update(updated)
    # Existing unused optional ferry preparation is canceled by a real death;
    # already owed services remain owed. A scripted city loss cannot trigger
    # the optional ordinary hunt rescue or Buffy last-spark override.
    last_ferry210.on_unrescued_death(raw)
    saved = raw[sparks153.KEY]
    outcome = {"id": saved["last"]["id"], "severity": "death", "lost_spark": True,
               "time": result["state"]["now"], "place": "Тиховодье", "cause": cause,
               "eventId": None, "cityLosses": result["city_losses"],
               "cityTerminal": terminal, "loot": [], "worn": []}
    saved[sparks153.CITY_LOSS_KEY]["outcome"] = outcome
    saved["last"] = {**saved["last"], **outcome}
    char.hp = 1 if terminal else min(char.max_hp, 55)
    # Do not retain a pre-city sleep plan that could heal the newly dead.
    # Normal road start already cancels bed rest; this also protects
    # transferred old saves. City's own delayed-heal queue belongs to caller.
    if terminal:
        from app.domains.world import survival
        survival.interrupt_bed_sleep(raw)
    return {**response, "outcome": outcome}


def claim_city_terminal(raw, *, attempt: int, step: int):
    """Consume the authoritative city terminal receipt, not a second defeat."""
    from app.domains.world import sparks153

    if not enabled():
        raise HTTPException(409, "Пять искр недоступны.")
    updated, outcome = sparks153.claim_city_terminal(raw, attempt=attempt, step=step)
    if outcome is None:
        raise HTTPException(409, "Возвращение из Тиховодья уже было принято.")
    raw.update(updated)
    return outcome

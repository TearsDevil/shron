"""Private indexed discovery. The character lock, receipt and loot share one transaction."""
from collections import Counter
from functools import lru_cache
import json
import random

from sqlalchemy import text

from app.core.config import settings

KEY = "_remains155"
SEEN = "_remainsSeen155"
USED = "_remainsUsed155"
SEARCH = "expedition.remains.search"
PASS = "expedition.remains.pass"
ACTIONS = {SEARCH, PASS}

MIRE = "mire:story"
RIDGE = "ridge:story"
TTL = 72 * 3600
OWN_DEATH_GAP = 300
MAX_SEEN = 80
PENDING = {"offered", "full"}

INSERT = text("""
INSERT INTO public.shron_remains155
(owner_id, death_key, loc, event_key, happened, expires, alias, gender, cause, epitaph, enemy, loot)
VALUES (:owner, :key, :loc, :event, :happened, :expires, :alias, :gender, :cause, :epitaph, :enemy, cast(:loot AS jsonb))
ON CONFLICT (owner_id, death_key) DO NOTHING
""")
FIND = text("""
SELECT owner_id, death_key, happened, expires, alias, gender, cause, epitaph, enemy
  FROM public.shron_remains155
 WHERE loc = :loc AND event_key = :event AND expires > :now AND owner_id <> :viewer
   AND NOT (cast(owner_id AS text) || ':' || death_key = ANY(cast(:seen AS text[])))
 ORDER BY expires DESC LIMIT 32
""")
LOCK = text("""
SELECT expires, claimed, loot
  FROM public.shron_remains155
 WHERE owner_id = :owner AND death_key = :key AND loc = :loc AND event_key = :event
   AND owner_id <> :viewer
 FOR UPDATE
""")
CLAIM = text("""
UPDATE public.shron_remains155 SET claimed = true, loot = '[]'
 WHERE owner_id = :owner AND death_key = :key
""")
CLEAN = text("""
DELETE FROM public.shron_remains155 WHERE (owner_id, death_key) IN (
  SELECT owner_id, death_key FROM public.shron_remains155 WHERE expires <= :now
  ORDER BY expires LIMIT 32 FOR UPDATE SKIP LOCKED
)
""")


def enabled():
    return settings.five_sparks153_enabled and settings.legacy155_enabled


def gender(char):
    return str(getattr(char.gender, "value", char.gender)).lower()


def public(view, *, timestamp=None):
    if not enabled() or not (p := view.get(KEY)):
        return None
    from app.domains.world.life153 import now

    current = now() if timestamp is None else timestamp
    s = p["status"]
    result = {k: p[k] for k in ("name", "cause", "epitaph", "description")}
    result.update(ageHours=max(0, (min(current, p["expires"]) - p["time"]) // 3600), status=s)
    if s in PENDING and current >= p["expires"]:
        return {**result, "status": "expired", "detail": "Следы исчезли. Можно идти дальше."}
    return {**result, **{k: p[k] for k in ("detail", "loot") if k in p}}


@lru_cache(maxsize=1)
def resource_catalogue():
    from app.domains.world import ridge067, survival

    # Craft metadata is not the complete resource registry: marsh slime and
    # several scripted Ridge drops exist only in their own loot catalogues.
    return {
        **{code: data["name"] for code, data in survival.materials.items()},
        **{row["template_code"]: row["name"] for table in survival.drops.values()
           for row in table if row["category"] == "RESOURCE"},
        **dict(ridge067.LOOT.values()),
    }


def eligible_loot(ledger):
    from app.domains.world import life153

    names = resource_catalogue()
    total = Counter()
    for row in ledger:
        code, quantity = row.get("code"), row.get("quantity")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or code not in names:
            continue
        if life153.eligible_material(code, {"category": "RESOURCE", "qty": quantity, **row}):
            total[code] += quantity
    return [dict(code=code, name=names[code], quantity=count) for code, count in total.items()]


async def publish_death(db, char, raw, *, loc, record):
    """The actual Five Sparks writer is the only source of paid-in items."""
    if not enabled() or not loc or not record["eventId"]:
        return
    happened = record["time"]
    previous = raw.get("_publicDeath155", 0)
    raw["_publicDeath155"] = happened
    if happened - previous < OWN_DEATH_GAP:
        return
    await db.execute(INSERT, dict(owner=char.id, key=record["id"], loc=loc, event=record["eventId"],
                                happened=happened, expires=record["expiresAt"], alias=char.name,
                                gender=gender(char), cause=record["cause"], epitaph=record["epigraph"],
                                enemy=record.get("enemyId"), loot=json.dumps(eligible_loot(record["loot"]))))
    await db.execute(CLEAN, {"now": happened})


def flavour(panel, status, viewer, now):
    from app.domains.world.legacy155_content import narration

    return narration(salt=panel["key"], region=panel["loc"], weather=panel["weather"],
                     period=panel["period"], cause=" ".join(x for x in (panel.get("enemy"), panel["cause"]) if x),
                     age_hours=max(0, (now - panel["time"]) // 3600), viewer_gender=gender(viewer),
                     deceased_gender=panel["gender"], status=status)


async def offer(db, char, raw, view, *, loc, event, now):
    """Only called when an accepted native command reaches an exact event."""
    if not enabled() or not event or view.get(USED):
        return
    from app.domains.world.weather130 import conditions

    seen = raw.get(SEEN, {})
    air = conditions(now)
    rows = (await db.execute(FIND, dict(loc=loc, event=event, now=now, viewer=char.id,
                                      seen=[key for key, expiry in seen.items() if expiry > now]))).mappings().all()
    if not rows:
        return
    # Favor unweathered traces with a wider recent window in rain/night; no
    # real-time/weather gate, no client control over the roll or dead player.
    threshold = 16 if air.weather in {"rain", "storm"} or air.part == "night" else 32
    row = random.SystemRandom().choices(rows, weights=[
        2 if now - r["happened"] < threshold * 3600 else 1 for r in rows
    ])[0]
    owner = str(row["owner_id"])
    panel = dict(owner=owner, key=row["death_key"], loc=loc, event=event, time=row["happened"],
                 expires=row["expires"], name=row["alias"], cause=row["cause"], epitaph=row["epitaph"],
                 gender=row["gender"], enemy=row["enemy"], weather=air.weather, period=air.part, status="offered")
    words = flavour(panel, "offered", char, now)
    panel.update(description=words["description"])
    if words.get("detail"):
        panel["detail"] = words["detail"]
    view.update({KEY: panel, USED: True})
    recent = [(k, exp) for k, exp in seen.items() if exp > now]
    raw[SEEN] = dict([*sorted(recent, key=lambda row: row[1])[-(MAX_SEEN-1):],
                     (owner + ":" + panel["key"], panel["expires"])])


async def act(db, char, view, *, action, now, items):
    from app.domains.combat.service import grant_item_to_character
    from app.domains.world.mire063 import CARRY_LIMIT

    panel = view.get(KEY)
    if not enabled() or not panel or panel.get("status") not in PENDING:
        return
    loot = []
    if action == PASS:
        status = "passed"
    else:
        row = (await db.execute(LOCK, dict(owner=panel["owner"], key=panel["key"], loc=panel["loc"],
                                           event=panel["event"], viewer=char.id))).mappings().one_or_none()
        # The lock may have waited behind another transaction; the original
        # request timestamp cannot extend the 72h expiry window.
        from app.domains.world.life153 import now as server_time
        now = max(now, server_time())
        if not row or row["expires"] <= now:
            status = "expired"
        elif row["claimed"]:
            status = "empty"
        else:
            ledger = row["loot"]
            loot = eligible_loot(json.loads(ledger) if isinstance(ledger, str) else ledger)
            stacks = {i.template_code for i in items if i.quantity > 0 and i.category.value == "RESOURCE"
                      and not i.equipped_slot}
            extra = {item["code"] for item in loot} - stacks
            count = sum(i.quantity > 0 and not i.equipped_slot for i in items)
            if not loot:
                status = "empty"
            elif extra and count + len(extra) > CARRY_LIMIT:
                status, loot = "full", []
            else:
                for item in loot:
                    await grant_item_to_character(db, char.id, char.hut_id, item["code"],
                                                  "RESOURCE", item["quantity"], item["name"])
                await db.execute(CLAIM, dict(owner=panel["owner"], key=panel["key"]))
                status = "claimed"
    words = flavour(panel, status, char, now)
    panel.update(status=status, loot=loot, detail={
        "full": "В рюкзаке нет места. Добыча осталась нетронутой.",
        "expired": "Следы исчезли. Можно идти дальше.",
        "passed": "Ты оставляешь останки в покое.",
        "empty": "Кто-то уже обыскал останки, или при погибшем ничего не осталось.",
        "claimed": "Найденное переложено в рюкзак.",
    }[status] if not words.get("detail") or status in {"full", "expired"} else words["detail"])
    if status not in {"full", "expired"}:
        char.biography_log = [*(char.biography_log or []),
            {"ts": str(now), "text": "Наследие погибших. " + (words.get("chronicle") or panel["detail"])}]

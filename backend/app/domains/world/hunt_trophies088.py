"""Rare personal hunt collection: same transaction as the real victory."""
from dataclasses import dataclass
from secrets import randbelow

from sqlalchemy import select

from app.models.game import Item, ItemCategory, ItemRarity

KEY = "_huntPity088"
SETTLED = "_trophySettled088"
GUARANTEED_AT = 15


@dataclass(frozen=True)
class Trophy:
    code: str
    name: str
    chance: int


TROPHIES = {
    "slope_wolf": Trophy("hunt_trophy_wolf_pelt", "Шкура крутового волка", 14),
    "pilot_leech": Trophy("hunt_trophy_leech_gland", "Железа Пиявочника", 12),
    "bell_raven": Trophy("hunt_trophy_bell_raven_feather", "Перо колокольного ворона", 10),
    "pilot_marsh_hunter": Trophy("hunt_trophy_hunter_bone_hook", "Костяной крюк ловчего", 10),
    "mavka": Trophy("hunt_trophy_mavka_wreath", "Увядший венок Мавки", 9),
    "boundary_guard": Trophy("hunt_trophy_guard_shard", "Осколок межевого сторожа", 8),
    "bog_wraith": Trophy("hunt_trophy_marsh_light", "Болотный огонёк", 7),
    "frost_wanderer": Trophy("hunt_trophy_frost_heart", "Ледяное сердце", 6),
    "lost_watchman": Trophy("hunt_trophy_watch_badge", "Сломанный знак дозора", 8),
}
CODES = frozenset(t.code for t in TROPHIES.values())
assert len(TROPHIES) == len(CODES) == 9


def misses(raw, foe):
    value = (raw.get(KEY) or {}).get(foe, 0)
    return min(GUARANTEED_AT - 1, max(0, value)) if type(value) is int else 0


def progress(raw, foe, owned=0):
    trophy = TROPHIES[foe]
    return dict(code=trophy.code, name=trophy.name, chancePercent=trophy.chance,
                misses=misses(raw, foe), guaranteedAt=GUARANTEED_AT, owned=owned)


def roll_percent():
    return randbelow(100)


def outcome(raw, foe):
    """Advance a single real win, independent of other species and old records."""
    trophy = TROPHIES[foe]
    failures = misses(raw, foe)
    guaranteed = failures + 1 == GUARANTEED_AT
    dropped = guaranteed or roll_percent() < trophy.chance
    raw[KEY] = {**(raw.get(KEY) or {}), foe: 0 if dropped else failures + 1}
    if not dropped:
        return None
    return dict(code=trophy.code, name=trophy.name, quantity=1, kind="trophy",
                rarity="rare", guaranteed=guaranteed)


async def settle(db, char, raw, attempt, status):
    if status != "victory" or attempt.get(SETTLED):
        return None
    foe = attempt["enemy"]
    if foe not in TROPHIES:
        return None
    attempt[SETTLED] = True
    drop = outcome(raw, foe)
    if drop is None:
        return None

    # Collection items are not communal RESOURCE donations. A real quest-category
    # row lives in the owner's bag, where ordinary inventory serialization shows it.
    # Per-character revision lock plus transaction make both pity and grant atomic.
    item = await db.scalar(select(Item).where(
        Item.owner_char_id == char.id, Item.template_code == drop["code"],
        Item.category == ItemCategory.QUEST, Item.quantity > 0,
    ).order_by(Item.id).limit(1).with_for_update())
    if item is not None:
        item.quantity += 1
    else:
        db.add(Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=drop["code"],
                    category=ItemCategory.QUEST, quantity=1, rarity=ItemRarity.FINE,
                    genetics={"custom_name":drop["name"], "huntTrophy":foe, "huntRarity":"rare"}))
    return drop

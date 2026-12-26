"""Personal view of the existing communal DAY stock; no extra wallet or timer."""
from collections import Counter

from fastapi import HTTPException
from sqlalchemy import select

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import equipment160, workshop125
from app.domains.hut.stores import depositable
from app.domains.world import expedition, mire060, ridge067, life153
from app.models.game import Item, ItemCategory, ItemRarity


LEGACY = frozenset({"rusty_nails", "wolf_sinew", "bog_amber", "riddle_iron_cleaver"})


def catalogue(cfg=None):
    cfg = cfg or game_data_manager.current
    offers = {offer.template_code: offer for offer in cfg.monsters_bosses.peddler_day_pool
              if settings.enable_peddler168 or offer.template_code in LEGACY}
    if settings.enable_wood226 and "raw_firewood" in offers:
        # Limited daily trade, payment in useful surplus rather than the very
        # material it is meant to spare. Current day's stored price is intact;
        # new price enters once through initialize_day at the next DAY.
        offers["raw_firewood"] = offers["raw_firewood"].model_copy(
            update={"price_code":"bast", "price_qty":2, "rotation":None, "kind":"basic"})
        # The seller also brings common usable branches, paid with Mire finds.
        # This is not a free grant and is never needed for accessing the Mire.
        offers["dry_branch"] = offers["raw_firewood"].model_copy(
            update={"template_code":"dry_branch","name":"Сухой сук","price_code":"bog_amber",
                    "price_qty":2,"stock":3,"region":"mire","kind":"regional"})
    return offers


def stock_for_day(day, cfg=None):
    return {
        code: offer.model_dump(exclude={"template_code"})
        for code, offer in catalogue(cfg).items()
        if (offer.rotation is None or day % 3 == offer.rotation)
        and (not offer.rare or day % 4 == 0)
    }



KEY = "_peddler168"


def initialize_day(hut, day):
    """Under existing communal lock: expand current day once, without touching
    old stock. Persist counts separately so 0.8.17 cannot trade new SKU."""
    if not settings.enable_peddler168:
        return False
    flags = dict(hut.world_flags or {})
    saved = flags.get(KEY) or {}
    if saved.get("day") == day:
        return False
    new = {code: offer for code, offer in stock_for_day(day).items() if code not in LEGACY}
    counts = {code: offer["stock"] for code, offer in new.items()}
    prices = {code: [offer["price_code"], offer["price_qty"]] for code, offer in new.items()}
    hut.world_flags = {**flags, KEY: {"day": day, "counts": counts, "prices": prices}}
    return True


def merged_stock(hut):
    # Previous executable only reads hut.peddler_stock. Keep all new keys
    # in the separate private object, even when this feature is disabled.
    result = {code: offer for code, offer in (hut.peddler_stock or {}).items() if code in LEGACY}
    saved = (hut.world_flags or {}).get(KEY) or {}
    if not settings.enable_peddler168 or saved.get("day") != hut.day_number:
        return result
    for code, offer in stock_for_day(hut.day_number).items():
        if code not in LEGACY and code in saved.get("counts", {}) and code in saved.get("prices", {}):
            pay, qty = saved["prices"][code]
            result[code] = {**offer, "stock": saved["counts"][code], "price_code": pay, "price_qty": qty}
    return result


def decrement(hut, code, offer):
    if code in LEGACY:
        hut.peddler_stock = {**hut.peddler_stock, code: {**offer, "stock": offer["stock"] - 1}}
    else:
        flags = dict(hut.world_flags or {})
        saved = flags[KEY]
        hut.world_flags = {**flags, KEY: {**saved,
            "counts": {**saved["counts"], code: offer["stock"] - 1}}}

def region_open(raw, region):
    if region == "home":
        return True
    if region == "mire":
        return not expedition.lock(raw, mire060.REGION)
    if region == "ridge":
        return bool(ridge067.branch(raw))
    return False


def personally_visible(raw, offer):
    return region_open(raw, offer.region) and (offer.reward_category != "ARMOR" or settings.enable_equipment160)


def locked(raw, offer, known_recipes=(), held=()):
    if not personally_visible(raw, offer):
        return "Товар недоступен"
    if life153.spirit(raw):
        return "Сначала вернись к жизни у очага"
    if offer.resident and not workshop125.endorsement(raw, offer.resident):
        return f"Нужно доверие: {workshop125.PEOPLE[offer.resident]}"
    if offer.reward_category == "RIDDLE":
        riddle = game_data_manager.current.get_riddle(offer.template_code)
        if not riddle:
            return "Для этой бересты нет чертежа"
        if riddle.unlocks_recipe_code in known_recipes or offer.template_code in held:
            return "Эта береста уже у тебя или рецепт изучен"
    return None


def item_info(cfg, offer):
    code = offer.template_code
    base = {
        "category": offer.reward_category, "slot": None, "stats": {},
        "rarity": "COMMON", "art_code": code, "durability": None,
        "description": None, "purpose": None,
    }
    if offer.reward_category == "ARMOR":
        entry = equipment160.rows(cfg)[code]
        recipe = cfg.recipes_riddles.recipes[entry.base]
        from app.domains.combat import traits169
        base.update(traits169.fields(entry.id))
        base.update(slot=recipe.equipped_slot, stats=dict(entry.stats), rarity=entry.rarity,
                    art_code=entry.base, durability=entry.durability, description=entry.history,
                    purpose="Готовая вещь. Можно надеть или сохранить.")
    elif offer.reward_category == "RESOURCE":
        base.update(purpose="Сырьё для ремесла и ремонта.")
    elif offer.reward_category == "RIDDLE":
        riddle = cfg.get_riddle(code)
        if riddle:
            base.update(description=riddle.folklore_text, purpose=f"Чертёж · верстак {riddle.tier}-го уровня")
    elif offer.reward_category == "CONSUMABLE":
        recipe = cfg.recipes_riddles.recipes[code]
        base.update(stats=dict(recipe.base_stats), purpose={"field_wrap":"Первая помощь в походе.",
                             "antivenom":"Лечение отравления.",
                             "tonic":"Восстановление здоровья и помощь при жаре."}.get(code, "Припасы в дорогу."))
    return base


def public_stock(raw_stock, char, *, cfg=None):
    cfg = cfg or game_data_manager.current
    offers = catalogue(cfg)
    raw = char.narrative or {}
    items = char.items
    pay = Counter()
    for item in items:
        if item.hut_id == char.hut_id and depositable(item):
            pay[item.template_code] += item.quantity
    held = {i.template_code for i in items if i.category == ItemCategory.RIDDLE and i.quantity > 0}
    view = {}
    for code, stored in raw_stock.items():
        offer = offers.get(code)
        if not offer or not personally_visible(raw, offer):
            continue
        # The stored quantity is the transactional source of truth. Never
        # replenish a surviving or exhausted offer before the next DAY.
        view[code] = {**offer.model_dump(exclude={"template_code", "rotation", "resident"}),
                      **{k: stored[k] for k in ("name", "stock", "price_code", "price_qty")},
                      "quantity": 1, "owned": pay[stored["price_code"]],
                      "locked_reason": locked(raw, offer, char.unlocked_recipes or [], held),
                      "item": item_info(cfg, offer)}
    return view


async def grant(db, char, offer, name):
    cfg = game_data_manager.current
    code = offer.template_code
    if offer.reward_category == "ARMOR":
        entry = equipment160.rows(cfg)[code]
        if entry.unique or entry.drop:
            raise HTTPException(409, "Товар недоступен")
        recipe = cfg.recipes_riddles.recipes[entry.base]
        genetics = equipment160._genetics(entry, recipe)
        genetics[equipment160.META] = {**genetics[equipment160.META], "source": "Обмен у коробейника"}
        db.add(Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=entry.base,
                    category=ItemCategory(recipe.category), quantity=1,
                    rarity=ItemRarity(equipment160.STORAGE[entry.rarity]), quality_score=60,
                    durability=entry.durability, max_durability=entry.durability, genetics=genetics))
        return
    category = ItemCategory(offer.reward_category)
    if category == ItemCategory.CONSUMABLE:
        recipe = cfg.recipes_riddles.recipes[code]
        db.add(Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=code,
                    category=category, quantity=1, rarity=ItemRarity.COMMON,
                    durability=1, max_durability=1, quality_score=40,
                    genetics={"custom_name": recipe.name, "stats": dict(recipe.base_stats)}))
        return
    # Do not merge an ordinary purchase into a bound/personalized stack.
    existing = (await db.scalars(select(Item).where(
        Item.owner_char_id == char.id, Item.hut_id == char.hut_id,
        Item.template_code == code, Item.category == category, Item.quantity > 0
    ).order_by(Item.id).with_for_update())).all()
    for item in existing:
        plain = depositable(item) if category == ItemCategory.RESOURCE else (
            not item.equipped_slot and set(item.genetics or {}) <= {"custom_name"} and
            (item.genetics or {}).get("custom_name", name) in {code,name})
        if plain:
            item.quantity += 1
            return
    db.add(Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=code,
                category=category, quantity=1, rarity=ItemRarity.COMMON,
                durability=100, max_durability=100, quality_score=50,
                genetics={"custom_name": name}))

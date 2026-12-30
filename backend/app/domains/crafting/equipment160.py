"""Fixed equipment variants on canonical item rows (no DB enum/schema change)."""
from __future__ import annotations

import math
from secrets import randbelow

from fastapi import HTTPException

from app.models.game import Item, ItemCategory, ItemRarity
from app.core.config import settings
from . import mastery

KEY = "equipment160"
META = "equipment160Meta"
CLAIMS = "_equipment160Claims"
OLD_DISPLAY = {"TRASH": "TRASH", "COMMON": "COMMON", "FINE": "RARE", "ENCHANTED": "EPIC", "MYTHIC": "MYTHIC"}
STORAGE = {"COMMON": "COMMON", "UNCOMMON": "FINE", "RARE": "FINE", "EPIC": "ENCHANTED",
           "LEGENDARY": "ENCHANTED", "MYTHIC": "MYTHIC", "RELIC": "MYTHIC"}
RANK = {r: i for i, r in enumerate(("TRASH", "COMMON", "UNCOMMON", "RARE", "EPIC", "LEGENDARY", "MYTHIC", "RELIC"))}
SCRAP = {"WOOD": "wood_chips", "METAL": "scrap_metal", "BONE": "bone_splinters",
         "FIBER": "rags", "LEATHER": "rags", "CLOTH": "rags", "ORGANIC": "rags"}


def rows(cfg):
    return {entry.id: entry for entry in cfg.equipment160.items}


def canonical(code):
    # For DTO clients that know only the variant ID. Persisted equipment always
    # stores the genuine base code so previous clients can equip/repair it.
    from app.domains.world import relic284
    if isinstance(code,str) and code in relic284.DATA:return relic284.DATA[code][0]
    if code=="209_last_bank_oar":return "ember_brand"
    from app.domains.world import relic252
    if isinstance(code,str) and code in relic252.DATA:return relic252.DATA[code]["base"]
    if not isinstance(code, str) or not code.startswith("160_"):
        return code
    from app.core.game_data import game_data_manager
    row = rows(game_data_manager.current).get(code)
    return row.base if row else code


def metadata(item):
    genetics = getattr(item, "genetics", None) or {}
    name = genetics.get(KEY)
    meta = genetics.get(META)
    from app.domains.world import relic252
    if isinstance(name,str) and name in relic252.DATA:
        if relic252.state(item) is None or not isinstance(meta,dict):return None
        return {**meta,"protected":True,"id":name,"art_code":item.template_code,"properties":relic252.exact_stats(item),"relic252":relic252.card(item)}
    from app.domains.world import relic284
    if isinstance(name,str) and name in relic284.DATA:
        if not isinstance(meta,dict) or not relic284.authentic(item):return None
        return {**meta,"protected":True,"id":name,"art_code":item.template_code,"properties":dict(genetics["stats"])}
    if name=="209_last_bank_oar":
        from app.domains.world.relic209 import authentic
        if not authentic(item):return None
    elif not isinstance(name, str) or not name.startswith("160_") or not isinstance(meta, dict):
        return None
    if meta.get("rarity") not in STORAGE:
        return None
    from app.domains.combat import traits169
    prop = traits169.fields(name)
    if prop:
        try:
            if canonical(name)!=item.template_code:
                prop={}
        except RuntimeError:
            prop={}  # read-only metadata before catalogue startup
    return {**meta, "id": name, "art_code": item.template_code, **prop,
            "properties": dict(genetics.get("stats") or {})}


def display(item):
    from . import cudgel266
    if cudgel266.enabled() and cudgel266.named(item):
        return "LEGENDARY"
    meta = metadata(item)
    if meta:
        return meta["rarity"]
    rarity = getattr(item, "rarity", None)
    return OLD_DISPLAY.get(getattr(rarity, "value", rarity), "COMMON")


def is_protected(item):
    genetics = getattr(item, "genetics", None) or {}
    meta = genetics.get(META)
    from app.domains.world import relic252
    if isinstance(genetics.get(KEY),str) and genetics.get(KEY) in relic252.DATA:return True
    if genetics.get(KEY)=="209_last_bank_oar":return True  # no dismantling; custody rules remain independent
    return bool(genetics.get(KEY) and (not isinstance(meta, dict) or meta.get("protected")))


def is_variant(item):
    return bool((getattr(item, "genetics", None) or {}).get(KEY))


def _ledger(raw):
    saved = raw.get(CLAIMS)
    return dict(saved) if isinstance(saved, dict) else {}


def _hold_claim(raw, entry):
    saved = _ledger(raw)
    if saved.get(entry.id):
        return False
    saved[entry.id] = True
    raw[CLAIMS] = saved
    return True


def _already_claimed(char, entry):
    return bool(_ledger(char.narrative or {}).get(entry.id)) or any(
        item.quantity > 0 and (item.genetics or {}).get(KEY) == entry.id
        for item in (getattr(char, "items", None) or []))


def trophy_wins(foe):
    from app.domains.world import hunt_trophies088
    p = hunt_trophies088.TROPHIES[foe].chance / 100
    return (1 - (1 - p) ** hunt_trophies088.GUARANTEED_AT) / p


def trophy_foes(entry):
    from app.domains.world import hunt_trophies088 as t
    if entry.drop:
        return {entry.drop: 1}
    by_code = {trophy.code: foe for foe, trophy in t.TROPHIES.items()}
    return {by_code[code]: n for code, n in entry.craft.cost.items() if code in by_code}


def material_source(cfg, code, available):
    from app.domains.world import hunt087
    from . import workshop125
    from app.domains.hut.night230 import MATERIALS
    if code in MATERIALS: return "Редкая находка дозора или самостоятельная выделка у верстака."
    if code in workshop125.TROPHIES:
        foe, _ = workshop125.TROPHIES[code]
        if not available[hunt087.REGIONS[foe]]:
            return "После завершения соответствующей главы"
        return f"Редкий трофей на охоте: {hunt087.label(foe)} (гарантия на 15-й победе)."
    if code in {"rags", "wood_chips", "scrap_metal", "bone_splinters"}:
        return "При разборе вещей на утиль и в вылазках."
    if code == "bog_oak":
        return "Победа над Болотником или древесина в вылазках." if available.get("mire") else "При поиске древесины в доступных вылазках."
    if code == "wolf_sinew":
        return "Трофеи зверей; после открытия охоты — Крутовой волк." if available.get("ridge") else "Трофеи зверей в доступных вылазках."
    if code in {"bast", "dry_branch", "hazel_rod", "raw_firewood"}:
        return "В доступных лесных вылазках, на следах и при сборе древесины."
    if code in {"rawhide_strap", "forged_spike", "iron_strip", "bone_hook"}:
        return "В доступных тайниках и у старых колодцев."
    if code in {"ash_dust", "rusty_nails"}:
        return "В старых кострищах и заброшенных постройках на доступных тропах."
    if code == "marsh_bone":
        return "На межевых камнях и в доступных находках."
    return "На доступных тропах."


def _source(entry):
    if entry.drop:
        from app.domains.world import hunt087
        return f"Первая полученная после обновления редкая добыча на охоте: {hunt087.label(entry.drop)}."
    return "Изготовление в мастерской"


def _repair_cost(entry, base):
    result = dict(base.repair_cost)
    if entry.rarity == "RARE":
        first = next(iter(result))
        result[first] += 1
    elif entry.rarity in {"EPIC", "LEGENDARY", "MYTHIC", "RELIC"}:
        result = {k: 2 * n for k, n in result.items()}
    return result


def repair_cost(item, base):
    meta = metadata(item)
    costs = meta.get("repair_cost") if meta else None
    if isinstance(costs, dict) and set(costs) == set(base.repair_cost) and all(
            type(n) is int and base.repair_cost[k] <= n <= 2 * base.repair_cost[k] for k, n in costs.items()):
        return dict(costs)
    return dict(base.repair_cost)


def _metadata(entry, base):
    return {"rarity": entry.rarity, "history": entry.history, "source": _source(entry),
            "unique": entry.unique, "protected": bool(entry.unique or entry.drop),
            "repair_cost": _repair_cost(entry, base)}


def _quality(char, row):
    rank = mastery.level(mastery.experience(char, row.craft.profession))
    hammer = mastery.tool(char)
    tool = min(10, max(0, round(mastery.stats(hammer).get("craft", 0)))) if hammer else 0
    if hammer and hammer.durability * 3 < hammer.max_durability:
        tool //= 2
    from app.domains.world import curse202, attributes203
    base = 54 + rank * 2 + tool - curse202.craft_penalty(char) + attributes203.craft_bonus(char)
    return rank, tool, min(90, base - 3), min(90, base + 3)


def _cost(entry, upgrade=None):
    if not entry.craft:
        return {}
    result = dict(entry.craft.cost)
    if upgrade is not None:
        # A real existing blank replaces one ordinary component; never refund
        # or discount the trophy. All recipes still consume >=3 units.
        from app.domains.hut.night230 import MATERIALS
        ordinary = next(code for code in result if not code.startswith("hunt_trophy_") and code not in MATERIALS)
        result[ordinary] -= 1
        if not result[ordinary]:
            del result[ordinary]
    return result


def _reforge250a(entry):
    from app.domains.combat.gear_062 import FIXED_STATS_250A
    return FIXED_STATS_250A.get(entry.id) == entry.base


def _upgradable(item, entry):
    from . import cudgel266
    if cudgel266.named(item):
        return False
    genetics = item.genetics or {}
    old_stats = genetics.get("stats") or {}
    common = (item.template_code == entry.base and item.quantity == 1 and not item.equipped_slot
              and not is_variant(item) and not genetics.get("unique") and not genetics.get("storyReward")
              and item.category in {ItemCategory.ARMOR, ItemCategory.WEAPON}
              and item.durability > 0 and entry.craft is not None and RANK[entry.rarity] >= RANK[display(item)]
              and isinstance(old_stats, dict) and all(type(v) in (int, float) and math.isfinite(v)
                                                       for v in old_stats.values()))
    if not common:
        return False
    if _reforge250a(entry):
        # These six authored recipes deliberately trade a property for another
        # (e.g. low-armour silent boots); a strict dominance test would make
        # an ordinary crafted blank ineligible. Require explicit confirmation
        # with the actual comparison, preserve its UUID/perks/quality and
        # exclude protected items. No old upgrade contract changes.
        from app.domains.world import fate200
        return (not fate200.protected(item) and not genetics.get("questReward") and
                item.category == (ItemCategory.WEAPON if entry.id == "160_gate_knocker" else ItemCategory.ARMOR))
    return entry.durability >= item.max_durability and all(entry.stats.get(key, 0) >= value
                                                           for key, value in old_stats.items())


def _view_allowed(entry, available, held):
    from app.domains.world import hunt087, hunt_trophies088
    # A player with an authentic old trophy can still use it even if the
    # corresponding hunt runtime is temporarily off.
    return all(available[hunt087.REGIONS[foe]] or held[hunt_trophies088.TROPHIES[foe].code] >= n
               for foe, n in trophy_foes(entry).items())


def _recipe_view(char, cfg, entry, level, held, available, upgrade=None):
    from app.domains.world import hunt087
    from . import workshop125
    base = cfg.recipes_riddles.recipes[entry.base]
    if entry.craft:
        rank, tool, low, high = _quality(char, entry)
        need = None if level >= entry.craft.level and rank >= entry.craft.rank else (
            f"Нужен верстак {entry.craft.level}-го уровня" if level < entry.craft.level else
            f"{mastery.rules['names'][entry.craft.profession]} · уровень {entry.craft.rank}")
        if entry.unique and _already_claimed(char, entry):
            need = "Именное изделие уже получено."
        profession = dict(id=entry.craft.profession, name=mastery.rules["names"][entry.craft.profession],
                          rank=rank, required=entry.craft.rank, tool_bonus=tool)
    else:
        profession = None
        low = high = entry.quality
        need = "Уже найдено" if _already_claimed(char, entry) else "Добывается только на охоте"
    if upgrade is not None:
        low, high = max(low, upgrade.quality_score), max(high, upgrade.quality_score)
    mats = lambda cost: [dict(code=code, name=workshop125.name(cfg, code), quantity=n, have=held[code],
                               source=material_source(cfg, code, available)) for code, n in cost.items()]
    cost = mats(_cost(entry, upgrade))
    foes = trophy_foes(entry)
    estimate = sum(trophy_wins(foe) * n for foe, n in foes.items()) if foes else None
    regions = {hunt087.REGIONS[foe] for foe in foes}
    row = dict(id=entry.id, name=entry.name, rarity=entry.rarity, art_code=entry.base,
               category=base.category, slot=base.equipped_slot, stats=dict(entry.stats),
               durability=entry.durability, history=entry.history, source=_source(entry),
               unique=entry.unique, protected=bool(entry.unique or entry.drop),
               region=next(iter(regions)) if len(regions) == 1 else None,
               workbench_level=entry.craft.level if entry.craft else None, profession=profession,
               quality={"min": low, "max": high}, cost=cost, repair_cost=mats(_repair_cost(entry, base)),
               lock=need, ready=bool(entry.craft and not need and all(m["have"] >= m["quantity"] for m in cost)),
               estimated_hunt_wins=round(estimate, 2) if estimate is not None else None,
               estimated_hunt_attempts=round(estimate / (.85 * .9), 2) if estimate is not None else None)
    from app.domains.combat import traits169
    row.update(traits169.fields(entry.id))
    if upgrade is not None:
        row.update(upgrade_item_id=str(upgrade.id), upgrade_item_name=(upgrade.genetics or {}).get("custom_name") or base.name)
        if _reforge250a(entry):
            from app.domains.combat.gear_062 import stats_for
            row.update(reforge250a=True, upgrade_base_stats250a=stats_for(upgrade),
                       upgrade_base_durability250a=upgrade.max_durability)
    return row


def book(char, cfg, level, url):
    from app.domains.world import hunt087, life153
    from . import workshop125
    output = dict(recipes=[], loot=[], upgrades=[], locked_count=0)
    if not settings.enable_equipment160 or char.onboarding_step < 5 or not level:
        return output
    held = workshop125.counted(char.items)
    available = hunt087.availability(char.narrative or {}, url)
    for entry in cfg.equipment160.items:
        if not _view_allowed(entry, available, held):
            output["locked_count"] += 1
            continue
        row = _recipe_view(char, cfg, entry, level, held, available)
        if life153.spirit(char.narrative or {}):
            row.update(lock="Сначала вернись к жизни у очага", ready=False)
        output["recipes" if entry.craft else "loot"].append(row)
        if entry.craft:
            for item in char.items:
                if _upgradable(item, entry):
                    view = _recipe_view(char, cfg, entry, level, held, available, item)
                    if life153.spirit(char.narrative or {}):
                        view.update(lock="Сначала вернись к жизни у очага", ready=False)
                    output["upgrades"].append(view)
    return output


def _genetics(entry, base, *, old=None):
    # Keep prior legitimate material perks and active abilities on the same
    # upgraded item. The fixed stats are never multiplied by rarity.
    return {**(old or {}), "custom_name": entry.name, "stats": dict(entry.stats),
            KEY: entry.id, META: _metadata(entry, base)}


async def make(db, char, cfg, level, recipe_id, upgrade_item_id=None, *, confirm_reforge250a=False):
    from app.domains.world import hunt087, life153
    from . import workshop125
    if not settings.enable_equipment160:
        raise HTTPException(409, "Новые изделия пока недоступны")
    entry = rows(cfg).get(recipe_id)
    if not entry or not entry.craft:
        raise HTTPException(404, "Такого рецепта изготовления нет")
    if life153.spirit(char.narrative or {}):
        raise HTTPException(409, "Сначала вернись к жизни у очага")
    held = workshop125.counted(char.items)
    available = hunt087.availability(char.narrative or {}, db.get_bind().url)
    if not _view_allowed(entry, available, held):
        raise HTTPException(409, "Рецепт пока недоступен")
    rank, _, low, high = _quality(char, entry)
    if level < entry.craft.level or rank < entry.craft.rank:
        raise HTTPException(409, "Не хватает уровня мастерской или ремесла")
    if entry.unique and _already_claimed(char, entry):
        raise HTTPException(409, "Именное изделие уже получено")
    target = next((item for item in char.items if item.id == upgrade_item_id), None) if upgrade_item_id else None
    if upgrade_item_id and not (target and _upgradable(target, entry)):
        raise HTTPException(409, "Вещь нельзя улучшить без потери свойств: выбери подходящую ненадетую основу")
    if target is not None and _reforge250a(entry) and not confirm_reforge250a:
        raise HTTPException(409, "Сверь свойства заготовки с чертежом и подтверди перековку")
    await workshop125.spend(db, char.items, _cost(entry, target))
    base = cfg.recipes_riddles.recipes[entry.base]
    quality = low + randbelow(high - low + 1)
    if entry.unique:
        raw = dict(char.narrative or {})
        if not _hold_claim(raw, entry):
            raise HTTPException(409, "Именное изделие уже получено")
        char.narrative = raw
    if target is None:
        target = Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=entry.base,
                      category=ItemCategory(base.category), quantity=1, quality_score=quality,
                      rarity=ItemRarity(STORAGE[entry.rarity]), durability=entry.durability,
                      max_durability=entry.durability, genetics=_genetics(entry, base))
        from app.domains.combat.fate201_magic import maybe_bind_new_weapon
        from . import cudgel266
        cudgel266.register_craft(char,target)
        maybe_bind_new_weapon(target)
        db.add(target)
    else:
        target.genetics = _genetics(entry, base, old=target.genetics)
        target.genetics = {k: v for k, v in target.genetics.items() if k != "workshop125Patched"}
        target.quality_score = max(quality, target.quality_score)
        target.rarity = ItemRarity(STORAGE[entry.rarity])
        target.durability = target.max_durability = entry.durability
    if hammer := mastery.tool(char):
        from app.domains.world import curse202
        hammer.durability=max(0,hammer.durability-curse202.wear(char,1))
    mastery.train(char, entry.craft.profession, mastery.rules["craft_xp"])
    if entry.unique:
        from app.domains.world import chronicle158
        await chronicle158.record(db, "craft", [char], f"craft:160:{char.id}:{entry.id}")
    from app.domains.world import xp203
    await xp203.craft(db,char,recipe_id,entry.rarity)
    return target


async def settle_hunt(db, char, raw, attempt, drop):
    """Once per hero, in the same lock/transaction as native trophy settlement.

    An old in-flight hunt has no equipment160 marker and receives the old loot.
    """
    if not attempt.get(KEY) or not drop:
        return None
    from app.core.game_data import game_data_manager
    cfg = game_data_manager.current
    entry = next((entry for entry in cfg.equipment160.items if entry.drop == attempt.get("enemy")), None)
    if not entry:
        return None
    if not _hold_claim(raw, entry):
        return None
    base = cfg.recipes_riddles.recipes[entry.base]
    item = Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=entry.base,
                category=ItemCategory(base.category), quantity=1, rarity=ItemRarity(STORAGE[entry.rarity]),
                durability=entry.durability, max_durability=entry.durability,
                quality_score=entry.quality, genetics=_genetics(entry, base))
    # An old hunt that was already running when the flag was enabled keeps its
    # original reward contract. A single newly born unique weapon may be sealed.
    if attempt.get("fate201MagicBirth") is True:
        from app.domains.combat.fate201_magic import maybe_bind_new_weapon
        maybe_bind_new_weapon(item)
    db.add(item)
    from app.domains.combat import traits169
    return dict(code=entry.base, name=entry.name, quantity=1, kind="equipment",
                rarity=entry.rarity.lower(), variant=entry.id, art_code=entry.base, **traits169.fields(entry.id))


def scrap_for(item, cfg):
    if not is_variant(item) or is_protected(item):
        return None
    recipe = cfg.recipes_riddles.recipes.get(item.template_code)
    base = cfg.get_material(recipe.slots.base) if recipe else None
    return SCRAP.get(base.group, "scrap_metal") if base else None


async def grant_story_reward(db,char,raw,items,code,story_title):
    """A recovered real catalogue variant in the caller's locked transaction.

    Never open a locked hunt, reveal hidden recipe IDs, replace equipped gear
    or mint a second unique item. Use native fixed stats and storage rarity.
    """
    if not settings.enable_equipment160:
        return None
    from app.core.game_data import game_data_manager
    from app.domains.world import hunt087
    from . import workshop125
    cfg=game_data_manager.current
    entry=rows(cfg).get(code)
    if entry is None or entry.drop or not entry.craft:
        return None
    if raw.get("road_count",0)<entry.craft.level:
        return None
    if not _view_allowed(entry,hunt087.availability(raw,db.get_bind().url),workshop125.counted(items)):
        return None
    if any(i.quantity>0 and (i.genetics or {}).get(KEY)==entry.id for i in items):
        return None
    if not _hold_claim(raw,entry):
        return None
    base=cfg.recipes_riddles.recipes[entry.base]
    genetics=_genetics(entry,base)
    genetics[META]={**genetics[META],"source":"Находка в истории: "+story_title}
    item=Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=entry.base,
                category=ItemCategory(base.category),quantity=1,rarity=ItemRarity(STORAGE[entry.rarity]),
                durability=entry.durability,max_durability=entry.durability,quality_score=60,genetics=genetics)
    from app.domains.combat.fate201_magic import maybe_bind_new_weapon
    maybe_bind_new_weapon(item)
    db.add(item)
    return entry.name

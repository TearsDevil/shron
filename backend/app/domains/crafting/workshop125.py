"""Fixed workbench batches, intentional component recovery and bounded patching."""

from app.domains.world import grave173
import json
from collections import Counter

from fastapi import HTTPException

from app.core.config import settings
from app.domains.world import hunt_trophies088, buffy245_rewards, injuries261, provisions277
from app.models.game import CharacterStatus, Item, ItemCategory, ItemRarity
from . import mastery, professions132

DATA = json.loads((settings.game_data_dir / "workshop_125.json").read_text(encoding="utf-8"))
# Keep old provision catalogue invariant: every entry makes a consumable.
# Night metallurgy/herbal conversions use the same command and spending path,
# but their output category is a material rather than a one-use supply.
NIGHT230_RECIPES={code:row for code,row in DATA["recipes"].items() if row.get("night230")}
RECIPES = {code:row for code,row in DATA["recipes"].items() if not row.get("night230")}
PRACTICE_RECIPES = professions132.recipes(RECIPES)
# Use existing fixed provision service; these are not equipable recipes or
# random genetic craft patterns. Gate both book and direct make requests.
CITY_PREP268={"rope261","ritual_salt261","smoke261"}
INJURY261_RECIPES={code:dict(name=name,out=code,cost=injuries261.RECIPES[code],injuries261=True)
                   for code,name in injuries261.EXTRA_SUPPLIES.items()}

# No new inventory or recipe engine: the existing provision batch service
# also supports one material conversion at the newly accessible tannery.
FLOOR172_RECIPES = {"floor172_tan_pelt": {"name": "Выделать волчью шкуру", "out": "rawhide_strap", "qty": 2, "cost": {"hunt_trophy_wolf_pelt": 1, "ash_dust": 1}, "floor172": "vat172"}}
# Each batch consumes actual ordinary material and fuel. No quality or
# rarity roll, and no path to turn iron back into raw ore.
FLOOR174_RECIPES = {
    "floor174_smelt_iron": {"name": "Выплавить железную полосу", "out": "iron_strip", "qty": 1,
                            "cost": {"marsh_ore": 2, "dry_branch": 1}, "floor174": "forge174"},
    "floor174_forge_spike": {"name": "Выковать костыль", "out": "forged_spike", "qty": 1,
                             "cost": {"iron_strip": 1, "dry_branch": 1}, "floor174": "forge174"},
}
FLOOR174_ANVIL = frozenset({"smith_hammer", "spiked_club", "iron_pick_axe", "polearm_pike", "iron_cleaver"})
TROPHIES = {t.code: (foe, t.name) for foe, t in hunt_trophies088.TROPHIES.items()}
GEAR = {ItemCategory.ARMOR, ItemCategory.WEAPON, ItemCategory.TOOL}
PEOPLE = {"elder": "Борислав", "savvana": "Саввана", "velta": "Вельта"}
PATCH = {"WOOD": "wood_chips", "BONE": "bone_splinters", "METAL": "scrap_metal",
         "FIBER": "rags", "LEATHER": "rags", "CLOTH": "rags", "ORGANIC": "rags"}


def endorsement(raw, who):
    from app.domains.narrative import residents124
    data = residents124.saved(raw)
    if not data or not residents124.known(raw, who):
        return False
    return residents124.trust(raw, who, data["people"].get(who, {})) >= 2


def learned251(char,entry):
    key=entry.get("story251")
    if not key:return True
    from app.domains.world.content232 import ADVERSE, PREFIX
    record=((char.narrative or {}).get("roadStories164") or {}).get(key,{})
    return bool(set(record.get("endings",()))-ADVERSE[key[len(PREFIX):]])

def unlocked(char, entry, level):
    if entry.get("injuries261") and not (settings.enable_difficulty260 or settings.enable_tikhovodie268 and entry["out"] in CITY_PREP268):return "Этот рецепт пока недоступен"
    if not learned251(char,entry):return "Этот рецепт пока неизвестен"
    if kind:=entry.get("buffy245"):
        if not buffy245_rewards.recipe_available(char.narrative or {},kind):return "Этот рецепт пока неизвестен или уже исполнен"
    job = entry.get("profession132")
    if entry.get("night230") and level < 2:
        return "Нужен верстак 2-го уровня"
    if job:
        from app.domains.world import mire063, ridge067

        raw = char.narrative or {}
        if raw.get("edge") or mire063.away(raw) or ridge067.away(raw) or grave173.any_away(raw):
            return "Сначала вернись к верстаку"
        if professions132.rank(char, job) < professions132.RECIPE_RANK:
            return f"{mastery.rules['names'][job]} · ранг {professions132.RECIPE_RANK}"
    who = entry.get("resident")
    if who and not endorsement(char.narrative or {}, who):
        return f"Нужно доверие: {PEOPLE[who]}"
    if entry["out"] == "tonic" and level < 2:
        return "Нужен верстак 2-го уровня"
    return None


def require_home(char, rooms, version):
    from .service import inventory_version
    from app.domains.world import hunt087
    room = rooms.get("cellar_1")
    if (char.onboarding_step < 5 or char.status != CharacterStatus.IDLE
            or char.expedition_ends_at is not None or hunt087.away(char.narrative or {}) or grave173.any_away(char.narrative or {})
            or not room or not room.is_unlocked):
        raise HTTPException(409, "Сначала вернись к верстаку")
    if inventory_version(char) != version:
        raise HTTPException(409, "Сумка изменилась. Обнови книгу рецептов")
    return int((room.stations or {}).get("workbench", 1))


def patch_material(item, cfg):
    recipe = cfg.recipes_riddles.recipes.get(item.template_code)
    if not recipe or not recipe.repair_cost or item.category not in GEAR:
        return None
    if item.equipped_slot in {"BODY", "BOOTS", "BACK"} or recipe.equipped_slot in {"BODY", "BOOTS", "BACK"}:
        return "rags"
    parts = [cfg.get_material(code) for code in (recipe.slots.working_part, recipe.slots.base) if code]
    return next((PATCH[m.group] for m in parts if m and m.group in PATCH), None)


def patch_plan(char, item, cfg):
    from . import cudgel266
    if cudgel266.enabled() and cudgel266.named(item):
        return None
    code = patch_material(item, cfg)
    if not code or item.quantity != 1 or not 0 < item.durability < item.max_durability:
        return None
    guided = endorsement(char.narrative or {}, "elder")
    target = min(item.max_durability * 3 // 4, item.durability + max(1, item.max_durability * (35 if guided else 20) // 100))
    if target <= item.durability or (item.genetics or {}).get("workshop125Patched"):
        return None
    return dict(code=code, name=cfg.get_material(code).name, quantity=2, target=target, guided=guided)


def recovered_component(item, cfg):
    from . import equipment160, economy167, cudgel266
    if cudgel266.enabled() and cudgel266.exact(item) and len(cudgel266.meta(item)["uses"]) >= 3:
        return None
    if economy167.salvage_policy(item) == "protected" or equipment160.is_variant(item):
        return None  # fixed variants use the bounded scrap-only path
    recipe = cfg.recipes_riddles.recipes.get(item.template_code)
    if item.category not in GEAR or item.equipped_slot or item.quantity != 1 or not recipe:
        return None
    slots = recipe.slots
    actual = (item.genetics or {}).get("materials", [])
    from .mastery import rules
    # Require provenance from a real crafting pattern, not just a world drop's template.
    if not isinstance(actual, list) or not actual:
        return None
    paid = [code for code in (actual[0], slots.binding, slots.working_part) if code]
    if (len(paid) < 2 or actual[0] not in [slots.base, *rules["variants"].get(item.template_code, [])]
            or actual[:len(paid)] != paid):
        return None
    # Never reclaim a catalyst or a rare/trophy ingredient. Choose the most
    # useful common component (working part before base before binding).
    priority = [slots.working_part, actual[0], slots.binding]
    for code in priority:
        mat = cfg.get_material(code) if code else None
        if mat and mat.tier_value < 20 and not mat.is_scrap and not mat.is_catalyst:
            return dict(code=code, name=mat.name, quantity=1)


def counted(items):
    counts = Counter()
    for item in items:
        if item.quantity <= 0 or item.equipped_slot:
            continue
        category = ItemCategory.QUEST if item.template_code in TROPHIES else ItemCategory.RESOURCE
        if item.category == category:
            if category == ItemCategory.QUEST and (item.genetics or {}).get("huntTrophy") != TROPHIES[item.template_code][0]:
                continue
            counts[item.template_code] += item.quantity
    return counts


async def spend(db, items, cost):
    stock = counted(items)
    from app.core.game_data import game_data_manager
    for code, amount in cost.items():
        if stock[code] < amount:
            label = name(game_data_manager.current, code)
            raise HTTPException(409, f"Не хватает материала «{label}» × {amount}")
    for code, amount in cost.items():
        category = ItemCategory.QUEST if code in TROPHIES else ItemCategory.RESOURCE
        for item in sorted(items, key=lambda x: str(x.id)):
            if (item.equipped_slot or item.quantity <= 0 or item.template_code != code or item.category != category
                    or category == ItemCategory.QUEST and (item.genetics or {}).get("huntTrophy") != TROPHIES[code][0]):
                continue
            take = min(amount, item.quantity)
            item.quantity -= take
            amount -= take
            if not item.quantity:
                await db.delete(item)
            if not amount:
                break


def name(cfg, code):
    if code in TROPHIES:
        return TROPHIES[code][1]
    material = cfg.get_material(code)
    return material.name if material else {"marsh_ore":"Болотная руда"}.get(code, code)


def floor172_ingredients(items):
    from app.domains.hut.stores import depositable
    # Hunt trophies carry a canonical provenance marker; protected/custom
    # quest objects, gear and noncanonical material stacks are not payments.
    return [it for it in items if (it.template_code in TROPHIES and it.category == ItemCategory.QUEST
                       and set((it.genetics or {}).keys()) <= {"custom_name", "huntTrophy", "huntRarity"})
                       or (depositable(it) and it.rarity in {ItemRarity.COMMON, ItemRarity.TRASH})]


def book(char, cfg, level, floor172_room=None, floor174_room=None, floor176_room=None):
    if char.onboarding_step < 5 or not level:
        return dict(recipes=[], materials={}, patches={}, salvage={})
    from app.domains.world import hunt087
    held = counted(char.items)
    legacy_uses = {}
    from .mastery import patterns
    from app.domains.world import tikhovodie268_region
    for recipe_code, recipe, slots in patterns(cfg):
        if not tikhovodie268_region.recipe_known(char,recipe_code):
            continue
        for code in set(slots) - {None}:
            legacy_uses.setdefault(code, []).append(recipe.name)
    receipts = []
    hints = {}
    from app.domains.world import floor172
    floor_available = floor172.can_use_station(char, floor172_room, "vat172")
    from app.domains.world import floor174, floor176
    at_herbalist = (char.narrative or {}).get("room",char.room_location)==floor176.ROOM or char.room_location==floor176.ROOM
    forge_available = floor174.can_use_station(char, floor174_room, "forge174")
    for code, row in (RECIPES | PRACTICE_RECIPES | provisions277.recipes(char.narrative or {}) | NIGHT230_RECIPES | (INJURY261_RECIPES if settings.enable_difficulty260 else {k:v for k,v in INJURY261_RECIPES.items() if settings.enable_tikhovodie268 and k in CITY_PREP268}) | (FLOOR172_RECIPES if floor_available else {}) |
                     (FLOOR174_RECIPES if forge_available else {}) | {k:v for k,v in buffy245_rewards.RECIPES.items() if buffy245_rewards.recipe_available(char.narrative or {},v["buffy245"])}).items():
        if not learned251(char,row):continue
        material = cfg.get_material(row["out"]) if row.get("floor172") or row.get("floor174") or row.get("night230") or row.get("buffy245") else None
        if row.get("injuries261") or row.get("field277"):
            from types import SimpleNamespace
            out=SimpleNamespace(name=row["name"],base_stats={})
        else:
            out = material or cfg.recipes_riddles.recipes[row["out"]]
        qty = row.get("qty", 1)
        need = unlocked(char, row, level)
        station176=floor176.PROVISION_RECIPES.get(code)
        if at_herbalist and (not station176 or not floor176.can_use_station(char,floor176_room,station176)):
            need=need or "Подойди к соответствующей лекарской станции"
        if row.get("resident") and need and not any(held[k] for k in row["cost"] if k in TROPHIES):
            continue
        ordinary_only = (at_herbalist or row.get("field277") or row.get("lesson277")
                         or (material and not row.get("night230") and not row.get("buffy245")))
        stock = counted(floor172_ingredients(char.items)) if ordinary_only else held
        mats = [dict(code=k, name=name(cfg, k), quantity=n, have=stock[k]) for k,n in row["cost"].items()]
        receipts.append(dict(id=code, name=row["name"], output=row["out"], outputName=out.name, quantity=qty,
                             materialOutput=bool(material),
                             stats={} if material else out.base_stats, cost=mats, lock=need, resident=PEOPLE.get(row.get("resident")),
                             floor172=row.get("floor172"), floor174=row.get("floor174"), floor176=station176,
                             ready=not need and all(m["have"] >= m["quantity"] for m in mats)))
        if job := row.get("profession132"):
            xp = mastery.experience(char, job)
            receipts[-1]["practice132"] = dict(name=mastery.rules["names"][job],
                xp=min(professions132.PRACTICE_XP, max(0, mastery.thresholds[-1] - xp)))
        for k in row["cost"]:
            hints.setdefault(k, []).append(row["name"])
    for k in held:
        source = DATA["sources"].get(k)
        if k == "marsh_ore":
            source = "Ближняя тропа в Гнилую Топь: успешный поиск среди болотных следов."
        if k in TROPHIES:
            source = f"Редкая добыча на охоте: {hunt087.label(TROPHIES[k][0])}."
        legacy = legacy_uses.get(k, [])
        recs = list(dict.fromkeys(hints.get(k, []) + legacy))
        repair = any(k in r.repair_cost and (tikhovodie268_region.recipe_known(char,c) or any(i.template_code==c for i in char.items)) for c,r in cfg.recipes_riddles.recipes.items()) or k in PATCH.values()
        if source or recs or repair:
            hints[k] = dict(source=source, uses=recs[:3], repair=repair)
    return dict(recipes=receipts, materials={k: v for k,v in hints.items() if isinstance(v,dict)},
                patches={str(it.id): plan for it in char.items if (plan := patch_plan(char,it,cfg))},
                salvage={str(it.id): part for it in char.items if (part := recovered_component(it,cfg))})


async def make(db, char, cfg, level, recipe_id, floor172_room=None, floor174_room=None, floor176_room=None):
    row = RECIPES.get(recipe_id) or PRACTICE_RECIPES.get(recipe_id) or NIGHT230_RECIPES.get(recipe_id) or FLOOR172_RECIPES.get(recipe_id) or FLOOR174_RECIPES.get(recipe_id) or buffy245_rewards.RECIPES.get(recipe_id) or INJURY261_RECIPES.get(recipe_id) or provisions277.recipes(char.narrative or {}).get(recipe_id)
    from app.domains.world import floor174, floor176
    at_herbalist = (char.narrative or {}).get("room",char.room_location)==floor176.ROOM or char.room_location==floor176.ROOM
    if not row:
        raise HTTPException(404, "Такого рецепта нет")
    if why := unlocked(char, row, level):
        raise HTTPException(409, why)
    if at_herbalist:
        station176=floor176.PROVISION_RECIPES.get(recipe_id)
        if not station176 or not floor176.can_use_station(char,floor176_room,station176) or not await floor176.lower_open(db,char):
            raise HTTPException(409,"Подойди к соответствующей лекарской станции Знахарского чулана")
    if station := row.get("floor174"):
        if not floor174.can_use_station(char, floor174_room, station):
            raise HTTPException(409, "Подойди к восстановленному горну в Старой плавильне")
        # Same depositable ordinary stack/provenance policy used by F2.
        await spend(db, floor172_ingredients(char.items), row["cost"])
        material = cfg.get_material(row["out"])
        item = Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=row["out"],
                    category=ItemCategory.RESOURCE, quantity=row["qty"], durability=10, max_durability=10,
                    quality_score=40, rarity=ItemRarity.COMMON, genetics={"custom_name": material.name})
        db.add(item)
        floor174.mark_production(char)
        raw = char.narrative or {}
        char.narrative = {**raw, "revision": raw.get("revision",0)+1}
        from app.domains.world import xp203
        await xp203.craft(db,char,recipe_id)
        return [item]
    if (char.narrative or {}).get("room", char.room_location) == "smeltery_3" or char.room_location == "smeltery_3":
        raise HTTPException(409, "Этот рецепт готовят в обычной мастерской")
    if station := row.get("floor172"):
        from app.domains.world import floor172
        if not floor172.can_use_station(char, floor172_room, station):
            raise HTTPException(409, "Подойди к кожевенному столу в Мясницком погребе")
        # Only authentic hunt trophies and ordinary canonical materials.
        await spend(db, floor172_ingredients(char.items), row["cost"])
        material = cfg.get_material(row["out"])
        item = Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=row["out"],
                    category=ItemCategory.RESOURCE, quantity=row["qty"], durability=10, max_durability=10,
                    quality_score=40, rarity=ItemRarity.COMMON, genetics={"custom_name": material.name})
        db.add(item)
        from app.domains.world import xp203
        await xp203.craft(db,char,recipe_id)
        return [item]
    ordinary_only = at_herbalist or row.get("field277") or row.get("lesson277")
    await spend(db, floor172_ingredients(char.items) if ordinary_only else char.items, row["cost"])
    if kind:=row.get("buffy245"):
        material=cfg.get_material(row["out"])
        item=Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=row["out"],category=ItemCategory.RESOURCE,
                  quantity=1,durability=10,max_durability=10,quality_score=40,rarity=ItemRarity.COMMON,
                  genetics={"custom_name":material.name,"storyReward":True,"protected":True})
        db.add(item);raw=dict(char.narrative or {});buffy245_rewards.mark_crafted(raw,kind);char.narrative=raw
        from app.domains.world import xp203
        await xp203.craft(db,char,recipe_id)
        return [item]
    if row.get("lesson277"):
        from app.domains.world import wisdom266
        wisdom266.mark_char(char,"craft277")
    if row.get("night230"):
        material=cfg.get_material(row["out"])
        item=Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=row["out"],
                  category=ItemCategory.RESOURCE,quantity=1,durability=10,max_durability=10,
                  quality_score=40,rarity=ItemRarity.COMMON,genetics={"custom_name":material.name})
        db.add(item)
        mastery.train(char,row["profession132"],professions132.PRACTICE_XP)
        from app.domains.world import xp203
        await xp203.craft(db,char,recipe_id)
        return [item]
    if row.get("injuries261") or row.get("field277"):
        if row.get("field277"):
            from app.domains.world import wisdom266
            wisdom266.mark_char(char,"craft277")
        item=Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=row["out"],category=ItemCategory.CONSUMABLE,
                  quantity=1,durability=1,max_durability=1,quality_score=40,rarity=ItemRarity.COMMON,
                  genetics={"custom_name":row["name"],"stats":{}})
        db.add(item)
        from app.domains.world import xp203
        await xp203.craft(db,char,recipe_id)
        return [item]
    recipe = cfg.recipes_riddles.recipes[row["out"]]
    result = []
    for _ in range(row.get("qty", 1)):
        # Consumers expect separate one-use items, not a stack. Keep canonical
        # template IDs and baseline stats, without perk or rarity rolls.
        item = Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=row["out"],
                    category=ItemCategory.CONSUMABLE, quantity=1, durability=1, max_durability=1,
                    quality_score=40, rarity=ItemRarity.COMMON,
                    genetics={"custom_name": recipe.name, "stats": dict(recipe.base_stats)})
        db.add(item)
        result.append(item)
    if job := row.get("profession132"):
        mastery.train(char, job, professions132.PRACTICE_XP)
    if at_herbalist:
        floor176.mark_production(char)
        raw=char.narrative or {}
        char.narrative={**raw,"revision":raw.get("revision",0)+1}
    from app.domains.world import xp203
    await xp203.craft(db,char,recipe_id)
    return result

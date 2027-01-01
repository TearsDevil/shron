from __future__ import annotations

from app.domains.world import grave173, memory175, starosta177, shrine178, leshy179, rune193
import random
from . import equipment160, mastery, workshop125, ridge_gear163, economy167
import uuid
from collections import Counter
from typing import Any
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.event_bus import CraftFailed, ItemCrafted, ItemSalvaged, event_bus
from app.core.game_data import GameDataSnapshot, MaterialDefinition, game_data_manager
from app.domains.hut.service import serialize_item
from app.domains.narrative.handlers import get_dominant_trait
from app.models.game import (
    Character,
    CharacterStatus,
    HutRoom,
    Item,
    ItemCategory,
    ItemRarity,
)
ACTIVE_SKILL_LABELS: dict[str, str] = {
    "heavy_slam": "Тяжёлый обвал",
    "nimble_step": "Лёгкий шаг",
    "deep_cast": "Дальний заброс",
    "armor_crack": "Пролом панциря",
    "spine_crunch": "Хруст хребта",
    "cleaving_arc": "Рассекающая дуга",
}
async def _add_resource_stack(
    db: AsyncSession,
    char: Character,
    snapshot: GameDataSnapshot,
    template_code: str,
    quantity: int,
) -> None:
    if quantity <= 0:
        return
    mat_def = snapshot.get_material(template_code)
    display_name = mat_def.name if mat_def else template_code
    from app.domains.hut.stores import depositable
    # An ordinary product never becomes part of a personally bound stack.
    # Match the same ownership, hut and ordinary-stack policy as the merchant.
    candidates = (await db.scalars(
        select(Item).where(Item.owner_char_id == char.id, Item.hut_id == char.hut_id,
                           Item.template_code == template_code, Item.category == ItemCategory.RESOURCE,
                           Item.quantity > 0).order_by(Item.id).with_for_update()
    )).all()
    existing = next((row for row in candidates if depositable(row)), None)
    if existing is not None:
        existing.quantity += quantity
    else:
        db.add(
            Item(
                owner_char_id=char.id,
                hut_id=char.hut_id,
                template_code=template_code,
                category=ItemCategory.RESOURCE,
                quantity=quantity,
                durability=10,
                max_durability=10,
                quality_score=40,
                rarity=ItemRarity.COMMON,
                genetics={"custom_name": display_name},
            )
        )
def inventory_version(char):
    import hashlib
    return hashlib.sha256(str(sorted((str(i.id),i.quantity,i.durability,i.equipped_slot) for i in char.items)).encode()).hexdigest()


class CraftingService:
    @staticmethod
    async def _load_char_with_rooms(
        db: AsyncSession,
        user_id: uuid.UUID,
        *, lock: bool = False, allow_first_evening: bool = False, dressing251: bool = False, workshop_action: bool = False,
    ) -> tuple[Character, dict[str, HutRoom]]:
        query = select(Character).where(Character.user_id == user_id).options(
            selectinload(Character.items)
        ).execution_options(populate_existing=True)
        char = await db.scalar(query.with_for_update() if lock else query)
        if char is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
        if lock:
            from app.domains.world import first_evening224
            if not allow_first_evening:
                first_evening224.preserve_private(char)
            from app.domains.world import fate201
            fate201.ensure_not_away(char)
            if not dressing251:fate201.require_awake251(char)
            from app.domains.world import relic252,state223
            if relic252.enabled() and relic252.ledger(char.narrative or {}).get("claims"):
                await state223.settle_home(db,char,force=True)
            from app.domains.world import hunt087, mire063, ridge067
            raw = char.narrative or {}
            if raw.get("edge") or any(d.away(raw) for d in (mire063, ridge067, hunt087, grave173, memory175, starosta177, shrine178, leshy179, rune193)):
                raise HTTPException(409, "Сначала вернись из вылазки")
        if lock and workshop_action:
            from app.domains.world import storage_room648
            await storage_room648.require_station(db,char,storage_room648.BENCH)
        rooms = (await db.execute(select(HutRoom).where(HutRoom.hut_id == char.hut_id))).scalars().all()
        return char, {r.room_code: r for r in rooms}
    @staticmethod
    async def get_crafting_book(db: AsyncSession, user_id: uuid.UUID) -> dict[str, Any]:
        char, rooms_map = await CraftingService._load_char_with_rooms(db, user_id)
        snapshot = game_data_manager.current
        cellar = rooms_map.get("cellar_1")
        sanctum = rooms_map.get("sanctum_5")
        workbench_level = int((cellar.stations or {}).get("workbench", 1)) if (cellar and cellar.is_unlocked) else 0
        altar_unlocked = bool(sanctum and sanctum.is_unlocked and int((sanctum.stations or {}).get("altar", 0)) >= 1)
        from app.domains.world import tikhovodie268_region
        unlocked_details: list[dict[str, Any]] = []
        for recipe_code in char.unlocked_recipes or []:
            if not tikhovodie268_region.recipe_known(char,recipe_code):
                continue
            recipe = snapshot.recipes_riddles.recipes.get(recipe_code)
            if recipe is None:
                continue
            base_mat = snapshot.get_material(recipe.slots.base)
            bind_mat = snapshot.get_material(recipe.slots.binding) if recipe.slots.binding else None
            work_mat = snapshot.get_material(recipe.slots.working_part) if recipe.slots.working_part else None
            unlocked_details.append(
                {
                    "recipe_code": recipe_code,
                    "name": recipe.name,
                    "category": recipe.category,
                    "equipped_slot": recipe.equipped_slot,
                    "required_workbench_level": recipe.required_workbench_level,
                    "requires_altar": recipe.requires_altar,
                    "base_durability": recipe.base_durability,
                    "base_stats": dict(recipe.base_stats),
                    "slots": {
                        "base": {"code": recipe.slots.base, "name": base_mat.name if base_mat else recipe.slots.base},
                        "binding": (
                            {"code": recipe.slots.binding, "name": bind_mat.name if bind_mat else recipe.slots.binding}
                            if recipe.slots.binding
                            else None
                        ),
                        "working_part": (
                            {
                                "code": recipe.slots.working_part,
                                "name": work_mat.name if work_mat else recipe.slots.working_part,
                            }
                            if recipe.slots.working_part
                            else None
                        ),
                        "catalyst_optional": recipe.slots.catalyst_optional,
                    },
                }
            )
        riddles_list: list[dict[str, Any]] = []
        unlocked_set = set(char.unlocked_recipes or [])
        for item in char.items or []:
            if item.category != ItemCategory.RIDDLE:
                continue
            riddle_def = snapshot.get_riddle(item.template_code)
            if riddle_def is None:
                continue
            riddles_list.append(
                {
                    "item_id": str(item.id),
                    "riddle_code": item.template_code,
                    "recipe_code": riddle_def.unlocks_recipe_code,
                    "title": riddle_def.title,
                    "tier": riddle_def.tier,
                    "folklore_text": riddle_def.folklore_text,
                    "is_solved": riddle_def.unlocks_recipe_code in unlocked_set,
                }
            )
        return {
            "inventory_version": inventory_version(char),
            "workshop125": workshop125.book(char, snapshot, workbench_level, rooms_map.get("butchery_2"), rooms_map.get("smeltery_3"), rooms_map.get("herbalist_4")),
            "equipment160": equipment160.book(char, snapshot, workbench_level, db.get_bind().url),
            **mastery.book(char, snapshot, get_dominant_trait(char.traits) == "SEER", altar_unlocked),
            "workbench_level": workbench_level,
            "catalyst_slot_unlocked": workbench_level >= 2,
            "altar_unlocked": altar_unlocked,
            "crafting_skill": (char.skills or {}).get("crafting", {"level": 1, "exp": 0}),
            "unlocked_recipes": unlocked_details,
            "riddles": riddles_list,
        }
    @staticmethod
    async def craft_first_evening(db: AsyncSession, char: Character) -> dict[str, Any]:
        """Exact native starter recipe within the caller's story transaction.
        Caller has already checked the revision/waypoint. No public API can
        select the private bench or bypass the normal shared-room guard.
        """
        from app.domains.world import first_evening224
        from app.domains.narrative.repository_030 import restore
        state=restore(char)
        if (not first_evening224.active_tutorial(char) or state.active_stage!=5
                or "descended_to_cellar_1" not in state.server_flags
                or "first_weapon_crafted" in state.server_flags
                or first_evening224.craft_id(char.narrative)):
            raise HTTPException(409,"Сначала доберись до своего верстака")
        recipe=game_data_manager.current.recipes_riddles.recipes[first_evening224.RECIPE]
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.category==ItemCategory.RESOURCE,
                             Item.quantity>0).order_by(Item.id).with_for_update())).all()
        materials={}
        for row in rows:
            materials.setdefault(row.template_code,row.id)
        if any(code and code not in materials for code in (recipe.slots.base,recipe.slots.binding,recipe.slots.working_part)):
            raise HTTPException(409,"Нужны сухой сук и лыко. Их можно снова собрать на опушке.")
        return await CraftingService.craft_item(db,char.user_id,materials[recipe.slots.base],
                    materials.get(recipe.slots.binding),materials.get(recipe.slots.working_part),_first_evening=True)

    @staticmethod
    async def craft_item(
        db: AsyncSession,
        user_id: uuid.UUID,
        base_item_id: uuid.UUID,
        binding_item_id: uuid.UUID | None = None,
        working_part_item_id: uuid.UUID | None = None,
        catalyst_item_id: uuid.UUID | None = None,
        version: str | None = None,
        *,
        _first_evening: bool = False,
    ) -> dict[str, Any]:
        char, rooms_map = await CraftingService._load_char_with_rooms(db, user_id, lock=True,allow_first_evening=_first_evening,workshop_action=True)
        if version is not None and (inventory_version(char)!=version or char.onboarding_step<3 or (char.narrative or {}).get("edge")):
            raise HTTPException(409,"Состав сумки изменился или верстак недоступен")
        if char.status not in {CharacterStatus.IDLE, CharacterStatus.CRAFTING}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Персонаж сейчас занят и не может стоять у верстака",
            )
        cellar = rooms_map.get("cellar_1")
        if not _first_evening and (cellar is None or not cellar.is_unlocked):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Сначала откройте кованый люк в Сырую клеть",
            )
        workbench_lvl = 1 if _first_evening else int((cellar.stations or {}).get("workbench", 1))
        sanctum = rooms_map.get("sanctum_5")
        at_altar = not _first_evening and bool(sanctum and sanctum.is_unlocked and int((sanctum.stations or {}).get("altar", 0)) >= 1)
        if catalyst_item_id is not None and workbench_lvl < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Слот Катализатора заперт — улучшите Верстак до Ур. 2",
            )
        slot_ids: dict[str, uuid.UUID | None] = {
            "BASE": base_item_id,
            "BINDING": binding_item_id,
            "WORKING_PART": working_part_item_id,
            "CATALYST": catalyst_item_id,
        }
        items_by_id = {it.id: it for it in (char.items or [])}
        usage_counts = Counter(uid for uid in slot_ids.values() if uid is not None)
        for uid, needed in usage_counts.items():
            inv_item = items_by_id.get(uid)
            if inv_item is None or inv_item.category != ItemCategory.RESOURCE:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="В слоты верстака можно класть только ресурсы из вашей сумки",
                )
            if inv_item.quantity < needed:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Недостаточно выбранного материала в сумке",
                )
        snapshot = game_data_manager.current
        slot_materials: dict[str, MaterialDefinition] = {}
        for slot_name, uid in slot_ids.items():
            if uid is None:
                continue
            inv_item = items_by_id[uid]
            from app.domains.world import tikhovodie268_region
            if inv_item.template_code in tikhovodie268_region.MATERIALS and not tikhovodie268_region.available(char.narrative or {}):
                raise HTTPException(409,"Способ работы с этим материалом пока неизвестен")
            mat_def = snapshot.get_material(inv_item.template_code)
            if mat_def is None or mat_def.is_scrap:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Утиль нельзя пустить в основу сборки",
                )
            if slot_name not in mat_def.allowed_slots:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Материал «{mat_def.name}» не подходит для выбранного гнезда верстака",
                )
            if slot_name == "CATALYST" and not mat_def.is_catalyst:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"«{mat_def.name}» не является катализатором",
                )
            slot_materials[slot_name] = mat_def
        matched = snapshot.find_recipe_by_slots(
            base=items_by_id[base_item_id].template_code,
            binding=items_by_id[binding_item_id].template_code if binding_item_id else None,
            working_part=items_by_id[working_part_item_id].template_code if working_part_item_id else None,
        )
        if not matched:
            selected = [items_by_id[slot_ids[k]].template_code if slot_ids[k] else None
                        for k in ("BASE", "BINDING", "WORKING_PART")]
            matched = next(((k, r) for k, r, parts in mastery.patterns(snapshot) if parts == selected), None)
        at_smeltery = (char.narrative or {}).get("room", char.room_location) == "smeltery_3" or char.room_location == "smeltery_3"
        if at_smeltery:
            from app.domains.world import floor174
            if not floor174.can_use_station(char, rooms_map.get("smeltery_3"), "anvil174"):
                raise HTTPException(409, "Подойди к наковальне в Старой плавильне")
            if not matched or matched[0] not in workshop125.FLOOR174_ANVIL:
                raise HTTPException(409, "Эта кузнечная операция недоступна на наковальне")
            from app.domains.hut.stores import depositable
            if any(not depositable(items_by_id[uid]) for uid in usage_counts):
                raise HTTPException(409, "Особую или экипированную вещь нельзя пустить в заготовку")
        from app.domains.world import floor176
        at_herbalist = (char.narrative or {}).get("room", char.room_location) == floor176.ROOM or char.room_location == floor176.ROOM
        if at_herbalist:
            station = floor176.NATIVE_RECIPES.get(matched[0]) if matched else None
            if (version is None or not station or not floor176.can_use_station(char, rooms_map.get(floor176.ROOM), station)
                    or not await floor176.lower_open(db,char)):
                raise HTTPException(409, "Выбери лечебный рецепт у соответствующей станции Знахарского чулана")
            from app.domains.hut.stores import depositable
            if any(not depositable(items_by_id[uid]) or items_by_id[uid].rarity not in (ItemRarity.COMMON,ItemRarity.TRASH) for uid in usage_counts):
                raise HTTPException(409, "Особые и экипированные вещи не могут служить материалом")
        if _first_evening and (not matched or matched[0]!="knotted_cudgel" or catalyst_item_id is not None):
            raise HTTPException(409,"Для обучения выбери рецепт суковатой дубины")
        recipe_valid = False
        if matched is not None:
            code, recipe = matched
            if not tikhovodie268_region.recipe_known(char,code):
                raise HTTPException(409,"Этот рецепт пока неизвестен")
            job, rank, need, bonus = mastery.mastery(char, code)
            if rank < need and (code not in (char.unlocked_recipes or []) or code in tikhovodie268_region.RECIPES):
                raise HTTPException(409, f"{mastery.rules['names'][job]} · нужен уровень {need}")
            if workbench_lvl >= recipe.required_workbench_level and (not recipe.requires_altar or at_altar):
                recipe_valid = True
        if not recipe_valid:
            if matched:
                raise HTTPException(409, "Сначала улучши верстак")
            fail_cfg = snapshot.balance.crafting.failed_craft
            loss_ratio = max(
                0.10,
                fail_cfg.base_material_loss_ratio - (workbench_lvl - 1) * fail_cfg.workbench_loss_reduction_per_level,
            )
            scrap_gained: Counter[str] = Counter()
            lost_names: list[str] = []
            saved_names: list[str] = []
            for slot_name, uid in slot_ids.items():
                if uid is None:
                    continue
                inv_item = items_by_id[uid]
                mat_def = slot_materials[slot_name]
                if random.random() < loss_ratio:
                    inv_item.quantity -= 1
                    lost_names.append(mat_def.name)
                    scrap_code = fail_cfg.scrap_by_material_group.get(mat_def.group)
                    if scrap_code:
                        scrap_gained[scrap_code] += 1
                else:
                    saved_names.append(mat_def.name)
            for inv_item in list(items_by_id.values()):
                if inv_item.quantity <= 0:
                    await db.delete(inv_item)
            for scrap_code, qty in scrap_gained.items():
                await _add_resource_stack(db, char, snapshot, scrap_code, qty)
            if _first_evening or char.onboarding_step < 5:
                # The legacy/new tutorial owns its station transition. A
                # resident's ordinary crafting never moves the hero; /v030
                # movement owns the actual room, position and revision.
                char.room_location = "cellar_1"
                char.pos_x = 0.34
                char.pos_y = 0.72
            from app.domains.world import wisdom266
            wisdom266.mark_char(char,"quality")
            await db.commit()
            if not lost_names:
                return {"outcome": "FAILED", "message": "Материалы сохранены. Проверь сочетание."}
            await event_bus.publish(
                CraftFailed(
                    hut_id=char.hut_id,
                    char_id=char.id,
                    workbench_level=workbench_lvl,
                    scrap_gained=dict(scrap_gained),
                )
            )
            return {
                "outcome": "FAILED",
                "message": "Заготовка треснула: детали не сошлись в единую снасть.",
                "lost_materials": lost_names,
                "saved_materials": saved_names,
                "scrap_gained": [
                    {
                        "template_code": code,
                        "name": snapshot.get_material(code).name if snapshot.get_material(code) else code,
                        "quantity": qty,
                    }
                    for code, qty in scrap_gained.items()
                ],
            }
        assert matched is not None
        recipe_code, recipe = matched
        for uid in slot_ids.values():
            if uid is None:
                continue
            items_by_id[uid].quantity -= 1
        for inv_item in list(items_by_id.values()):
            if inv_item.quantity <= 0:
                await db.delete(inv_item)
        cat_mat = slot_materials.get("CATALYST")
        b_mat = sum(m.tier_value for m in slot_materials.values())
        s_craft = int((char.skills or {}).get("crafting", {}).get("level", 1))
        qf = snapshot.balance.crafting.quality_formula
        dominant_trait = get_dominant_trait(char.traits)
        r_rng = random.randint(qf.rng_min, qf.rng_max)
        catalyst_bonus = 0
        if cat_mat is not None:
            catalyst_bonus += qf.catalyst_rng_shift
            if dominant_trait == "SEER":
                catalyst_bonus += qf.seer_trait_catalyst_bonus
        from app.domains.world import curse202, attributes203
        from app.domains.hut.maintenance261 import consume_bench
        upkeep = consume_bench(char) if not _first_evening else 0
        quality_score = round(upkeep + b_mat + (s_craft * qf.skill_multiplier) + r_rng + catalyst_bonus + rank - 1 + bonus - curse202.craft_penalty(char) + attributes203.craft_bonus(char))
        rarity_code, tier_cfg = snapshot.resolve_rarity_tier(
            quality_score=quality_score,
            has_catalyst=cat_mat is not None,
            at_altar=at_altar,
        )
        priority_slots = ["BASE", "WORKING_PART", "CATALYST", "BINDING"]
        candidate_perk_codes: list[str] = []
        for s_name in priority_slots:
            m = slot_materials.get(s_name)
            if m and m.gene_perk and m.gene_perk not in candidate_perk_codes:
                candidate_perk_codes.append(m.gene_perk)
        inherited_perks: list[dict[str, Any]] = []
        total_durability_bonus = 0.0
        flat_dmg_bonus = 0.0
        for perk_code in candidate_perk_codes[: tier_cfg.inherited_perks_count]:
            perk_def = snapshot.get_perk(perk_code)
            if perk_def is None:
                continue
            inherited_perks.append(
                {
                    "code": perk_code,
                    "name": perk_def.name,
                    "description": perk_def.description,
                    "modifiers": dict(perk_def.modifiers),
                }
            )
            total_durability_bonus += float(perk_def.modifiers.get("durability_mult", 0.0))
            flat_dmg_bonus += float(perk_def.modifiers.get("dmg_flat", 0.0))
        scaled_stats: dict[str, float] = {}
        for stat_key, base_val in recipe.base_stats.items():
            jitter = random.uniform(0.95, 1.05)
            val = base_val * tier_cfg.stat_multiplier * jitter
            if stat_key in {"dmg_min", "dmg_max"} and flat_dmg_bonus != 0.0:
                val += flat_dmg_bonus
            scaled_stats[stat_key] = round(val, 2) if isinstance(base_val, float) or val < 10 else round(val)
        max_dur = max(
            8,
            round(recipe.base_durability * tier_cfg.durability_multiplier * (1.0 + total_durability_bonus)),
        )
        active_skill_obj: dict[str, Any] | None = None
        if tier_cfg.grants_active_skill and recipe.active_skills_pool:
            chosen_skill_code = random.choice(recipe.active_skills_pool)
            active_skill_obj = {
                "code": chosen_skill_code,
                "name": ACTIVE_SKILL_LABELS.get(chosen_skill_code, chosen_skill_code),
                "cooldown": 3 if rarity_code == "MYTHIC" else 4,
            }
        used_material_codes = [items_by_id[uid].template_code for uid in slot_ids.values() if uid is not None]
        crafted_item = Item(
            owner_char_id=char.id,
            hut_id=char.hut_id,
            template_code=recipe_code,
            category=ItemCategory(recipe.category),
            quantity=1,
            equipped_slot=None,
            durability=max_dur,
            max_durability=max_dur,
            quality_score=quality_score,
            rarity=ItemRarity(rarity_code),
            genetics={
                "custom_name": f"{tier_cfg.label}: {recipe.name}",
                "materials": used_material_codes,
                "stats": scaled_stats,
                "perks": inherited_perks,
                "active_skill": active_skill_obj,
            },
        )
        from . import cudgel266
        cudgel266.register_craft(char, crafted_item, catalyst=cat_mat is not None)
        hammer = mastery.tool(char)
        if hammer:
            hammer.durability = max(0, hammer.durability - curse202.wear(char,1))
        mastery.train(char, job, mastery.rules["craft_xp"])
        # 201 is disabled by default; only the newly born item can receive a seal.
        from app.domains.combat.fate201_magic import maybe_bind_new_weapon
        maybe_bind_new_weapon(crafted_item)
        db.add(crafted_item)
        unlocked_list = list(char.unlocked_recipes or [])
        is_new_discovery = recipe_code not in unlocked_list
        if is_new_discovery:
            unlocked_list.append(recipe_code)
            char.unlocked_recipes = unlocked_list
        if char.onboarding_step == 3 and recipe_code == "knotted_cudgel":
            char.onboarding_step = 4
        if at_smeltery or at_herbalist:
            if at_smeltery:
                floor174.mark_production(char)
            elif recipe_code != "amber_ward_talisman":
                floor176.mark_production(char)
            raw = char.narrative or {}
            char.narrative = {**raw, "revision":raw.get("revision",0)+1}
        else:
            if _first_evening or char.onboarding_step < 5:
                # The legacy/new tutorial owns its station transition. A
                # resident's ordinary crafting never moves the hero; /v030
                # movement owns the actual room, position and revision.
                char.room_location = "cellar_1"
                char.pos_x = 0.34
                char.pos_y = 0.72
        if rarity_code == "MYTHIC":
            from app.domains.world import chronicle158
            await chronicle158.record(db, "craft", [char], f"craft:{char.id}:{recipe_code}")
        from app.domains.world import xp203
        await xp203.craft(db,char,recipe_code,rarity_code)
        from app.domains.world import wisdom266
        wisdom266.mark_char(char,"quality","rarity")
        if _first_evening:
            # The receipt, inventory debit, resulting UUID and both XP systems
            # must commit together with the 030 story revision. The ordinary
            # event handler performs its update in a separate transaction;
            # here reuse its native math without an early commit or duplicate.
            from app.domains.narrative.handlers import apply_skill_exp
            exp=snapshot.balance.crafting.skill_exp
            gain=exp.craft_success_base+(exp.recipe_discovered_bonus if is_new_discovery else 0)
            apply_skill_exp(char,"crafting",gain)
            await db.flush()
        else:
            await db.commit()
            await db.refresh(crafted_item)
            await event_bus.publish(
                ItemCrafted(
                    hut_id=char.hut_id,
                    char_id=char.id,
                    recipe_code=recipe_code,
                    quality_score=quality_score,
                    rarity=rarity_code,
                    is_new_discovery=is_new_discovery,
                )
            )
        return {
            "outcome": "SUCCESS",
            "is_new_discovery": is_new_discovery,
            "quality_breakdown": {
                "b_mat": b_mat,
                "s_craft_bonus": round(s_craft * qf.skill_multiplier, 1),
                "r_rng": r_rng,
                "catalyst_bonus": catalyst_bonus,
                "total_q": quality_score,
            },
            "item": serialize_item(crafted_item),
        }
    @staticmethod
    async def salvage_item(db: AsyncSession, user_id: uuid.UUID, item_id: uuid.UUID, *, version=None, confirm_valuable=False) -> dict[str, Any]:
        char, rooms_map = await CraftingService._load_char_with_rooms(db, user_id, lock=True,workshop_action=True)
        cellar = rooms_map.get("cellar_1")
        if cellar is None or not cellar.is_unlocked:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Для разбора вещей нужен доступ к верстаку в Сырой клети",
            )
        target = next((it for it in (char.items or []) if it.id == item_id), None)
        if target is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Предмет не найден")
        from app.domains.world import curse202
        if target.category == ItemCategory.WEAPON and curse202.no_weapon(char):
            raise HTTPException(409,"Мёртвая кисть не держит оружие")
        if target.category not in {ItemCategory.WEAPON, ItemCategory.ARMOR, ItemCategory.TOOL}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Разобрать на утиль можно только оружие, броню или инструмент",
            )
        if target.equipped_slot is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Сначала снимите вещь с персонажа перед разбором",
            )
        from . import cudgel266
        cudgel266.guard_salvage(char,target)
        policy = economy167.salvage_policy(target)
        if policy == "protected":
            raise HTTPException(409, "Уникальную или однажды найденную вещь нельзя разобрать")
        if policy == "valuable" and (not confirm_valuable or version is None):
            raise HTTPException(409, "Подтверди разбор ценной вещи по свежей книге рецептов")
        if version is not None and inventory_version(char) != version:
            raise HTTPException(409, "Сумка изменилась. Обнови книгу рецептов")
        snapshot = game_data_manager.current
        salvage_cfg = snapshot.balance.crafting.salvage
        fail_cfg = snapshot.balance.crafting.failed_craft
        s_craft = int((char.skills or {}).get("crafting", {}).get("level", 1))
        dominant_trait = get_dominant_trait(char.traits)
        return_ratio = salvage_cfg.min_return_ratio + (s_craft * salvage_cfg.skill_bonus_per_level)
        if dominant_trait == "CAUTIOUS":
            return_ratio += salvage_cfg.cautious_trait_bonus
        return_ratio = min(salvage_cfg.max_return_ratio, return_ratio)
        mat_codes: list[str] = list((target.genetics or {}).get("materials", []))
        if not mat_codes and target.template_code in snapshot.recipes_riddles.recipes:
            rec = snapshot.recipes_riddles.recipes[target.template_code]
            mat_codes = [c for c in (rec.slots.base, rec.slots.binding, rec.slots.working_part) if c]
        if not mat_codes:
            mat_codes = ["dry_branch", "rusty_nails"]
        scrap_gained: Counter[str] = Counter()
        recovered_rare: list[dict[str, Any]] = []
        rare_chance = min(
            salvage_cfg.rare_component_recover_max,
            salvage_cfg.rare_component_recover_base + s_craft * 0.003,
        )
        variant = equipment160.is_variant(target)
        eligible = [] if variant else [c for c in mat_codes if snapshot.get_material(c) and not snapshot.get_material(c).is_catalyst]
        if variant and (scrap := equipment160.scrap_for(target, snapshot)):
            scrap_gained[scrap] += 1
        random.shuffle(eligible)
        for code in eligible[:mastery.salvage_limit(len(mat_codes), return_ratio)]:
            mat_def = snapshot.get_material(code)
            if mat_def is None:
                continue
            if mat_def.tier_value >= 20 and random.random() < rare_chance:
                await _add_resource_stack(db, char, snapshot, code, 1)
                recovered_rare.append({"template_code": code, "name": mat_def.name, "quantity": 1})
                continue
            scrap_code = fail_cfg.scrap_by_material_group.get(mat_def.group, "scrap_metal")
            scrap_gained[scrap_code] += 1
        for scrap_code, qty in scrap_gained.items():
            await _add_resource_stack(db, char, snapshot, scrap_code, qty)
        discovered_recipe: str | None = None
        if (
            not variant and target.template_code in snapshot.recipes_riddles.recipes
            and target.template_code not in (char.unlocked_recipes or [])
        ):
            discover_chance = min(0.45, 0.12 + s_craft * 0.01)
            if random.random() < discover_chance:
                unlocked = list(char.unlocked_recipes or [])
                unlocked.append(target.template_code)
                char.unlocked_recipes = unlocked
                discovered_recipe = target.template_code
        template_code = target.template_code
        rarity_val = target.rarity.value
        item_display_name = (target.genetics or {}).get("custom_name", template_code)
        if target.quantity > 1:
            target.quantity -= 1
        else:
            await db.delete(target)
        from app.domains.world import wisdom266
        wisdom266.mark_char(char,"salvage")
        await db.commit()
        await event_bus.publish(
            ItemSalvaged(
                hut_id=char.hut_id,
                char_id=char.id,
                template_code=template_code,
                rarity=rarity_val,
                scrap_gained=dict(scrap_gained),
                discovered_recipe=discovered_recipe,
            )
        )
        return {
            "salvaged_item_name": item_display_name,
            "scrap_gained": [
                {
                    "template_code": code,
                    "name": snapshot.get_material(code).name if snapshot.get_material(code) else code,
                    "quantity": qty,
                }
                for code, qty in scrap_gained.items()
            ],
            "recovered_rare": recovered_rare,
            "discovered_recipe": (
                {
                    "recipe_code": discovered_recipe,
                    "name": snapshot.recipes_riddles.recipes[discovered_recipe].name,
                }
                if discovered_recipe
                else None
            ),
        }
    @staticmethod
    async def transcribe_riddle(db: AsyncSession, user_id: uuid.UUID, recipe_code: str) -> dict[str, Any]:
        char, _ = await CraftingService._load_char_with_rooms(db, user_id, lock=True,workshop_action=True)
        if recipe_code not in (char.unlocked_recipes or []):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Вы ещё не разгадали этот рецепт, чтобы переписать его на бересту",
            )
        snapshot = game_data_manager.current
        riddle_entry = next(
            (
                (r_code, r_def)
                for r_code, r_def in snapshot.recipes_riddles.riddles.items()
                if r_def.unlocks_recipe_code == recipe_code
            ),
            None,
        )
        if riddle_entry is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Для этого рецепта нет берестяного свитка")
        bast = next(
            (it for it in (char.items or []) if it.template_code == "bast" and it.category == ItemCategory.RESOURCE),
            None,
        )
        if bast is None or bast.quantity < 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Для записи загадки нужен 1 пучок Лыка")
        bast.quantity -= 1
        if bast.quantity <= 0:
            await db.delete(bast)
        riddle_code, riddle_def = riddle_entry
        scroll = Item(
            owner_char_id=char.id,
            hut_id=char.hut_id,
            template_code=riddle_code,
            category=ItemCategory.RIDDLE,
            quantity=1,
            durability=10,
            max_durability=10,
            quality_score=50,
            rarity=ItemRarity.COMMON,
            genetics={"custom_name": riddle_def.title},
        )
        db.add(scroll)
        await db.commit()
        await db.refresh(scroll)
        return {
            "message": f"Загадка «{riddle_def.title}» переписана на свежую бересту.",
            "scroll": serialize_item(scroll),
        }
    @staticmethod
    async def equip_first_evening(db: AsyncSession, char: Character, item_id: uuid.UUID) -> dict[str, Any]:
        from app.domains.world import first_evening224
        from app.domains.narrative.repository_030 import restore
        st=restore(char)
        if (not first_evening224.active_tutorial(char) or st.active_stage!=5
            or "first_weapon_crafted" not in st.server_flags or str(item_id)!=first_evening224.craft_id(char.narrative)):
            raise HTTPException(409,"Сначала изготовь оружие")
        return await CraftingService.toggle_equip_item(db,char.user_id,item_id,True,_first_evening=True)

    @staticmethod
    async def toggle_equip_item(
        db: AsyncSession,
        user_id: uuid.UUID,
        item_id: uuid.UUID,
        equip: bool,
        *,
        _first_evening: bool = False,
    ) -> dict[str, Any]:
        char, _ = await CraftingService._load_char_with_rooms(db, user_id, lock=True,allow_first_evening=_first_evening,dressing251=True)
        target = next((it for it in (char.items or []) if it.id == item_id), None)
        if target is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Предмет не найден")
        if target.template_code == ridge_gear163.CLOAK:
            slot_name = ridge_gear163.set_cloak(char.items, target, equip)
            await db.commit()
            return {"item_id": str(target.id), "equipped_slot": slot_name}
        if target.template_code in ridge_gear163.CARRIED_TOOLS:
            if equip:
                raise HTTPException(409, "Этот путевой инструмент используется из рюкзака")
            ridge_gear163.clear_misplaced_tools(char.items, target)
            await db.commit()
            return {"item_id": str(target.id), "equipped_slot": None}
        if not equip:
            target.equipped_slot = None
            await db.commit()
            return {"item_id": str(target.id), "equipped_slot": None}
        from app.domains.world import curse202
        if target.category == ItemCategory.WEAPON and curse202.no_weapon(char):
            raise HTTPException(409,"Мёртвая кисть не держит оружие")
        if target.category not in {ItemCategory.WEAPON, ItemCategory.ARMOR, ItemCategory.TOOL}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Этот предмет нельзя экипировать")
        from . import cudgel266
        if target.durability <= 0 and not (cudgel266.enabled() and cudgel266.exact(target)):
            raise HTTPException(409, "Сначала почини предмет")
        snapshot = game_data_manager.current
        recipe = snapshot.recipes_riddles.recipes.get(target.template_code)
        slot_name = ("NECK" if target.template_code=="story_buffy_swallow" and target.category==ItemCategory.ARMOR
                     else recipe.equipped_slot if (recipe and recipe.equipped_slot) else "MAIN_HAND")
        from app.domains.world.relic209 import enforce_equip
        enforce_equip(target,char.items or [],slot_name)
        for other in char.items or []:
            if other.id != target.id and other.equipped_slot == slot_name:
                if other.template_code == ridge_gear163.CLOAK:
                    ridge_gear163.normalize_cloak(other)
                    # Migrate the misplaced cloak only when its own slot is free.
                    # If occupied, ordinary replacement puts it in the pack.
                    occupied = any(i.equipped_slot == ridge_gear163.SLOT for i in char.items)
                    if occupied and target.equipped_slot:
                        from app.domains.world.mire063 import CARRY_LIMIT
                        if sum(i.quantity > 0 and not i.equipped_slot for i in char.items) >= CARRY_LIMIT:
                            raise HTTPException(409, "Освободи место в рюкзаке для прежней накидки")
                    other.equipped_slot = None if occupied else ridge_gear163.SLOT
                else:
                    other.equipped_slot = None
        target.equipped_slot = slot_name
        if _first_evening:
            await db.flush()
        else:
            await db.commit()
        return {"item_id": str(target.id), "equipped_slot": slot_name}

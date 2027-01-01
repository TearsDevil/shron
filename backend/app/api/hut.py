from __future__ import annotations

from app.domains.world import grave173, memory175, starosta177, shrine178, leshy179, rune193

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select,text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.game_data import game_data_manager
from app.domains.auth.telegram import get_current_user_id
from app.domains.crafting.service import CraftingService
from app.domains.combat.service import grant_item_to_character
from app.domains.hut.service import HutService, compute_msk_cycle, publish_resident, resident_location
from app.domains.world import mire063
from app.models.game import Character, Hut, HutPhase, HutRoom, Item, ItemCategory
from app.ws.manager import ws_manager

router = APIRouter(prefix="/hut", tags=["hut"])
UserId = Depends(get_current_user_id)
Database = Depends(get_db)


async def load_character(db: AsyncSession, user_id: uuid.UUID, *, lock: bool = False, allow_fate201: bool = False, allow_sleep251: bool = False) -> Character:
    query = select(Character).where(Character.user_id == user_id)
    char = await db.scalar(query.with_for_update().execution_options(populate_existing=True) if lock else query)
    if char is None:
        raise HTTPException(404, "Персонаж не найден")
    from app.domains.world import relic252
    await relic252.load(db,char)
    if lock:
        from app.domains.world import fate201
        if not allow_fate201:fate201.ensure_not_away(char)
        if not allow_sleep251:fate201.require_awake251(char)
    return char


async def snapshot_for(db: AsyncSession, char: Character) -> dict:
    online_ids = await ws_manager.get_online_char_ids(char.hut_id)
    return await HutService.build_snapshot(db, char.user_id, online_ids)


async def sync_hut(db: AsyncSession, user_id: uuid.UUID, result: dict) -> dict:
    char = await load_character(db, user_id)
    snapshot = await snapshot_for(db, char)
    await ws_manager.broadcast_hut(
        char.hut_id, "PLAYER_STATE_CHANGED", {"char_id": str(char.id)}, exclude_char_id=char.id,
    )
    await publish_resident(db, char)
    return {"result": result, "snapshot": snapshot}


class MoveRequest(BaseModel):
    room_location: str = Field(max_length=32)
    pos_x: float = Field(allow_inf_nan=False)
    pos_y: float = Field(allow_inf_nan=False)


class StoveRequest(BaseModel):
    choice: Literal["DARING", "FOLKSY", "CAUTIOUS", "SEER"]


class CommunityRequest(BaseModel):
    target: Literal["DOOR", "BUTCHERY"]


@router.get("/snapshot")
async def get_hut_snapshot(user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    return await snapshot_for(db, await load_character(db, user_id))


class ResolveAppearance211a(BaseModel):
    preset: str = Field(max_length=64)


@router.post("/appearance/resolve")
async def resolve_appearance211a(body: ResolveAppearance211a, user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    from app.domains.combat.appearance_120 import allowed_preset211a, combat_appearance, legacy_reselection211a
    from app.domains.world import life153
    char = await load_character(db, user_id, lock=True)
    if not allowed_preset211a(char, body.preset):
        raise HTTPException(400, "Выберите облик своего пола")
    current = combat_appearance(char).get("preset")
    if current == body.preset:
        # A retry cannot reapply progression or alter any other field.
        return {"result": {"preset": current}, "snapshot": await snapshot_for(db, char)}
    from app.domains.world import curse202, fate201
    if curse202.appearance(char)["changed"] or fate201.away(char.narrative):
        raise HTTPException(409, "Сначала заверши предание или сними проклятие облика")
    state = await fate201.read_state(db,char,lock=True)
    if fate201.active(state.get("run")):
        raise HTTPException(409, "Сначала заверши предание")
    if await db.scalar(text("SELECT EXISTS(SELECT 1 FROM public.shron_item_custody090 WHERE owner_char_id=:c AND state IN ('held','left','lost'))"), {"c":char.id}):
        raise HTTPException(409, "Сначала уладь судьбу изъятых вещей")
    if not legacy_reselection211a(char):
        raise HTTPException(409, "Выбранный облик уже сохранён")
    if not resident_location(char)[1] or life153.spirit(char.narrative):
        raise HTTPException(409, "Выбрать облик можно после возвращения в избу")
    from app.core.config import settings
    from app.domains.world import coop156
    from app.domains.combat import coop_battle157
    if settings.enable_coop156:
        row = await coop156.actor_live(db, char.id)
        if row and row["status"] == "active" and row["expires_at"] > coop156.clock():
            raise HTTPException(409, "Сначала заверши совместное приключение")
    if await coop_battle157.active(db, char.id):
        raise HTTPException(409, "Сначала заверши совместный бой")
    raw = char.appearance if isinstance(char.appearance, dict) else {}
    char.appearance = {**raw, "preset": body.preset}
    # Only the visual identity is repaired. In particular do not set
    # customization_completed, origin, skills, rewards, room or revision.
    await db.commit()
    return await sync_hut(db, user_id, {"preset": body.preset})


@router.post("/onboarding/stoke-stove")
async def stoke_stove(body: StoveRequest, user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    return await sync_hut(db, user_id, await HutService.stoke_stove(db, user_id, body.choice))


@router.post("/onboarding/start-scout")
async def start_scout(user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    return await sync_hut(db, user_id, await HutService.start_scout(db, user_id))


@router.post("/onboarding/claim-scout")
async def claim_scout(user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    return await sync_hut(db, user_id, await HutService.claim_scout(db, user_id))


@router.post("/onboarding/unlock-hatch")
async def unlock_hatch(user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    return await sync_hut(db, user_id, await HutService.unlock_hatch(db, user_id))


@router.post("/onboarding/first-craft")
async def first_craft(user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    char, _ = await CraftingService._load_char_with_rooms(db, user_id, lock=True)
    if char.onboarding_step != 3:
        raise HTTPException(409, "Этот шаг обучения сейчас недоступен")
    cfg = game_data_manager.current
    recipe = cfg.recipes_riddles.recipes[cfg.onboarding.steps.step_4_craft.target_recipe_code]
    materials = {item.template_code: item.id for item in char.items if item.category == ItemCategory.RESOURCE}
    codes = [recipe.slots.base, recipe.slots.binding, recipe.slots.working_part]
    if any(code and code not in materials for code in codes):
        raise HTTPException(400, "Для дубины не хватает материалов")
    result = await CraftingService.craft_item(
        db, user_id, materials[recipe.slots.base], materials.get(recipe.slots.binding),
        materials.get(recipe.slots.working_part),
    )
    return await sync_hut(db, user_id, {**result, "item_name": result["item"]["name"]})


@router.post("/onboarding/contribute")
async def contribute(body: CommunityRequest, user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    return await sync_hut(db, user_id, await HutService.contribute_community(db, user_id, body.target))

class PeddlerRequest(BaseModel):
    template_code: str = Field(max_length=64)
    expected_day: int | None = Field(default=None, ge=0)
    expected_stock: int | None = Field(default=None, ge=1)


@router.post("/peddler/trade")
async def trade(body: PeddlerRequest, user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    current = await load_character(db, user_id)
    hut = await db.scalar(select(Hut).where(Hut.id == current.hut_id).with_for_update())
    char = await load_character(db, user_id, lock=True)
    phase, day, _ = compute_msk_cycle()
    raw = char.narrative or {}
    from app.domains.world import hunt087, ridge067
    if raw.get("edge") or any(d.away(raw) for d in (mire063, ridge067, hunt087, grave173, memory175, starosta177, shrine178, leshy179, rune193)):
        raise HTTPException(409,"Сначала вернись из вылазки")
    if not hut or char.hut_id != hut.id or phase != HutPhase.DAY or hut.phase != phase or hut.day_number != day or char.onboarding_step < 5 or not resident_location(char)[1]:
        raise HTTPException(409, "Коробейник торгует днём после обучения")
    from app.domains.hut import peddler168
    definition = peddler168.catalogue().get(body.template_code)
    stock = peddler168.merged_stock(hut)
    offer = stock.get(body.template_code)
    if not definition or not peddler168.personally_visible(raw, definition) or not offer or offer["stock"] < 1:
        raise HTTPException(409, "Товар закончился")
    # A quote is tied to the current day and shared offer count. An identical
    # retry after commit cannot buy a second unit, even if payment remains.
    if body.expected_day != day or body.expected_stock != offer["stock"]:
        raise HTTPException(409, "Предложение изменилось. Обнови лавку")
    held = ()
    if definition.reward_category == "RIDDLE":
        held = (await db.scalars(select(Item.template_code).where(
            Item.owner_char_id == char.id, Item.hut_id == hut.id,
            Item.template_code == body.template_code, Item.category == ItemCategory.RIDDLE,
            Item.quantity > 0))).all()
    reason = peddler168.locked(raw, definition, char.unlocked_recipes or [], held)
    if reason:
        raise HTTPException(409, reason)
    from app.domains.hut.stores import depositable
    payments = (await db.scalars(select(Item).where(
        Item.owner_char_id == char.id, Item.hut_id == hut.id,
        Item.template_code == offer["price_code"], Item.category == ItemCategory.RESOURCE,
        Item.quantity > 0).order_by(Item.id).with_for_update())).all()
    usable = [item for item in payments if depositable(item)]
    remaining = offer["price_qty"]
    if sum(item.quantity for item in usable) < remaining:
        raise HTTPException(400, "Не хватает обычного сырья для обмена")
    for payment in usable:
        take = min(remaining, payment.quantity)
        payment.quantity -= take
        remaining -= take
        if payment.quantity == 0:
            await db.delete(payment)
        if not remaining:
            break
    peddler168.decrement(hut, body.template_code, offer)
    await peddler168.grant(db, char, definition, offer["name"])
    await db.commit()
    return await sync_hut(db, user_id, {"message": f"Получено: {offer['name']}"})


MaterialCode = Annotated[str, Field(min_length=1, max_length=64)]
MaterialQuantity = Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]


class CommunityAction(BaseModel):
    revision: int
    code: str = Field(max_length=48)
    materials: list[MaterialCode] | None = Field(default=None, min_length=1, max_length=256)
    quantities: dict[MaterialCode, MaterialQuantity] | None = Field(default=None, min_length=1, max_length=256)


@router.get("/yard335")
async def yard_view(user_id: uuid.UUID=UserId,db: AsyncSession=Database):
    from app.domains.hut import yard335
    char=await load_character(db,user_id)
    house=await db.get(Hut,char.hut_id)
    return await yard335.public(db,house,char)


@router.post("/community")
async def community(body: CommunityAction, user_id: uuid.UUID=UserId, db: AsyncSession=Database):
    from app.domains.hut.service import floors
    hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
    house=await db.scalar(select(Hut).where(Hut.id==hut_id).with_for_update())
    char=await load_character(db,user_id,lock=True)
    if not house or char.hut_id != hut_id:
        raise HTTPException(409,"Состав избы изменился")
    raw = char.narrative or {}
    from app.domains.world import hunt087, ridge067
    if char.onboarding_step<5 or raw.get("edge") or any(d.away(raw) for d in (mire063, ridge067, hunt087, grave173, memory175, starosta177, shrine178, leshy179, rune193)):
        raise HTTPException(409,"Вернитесь в общую избу")
    from app.domains.hut import siege226
    if siege226.enabled():
        from app.domains.hut.service import synchronize_hut_phase,compute_msk_cycle,phase_may_advance
        phase,day,_=compute_msk_cycle()
        if not phase_may_advance(house,phase,day):
            raise HTTPException(409,"Смена дозора обновляется. Попробуй позже.")
        synchronize_hut_phase(house)
    flags=dict(house.world_flags)
    if body.revision!=flags.get("community_rev",0):
        raise HTTPException(409,"Запасы изменились. Проверьте ларь.")
    stock=dict(house.shared_storage)
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone(timedelta(hours=3)))
    key = str(char.id)
    tally = dict(flags.get("gifts", {}))
    from app.domains.world import floor172, floor174, floor176, storage_room648
    if storage_room648.current(char):
        from app.domains.hut.stores import LEGACY_LABELS
        floor172.require(body.code in {"deposit_bulk","take_branch"} or game_data_manager.current.get_material(body.code)
                         or body.code in LEGACY_LABELS,"Поднимись в избу для этого действия.")
        await storage_room648.require_station(db,char,storage_room648.COMMON)
    if floor172.current_room(char)==floor172.ROOM and (
            body.code in {"deposit_bulk","take_branch"} or
            game_data_manager.current.get_material(body.code)):
        floor172.require(floor172.accessible(char,await floor172.load_room(db,char)) and
                         floor172.idle(char) and floor172.at(char,"wp_chest"),
                         "Подойди к общему ларю в погребе.")
    if floor174.current_room(char)==floor174.ROOM:
        from app.domains.hut.stores import LEGACY_LABELS
        floor172.require(body.code in {"deposit_bulk","take_branch"} or game_data_manager.current.get_material(body.code) or
                         body.code in LEGACY_LABELS,"Поднимись в избу для этого действия.")
        floor172.require(floor174.chest_access(char,await floor174.load_room(db,char)) and await floor174.lower_open(db,char),
                         "Подойди к общему ларю в плавильне.")
    if floor176.current_room(char)==floor176.ROOM or char.room_location==floor176.ROOM:
        from app.domains.hut.stores import LEGACY_LABELS
        floor172.require(body.code in {"deposit_bulk","take_branch"} or game_data_manager.current.get_material(body.code)
                         or body.code in LEGACY_LABELS,"Поднимись в избу для этого действия.")
        floor172.require(floor176.chest_access(char,await floor176.load_room(db,char)) and await floor176.lower_open(db,char),
                         "Подойди к общему ларю в Знахарском чулане.")
    if body.code.startswith(("yard_","raid_")):
        from app.domains.hut import yard335
        note=await yard335.apply(db,house,char,flags,body.code)
    elif body.code == "deposit_bulk":
        from app.domains.hut.stores import bulk_deposit_totals, depositable

        if not resident_location(char)[1]:
            raise HTTPException(409, "Вернитесь в общую избу")
        materials = body.materials or []
        expected = body.quantities or {}
        if not materials or len(materials) != len(set(materials)) or set(materials) != set(expected):
            raise HTTPException(422, "Подтвердите количество каждого выбранного материала")
        items = (await db.scalars(
            select(Item)
            .where(Item.owner_char_id == char.id, Item.hut_id == hut_id, Item.template_code.in_(materials),
                   Item.category == ItemCategory.RESOURCE, Item.quantity > 0)
            .order_by(Item.id)
            .with_for_update()
        )).all()
        counts = bulk_deposit_totals(items)
        # Match exactly what the player saw in the confirmation. No partial transfer,
        # no retry with a new revision, and no removal until all stacks validate.
        if counts != expected:
            raise HTTPException(409, "Содержимое рюкзака изменилось. Проверьте количество и подтвердите снова.")
        for item in items:
            if depositable(item):
                await db.delete(item)
        for material, quantity in counts.items():
            stock[material] = stock.get(material, 0) + quantity
        units = sum(counts.values())
        tally[key] = tally.get(key, 0) + units
        flags["gifts"] = tally
        note = f"Вклад в ларь · {units} шт."
    elif body.code == "take_branch":
        from app.domains.hut.stores import allowance
        issue = allowance(flags, stock, char, now)
        if issue["reason"]:
            raise HTTPException(409, issue["reason"])
        stock["dry_branch"] -= 1
        flags["issued053"] = {k: v for k, v in flags.get("issued053", {}).items() if v == issue["day"]}
        flags["issued053"][key] = issue["day"]
        await grant_item_to_character(db, char.id, hut_id, "dry_branch", "RESOURCE", 1, "Сухой сук")
        note = "Выдан сухой сук · 1"
    elif body.code == "rest_bench":
        if flags.get("bench_parts", 0) < 3 or char.stamina >= char.max_stamina:
            raise HTTPException(409, "Нужна готовая лавка и усталость")
        if (char.narrative or {}).get("room", "izba") != "izba":
            raise HTTPException(409, "Лавка стоит в избе")
        today = now.date().isoformat()
        if (char.narrative or {}).get("bench_day") == today:
            raise HTTPException(409, "Сегодня уже отдыхали на лавке")
        char.narrative = {**(char.narrative or {}), "bench_day": today}
        gain = min(15, char.max_stamina - char.stamina)
        char.stamina += gain
        note = f"Передышка · +{gain} сил"
    elif body.code in {"fuel", "fuel_wood", "fuel_chips", "fuel_buffy_coal", "ignite", "mend_stove"}:
        import time
        from app.domains.hut.hearth import change
        if (char.narrative or {}).get("room", "izba") != "izba":
            raise HTTPException(409, "Поднимись в избу")
        try:
            note = change(flags, stock, body.code, int(time.time()))
            if body.code == "ignite":
                char.has_chill = False
        except ValueError as error:
            raise HTTPException(409, str(error)) from error
    elif body.code in {"reinforce","reinforce_watch_pin"}:
        rare=body.code=="reinforce_watch_pin"
        material="watch_black_pin" if rare else "dry_branch"
        missing=house.door_max_hp-house.door_hp
        if rare and (not siege226.enabled() or not await siege226.available_for_role(db,char) or missing<=15):
            raise HTTPException(409,"Шпилька нужна только для существенного ремонта двери в избе")
        if missing<=0 or stock.get(material,0)<1:
            raise HTTPException(409,"Для ремонта нужен материал и повреждённая дверь")
        stock[material]-=1
        gain = min(30 if rare else 15, missing)
        house.door_hp += gain
        repairs = dict(flags.get("repairs053", {}))
        repairs[key] = repairs.get(key, 0) + gain
        flags["repairs053"] = repairs
        note = f"Укреплена дверь · +{gain}"
    elif body.code=="unlock":
        rooms={r.room_code:r for r in (await db.scalars(select(HutRoom).where(HutRoom.hut_id==hut_id).with_for_update())).all()}
        floor=next((f for f in floors if not rooms[f["id"]].is_unlocked),None)
        from app.domains.world import floor172
        # Lower-story floors never use generic payment: disabling a scene
        # must not spend resources on an inaccessible room.
        if floor and floor["floor"]>=3:
            raise HTTPException(409,"Нижние этажи открываются через сюжетные проходы.")
        if floor172.enabled() and floor and floor["id"]==floor172.ROOM:
            raise HTTPException(409,"Мясницкий погреб открывается у старой двери после поручения Борислава.")
        if not floor or any(stock.get(k,0)<v for k,v in floor["cost"].items()):
            raise HTTPException(409,"Недостаточно общих припасов")
        for k,v in floor["cost"].items():
            stock[k]-=v
        room=rooms[floor["id"]]
        room.is_unlocked=True
        from app.domains.world import xp203
        await xp203.award(db,char,"room",floor["id"])
        if floor["floor"]==5:
            room.stations={**room.stations,"altar":1}
        house.season_chapter=max(house.season_chapter,floor["floor"])
        note="Открыт этаж · "+floor["name"]
    else:
        bench = body.code == "build_bench"
        if bench and flags.get("bench_parts", 0) >= 3:
            raise HTTPException(409, "Лавка уже готова")
        material = "dry_branch" if bench else body.code
        from app.domains.hut.stores import depositable
        items = (await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.hut_id==hut_id,
                Item.template_code==material, Item.category==ItemCategory.RESOURCE,Item.quantity>0)
                .order_by(Item.id).with_for_update())).all()
        item = next((row for row in items if depositable(row)), None)
        if not item:
            raise HTTPException(409,"В сумке нет материала, доступного для общего ларя")
        if bench:
            flags["bench_parts"] = flags.get("bench_parts", 0) + 1
        else:
            stock[material] = stock.get(material, 0) + 1
        tally[key] = tally.get(key, 0) + 1
        flags["gifts"] = tally
        item.quantity-=1
        if item.quantity==0:
            await db.delete(item)
        note = ("Общая лавка готова" if flags["bench_parts"] == 3 else "Сук для лавки") if bench else "Вклад в ларь"
    if body.code != "rest_bench":
        line = f"{now:%d.%m %H:%M} · {char.name} · {note}"
        flags["chronicle"] = [line, *flags.get("chronicle", [])[:11]]
    changes = {k: v - house.shared_storage.get(k, 0) for k, v in stock.items()
               if v != house.shared_storage.get(k, 0)}
    if changes:
        entry = {"line": line, "delta": changes}
        flags["ledger053"] = [entry, *flags.get("ledger053", [])[:19]]
    if siege226.enabled():
        siege226.record_materials(flags, house.day_number, char, body.code, changes,
                                  repair=gain if body.code in {"reinforce","reinforce_watch_pin"} else 0)
    house.shared_storage=stock
    house.world_flags={**flags,"community_rev":body.revision+1,"community_note":note}
    await db.commit()
    await ws_manager.broadcast_hut(hut_id,"ACTIVITY",{"id":key,"action":body.code},exclude_char_id=char.id)
    return await sync_hut(db,user_id,{"note":note})

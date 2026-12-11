from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.game_data import game_data_manager
from app.domains.auth.telegram import get_current_user_id
from app.domains.crafting.service import CraftingService
from app.domains.combat.service import grant_item_to_character
from app.domains.hut.service import HutService, compute_msk_cycle, serialize_character_public
from app.models.game import Character, Hut, HutPhase, HutRoom, Item, ItemCategory
from app.ws.manager import ws_manager

router = APIRouter(prefix="/hut", tags=["hut"])
UserId = Depends(get_current_user_id)
Database = Depends(get_db)


async def load_character(db: AsyncSession, user_id: uuid.UUID, *, lock: bool = False) -> Character:
    query = select(Character).where(Character.user_id == user_id)
    char = await db.scalar(query.with_for_update() if lock else query)
    if char is None:
        raise HTTPException(404, "Персонаж не найден")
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


@router.post("/move")
async def move_character(body: MoveRequest, user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    char = await load_character(db, user_id, lock=True)
    if body.room_location != "izba":
        room = await db.scalar(select(HutRoom).where(
            HutRoom.hut_id == char.hut_id, HutRoom.room_code == body.room_location,
        ))
        if room is None or not room.is_unlocked or char.onboarding_step < 3:
            raise HTTPException(403, "Помещение закрыто")
    char.room_location = body.room_location
    bounds = game_data_manager.current.world_rules.rooms[body.room_location].bounds
    char.pos_x = max(bounds.min_x, min(bounds.max_x, body.pos_x))
    char.pos_y = max(bounds.min_y, min(bounds.max_y, body.pos_y))
    await db.commit()
    resident = serialize_character_public(char, await ws_manager.get_online_char_ids(char.hut_id))
    result = {
        "char_id": str(char.id), "room_location": char.room_location,
        "pos_x": char.pos_x, "pos_y": char.pos_y,
    }
    await ws_manager.broadcast_hut(
        char.hut_id, "PLAYER_MOVED", {**result, "resident": resident}, exclude_char_id=char.id,
    )
    return result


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


@router.post("/peddler/trade")
async def trade(body: PeddlerRequest, user_id: uuid.UUID = UserId, db: AsyncSession = Database) -> dict:
    current = await load_character(db, user_id)
    hut = await db.scalar(select(Hut).where(Hut.id == current.hut_id).with_for_update())
    char = await load_character(db, user_id, lock=True)
    phase, day, _ = compute_msk_cycle()
    if phase != HutPhase.DAY or hut.day_number != day or char.onboarding_step < 5:
        raise HTTPException(409, "Коробейник торгует днём после обучения")
    stock = dict(hut.peddler_stock)
    offer = stock.get(body.template_code)
    if not offer or offer["stock"] < 1:
        raise HTTPException(409, "Товар закончился")
    payment = await db.scalar(select(Item).where(
        Item.owner_char_id == char.id,
        Item.template_code == offer["price_code"],
        Item.category == ItemCategory.RESOURCE,
    ))
    if payment is None or payment.quantity < offer["price_qty"]:
        raise HTTPException(400, "Не хватает сырья для обмена")
    payment.quantity -= offer["price_qty"]
    if payment.quantity == 0:
        await db.delete(payment)
    stock[body.template_code] = {**offer, "stock": offer["stock"] - 1}
    hut.peddler_stock = stock
    await grant_item_to_character(
        db, char.id, hut.id, body.template_code,
        "RIDDLE" if body.template_code.startswith("riddle_") else "RESOURCE", 1, offer["name"],
    )
    await db.commit()
    return await sync_hut(db, user_id, {"message": f"Получено: {offer['name']}"})

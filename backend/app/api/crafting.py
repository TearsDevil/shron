from __future__ import annotations
import uuid
from typing import Any
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domains.auth.telegram import get_current_user_id
from app.domains.crafting.service import CraftingService
from app.domains.hut.service import HutService, serialize_character_public
from app.models.game import Character
from app.ws.manager import ws_manager
router = APIRouter(prefix="/crafting", tags=["crafting"])
class CraftRequest(BaseModel):
    base_item_id: uuid.UUID
    binding_item_id: uuid.UUID | None = None
    working_part_item_id: uuid.UUID | None = None
    catalyst_item_id: uuid.UUID | None = None
class SalvageRequest(BaseModel):
    item_id: uuid.UUID
class TranscribeRequest(BaseModel):
    recipe_code: str
class EquipRequest(BaseModel):
    item_id: uuid.UUID
    equip: bool = True
async def _with_hut_sync(
    db: AsyncSession,
    user_id: uuid.UUID,
    payload: dict[str, Any],
) -> dict[str, Any]:
    char = (await db.execute(select(Character).where(Character.user_id == user_id))).scalar_one()
    online_ids = await ws_manager.get_online_char_ids(char.hut_id)
    await ws_manager.broadcast_hut(
        hut_id=char.hut_id,
        event_type="PLAYER_STATE_CHANGED",
        payload=serialize_character_public(char, online_ids),
        exclude_char_id=char.id,
    )
    snapshot = await HutService.build_snapshot(db=db, user_id=user_id, online_ids=online_ids)
    return {"result": payload, "snapshot": snapshot}
@router.get("/book")
async def get_crafting_book(
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await CraftingService.get_crafting_book(db, user_id)
@router.post("/craft")
async def craft_on_workbench(
    body: CraftRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    res = await CraftingService.craft_item(
        db=db,
        user_id=user_id,
        base_item_id=body.base_item_id,
        binding_item_id=body.binding_item_id,
        working_part_item_id=body.working_part_item_id,
        catalyst_item_id=body.catalyst_item_id,
    )
    return await _with_hut_sync(db, user_id, res)
@router.post("/salvage")
async def salvage_item(
    body: SalvageRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    res = await CraftingService.salvage_item(db, user_id, body.item_id)
    return await _with_hut_sync(db, user_id, res)
@router.post("/transcribe")
async def transcribe_riddle_scroll(
    body: TranscribeRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    res = await CraftingService.transcribe_riddle(db, user_id, body.recipe_code)
    return await _with_hut_sync(db, user_id, res)
@router.post("/equip")
async def equip_or_unequip_item(
    body: EquipRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    res = await CraftingService.toggle_equip_item(db, user_id, body.item_id, body.equip)
    return await _with_hut_sync(db, user_id, res)

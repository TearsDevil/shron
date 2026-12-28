"""Authenticated in-hut interactions with Баффи; no client odds or clocks."""
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, snapshot_for, load_character
from app.api.needs_170 import in_shared_scene
from app.domains.world import buffy245, state223
from app.models.game import Character, Hut, Item
from app.ws.manager import ws_manager

router = APIRouter(prefix="/hut/buffy", tags=["Баффи"])


class Action(BaseModel):
    action: Literal["feed", "pet", "play", "observe"]
    revision: int = Field(strict=True, ge=0)


@router.post("/action")
async def action(body: Action, response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    if not buffy245.enabled():
        raise HTTPException(409, "Баффи пока не появилась")
    hut_id = await db.scalar(select(Character.hut_id).where(Character.user_id == user_id))
    if not hut_id:
        raise HTTPException(404, "Персонаж не найден")
    hut = await db.scalar(select(Hut).where(Hut.id == hut_id).with_for_update().execution_options(populate_existing=True))
    char = await load_character(db, user_id, lock=True)
    if not hut or char.hut_id != hut.id:
        raise HTTPException(409, "Состав избы изменился")
    if not buffy245.available(char) or await in_shared_scene(db, char):
        raise HTTPException(409, "Баффи сейчас не у очага")
    await state223.settle_home(db, char, house=hut)
    items = (await db.scalars(select(Item).where(
        Item.hut_id == hut.id, Item.owner_char_id == char.id, Item.quantity > 0,
    ).order_by(Item.id).with_for_update().execution_options(populate_existing=True))).all()
    result = await buffy245.apply(db, hut, char, action=body.action, revision=body.revision, items=items)
    await db.commit()
    await ws_manager.broadcast_hut(hut.id, "PLAYER_STATE_CHANGED", {"char_id": str(char.id)}, exclude_char_id=char.id)
    return {"result": result, "snapshot": await snapshot_for(db, char)}

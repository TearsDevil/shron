"""Explicitly gated test route; ordinary combat and quests stay untouched."""
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.domains.combat import gear_062, sandbox_061 as combat
from app.models.game import Item


def require_sandbox():
    if not settings.enable_combat_061 or settings.app_env.lower() not in {"development", "test"}:
        raise HTTPException(404, "Не найдено")


router = APIRouter(prefix="/v061/combat", tags=["Учебный тактический бой"],
                   dependencies=[Depends(require_sandbox)], include_in_schema=False)


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(ge=0, strict=True)
    action: Literal["start", "attack", "heavy", "guard", "dodge", "tonic", "retreat"]
    enemyProfile: Literal["pressure", "bulwark"] | None = None


@router.get("")
async def snapshot(user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    char = await load_character(db, user_id)
    state = (char.narrative or {}).get(combat.KEY)
    if not state:
        items = (await db.scalars(select(Item).where(Item.owner_char_id == char.id))).all()
        state = combat.initial(gear_062.build_loadout(items))
    return combat.view(state)


@router.post("/command")
async def command(body: Command, user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    # Same row lock as normal actions. Reuse its JSON object, without changing
    # its gameplay revision, stats, quests, grants or active expedition data.
    char = await load_character(db, user_id, lock=True)
    raw = char.narrative or {}
    current = raw.get(combat.KEY) or combat.initial()
    if body.revision < current["revision"]:
        return combat.view(current)
    if body.revision != current["revision"]:
        raise HTTPException(409, "Сверь состояние боя")
    if body.enemyProfile is not None and body.action != "start":
        raise HTTPException(409, "Выбирай манеру боя до старта")
    loadout = None
    if body.action == "start" and combat.reason(current, "start") is None:
        items = (await db.scalars(select(Item).where(Item.owner_char_id == char.id))).all()
        loadout = gear_062.build_loadout(items)
    try:
        nxt = combat.advance(current, body.action, loadout, body.enemyProfile or "pressure")
    except combat.InvalidAction as error:
        raise HTTPException(409, str(error)) from error
    char.narrative = {**raw, combat.KEY: nxt}
    await db.commit()
    return combat.view(nxt)

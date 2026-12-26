"""Authenticated entry points to server-owned cooperative combat."""
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.domains.combat import coop_battle157 as coop

router = APIRouter(prefix="/coop157", tags=["Совместный бой"])


class Invite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    targetId: UUID


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sessionId: UUID
    round: Annotated[int, Field(ge=0, le=500)]
    action: Literal["accept", "decline", "cancel", "attack", "defend", "cover", "distract", "aid", "free", "retreat", "incantation"]


@router.get("")
async def read(response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    if not settings.enable_coop157:
        return coop.DISABLED
    return await coop.read(db, await load_character(db, user_id))


@router.post("/invite")
async def invite(body: Invite, response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    coop.require(settings.enable_coop157, "Совместные бои пока недоступны")
    try:
        return await coop.invite(db, await load_character(db, user_id), body.targetId)
    except IntegrityError:
        await db.rollback()
        coop.require(False, "У одного из героев уже есть приглашение")


@router.post("/command")
async def command(body: Command, response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    coop.require(settings.enable_coop157, "Совместные бои пока недоступны")
    return await coop.command(db, await load_character(db, user_id), body.sessionId, body.round, body.action)

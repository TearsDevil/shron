"""Optional co-op narrative; never accepts prose, RNG, timestamps or rewards from clients."""
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.domains.world import coop156

router = APIRouter(prefix="/coop156", tags=["Совместные истории"])
DISABLED = {"enabled": False, "session": None, "regions": []}
Key = Annotated[str, Field(min_length=1, max_length=80)]


class Invite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    targetId: UUID
    regionId: Key


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sessionId: UUID
    stage: Annotated[int, Field(ge=0, le=100)]
    action: Literal["accept", "decline", "choose", "hint", "leave"]
    choice: Key | None = None


@router.get("")
async def get_session(response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    if not (catalogue := coop156.stories()):
        return DISABLED
    return await coop156.read(db, await load_character(db, user_id), catalogue)


@router.post("/invite")
async def invite(body: Invite, response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    catalogue = coop156.stories()
    coop156.require(catalogue, "Совместные истории пока недоступны")
    try:
        return await coop156.invite(db, await load_character(db, user_id), body.targetId, body.regionId, catalogue)
    except IntegrityError:
        await db.rollback()
        coop156.require(False, "У одного из участников уже есть совместная история")


@router.post("/command")
async def command(body: Command, response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    catalogue = coop156.stories()
    coop156.require(catalogue, "Совместные истории пока недоступны")
    coop156.require((body.action == "choose") == (body.choice is not None), "Неизвестный вариант")
    return await coop156.command(db, await load_character(db, user_id), body.sessionId, body.stage,
                                 body.action, body.choice, catalogue)

"""No hut ID input: every read is restricted to the signed character's hut."""
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.domains.world import chronicle158
from app.models.game import Character

router = APIRouter(prefix="/chronicle158", tags=["Летопись общины"])


def guard(response: Response):
    response.headers["Cache-Control"] = "private, no-store"
    if not settings.enable_chronicle158:
        raise HTTPException(404, "Летопись ещё закрыта")


@router.get("")
async def history(response: Response,
                  section: Literal["history","great","fallen"] = "history",
                  kind: Annotated[str | None, Query(max_length=16)] = None,
                  before: Annotated[int | None, Query(ge=1,le=9223372036854775807)] = None,
                  user_id: UUID = UserId, db: AsyncSession = Database):
    guard(response)
    if kind is not None and kind not in chronicle158.KINDS:
        raise HTTPException(422, "Неизвестный вид записи")
    return await chronicle158.page(db, await load_character(db,user_id), section, kind, before)


@router.get("/profiles/{character_id}")
async def profile(response: Response, character_id: UUID, user_id: UUID = UserId,
                  db: AsyncSession = Database):
    guard(response)
    me = await load_character(db,user_id)
    other = await db.scalar(select(Character).where(Character.id==character_id,Character.hut_id==me.hut_id))
    if not other:
        raise HTTPException(404, "Житель не найден")
    return chronicle158.actor(other)

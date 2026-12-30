"""No hut ID input: every read is restricted to the signed character's hut."""
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.domains.world import chronicle158, decision_memory196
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


@router.get("/memory")
async def memory(response: Response,
                 before: Annotated[int | None, Query(ge=1,le=9223372036854775807)] = None,
                 limit: Annotated[int, Query(ge=1,le=40)] = 20,
                 story: Annotated[str | None, Query(max_length=180)] = None,
                 user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    if not decision_memory196.enabled():
        raise HTTPException(404, "Память пока закрыта")
    return await decision_memory196.page(db, await load_character(db,user_id), before=before,limit=limit,story=story)


@router.get("/personal337")
async def personal337_book(response:Response,user_id:UUID=UserId,db:AsyncSession=Database):
    from app.domains.world import personal337,custody201
    response.headers["Cache-Control"]="private, no-store"
    if not personal337.enabled():return {"enabled":False}
    char=await load_character(db,user_id)
    items=await custody201.owned_items_for_custody(db,char,lock=False)
    held=await custody201.load_custody(db,char,lock=False)
    return personal337.project(char,items,held)

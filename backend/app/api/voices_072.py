"""Isolated optional narrative transport. Only a dedicated local game DB can opt in."""
from uuid import UUID
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.domains.narrative import voices_072 as domain
from app.domains.world import ridge067

router = APIRouter(prefix="/v072/voices", include_in_schema=False)


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(strict=True, ge=0)
    sceneId: str = Field(pattern=r"^[a-z_]+$", max_length=40)
    choiceId: str = Field(pattern=r"^[a-z_]+$", max_length=32)
    operationId: UUID


def require_scope(db):
    if not domain.isolated(getattr(db.get_bind(), "url", None), enabled=settings.enable_voices072, environment=settings.app_env):
        raise HTTPException(404, "Не найдено")


@router.get("")
async def read_voices(user_id: UUID = UserId, db: AsyncSession = Database):
    require_scope(db)
    hero = await load_character(db, user_id)
    raw = hero.narrative or {}
    ridge_enabled = ridge067.isolated(db.get_bind().url)
    return {**domain.view(domain.saved(raw), domain.canonical(hero, ridge_enabled=ridge_enabled),
                          boss_nearby=domain.gatekeeper_prepared(raw)),
            "notices": domain.ridge_notices(raw) if ridge_enabled else []}


@router.post("")
async def choose_voice(body: Command, user_id: UUID = UserId, db: AsyncSession = Database):
    require_scope(db)
    hero = await load_character(db, user_id, lock=True)
    raw = hero.narrative or {}
    ridge_enabled = ridge067.isolated(db.get_bind().url)
    available = domain.canonical(hero, ridge_enabled=ridge_enabled)
    try:
        state, applied = domain.choose(domain.writable_saved(raw), available, body.revision, body.sceneId, body.choiceId, str(body.operationId))
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    if applied:
        hero.narrative = {**raw, domain.KEY: state}
        await db.commit()
    return {**domain.view(state, available, applied=applied, boss_nearby=domain.gatekeeper_prepared(raw)),
            "notices": domain.ridge_notices(raw) if ridge_enabled else []}

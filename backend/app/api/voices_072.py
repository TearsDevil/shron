"""Authenticated optional narratives; live play and disposable QA opt in separately."""
from uuid import UUID
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.domains.narrative import voices_072 as domain
from app.domains.world import mire063, ridge067, decision_memory196 as memory196, curse202

router = APIRouter(prefix="/v072/voices", include_in_schema=False)


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(strict=True, ge=0)
    sceneId: str = Field(pattern=r"^[a-z_]+$", max_length=40)
    choiceId: str = Field(pattern=r"^[a-z_]+$", max_length=32)
    operationId: UUID


def require_scope(db):
    url = getattr(db.get_bind(), "url", None)
    if domain.isolated(url, enabled=settings.enable_voices072, environment=settings.app_env):
        return url
    if not domain.live(url, enabled=settings.enable_voices072_live,
                       binding_scope=mire063.binding_scope(url), bot_token=settings.bot_token):
        raise HTTPException(404, "Не найдено")
    return url


def curse_view(hero, result):
    codes=curse202.active_codes(hero)
    if "mute" not in codes and "oath_bind" not in codes:return result
    for scene in result["scenes"]:
        if scene.get("status")!="available":continue
        lines=scene.get("lines") or []
        if "mute" in codes and lines and lines[0].get("speaker")=="Герой":
            lines[0]["text"]="Ты пытаешься объясниться жестами."
            lines[0]["emotion"]="молча"
        if "oath_bind" in codes and lines:
            lines[-1]["text"]+=" Борислав смотрит настороженно, словно услышал чужую клятву."
    return result

@router.get("")
async def read_voices(user_id: UUID = UserId, db: AsyncSession = Database):
    url = require_scope(db)
    hero = await load_character(db, user_id)
    raw = hero.narrative or {}
    ridge_enabled = bool(ridge067.entry_flags(raw, url))
    return {**curse_view(hero,domain.view(domain.saved(raw), domain.canonical(hero, ridge_enabled=ridge_enabled),
                          boss_nearby=domain.gatekeeper_prepared(raw))),
            "notices": domain.ridge_notices(raw) if ridge_enabled else []}


@router.post("")
async def choose_voice(body: Command, user_id: UUID = UserId, db: AsyncSession = Database):
    url = require_scope(db)
    hero = await load_character(db, user_id, lock=True)
    raw = hero.narrative or {}
    ridge_enabled = bool(ridge067.entry_flags(raw, url))
    available = domain.canonical(hero, ridge_enabled=ridge_enabled)
    try:
        state, applied = domain.choose(domain.writable_saved(raw), available, body.revision, body.sceneId, body.choiceId, str(body.operationId))
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    if applied:
        hero.narrative = {**raw, domain.KEY: state}
        response = domain.view(state, available, boss_nearby=domain.gatekeeper_prepared(raw))
        scene = next(row for row in response["scenes"] if row["id"] == body.sceneId)
        location = "swamp_gate" if body.sceneId == "gatekeeper_warning" else raw.get("room", "izba")
        location_name = {"swamp_gate":"Старая гать", "izba":"Изба", "cellar_1":"Сырая клеть"}.get(location, "Схрон")
        await memory196.record(db, hero, scope="voices072", location_id=location, location_label=location_name,
            story_id="voices072", story_label="Голоса Схрона", stage_id=body.sceneId, stage_label=scene["title"],
            decision_id=body.choiceId, decision_label=domain.LABELS[body.choiceId], result=scene["response"],
            changes=[], source=f"voices072:{body.operationId}")
        await db.commit()
    return {**curse_view(hero,domain.view(state, available, applied=applied, boss_nearby=domain.gatekeeper_prepared(raw))),
            "notices": domain.ridge_notices(raw) if ridge_enabled else []}

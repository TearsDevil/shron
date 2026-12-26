from __future__ import annotations

from app.domains.world import grave173
import uuid
from typing import Any, Literal
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.admin import verify_admin_token
from app.api.hut import load_character, sync_hut
from app.core.database import get_db
from app.domains.auth.telegram import get_current_user_id
from app.domains.combat.service import run_cooperative_raid, set_character_night_duty
from app.domains.expedition.tunnel import execute_night_tunnel_sortie
from app.models.game import Character, Hut, HutPhase
from app.scheduler.msk_cycle import process_midnight_phase_switch, process_siege_wave
router = APIRouter(prefix="/night", tags=["night"])
class SetDutyRequest(BaseModel):
    duty: Literal["DOOR_TRAPS", "WATCH_GUARD", "HEARTH_MEDIC", "SLEEP"]
    day: int | None = None  # Required for the generation-scoped 226 order.
    revision: int | None = None
class TunnelSortieRequest(BaseModel):
    action: Literal["FORAGE_NIGHT", "SABOTAGE_LEADER"]
    operation_id: uuid.UUID | None = None
    day: int | None = None
class CoopRaidRequest(BaseModel):
    boss_code: str
    participant_char_ids: list[uuid.UUID] = Field(min_length=2, max_length=10)
    operation_id: uuid.UUID | None = None
async def _get_char_for_user(db: AsyncSession, user_id: uuid.UUID) -> Character:
    char = (await db.execute(select(Character).where(Character.user_id == user_id))).scalar_one_or_none()
    if not char:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
    return char
@router.post("/duty")
async def update_night_duty(
    body: SetDutyRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    char = await _get_char_for_user(db, user_id)
    return await sync_hut(db, user_id, await set_character_night_duty(db, char.id, body.duty, body.day, body.revision))
@router.post("/tunnel")
async def start_tunnel_sortie(
    body: TunnelSortieRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    char = await _get_char_for_user(db, user_id)
    return await sync_hut(db, user_id, await execute_night_tunnel_sortie(db, char.id, body.action, operation_id=body.operation_id,expected_day=body.day))

class NightEventRequest(BaseModel):
    eventId: str = Field(min_length=1,max_length=80)
    choiceId: Literal["0","1"]

@router.post("/event")
async def choose_night_event(body: NightEventRequest,
        user_id: uuid.UUID = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    from app.domains.hut import night230
    # The same actor lock as other native operations guards duplicate choices,
    # including a simultaneous second session. No wave is advanced here.
    char=await load_character(db,user_id,lock=True)
    result=await night230.decide(db,char,body.eventId,body.choiceId)
    await db.commit()
    return await sync_hut(db,user_id,result)

class RaidReadyRequest(BaseModel):
    ready: bool
    magicItemId: uuid.UUID | None = None
    magicCode: str | None = None


@router.get("/raid-magic")
async def raid_magic_quote(user_id: uuid.UUID = Depends(get_current_user_id),db: AsyncSession = Depends(get_db)):
    from app.api.mire_063 import owned
    from app.domains.combat import fate202_raid_magic as magic
    char=await load_character(db,user_id)
    return {"offer":magic.quote(char,await owned(db,char.id))}


@router.post("/raid-ready")
async def set_raid_ready(
    body: RaidReadyRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    char = await _get_char_for_user(db, user_id)
    hut = await db.scalar(select(Hut).where(Hut.id == char.hut_id).with_for_update())
    char = await load_character(db,user_id,lock=True)
    from app.domains.world import mire063
    if not hut or char.hut_id != hut.id or mire063.away(char.narrative or {}) or grave173.any_away(char.narrative or {}):
        raise HTTPException(409, "Сначала вернись в избу")
    if hut.phase != HutPhase.NIGHT or char.onboarding_step < 5:
        raise HTTPException(409, "Рейд доступен ночью после обучения")
    flags = dict(hut.world_flags)
    ready = dict(flags.get("raid_ready", {}))
    from app.api.mire_063 import owned
    from app.domains.combat import fate202_raid_magic as magic
    consent=dict(flags.get("raid_magic202",{}))
    consent.pop(str(char.id),None)
    if body.ready and (body.magicItemId or body.magicCode):
        q=magic.quote(char,await owned(db,char.id,lock=True))
        if not q or str(body.magicItemId)!=q["itemId"] or body.magicCode!=q["code"]:raise HTTPException(409,"Наговор недоступен")
        consent[str(char.id)]={"day":hut.day_number,"itemId":q["itemId"],"code":q["code"]}
    if body.ready:
        ready[str(char.id)] = hut.day_number
    else:
        ready.pop(str(char.id), None)
    hut.world_flags = {**flags, "raid_ready": ready, **({"raid_magic202":consent} if consent or "raid_magic202" in flags else {})}
    await db.commit()
    return await sync_hut(db, user_id, {"ready": body.ready})


@router.post("/raid")
async def start_cooperative_raid(
    body: CoopRaidRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    char = await _get_char_for_user(db, user_id)
    if char.id not in body.participant_char_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Инициатор рейда должен входить в состав отряда",
        )
    return await sync_hut(db, user_id, await run_cooperative_raid(db, char.hut_id, body.boss_code, body.participant_char_ids, operation_id=body.operation_id,initiator_id=char.id))
@router.post("/admin/force-phase-switch", dependencies=[Depends(verify_admin_token)])
async def force_phase_switch() -> dict[str, str]:
    await process_midnight_phase_switch()
    return {"status": "ok", "event": "phase_switched"}
@router.post("/admin/force-wave/{wave_hour}", dependencies=[Depends(verify_admin_token)])
async def force_siege_wave(wave_hour: int) -> dict[str, Any]:
    if wave_hour not in (3, 13, 21):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Допустимые часы волн: 3, 13, 21")
    await process_siege_wave(wave_hour)
    return {"status": "ok", "wave_hour": wave_hour}

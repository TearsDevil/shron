from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Header, HTTPException, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import AsyncSessionLocal, get_db
from app.core.game_data import game_data_manager
from app.models.game import Character, Hut, HutPhase, HutRoom, Item, User
from app.services.auth_service import parse_session_token
from app.ws.manager import hut_ws_manager

router = APIRouter(prefix="/hut", tags=["hut"])


def compute_server_msk_phase(now_utc: datetime | None = None) -> tuple[HutPhase, int, str]:
    now = now_utc or datetime.now(timezone.utc)
    msk_tz = ZoneInfo(settings.tz)
    now_msk = now.astimezone(msk_tz)
    epoch_date = datetime(2026, 12, 8, 0, 0, 0, tzinfo=msk_tz).date()
    days_since = (now_msk.date() - epoch_date).days
    phase = HutPhase.DAY if days_since % 2 == 0 else HutPhase.NIGHT
    day_number = max(1, (days_since // 2) + 1)
    next_midnight = now_msk.replace(hour=0, minute=0, second=0, microsecond=0)
    if next_midnight <= now_msk:
        next_midnight = next_midnight + timedelta(days=1)
    rem = int((next_midnight - now_msk).total_seconds())
    hh = rem // 3600
    mm = (rem % 3600) // 60
    return phase, day_number, f"{hh:02d}:{mm:02d} до 00:00 МСК"


async def get_current_character(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> Character:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Требуется авторизация")
    token = authorization.removeprefix("Bearer ").strip()
    user_id = parse_session_token(token)
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Пользователь не найден")
    char = (await db.execute(select(Character).where(Character.user_id == user.id))).scalar_one_or_none()
    if not char:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Персонаж не найден")
    return char


class MoveRequest(BaseModel):
    room_location: str
    pos_x: float
    pos_y: float


@router.get("/snapshot")
async def get_hut_snapshot(
    char: Character = Depends(get_current_character),
    db: AsyncSession = Depends(get_db),
) -> dict:
    hut = (await db.execute(select(Hut).where(Hut.id == char.hut_id))).scalar_one()
    server_phase, server_day, countdown = compute_server_msk_phase()
    hut.phase = server_phase
    hut.day_number = server_day
    await db.commit()

    rooms = (await db.execute(select(HutRoom).where(HutRoom.hut_id == hut.id))).scalars().all()
    residents = (await db.execute(select(Character).where(Character.hut_id == hut.id))).scalars().all()
    items = (await db.execute(select(Item).where(Item.owner_char_id == char.id))).scalars().all()
    online_ids = hut_ws_manager.online_character_ids(hut.id)

    snapshot = game_data_manager.current
    return {
        "hut": {
            "id": str(hut.id),
            "name": hut.name,
            "phase": hut.phase.value,
            "day_number": hut.day_number,
            "msk_countdown": countdown,
            "season_chapter": hut.season_chapter,
            "door_hp": hut.door_hp,
            "door_max_hp": hut.door_max_hp,
            "tunnel_level": hut.tunnel_level,
            "shared_storage": hut.shared_storage,
            "max_players": snapshot.balance.hut.max_players,
        },
        "rooms": [
            {
                "room_code": r.room_code,
                "is_unlocked": r.is_unlocked,
                "unlock_progress": r.unlock_progress,
                "stations": r.stations,
            }
            for r in rooms
        ],
        "residents": [
            {
                "id": str(c.id),
                "name": c.name,
                "avatar_variant": c.avatar_variant,
                "is_online": c.id in online_ids or c.id == char.id,
                "room_location": c.room_location,
                "pos_x": c.pos_x,
                "pos_y": c.pos_y,
                "hp": c.hp,
                "max_hp": c.max_hp,
                "stamina": c.stamina,
                "max_stamina": c.max_stamina,
                "has_chill": c.has_chill,
                "status": c.status.value,
                "night_duty": c.night_duty.value,
                "onboarding_step": c.onboarding_step,
            }
            for c in residents
        ],
        "me": {
            "id": str(char.id),
            "name": char.name,
            "avatar_variant": char.avatar_variant,
            "is_online": True,
            "room_location": char.room_location,
            "pos_x": char.pos_x,
            "pos_y": char.pos_y,
            "hp": char.hp,
            "max_hp": char.max_hp,
            "stamina": char.stamina,
            "max_stamina": char.max_stamina,
            "has_chill": char.has_chill,
            "status": char.status.value,
            "night_duty": char.night_duty.value,
            "skills": char.skills,
            "traits": char.traits,
            "unlocked_recipes": char.unlocked_recipes,
            "onboarding_step": char.onboarding_step,
            "biography_log": char.biography_log,
            "inventory": [
                {
                    "id": str(it.id),
                    "template_code": it.template_code,
                    "category": it.category.value,
                    "quantity": it.quantity,
                    "equipped_slot": it.equipped_slot,
                    "durability": it.durability,
                    "max_durability": it.max_durability,
                    "quality_score": it.quality_score,
                    "rarity": it.rarity.value,
                    "genetics": it.genetics,
                }
                for it in items
            ],
        },
        "onboarding_narrative": snapshot.onboarding.steps.step_0_intro.narrative,
    }


@router.post("/move")
async def move_character(
    req: MoveRequest,
    char: Character = Depends(get_current_character),
    db: AsyncSession = Depends(get_db),
) -> dict:
    char.room_location = req.room_location[:32]
    char.pos_x = max(0.05, min(0.95, float(req.pos_x)))
    char.pos_y = max(0.05, min(0.95, float(req.pos_y)))
    await db.commit()
    await hut_ws_manager.broadcast_to_hut(
        char.hut_id,
        {
            "type": "PLAYER_STATE_CHANGED",
            "char_id": str(char.id),
            "room_location": char.room_location,
            "pos_x": char.pos_x,
            "pos_y": char.pos_y,
        },
    )
    return {
        "char_id": str(char.id),
        "room_location": char.room_location,
        "pos_x": char.pos_x,
        "pos_y": char.pos_y,
    }


@router.websocket("/ws")
async def hut_websocket(websocket: WebSocket, token: str = "") -> None:
    try:
        user_id = parse_session_token(token)
    except HTTPException:
        await websocket.close(code=4401)
        return

    async with AsyncSessionLocal() as db:
        char = (await db.execute(select(Character).where(Character.user_id == user_id))).scalar_one_or_none()
        if not char:
            await websocket.close(code=4404)
            return
        hut_id = char.hut_id
        char_id = char.id

    await hut_ws_manager.connect(hut_id, char_id, websocket)
    await hut_ws_manager.broadcast_to_hut(hut_id, {"type": "PRESENCE_UPDATE", "char_id": str(char_id), "online": True})
    try:
        while True:
            msg = await websocket.receive_json()
            if msg.get("type") == "PING":
                await websocket.send_json({"type": "PONG"})
    except WebSocketDisconnect:
        hut_ws_manager.disconnect(hut_id, char_id, websocket)
        await hut_ws_manager.broadcast_to_hut(hut_id, {"type": "PRESENCE_UPDATE", "char_id": str(char_id), "online": False})

from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core import campaign228
from app.core.database import get_db
from app.domains.auth.telegram import issue_session_token, verify_telegram_init_data, owner_reset_generation
from app.domains.hut.service import HutService
from app.ws.manager import ws_manager
router = APIRouter(prefix="/auth", tags=["auth"])
class TelegramAuthRequest(BaseModel):
    init_data: str = ""
    campaign_protocol: int | None = None
    dev_tg_id: int | None = None
    dev_name: str | None = None
@router.post("/telegram")
async def auth_telegram(
    body: TelegramAuthRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    campaign228.admit(body.campaign_protocol)
    if body.init_data:
        identity = verify_telegram_init_data(body.init_data, settings.bot_token)
    elif settings.app_env.lower() == "development" and body.dev_tg_id is not None:
        identity = {
            "tg_id": int(body.dev_tg_id),
            "username": None,
            "first_name": (body.dev_name or f"Выживший #{int(body.dev_tg_id) % 100}")[:128],
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуются подлинные данные Telegram initData",
        )
    user_id, char = await HutService.get_or_create_player_session(
        db=db,
        tg_id=identity["tg_id"],
        username=identity["username"],
        first_name=identity["first_name"],
    )
    generation = await owner_reset_generation(db,user_id,identity["tg_id"])
    token = issue_session_token(user_id=user_id, tg_id=identity["tg_id"], telegram_verified=bool(body.init_data), owner_reset_generation=generation)
    online_ids = await ws_manager.get_online_char_ids(char.hut_id)
    snapshot = await HutService.build_snapshot(db=db, user_id=user_id, online_ids=online_ids)
    return {"access_token": token, "snapshot": snapshot, **campaign228.claims_for(user_id)}

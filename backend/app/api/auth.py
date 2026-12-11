from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.services.auth_service import (
    get_or_create_player_session,
    issue_session_token,
    verify_telegram_init_data,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class TelegramAuthRequest(BaseModel):
    init_data: str = ""
    dev_tg_id: int | None = None
    dev_name: str | None = None
    character_name: str | None = None
    avatar_variant: int | None = None


class AuthResponse(BaseModel):
    access_token: str
    character_id: str
    hut_id: str
    name: str
    avatar_variant: int
    onboarding_step: int


@router.post("/telegram", response_model=AuthResponse)
async def auth_telegram(req: TelegramAuthRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    if req.init_data:
        tg_user = verify_telegram_init_data(
            init_data=req.init_data,
            bot_token=settings.bot_token,
            max_age_sec=settings.init_data_ttl_seconds,
        )
        tg_id = int(tg_user["id"])
        first_name = str(tg_user.get("first_name") or tg_user.get("username") or f"Игрок {tg_id}")
        username = tg_user.get("username")
    else:
        if settings.app_env != "development" or not req.dev_tg_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Требуется корректный Telegram initData",
            )
        tg_id = int(req.dev_tg_id)
        first_name = (req.dev_name or f"Выживший #{tg_id % 100}")[:128]
        username = None

    user, char = await get_or_create_player_session(
        db=db,
        tg_id=tg_id,
        first_name=first_name,
        username=username,
        custom_char_name=req.character_name,
        avatar_variant=req.avatar_variant,
    )
    token = issue_session_token(user.id)
    return AuthResponse(
        access_token=token,
        character_id=str(char.id),
        hut_id=str(char.hut_id),
        name=char.name,
        avatar_variant=char.avatar_variant,
        onboarding_step=char.onboarding_step,
    )

from __future__ import annotations
import base64
import hashlib
import hmac
import json
import time
import uuid
from typing import Any
from urllib.parse import parse_qsl
from fastapi import Depends, Header, HTTPException, status
from app.core.config import settings
from app.core import campaign228
from app.core.database import get_db
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
TOKEN_TTL_SECONDS = 60 * 60 * 24 * 7
def _sign_payload(payload_bytes: bytes) -> str:
    secret = getattr(settings, "secret_key", None) or settings.admin_reload_token
    sig = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
def issue_session_token(user_id: uuid.UUID, tg_id: int, *, telegram_verified: bool = False, owner_reset_generation: str | None = None) -> str:
    body = {
        "sub": str(user_id),
        "tg": tg_id,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
        **campaign228.claims_for(user_id),
    }
    if owner_reset_generation:
        body["ownerReset211a"] = owner_reset_generation
    if telegram_verified:
        body["auth"] = "telegram"
    raw = json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8")
    encoded_body = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return f"{encoded_body}.{_sign_payload(raw)}"
def decode_session_token(token: str) -> dict[str, Any]:
    if not token or "." not in token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Некорректный токен сессии")
    encoded_body, provided_sig = token.split(".", 1)
    padded = encoded_body + "=" * (-len(encoded_body) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Повреждённый токен сессии") from exc
    expected_sig = _sign_payload(raw)
    if not hmac.compare_digest(expected_sig, provided_sig):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверная подпись токена сессии")
    try:
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data,dict):
            raise ValueError()
        expires=int(data.get("exp",0))
    except (TypeError,ValueError,UnicodeDecodeError) as exc:
        raise HTTPException(401,"Некорректная сессия") from exc
    if expires < int(time.time()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Срок действия сессии истёк")
    campaign228.validate_claims(data)
    return data
def verify_telegram_init_data(init_data: str, bot_token: str) -> dict[str, Any]:
    """
    Проверяет подпись Telegram Mini App initData согласно спецификации Telegram WebApp
    (HMAC-SHA256 от data_check_string по ключу HMAC-SHA256('WebAppData', bot_token)).
    """
    if not init_data or not bot_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Отсутствуют initData или токен бота",
        )
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="В initData отсутствует hash")
    try:
        auth_date=int(pairs.get("auth_date", ""))
        age = int(time.time()) - auth_date
    except ValueError as exc:
        raise HTTPException(401, "Некорректный auth_date") from exc
    if not -60 <= age <= settings.init_data_ttl_seconds:
        raise HTTPException(401, "Данные авторизации устарели")
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    computed_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(computed_hash, received_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Недействительная подпись Telegram initData")
    campaign228.validate_init_date(auth_date)
    raw_user = pairs.get("user")
    if not raw_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="В initData отсутствует блок user")
    try:
        user_obj = json.loads(raw_user)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Некорректный JSON пользователя Telegram") from exc
    tg_id = user_obj.get("id") if isinstance(user_obj, dict) else None
    if type(tg_id) is not int or not 0 < tg_id < 2**63:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Некорректный tg_id пользователя")
    return {
        "tg_id": tg_id,
        "username": user_obj.get("username"),
        "first_name": user_obj.get("first_name") or "Выживший",
    }
def bearer_claims(authorization: str | None) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Требуется Bearer-токен")
    token = authorization.removeprefix("Bearer ").strip()
    return decode_session_token(token)

def session_user(claims: dict[str, Any]) -> uuid.UUID:
    try:
        return uuid.UUID(str(claims["sub"]))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Некорректный идентификатор пользователя") from exc

async def owner_reset_history(db, user_id):
    """Return latest immutable generation UUID and ordinal; reject broken chains."""
    first=await db.scalar(text("SELECT id FROM public.shron_owner_reset211a WHERE user_id=:u"),{"u":user_id})
    repeated=await db.scalar(text("SELECT to_regclass('public.shron_owner_reset211b') IS NOT NULL"))
    if not repeated:
        # Missing B after a partial restore could revive an obsolete A token.
        # 0.8.47 requires both archives for configured owner even when reset is off.
        raise HTTPException(503,"Архив повторных прохождений не установлен")
    # Verify the full linear chain in SQL without reading private saved payloads.
    row=(await db.execute(text("""
        WITH chain AS (
          SELECT id,character_id,ordinal,prior_generation,
                 lag(id) OVER(ORDER BY ordinal) AS previous_id,
                 lag(ordinal) OVER(ORDER BY ordinal) AS previous_ordinal
            FROM public.shron_owner_reset211b WHERE user_id=:u
        )
        SELECT count(*) AS total,
            coalesce(bool_and(CASE WHEN ordinal=2 THEN
                previous_id IS NULL AND prior_generation=(SELECT id FROM public.shron_owner_reset211a WHERE user_id=:u AND character_id=chain.character_id)
                ELSE previous_id=prior_generation AND previous_ordinal=ordinal-1
                  AND EXISTS(SELECT 1 FROM public.shron_owner_reset211a WHERE user_id=:u AND character_id=chain.character_id) END IS TRUE),true) AS valid,
            (array_agg(id ORDER BY ordinal DESC))[1] AS latest,
            max(ordinal) AS ordinal
          FROM chain
    """),{"u":user_id})).mappings().one()
    if not row["valid"] or (row["total"] and (not first or row["ordinal"] != row["total"]+1)):
        raise HTTPException(503,"Цепочка архивов персонажа недоступна")
    if row["total"]:
        return str(row["latest"]),row["ordinal"]
    return (str(first),1) if first else (None,0)


async def owner_reset_generation(db, user_id, tg_id, *, lock=True):
    """Only configured owner pays this DB cost. Keep ID configured after disable."""
    if not settings.owner_reset211a_telegram_id or tg_id != settings.owner_reset211a_telegram_id:
        return None
    if lock:
        await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,211))"), {"key":str(user_id)})
    if not await db.scalar(text("SELECT to_regclass('public.shron_owner_reset211a') IS NOT NULL")):
        raise HTTPException(503,"Защищённое состояние персонажа недоступно")
    generation,_=await owner_reset_history(db,user_id)
    return generation


async def validate_owner_session(db, claims, *, lock=True):
    campaign228.validate_claims(claims)
    uid=session_user(claims)
    generation=await owner_reset_generation(db,uid,claims.get("tg"),lock=lock)
    if generation is not None and claims.get("ownerReset211a") != generation:
        raise HTTPException(401,"Состояние персонажа обновилось. Откройте игру заново через Telegram")
    return uid


async def get_current_user_id(authorization: str | None = Header(default=None),db:AsyncSession=Depends(get_db)) -> uuid.UUID:
    return await validate_owner_session(db,bearer_claims(authorization))

"""Owner-only onboarding reset; separately opted-in immutable generations. No shared rows are written."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.game_data import game_data_manager
from app.domains.auth.telegram import bearer_claims, session_user, validate_owner_session, owner_reset_history
from app.domains.hut.service import new_player_character
from app.domains.world import grave173, hunt087, mire063, ridge067
from app.models.game import Character, CharacterStatus, Hut, User
from app.ws.manager import ws_manager

router = APIRouter(prefix="/owner-reset", tags=["owner-reset"])
PHRASE = "НАЧАТЬ ЗАНОВО"
TTL = 120
TABLE = "public.shron_owner_reset211a"
REPEATS = "public.shron_owner_reset211b"
PERSONAL = ("shron_memory196", "shron_memory_operation196")


class Confirmation(BaseModel):
    token: str
    confirmationText: str


def forbidden():
    return HTTPException(404, "Недоступно")


def conflict(reason):
    return HTTPException(409, reason)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(state):
    return hashlib.sha256(canonical(state).encode()).hexdigest()


def key():
    return settings.secret_key.encode()


def seal(data):
    raw = canonical(data).encode()
    return base64.urlsafe_b64encode(raw).decode() + "." + hmac.new(key(), b"owner-reset211a:" + raw, hashlib.sha256).hexdigest()


def unseal(token):
    try:
        if len(token) > 2048:
            raise ValueError()
        body, signature = token.split(".", 1)
        raw = base64.b64decode(body, altchars=b"-_", validate=True)
        if not hmac.compare_digest(signature, hmac.new(key(), b"owner-reset211a:" + raw, hashlib.sha256).hexdigest()):
            raise ValueError()
        data = json.loads(raw)
        if type(data["exp"]) is not int or data["exp"] <= int(time.time()):
            raise ValueError()
        uuid.UUID(data["id"])
        return data
    except (ValueError, KeyError, TypeError):
        raise conflict("Подтверждение устарело или недействительно") from None


async def authorize(db, authorization):
    if (not settings.enable_owner_reset211a or settings.owner_reset211a_telegram_id <= 0
            or settings.secret_key in ("", "skhron_dev_secret_key_change_in_prod")):
        raise forbidden()
    claims = bearer_claims(authorization)
    if claims.get("auth") != "telegram" or claims.get("tg") != settings.owner_reset211a_telegram_id:
        raise forbidden()
    user = await db.get(User, await validate_owner_session(db,claims))
    if user is None or user.tg_id != settings.owner_reset211a_telegram_id:
        raise forbidden()
    # Gate private archive and dependencies, including effective role privileges.
    safe = await db.scalar(text("""
        SELECT to_regclass('public.shron_owner_reset211a') IS NOT NULL
           AND to_regclass('public.shron_memory196') IS NOT NULL
           AND to_regclass('public.shron_memory_operation196') IS NOT NULL
           AND to_regclass('public.shron_coop156') IS NOT NULL
           AND to_regclass('public.shron_coop_actor156') IS NOT NULL
           AND to_regclass('public.shron_coop_battle157') IS NOT NULL
           AND to_regclass('public.shron_coop_battle_actor157') IS NOT NULL
        """))
    if not safe:
        raise forbidden()
    safe = await db.scalar(text("""
        SELECT c.relrowsecurity AND NOT EXISTS (
            SELECT 1 FROM pg_roles r
            WHERE r.rolname IN ('anon','authenticated','service_role')
              AND has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
           AND NOT EXISTS (SELECT 1 FROM pg_policy p WHERE p.polrelid=c.oid)
        FROM pg_class c WHERE c.oid='public.shron_owner_reset211a'::regclass
        """))
    if safe is not True:
        raise forbidden()
    if settings.enable_owner_reset211b:
        if not await db.scalar(text("SELECT to_regclass('public.shron_owner_reset211b') IS NOT NULL")):
            raise forbidden()
        if not await db.scalar(text("""
            SELECT c.relrowsecurity AND NOT EXISTS(SELECT 1 FROM pg_policy p WHERE p.polrelid=c.oid)
            AND NOT EXISTS(SELECT 1 FROM pg_roles r WHERE r.rolname IN ('anon','authenticated','service_role')
              AND has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
            AND EXISTS(SELECT 1 FROM pg_trigger t WHERE t.tgrelid=c.oid AND t.tgname='shron_owner_reset211b_append' AND t.tgenabled IN ('O','A'))
            FROM pg_class c WHERE c.oid='public.shron_owner_reset211b'::regclass
        """)):
            raise forbidden()
    return user


async def current(db,user, *, lock=False):
    query = select(Character).where(Character.user_id == user.id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    char = await db.scalar(query)
    if char is None:
        raise conflict("Персонаж не найден")
    return char


async def reason(db,user,char, *, lock=False):
    _,ordinal=await owner_reset_history(db,user.id)
    if ordinal and not settings.enable_owner_reset211b:
        return "Тестовый сброс уже использован"
    raw = char.narrative or {}
    if (char.status != CharacterStatus.IDLE or char.room_location != "izba" or char.expedition_ends_at
            or raw.get("edge") or raw.get("room","izba") != "izba" or grave173.any_away(raw) or any(m.away(raw) for m in (hunt087,mire063,ridge067))):
        return "Сначала завершите поход, бой или другое активное действие и вернитесь в избу"
    hut = await db.get(Hut,char.hut_id,with_for_update=lock)
    if not hut or str(char.id) in ((hut.world_flags or {}).get("raid_ready") or {}):
        return "Сначала завершите участие в рейде"
    params={"c":char.id,"h":char.hut_id}
    if await db.scalar(text("""
        SELECT EXISTS(SELECT 1 FROM public.shron_coop_actor156 WHERE char_id=:c)
            OR EXISTS(SELECT 1 FROM public.shron_coop_battle_actor157 WHERE char_id=:c)
            OR EXISTS(SELECT 1 FROM public.shron_coop156 WHERE (a_id=:c OR b_id=:c) AND status IN ('invited','active'))
            OR EXISTS(SELECT 1 FROM public.shron_coop_battle157 WHERE (a_id=:c OR b_id=:c) AND status IN ('invited','active'))
            OR EXISTS(SELECT 1 FROM public.items WHERE owner_char_id=:c AND hut_id<>:h)
        """),params):
        return "Завершите совместную игру или разберите конфликт принадлежности вещей"
    return None


async def capture(db, user, char):
    state = {"character": await db.scalar(text("SELECT to_jsonb(c) FROM public.characters c WHERE c.id=:c"),{"c":char.id}),
             "items": await db.scalar(text("SELECT COALESCE(jsonb_agg(to_jsonb(i) ORDER BY i.id),'[]') FROM public.items i WHERE owner_char_id=:c"),{"c":char.id})}
    for table in PERSONAL:
        state[table] = await db.scalar(text(f"SELECT COALESCE(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text),'[]') FROM public.{table} t WHERE user_id=:u"),{"u":user.id})
    return state


@router.get("/status")
async def reset_status(authorization: str | None=Header(default=None),db:AsyncSession=Depends(get_db)):
    user=await authorize(db,authorization)
    char=await current(db,user)
    why=await reason(db,user,char)
    _,ordinal=await owner_reset_history(db,user.id)
    return {"available":True,"eligible":why is None,"resetCount":ordinal,"repeatEnabled":settings.enable_owner_reset211b, **({"reason":why} if why else {})}


@router.post("/prepare")
async def prepare(authorization: str | None=Header(default=None),db:AsyncSession=Depends(get_db)):
    user=await authorize(db,authorization)
    char=await current(db,user)
    why=await reason(db,user,char)
    if why:
        raise conflict(why)
    # Bind to the actual durable state, not just a user-supplied identity.
    state=await capture(db,user,char)
    expires=int(time.time())+TTL
    prior,ordinal=await owner_reset_history(db,user.id)
    data={"id":str(uuid.uuid4()),"user":str(user.id),"char":str(char.id),"digest":digest(state),"exp":expires,"prior":prior,"ordinal":ordinal+1}
    return {"token":seal(data),"expiresAt":datetime.fromtimestamp(expires,timezone.utc).isoformat(),
            "characterName":char.name,"confirmationText":PHRASE,"generation":ordinal+1}


@router.post("/confirm")
async def confirm(body: Confirmation,authorization: str | None=Header(default=None),db:AsyncSession=Depends(get_db)):
    user=await authorize(db,authorization)
    data=unseal(body.token)
    if body.confirmationText != PHRASE or data.get("user") != str(user.id):
        raise conflict("Подтверждение не совпадает")
    await db.execute(text("SET LOCAL lock_timeout='3s'"))
    initial=await current(db,user)
    # Match shared raid/battle lock order: hut before character.
    await db.get(Hut,initial.hut_id,with_for_update=True)
    char=await current(db,user,lock=True)
    if data.get("char") != str(char.id):
        raise conflict("Персонаж изменился")
    why=await reason(db,user,char,lock=True)
    if why:
        raise conflict(why)
    prior,ordinal=await owner_reset_history(db,user.id)
    if data.get("prior")!=prior or data.get("ordinal")!=ordinal+1:
        raise conflict("Подтверждение относится к предыдущему прохождению")
    # The character lock serializes native commands; lock exact owned rows as well.
    await db.execute(text("SELECT id FROM public.items WHERE owner_char_id=:c ORDER BY id FOR UPDATE"),{"c":char.id})
    before=await capture(db,user,char)
    if data.get("digest") != digest(before):
        raise conflict("Состояние изменилось. Подготовьте новое подтверждение")
    fresh=new_player_character(user.id,char.hut_id,user.first_name,game_data_manager.current)
    for column in Character.__table__.columns:
        if column.key not in ("id","user_id","hut_id"):
            setattr(char,column.key,getattr(fresh,column.key))
    await db.execute(text("DELETE FROM public.items WHERE owner_char_id=:c"),{"c":char.id})
    for table in PERSONAL:
        await db.execute(text(f"DELETE FROM public.{table} WHERE user_id=:u"),{"u":user.id})
    await db.flush()
    after=await capture(db,user,char)
    # Current state and archive are atomic. No prior archive is reused/overwritten.
    backup_id=uuid.UUID(data["id"])
    vals={"id":backup_id,"u":user.id,"c":char.id,"before":canonical(before),"after":canonical(after)}
    if ordinal==0:
        await db.execute(text(f"""
            INSERT INTO {TABLE}(id,user_id,character_id,before_state,after_state)
            VALUES(:id,:u,:c,CAST(:before AS jsonb),CAST(:after AS jsonb))
            """),vals)
    else:
        await db.execute(text(f"""
            INSERT INTO {REPEATS}(id,user_id,character_id,ordinal,prior_generation,before_state,after_state)
            VALUES(:id,:u,:c,:ordinal,:prior,CAST(:before AS jsonb),CAST(:after AS jsonb))
            """),{**vals,"ordinal":ordinal+1,"prior":uuid.UUID(prior)})
    await db.commit()
    await ws_manager.invalidate_character_sessions(char.hut_id,char.id)
    return {"reset":True,"backupId":str(backup_id),"generation":ordinal+1}

from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.core.redis import redis_lock
from app.models.game import Character, Hut, HutPhase, HutRoom, Item, ItemCategory, ItemRarity, User


def verify_telegram_init_data(init_data: str, bot_token: str, max_age_sec: int = 86400) -> dict:
    if not init_data or not bot_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Некорректные данные Telegram initData")

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Отсутствует подпись initData")

    auth_date_raw = parsed.get("auth_date")
    if auth_date_raw:
        try:
            auth_date = int(auth_date_raw)
            if int(time.time()) - auth_date > max_age_sec:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Срок действия initData истёк")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Некорректный auth_date") from exc

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    computed_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(computed_hash, received_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Подпись initData не прошла проверку")

    user_raw = parsed.get("user")
    if not user_raw:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="В initData отсутствует профиль пользователя")
    return json.loads(user_raw)


def issue_session_token(user_id: uuid.UUID) -> str:
    payload = f"{user_id}:{int(time.time()) + settings.init_data_ttl_seconds}"
    sig = hmac.new(settings.secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"


def parse_session_token(token: str) -> uuid.UUID:
    parts = token.split(":")
    if len(parts) != 3:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Некорректный токен сессии")
    user_id_str, exp_str, sig = parts
    payload = f"{user_id_str}:{exp_str}"
    expected_sig = hmac.new(settings.secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверная подпись токена сессии")
    if int(time.time()) > int(exp_str):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Токен сессии истёк")
    return uuid.UUID(user_id_str)


async def allocate_hut_for_character(db: AsyncSession) -> Hut:
    snapshot = game_data_manager.current
    max_players = snapshot.balance.hut.max_players

    async with redis_lock("hut_allocation", ttl_ms=5000):
        stmt = select(Hut).order_by(Hut.created_at.asc())
        huts = (await db.execute(stmt)).scalars().all()
        for hut in huts:
            chars = (await db.execute(select(Character).where(Character.hut_id == hut.id))).scalars().all()
            if len(chars) < max_players:
                return hut

        hut_number = len(huts) + 1
        new_hut = Hut(
            name=f"{snapshot.onboarding.starter_hut.default_name_prefix} №{hut_number}",
            phase=HutPhase.DAY,
            day_number=1,
            season_chapter=1,
            door_hp=snapshot.balance.hut.base_door_hp,
            door_max_hp=snapshot.balance.hut.max_door_hp,
            tunnel_level=0,
            shared_storage=dict(snapshot.onboarding.starter_hut.initial_shared_storage),
            peddler_stock={},
            world_flags={},
        )
        db.add(new_hut)
        await db.flush()

        for room_cfg in snapshot.onboarding.starter_hut.rooms:
            db.add(
                HutRoom(
                    hut_id=new_hut.id,
                    room_code=room_cfg.room_code,
                    is_unlocked=room_cfg.is_unlocked_by_default,
                    unlock_progress={},
                    stations=dict(room_cfg.default_stations),
                )
            )
        await db.flush()
        return new_hut


async def get_or_create_player_session(
    db: AsyncSession,
    tg_id: int,
    first_name: str,
    username: str | None = None,
    custom_char_name: str | None = None,
    avatar_variant: int | None = None,
) -> tuple[User, Character]:
    stmt = select(User).where(User.tg_id == tg_id)
    user = (await db.execute(stmt)).scalar_one_or_none()
    if user is None:
        user = User(tg_id=tg_id, first_name=first_name, username=username)
        db.add(user)
        await db.flush()
    else:
        user.first_name = first_name
        if username:
            user.username = username

    char = (await db.execute(select(Character).where(Character.user_id == user.id))).scalar_one_or_none()
    if char is None:
        snapshot = game_data_manager.current
        hut = await allocate_hut_for_character(db)
        sc = snapshot.onboarding.starter_character
        chosen_variant = avatar_variant if avatar_variant in (1, 2, 3, 4) else ((tg_id % 4) + 1)
        char_name = (custom_char_name or first_name or f"Выживший #{tg_id % 1000}")[:64]

        from app.domains.world import progression222
        char = Character(
            **({"narrative": cohort} if (cohort := progression222.new_narrative()) else {}),
            user_id=user.id,
            hut_id=hut.id,
            name=char_name,
            avatar_variant=chosen_variant,
            room_location=sc.spawn_room,
            pos_x=sc.spawn_x,
            pos_y=sc.spawn_y,
            hp=snapshot.balance.character.base_hp,
            max_hp=snapshot.balance.character.base_hp,
            stamina=snapshot.balance.character.base_stamina,
            max_stamina=snapshot.balance.character.base_stamina,
            has_chill=True,
            skills={k: dict(v) for k, v in sc.initial_skills.items()},
            traits=dict(sc.initial_traits),
            unlocked_recipes=[],
            onboarding_step=0,
            biography_log=[{"ts": "day_1", "text": snapshot.onboarding.steps.step_0_intro.narrative}],
        )
        db.add(char)
        await db.flush()

        for item_cfg in sc.starter_items:
            db.add(
                Item(
                    owner_char_id=char.id,
                    hut_id=hut.id,
                    template_code=item_cfg.template_code,
                    category=ItemCategory(item_cfg.category),
                    quantity=item_cfg.quantity,
                    durability=50,
                    max_durability=50,
                    quality_score=40,
                    rarity=ItemRarity.COMMON,
                    genetics={"name": item_cfg.name},
                )
            )

    await db.commit()
    await db.refresh(char)
    return user, char

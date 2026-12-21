from __future__ import annotations

import logging
import uuid

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.game import Character, User

logger = logging.getLogger("skhron.bot")


def build_launch_keyboard(url: str, *, feedback: str = "") -> InlineKeyboardMarkup | None:
    if not url:
        return None
    rows = [[InlineKeyboardButton(text="Играть", web_app=WebAppInfo(url=url))]]
    if feedback:
        rows.append([InlineKeyboardButton(text="Оставить отзыв", url=feedback)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def notify_hut_players(
    db: AsyncSession,
    hut_id: uuid.UUID,
    text: str,
) -> None:
    if not settings.bot_token or settings.bot_token.startswith("0000000000:"):
        logger.debug("BOT_TOKEN не задан, уведомление пропущено: %s", text)
        return

    stmt = (
        select(User.tg_id)
        .join(Character, Character.user_id == User.id)
        .where(Character.hut_id == hut_id)
    )
    tg_ids = (await db.execute(stmt)).scalars().all()
    if not tg_ids:
        return

    bot = Bot(token=settings.bot_token)
    markup = build_launch_keyboard(settings.webapp_url)
    try:
        for tg_id in tg_ids:
            try:
                await bot.send_message(chat_id=tg_id, text=text, reply_markup=markup)
            except Exception as exc:
                logger.warning("Не удалось отправить пуш игроку tg_id=%s: %s", tg_id, exc)
    finally:
        await bot.session.close()

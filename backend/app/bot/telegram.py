from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import time
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import AsyncIterator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramAPIError
from aiogram.types import (
    BotCommand,
    FSInputFile,
    InputProfilePhotoStatic,
    MenuButtonWebApp,
    Update,
    WebAppInfo,
)
from aiogram.utils.token import TokenValidationError
from fastapi import APIRouter, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError
from fastapi.responses import JSONResponse

from app.bot.asset_pilot150 import invite_matches, issue_claim, valid_claim
from app.bot.feedback151 import feedback_invite
from app.bot.notifier import build_launch_keyboard
from app.core.config import settings
from app.core import campaign228
from app.domains.auth.telegram import verify_telegram_init_data

logger = logging.getLogger("skhron.bot")
router = APIRouter()
WEBHOOK_PATH = "/api/telegram/webhook"
SHORT_DESCRIPTION = "Тёмное славянское выживание. Согрей избу и встреть Мор."
WELCOME = (
    "Добро пожаловать в Схрон. За дверью старостиной избы ходит Мор. "
    "Разожги печь, собери припасы и приготовься к ночи."
)


class TelegramLaunch:
    def __init__(self, assets: Path | None) -> None:
        self.bot = Bot(token=settings.bot_token, session=AiohttpSession(timeout=12))
        self.url = settings.webapp_url.rstrip("/")
        self.assets = assets
        self.webhook_secret = hmac.new(
            settings.bot_token.encode(), b"shron-telegram-webhook", hashlib.sha256
        ).hexdigest()
        self.username: str | None = None
        self.menu_ready = False
        self.webhook_ready = False
        self.logo_status = "pending"

    async def configure(self) -> None:
        for attempt in range(3):
            try:
                await self._configure()
                return
            except TelegramAPIError as exc:
                logger.warning("Telegram setup failed: %s", type(exc).__name__)
                if attempt < 2:
                    await asyncio.sleep(2 ** attempt)

    async def _configure(self) -> None:
        profile = await self.bot.get_me()
        self.username = profile.username
        await self.bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(text="Играть", web_app=WebAppInfo(url=self.url))
        )
        self.menu_ready = True
        await self.bot.set_my_description(description=WELCOME)
        await self.bot.set_my_commands(
            commands=[BotCommand(command="start", description="Открыть «Схрон»")]
        )

        webhook_url = f"{self.url}{WEBHOOK_PATH}"
        previous = await self.bot.get_webhook_info()
        if not previous.url or previous.url == webhook_url:
            await self.bot.set_webhook(
                url=webhook_url, secret_token=self.webhook_secret, allowed_updates=["message"]
            )
            self.webhook_ready = True
        else:
            logger.warning("Telegram welcome webhook conflicts with an existing webhook")

        logo = self.assets / "shron-logo.jpg" if self.assets is not None else None
        if logo is not None and logo.is_file():
            # Avoid increasing the profile photo history each time the app restarts.
            current = await self.bot.get_user_profile_photos(user_id=profile.id, limit=1)
            description = await self.bot.get_my_short_description()
            if not current.total_count or description.short_description != SHORT_DESCRIPTION:
                await self.bot.set_my_profile_photo(
                    photo=InputProfilePhotoStatic(photo=FSInputFile(logo))
                )
            self.logo_status = "installed"
        await self.bot.set_my_short_description(short_description=SHORT_DESCRIPTION)

    async def welcome(self, update: Update) -> None:
        message = update.message
        if message is None or message.chat.type != "private" or not message.text:
            return

        world=campaign228.configured()
        if world is not None and message.date.timestamp() < world.starts_at:
            return  # do not deliver an old queued Telegram update after cutover

        command = message.text.split(maxsplit=1)[0].partition("@")[0]
        if command != "/start":
            return

        parts = message.text.split(maxsplit=1)
        if len(parts) == 2 and parts[1].startswith("gfx_"):
            sender = message.from_user
            if (not settings.enable_asset_pilot150 or sender is None or sender.id != message.chat.id
                    or not invite_matches(parts[1][4:], int(time.time()))):
                return
            url = urlsplit(self.url)
            params = dict(parse_qsl(url.query))
            params["asset150"] = issue_claim(settings.bot_token, sender.id)
            launch_url = urlunsplit(url._replace(query=urlencode(params)))
            await self.bot.send_message(
                chat_id=sender.id,
                text="Тест графики. Открой игру и нажми «CDN-тест». Обычная кнопка «Играть» не включает тест.",
                reply_markup=build_launch_keyboard(launch_url),
            )
            return

        keyboard = build_launch_keyboard(self.url, feedback=feedback_invite(settings.feedback_telegram_url))
        banner = self.assets / "shron-welcome.jpg" if self.assets is not None else None
        if banner is not None and banner.is_file():
            await self.bot.send_photo(
                chat_id=message.chat.id, photo=FSInputFile(banner),
                caption=WELCOME, reply_markup=keyboard
            )
        else:
            await self.bot.send_message(
                chat_id=message.chat.id, text=WELCOME, reply_markup=keyboard
            )


@asynccontextmanager
async def run_telegram(app: FastAPI, assets: Path | None) -> AsyncIterator[None]:
    app.state.telegram = None
    url = urlsplit(settings.webapp_url)
    if (
        not settings.bot_token
        or settings.bot_token.startswith("0000000000:")
        or url.scheme != "https"
        or not url.netloc
    ):
        yield
        return

    try:
        telegram = TelegramLaunch(assets)
    except TokenValidationError:
        logger.warning("Telegram setup skipped: invalid bot token")
        yield
        return

    app.state.telegram = telegram
    setup = asyncio.create_task(telegram.configure())
    try:
        yield
    finally:
        setup.cancel()
        with suppress(asyncio.CancelledError):
            await setup
        await telegram.bot.session.close()


@router.get("/api/telegram/launch")
async def launch_status(request: Request) -> dict:
    telegram = request.app.state.telegram
    if telegram is None:
        return {"enabled": False}
    return {
        "enabled": True,
        "bot_username": telegram.username,
        "menu_ready": telegram.menu_ready,
        "welcome_ready": telegram.webhook_ready,
        "logo_status": telegram.logo_status,
    }


class AssetPilotRequest(BaseModel):
    claim: str = Field(max_length=80)
    init_data: str = Field(max_length=8192)


@router.post("/api/telegram/asset-pilot150", include_in_schema=False)
async def permit_asset_pilot(body: AssetPilotRequest) -> JSONResponse:
    if not settings.enable_asset_pilot150 or not body.claim:
        raise HTTPException(404)
    identity = verify_telegram_init_data(body.init_data, settings.bot_token)
    if not valid_claim(settings.bot_token, identity["tg_id"], body.claim):
        raise HTTPException(403)
    return JSONResponse({"allowed": True}, headers={"Cache-Control": "no-store"})


@router.post(WEBHOOK_PATH, include_in_schema=False)
async def telegram_webhook(request: Request) -> dict[str, bool]:
    telegram = request.app.state.telegram
    provided = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if telegram is None or not hmac.compare_digest(provided.encode(), telegram.webhook_secret.encode()):
        raise HTTPException(status_code=403)

    try:
        update = Update.model_validate_json(await request.body())
    except ValidationError as exc:
        raise HTTPException(status_code=400) from exc
    try:
        await telegram.welcome(update)
    except TelegramAPIError as exc:
        logger.warning("Telegram welcome delivery failed: %s", type(exc).__name__)
        raise HTTPException(status_code=502) from exc
    return {"ok": True}

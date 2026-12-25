from __future__ import annotations

import logging
import os

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.api.routers.shron_030_router import router as story_router
from app.api.sparks_153 import router as sparks_153_router
from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.hunt_087 import router as hunt_087_router
from app.api.bestiary_084 import router as bestiary_084_router
from app.api.hut import router as hut_router
from app.api.needs_170 import router as needs_170_router
from app.domains.hut import needs170
from app.api.crafting import router as crafting_router
from app.api.combat_061 import router as combat_061_router
from app.api.mire_063 import router as mire_063_router
from app.api.ridge_067 import router as ridge_067_router
from app.api.grave_173 import router as grave_173_router
from app.api.memory_175 import router as memory_175_router
from app.api.starosta_177 import router as starosta_177_router
from app.api.shrine_178 import router as shrine_178_router
from app.api.leshy_179 import router as leshy_179_router
from app.api.rune_193 import router as rune_193_router
from app.api.voices_072 import router as voices_072_router
from app.api.night import router as night_router
from app.api.ws_hut import router as ws_hut_router
from app.api.coop_156 import router as coop_156_router
from app.api.chronicle_158 import router as chronicle_158_router
from app.api.coop_battle_157 import router as coop_battle_157_router
from app.domains.world import coop156, adventure164
from app.bot.feedback151 import feedback_invite
from app.bot.telegram import router as telegram_router, run_telegram
from app.core.config import settings
from app.core.static_assets import BuildAssets, client_cache_policy
from app.core.database import engine, AsyncSessionLocal
from app.core.game_data import game_data_manager
from app.domains.narrative.handlers import register_domain_handlers
from app.domains.world import mire063, floor172, grave173, floor174, memory175, floor176, starosta177, shrine178, leshy179, rune193, floor194
from app.scheduler.msk_cycle import msk_scheduler, restore_msk_cycle

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    mire_readiness()  # Fail an invalid opt-in before watcher/scheduler/Telegram startup.
    if settings.owner_reset211a_telegram_id or settings.enable_owner_reset211a or settings.enable_owner_reset211b or settings.legacy155_enabled or coop156.stories() or settings.enable_coop157 or settings.enable_chronicle158 or settings.enable_decision_memory196:
        await ready()
    await game_data_manager.reload(trigger="startup")
    if not rune193.enabled() and settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await rune193.evacuate_all(db)
    if not leshy179.enabled() and settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await leshy179.evacuate_all(db)
    if not shrine178.enabled() and settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await shrine178.evacuate_all(db)
    if not starosta177.enabled() and settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await starosta177.evacuate_all(db)
    if settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await floor194.evacuate_all(db)
    if not floor176.enabled() and settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await floor176.evacuate_all(db)
    if not memory175.enabled() and settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await memory175.evacuate_all(db)
    if not floor174.enabled() and settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await floor174.evacuate_all(db)
    if not settings.enable_floor172 and settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await floor172.evacuate_all(db)
    if not settings.enable_grave173 and settings.app_env.lower() == "production":
        async with AsyncSessionLocal() as db:
            await grave173.evacuate_all(db)
    if settings.game_data_auto_watch:
        await game_data_manager.start_watcher(interval_sec=settings.game_data_watch_interval_sec)
    if settings.app_env.lower() == "production" and settings.bot_token:
        await restore_msk_cycle()
    register_domain_handlers()
    msk_scheduler.start()
    assets = static_dist / "assets" if static_dist is not None else None
    try:
        async with run_telegram(_app, assets):
            yield
    finally:
        msk_scheduler.stop()
        await game_data_manager.stop_watcher()
        await engine.dispose()


app = FastAPI(
    title="Схрон — Slavic Survival Idle RPG Backend",
    version="0.8.47",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(story_router)
app.include_router(sparks_153_router)
from app.api.owner_reset211a import router as owner_reset_router
app.include_router(owner_reset_router)
app.include_router(admin_router)
app.include_router(auth_router)
app.include_router(hunt_087_router)
app.include_router(bestiary_084_router)
app.include_router(hut_router)
app.include_router(needs_170_router)
app.include_router(crafting_router)
if settings.app_env.lower() in {"development","test"}:
    app.include_router(combat_061_router)
app.include_router(mire_063_router)
app.include_router(ridge_067_router)
app.include_router(grave_173_router)
app.include_router(memory_175_router)
app.include_router(starosta_177_router)
app.include_router(shrine_178_router)
app.include_router(leshy_179_router)
app.include_router(rune_193_router)
app.include_router(voices_072_router)
app.include_router(night_router)
app.include_router(ws_hut_router)
app.include_router(coop_156_router)
app.include_router(coop_battle_157_router)
app.include_router(chronicle_158_router)
app.include_router(telegram_router)


def mire_readiness() -> dict[str, str | bool]:
    scope = mire063.binding_scope(engine.url)
    # Render may use /health rather than /ready; protect both deployment probes.
    if settings.enable_mire063_live and settings.mire063_mode in {"on","drain"} and scope != "live":
        raise HTTPException(503, "Конфигурация выпуска «Хозяин Гнилой Топи» не готова")
    enabled = scope == "live" and settings.enable_mire063_live and settings.mire063_mode == "on"
    return {"mire_story_enabled": enabled,
            "mire_story_mode": settings.mire063_mode if scope == "live" and settings.enable_mire063_live else "off"}


@app.get("/ready", tags=["system"])
async def ready() -> dict[str, str]:
    mire_readiness()
    try:
        async with engine.connect() as connection:
            revision = await connection.scalar(text("SELECT version_num FROM alembic_version"))
            if settings.enable_owner_reset211a and (settings.owner_reset211a_telegram_id <= 0 or settings.secret_key in ("", "skhron_dev_secret_key_change_in_prod")):
                raise HTTPException(503, "Защита управления персонажем не готова")
            if settings.owner_reset211a_telegram_id or settings.enable_owner_reset211a:
                if not await connection.scalar(text("SELECT to_regclass('public.shron_owner_reset211a') IS NOT NULL")):
                    raise HTTPException(503, "Защищённый архив персонажа не установлен")
                if not await connection.scalar(text("""SELECT c.relrowsecurity
                    AND NOT EXISTS (SELECT 1 FROM pg_policy p WHERE p.polrelid=c.oid)
                    AND NOT EXISTS (SELECT 1 FROM pg_roles r WHERE r.rolname IN ('anon','authenticated','service_role')
                      AND has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
                    FROM pg_class c WHERE c.oid='public.shron_owner_reset211a'::regclass""")):
                    raise HTTPException(503, "Права закрытого архива персонажа не готовы")
            if settings.enable_owner_reset211b and not settings.enable_owner_reset211a:
                raise HTTPException(503,"Повторный сброс требует основной защиты владельца")
            if settings.owner_reset211a_telegram_id or settings.enable_owner_reset211b:
                from app.domains.auth.telegram import owner_reset_history
                archive_exists=await connection.scalar(text("SELECT to_regclass('public.shron_owner_reset211b') IS NOT NULL"))
                if not archive_exists:
                    raise HTTPException(503,"Архив повторных прохождений не установлен")
                if archive_exists and not await connection.scalar(text("""
                    SELECT c.relrowsecurity
                      AND NOT EXISTS(SELECT 1 FROM pg_policy p WHERE p.polrelid=c.oid)
                      AND NOT EXISTS(SELECT 1 FROM pg_roles r WHERE r.rolname IN ('anon','authenticated','service_role')
                        AND has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
                      AND EXISTS(SELECT 1 FROM pg_trigger t WHERE t.tgrelid=c.oid AND t.tgname='shron_owner_reset211b_append' AND t.tgenabled IN ('O','A'))
                    FROM pg_class c WHERE c.oid='public.shron_owner_reset211b'::regclass
                    """)):
                    raise HTTPException(503,"Права архива повторных прохождений не готовы")
                owner=await connection.scalar(text("SELECT u.id FROM users u JOIN characters c ON c.user_id=u.id WHERE u.tg_id=:owner"),{"owner":settings.owner_reset211a_telegram_id})
                if settings.enable_owner_reset211b and owner is None:
                    raise HTTPException(503,"Учётная запись владельца не найдена")
                if owner is not None:
                    await owner_reset_history(connection,owner)
            if settings.legacy155_enabled and not await connection.scalar(text(
                    "SELECT to_regclass('public.shron_remains155') IS NOT NULL")):
                raise HTTPException(503, "Не завершена установка «Наследия погибших»")
            if coop156.stories() and not await connection.scalar(text(
                    "SELECT to_regclass('public.shron_coop156') IS NOT NULL AND "
                    "to_regclass('public.shron_coop_actor156') IS NOT NULL")):
                raise HTTPException(503, "Не завершена установка совместных историй")
            if settings.enable_coop157 and not await connection.scalar(text(
                    "SELECT to_regclass('public.shron_coop_battle157') IS NOT NULL AND "
                    "to_regclass('public.shron_coop_battle_actor157') IS NOT NULL")):
                raise HTTPException(503, "Не завершена установка совместных боёв")
            if settings.enable_decision_memory196 and not await connection.scalar(text(
                    "SELECT to_regclass('public.shron_memory196') IS NOT NULL AND "
                    "to_regclass('public.shron_memory_operation196') IS NOT NULL")):
                raise HTTPException(503, "Не завершена установка Памяти решений")
            if settings.enable_chronicle158 and not await connection.scalar(text(
                    "SELECT to_regclass('public.shron_chronicle_entry158') IS NOT NULL AND "
                    "to_regclass('public.shron_chronicle_state158') IS NOT NULL AND "
                    "to_regclass('public.shron_chronicle_epoch158') IS NOT NULL AND "
                    "to_regclass('public.shron_coop156_invitation_order158') IS NOT NULL")):
                raise HTTPException(503, "Не завершена установка летописи общины")
    except (OSError, SQLAlchemyError) as exc:
        raise HTTPException(503, "База данных недоступна") from exc
    if revision != "0004_bestiary084":
        raise HTTPException(503, "Не завершено обновление схемы базы данных")
    return {"status": "ok", "database_revision": revision}


app.middleware("http")(client_cache_policy)


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str | bool | int]:
    snapshot = game_data_manager.current
    coop_stories = coop156.stories()
    return {
        "status": "ok",
        "version": app.version,
        "commit": os.getenv("RENDER_GIT_COMMIT", ""),
        "game_data_revision": snapshot.revision_hash,
        "balance_version": snapshot.balance.meta.version,
        **mire_readiness(),
        "hunt087_accept_new": settings.hunt087_accept_new,
        "ridge_story_live": settings.enable_ridge067_live,
        "ridge_story_mode": settings.ridge067_mode if settings.enable_ridge067_live else "off",
        "voices_live": settings.enable_voices072_live,
        "five_sparks153": settings.five_sparks153_enabled,
        "legacy155": settings.five_sparks153_enabled and settings.legacy155_enabled,
        "coop156": bool(coop_stories),
        "coop157": settings.enable_coop157,
        "duo_balance159": settings.enable_coop157 and settings.enable_duo_balance159,
        "gear160": settings.enable_gear160,
        "preparation166": settings.enable_gear160 and settings.enable_preparation166,
        "peddler168": settings.enable_peddler168,
        "needs170": needs170.enabled(),
        "floor172": settings.enable_floor172,
        "floor174": floor174.enabled(),
        "memory175": memory175.enabled(),
        "floor176": floor176.enabled(),
        "floor194": floor194.enabled(),
        "floor194Charge": floor194.charge_enabled(),
        "starosta177": starosta177.enabled(),
        "shrine178": shrine178.enabled(),
        "leshy179": leshy179.enabled(),
        "rune193": rune193.enabled(),
        "grave173": settings.enable_grave173,
        "traits169": settings.enable_traits169 and settings.enable_equipment160 and settings.enable_gear160,
        "equipment160": settings.enable_equipment160,
        "chronicle158": settings.enable_chronicle158,
        "decisionMemory196": settings.enable_decision_memory196,
        "ownerReset211a": settings.enable_owner_reset211a and settings.owner_reset211a_telegram_id > 0,
        "ownerReset211b": settings.enable_owner_reset211b and settings.enable_owner_reset211a and settings.owner_reset211a_telegram_id > 0,
        "coop156_adventures": len(coop_stories),
        "adventure164": adventure164.enabled(),
        "adventure164_stories": len(adventure164.catalogue()) if adventure164.enabled() else 0,
    }


app_root = Path(__file__).resolve().parents[1]
static_dist = next(
    (
        candidate
        for candidate in (app_root / "frontend_dist", app_root.parent / "frontend" / "dist")
        if (candidate / "index.html").is_file()
    ),
    None,
)
if static_dist is not None:
    app.mount("/assets", BuildAssets(static_dist), name="assets")

    @app.get("/asset-delivery147.js", include_in_schema=False)
    async def asset_worker147() -> FileResponse:
        worker = static_dist / "asset-delivery147.js"
        if not worker.is_file():
            raise HTTPException(404, "Asset worker unavailable")
        return FileResponse(worker, media_type="application/javascript", headers={"Cache-Control": "no-store"})

    @app.get("/asset-pilot150.js", include_in_schema=False)
    async def asset_worker150() -> FileResponse:
        worker = static_dist / "asset-pilot150.js"
        if not settings.enable_asset_pilot150 or not worker.is_file():
            raise HTTPException(404)
        return FileResponse(worker, media_type="application/javascript", headers={"Cache-Control": "no-store"})

    @app.get("/")
    async def serve_index():
        pilot147 = (static_dist / ".vite" / "asset-edge147").is_file()
        feedback = feedback_invite(settings.feedback_telegram_url)
        if pilot147 or feedback:
            from fastapi.responses import HTMLResponse
            index = (static_dist / "index.html").read_text(encoding="utf-8")
            if pilot147:
                index = index.replace('<html lang="ru">', '<html lang="ru" data-asset-edge147="on">', 1)
            if feedback:
                index = index.replace("</head>", f'<meta name="shron-feedback" content="{feedback}">\n</head>', 1)
            return HTMLResponse(index)
        return FileResponse(static_dist / "index.html")

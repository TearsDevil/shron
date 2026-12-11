from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.hut import router as hut_router
from app.bot.telegram import router as telegram_router, run_telegram
from app.core.config import settings
from app.core.game_data import game_data_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    await game_data_manager.reload(trigger="startup")
    if settings.game_data_auto_watch:
        await game_data_manager.start_watcher(interval_sec=settings.game_data_watch_interval_sec)
    assets = static_dist / "assets" if static_dist is not None else None
    try:
        async with run_telegram(_app, assets):
            yield
    finally:
        await game_data_manager.stop_watcher()


app = FastAPI(
    title="Схрон — Slavic Survival Idle RPG Backend",
    version="0.0.1",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(admin_router)
app.include_router(auth_router)
app.include_router(hut_router)
app.include_router(telegram_router)


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    snapshot = game_data_manager.current
    return {
        "status": "ok",
        "game_data_revision": snapshot.revision_hash,
        "balance_version": snapshot.balance.meta.version,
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
    app.mount("/assets", StaticFiles(directory=str(static_dist / "assets")), name="assets")

    @app.get("/")
    async def serve_index() -> FileResponse:
        return FileResponse(static_dist / "index.html")

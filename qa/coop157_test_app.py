"""Loopback-only signed browser harness; never used by the production binary."""
from pathlib import Path
import os

from app.core.config import settings
from app.core.database import engine
from app.domains.combat import coop_battle157
from app.main import app  # noqa: F401

assert settings.app_env == "development" and settings.enable_coop157
assert settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_mire063_coop157"
assert not engine.url.query
if path := os.getenv("SHRON_COOP157_CLOCK"):
    normal = coop_battle157.clock
    f = Path(path)
    coop_battle157.clock = lambda: normal() + (int(f.read_text()) if f.exists() else 0)

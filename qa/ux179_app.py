"""Disposable UX179 test server. Deterministic daytime so the real merchant
screen is available regardless of CI execution hour. Only the hut clock is
pinned, not random encounters or reward calculations.
"""
from datetime import datetime, timezone
from app.core.config import settings
from app.core.database import engine
from app.domains.hut import service
assert settings.app_env == 'development' and settings.bot_token == '123456:LOCAL_TEST_BOT'
assert engine.url.host == '127.0.0.1' and engine.url.database == 'shron_mire063_ridge067' and not engine.url.query
real_cycle=service.compute_msk_cycle

def daytime(now_utc=None):
    return real_cycle(now_utc or datetime(2026,12,8,12,tzinfo=timezone.utc))
service.compute_msk_cycle=daytime
from app.main import app

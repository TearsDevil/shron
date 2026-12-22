"""Disposable QA server with explicit test day; never import in production."""
from datetime import datetime, timezone
from pathlib import Path
import os
from app.core.config import settings
from app.core.database import engine

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_ui096" and not engine.url.query
clock = Path(os.environ["SHRON168_TEST_CLOCK"])
assert clock.resolve().is_relative_to(Path("/tmp"))
from app.domains.hut import service
real_cycle = service.compute_msk_cycle

def test_cycle(now_utc=None):
    return real_cycle(now_utc or datetime.fromisoformat(clock.read_text().strip()).astimezone(timezone.utc))

service.compute_msk_cycle = test_cycle
from app.main import app  # noqa: E402 — app must see the isolated test clock

@app.post("/__qa/peddler168/midnight")
async def advance_midnight():
    from app.scheduler.msk_cycle import process_midnight_phase_switch
    await process_midnight_phase_switch(notify=False)
    return {"ok": True}

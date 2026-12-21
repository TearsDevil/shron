"""Fast local-only demo catalogue; not imported by Docker or the game."""
import json
import os
from pathlib import Path

from app.core.config import settings
from app.core.database import engine
from app.domains.world import coop156_content
from app.main import app  # noqa: F401

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert settings.enable_coop156
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_coop156" and not engine.url.query
if os.getenv("SHRON_COOP156_RELEASE_CONTENT") == "1":
    assert len(coop156_content.catalogue()) in {6, 30}, "no complete release pack"
else:
    story = json.loads((Path(__file__).resolve().parents[1] / "backend/tests/fixtures/coop156_pilot.json").read_text())
    coop156_content.catalogue = lambda: {story["id"]: story}

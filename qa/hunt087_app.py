"""Isolated test application: fix only the track roll; all game commands are real."""
from app.core.config import settings
from app.core.database import engine
from app.domains.world import ridge067

assert settings.bot_token == "123456:LOCAL_TEST_BOT" and ridge067.isolated(engine.url)
from app.api import hunt_087  # noqa: E402
from app.main import app  # noqa: E402

# Ensure the smoke route finds its selected opponent rather than a random side event.
hunt_087.randbelow = lambda n: n - 1

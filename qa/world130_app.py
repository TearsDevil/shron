"""Fixed atmospheric clock on the signed, disposable localhost QA application only."""
from hunt088_app import app
from app.domains.world import weather130

# hunt088_app verifies both the isolated PostgreSQL target and synthetic bot.
weather130.conditions = lambda now=None: weather130.Conditions("night", "fog", 720, 2_000_009)

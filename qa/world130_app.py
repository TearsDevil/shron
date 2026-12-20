"""Controlled atmospheric clock on the disposable localhost QA application only."""
from typing import Literal

from hunt088_app import app
from app.domains.world import weather130

# hunt088_app verifies both isolated PostgreSQL and the synthetic bot. This file
# is not copied into the runtime image. The test clock never mutates a save.
fixtures = {
    "night": weather130.Conditions("night", "fog", 5, 2_000_009),
    "dawn": weather130.Conditions("dawn", "storm", 5, 2_000_010),
}
active = fixtures["night"]
weather130.conditions = lambda now=None: active


@app.post("/_qa/weather130/{part}")
async def qa_weather130(part: Literal["night", "dawn"]):
    global active
    active = fixtures[part]
    return active.public()

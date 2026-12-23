"""Isolated test fixture: reuse completed prior chapter fixture, then mark
the already-tested VII chapter as complete. No VIII decisions or loot injected."""
import asyncio,sys
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import ridge067,shrine178
from app.models.game import Character
assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert ridge067.isolated(engine.url)
async def run():
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).where(Character.id==UUID(sys.argv[1])))
        assert char and shrine178.eligible(char.narrative)
        raw=dict(char.narrative)
        saved=shrine178.initial(raw)
        saved.update(step="complete",ending=next(iter(shrine178.endings())),rewarded=True,leshyInquiryRight=True,
                     away=False,completedStages=list(shrine178.scenes()),
                     clues=list(shrine178.catalogue()["required_clues"]))
        raw[shrine178.KEY]=saved
        char.narrative=raw
        await db.commit()
asyncio.run(run())

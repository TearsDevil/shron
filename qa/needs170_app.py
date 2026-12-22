"""Disposable signed QA. Clock/advance only; all gameplay uses native handlers."""
from pathlib import Path
import os
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import engine, AsyncSessionLocal
from app.domains.world import ridge067
from app.domains.hut import needs170
from app.models.game import Hut

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and not engine.url.query
assert engine.url.database == "shron_ui096" or ridge067.isolated(engine.url)
clock = Path(os.environ["SHR170_QA_CLOCK"])
assert clock.resolve().is_relative_to(Path("/tmp")) or (os.getenv("CI") == "true" and clock.resolve().is_relative_to(Path(os.environ["RUNNER_TEMP"])))
needs170.now = lambda: int(clock.read_text())
# Test the same settlement time at consumption; native bed cooldown, actual
# character stamina/health and receipt calculations still use real time.
real_nap = needs170.apply_nap
def test_nap(hut,char,raw,stamp,action):
    return real_nap(hut,char,raw,needs170.now(),action)
needs170.apply_nap = test_nap
from app.main import app

@app.post("/__qa/needs170/advance/{hut_id}")
async def advance(hut_id: UUID):
    async with AsyncSessionLocal() as db:
        hut = await db.scalar(select(Hut).where(Hut.id == hut_id).with_for_update())
        assert hut and hut.name=="Изба QA170"
        changed = await needs170.advance(db, hut, needs170.now())
        await db.commit()
    if changed:
        await needs170.broadcast(hut_id)
    return {"changed":changed}

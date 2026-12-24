"""179C prior-save appearance fixture; no VIII state/gear/loot changes.
Only explicit permitted saved preset identity on isolated signed characters.
"""
import asyncio,sys
from uuid import UUID
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import ridge067,shrine178
from app.models.game import Character
assert settings.app_env=='development' and settings.bot_token=='123456:LOCAL_TEST_BOT'
assert ridge067.isolated(engine.url) and engine.url.host=='127.0.0.1' and not engine.url.query
cid,preset=UUID(sys.argv[1]),sys.argv[2]
assert preset in {'preset_m_wanderer_0','preset_m_hunter_0','preset_f_scout_0','preset_f_craftsman_0','preset_f_fisher_0','preset_m_guardsman_0'}
async def main():
    async with AsyncSessionLocal() as db:
        c=await db.get(Character,cid)
        assert c and shrine178.complete(shrine178.saved(c.narrative)) and 'leshy179' not in c.narrative
        assert c.gender.value==('FEMALE' if preset.startswith('preset_f_') else 'MALE')
        c.appearance={**(c.appearance or {}),'preset':preset}
        await db.commit()
    await engine.dispose()
asyncio.run(main())

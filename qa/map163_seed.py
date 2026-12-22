"""Populate the disposable signed map QA hero with a known material."""
import asyncio
import sys
import runpy
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import ridge067
from app.models.game import Character, HutRoom, Item, ItemCategory, ItemRarity, User

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and ridge067.isolated(engine.url) and not engine.url.query
assert int(sys.argv[2]) in {320,390}
# Reuse deterministic first-path fixture (never a production account).
runpy.run_path("qa/journey094_seed.py",run_name="__main__")

async def seed():
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).join(User,User.id==Character.user_id)
                             .where(Character.id==UUID(sys.argv[1]),User.tg_id==1700940000+int(sys.argv[2])))
        assert char and not char.bestiary084
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        assert room
        room.is_unlocked=True
        room.stations={"workbench":1}
        db.add(Item(hut_id=char.hut_id,owner_char_id=char.id,template_code="dry_branch",
                    category=ItemCategory.RESOURCE,quantity=3,quality_score=50,durability=50,
                    max_durability=50,rarity=ItemRarity.COMMON,genetics={"custom_name":"Сухой сук"}))
        await db.commit()
    await engine.dispose()

asyncio.run(seed())

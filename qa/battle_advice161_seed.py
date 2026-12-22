"""Disposable signed hunter; real combat commands, weak kit to exercise post-defeat advice."""
import asyncio
import sys
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import ridge067
from app.models.game import Character, Item, User
assert settings.bot_token == "123456:LOCAL_TEST_BOT" and ridge067.isolated(engine.url)
assert sys.argv[2] == "320"
# Reuse the pre-existing isolated hunter fixture; this file never touches live saves.
import hunt087_seed
async def adjust():
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(Character.id==UUID(sys.argv[1]),User.tg_id==1700870320))
        assert char and not char.bestiary084
        char.hp=3
        char.stamina=80
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.equipped_slot=="MAIN_HAND"))).all():
            if item.template_code=="hunter_spear":item.durability=1
        await db.commit()
    await engine.dispose()
asyncio.run(adjust())

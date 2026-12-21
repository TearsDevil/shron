"""Small signed chest fixture. This script refuses to alter any other DB or hero."""
import asyncio
import sys
import time
from uuid import UUID

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.models.game import Character, CharacterStatus, Item, ItemCategory, User
from sqlalchemy import select

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_chest153" and not engine.url.query


async def run() -> None:
    async with AsyncSessionLocal() as db:
        character = await db.scalar(
            select(Character).join(User, User.id == Character.user_id).where(
                Character.id == UUID(sys.argv[1]), User.tg_id == 1701530001
            )
        )
        assert character and not character.narrative
        character.onboarding_step = 5
        character.customization_completed = True
        character.status = CharacterStatus.IDLE
        character.room_location = "izba"
        character.pos_x, character.pos_y = 416 / 540, 753 / 960
        character.narrative = {
            "version": "0.3.0", "resident": True, "room": "izba",
            "position": [416, 753], "revision": 0, "rest": int(time.time()),
            "narrative": {"chapter_completed": True, "active_stage": 8,
                          "completed_stages": list(range(1, 9)), "server_flags": ["first_night_survived"]},
        }
        for code, count, category in (
            ("dry_branch", 2, ItemCategory.RESOURCE), ("rags", 3, ItemCategory.RESOURCE),
            ("ash_dust", 4, ItemCategory.RESOURCE), ("knotted_cudgel", 1, ItemCategory.WEAPON)
        ):
            db.add(Item(owner_char_id=character.id, hut_id=character.hut_id, category=category,
                        template_code=code, quantity=count, quality_score=100, durability=80, max_durability=100))
        await db.commit()
    await engine.dispose()


asyncio.run(run())

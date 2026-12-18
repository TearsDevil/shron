"""Synthetic signed technical fixture, never a natural gameplay proof."""
import asyncio
import os
import re
import sys
import time
from urllib.parse import urlsplit
from uuid import UUID

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from app.models.game import Character, CharacterGender, Item, ItemCategory, User


async def seed():
    target = os.environ["DATABASE_URL"]
    url = urlsplit(target)
    assert url.hostname == "127.0.0.1" and not url.query
    assert re.fullmatch(r"/shron_release064_tech_e6_(old|candidate|warm)", url.path)
    assert os.environ.get("APP_ENV") == "production"
    assert os.environ.get("BOT_TOKEN") == "123456:LOCAL_TEST_BOT"
    db = create_async_engine(target)
    try:
        async with async_sessionmaker(db)() as session:
            character = await session.get(Character, UUID(sys.argv[1]))
            user = await session.get(User, character.user_id)
            assert 1700659000 < user.tg_id < 1700663000 and not character.narrative
            character.onboarding_step = 5
            character.customization_completed = True
            character.gender = CharacterGender.FEMALE
            character.appearance = {**character.appearance, "preset": "preset_f_herbalist_0"}
            character.narrative = {
                "version": "0.3.0", "resident": True, "room": "izba", "road_count": 2, "rest": int(time.time()),
                "narrative": {"chapter_completed": True, "active_stage": 8,
                    "completed_stages": list(range(1, 9)), "server_flags": ["first_night_survived"]},
                "mire060": {"state": "goal", "attempt": 1, "clue": True, "outcome": "A_FULL",
                    "receipt": {"mireOutcome": "A_FULL"}},
            }
            for code, label, category, slot in (
                ("knotted_cudgel", "Суковатая дубина", ItemCategory.WEAPON, "MAIN_HAND"),
                ("bark_buckler", "Окованный щиток", ItemCategory.ARMOR, "OFF_HAND"),
            ):
                session.add(Item(owner_char_id=character.id, hut_id=character.hut_id, template_code=code,
                                 category=category, equipped_slot=slot, quantity=1, quality_score=50,
                                 max_durability=35,durability=35, genetics={"custom_name":label}))
            await session.commit()
    finally:
        await db.dispose()


if __name__ == "__main__":
    asyncio.run(seed())

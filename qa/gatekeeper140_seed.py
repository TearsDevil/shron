"""Isolated discovered-boss checkpoint for the signed 0.7.33 browser smoke."""
import asyncio
import os
import sys
import time
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from app.models.game import Character, CharacterGender, Item, ItemCategory, User

async def main():
    # A discovered checkpoint, not a forged battle result; all turns, HP
    # thresholds, reload, and the story reward use the real API below.
    from app.domains.world import mire063
    from app.models.game import CharacterStatus
    url = os.environ["DATABASE_URL"]
    d = urlparse(url)
    assert d.hostname == "127.0.0.1" and d.path == "/shron_release064_tech_gate140" and not d.query
    assert os.environ.get("APP_ENV") == "production" and os.environ.get("BOT_TOKEN") == "123456:LOCAL_TEST_BOT"
    ident = UUID(sys.argv[1])
    stack = create_async_engine(url)
    try:
        async with async_sessionmaker(stack)() as db:
            char = await db.get(Character, ident)
            user = await db.get(User, char.user_id)
            assert user.tg_id in {1701400390, 1701400320} and not char.narrative
            char.onboarding_step = 5
            char.customization_completed = True
            char.gender = CharacterGender.MALE
            char.appearance = {**char.appearance, "preset": "preset_m_wanderer_0"}
            char.hp = char.max_hp
            char.stamina = char.max_stamina
            char.status = CharacterStatus.IDLE
            s = mire063.initial()
            s.update(status="investigation", episode="sluice", discovered=True,
                     clues=list(mire063.REQUIRED), defeated=["bog_wraith"], optional=["hidden_order"])
            char.narrative = {
                "version": "0.3.0", "resident": True, "room": "izba", "road_count": 2, "rest": int(time.time()),
                "narrative": {"chapter_completed": True, "active_stage": 8, "completed_stages": list(range(1,9)),
                              "server_flags": ["first_night_survived"]},
                "mire060": {"state": "goal", "attempt": 1, "clue": True, "outcome": "A_FULL",
                            "receipt": {"mireOutcome": "A_FULL"}},
                mire063.KEY: s,
            }
            for code, category, slot in (
                ("hunter_spear", ItemCategory.WEAPON, "MAIN_HAND"),
                ("bark_buckler", ItemCategory.ARMOR, "OFF_HAND"),
            ):
                db.add(Item(owner_char_id=ident, hut_id=char.hut_id, template_code=code, category=category,
                            equipped_slot=slot, quantity=1, quality_score=100, durability=100, max_durability=100))
            await db.commit()
    finally:
        await stack.dispose()


if __name__ == "__main__":
    asyncio.run(main())

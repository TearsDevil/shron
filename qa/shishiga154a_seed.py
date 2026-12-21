"""Install a pre-cart encounter checkpoint for a newly signed test hero only."""
import asyncio
import sys
import time
from uuid import UUID

from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.models.game import Character, CharacterGender, User

MODES = {"victory": 1715410001, "retreat": 1715410002, "escape": 1715410003}
assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_shishiga154a" and not engine.url.query


async def seed():
    hero_id, mode = UUID(sys.argv[1]), sys.argv[2]
    async with AsyncSessionLocal() as db:
        character = await db.scalar(select(Character).join(User, User.id == Character.user_id)
                                    .where(Character.id == hero_id, User.tg_id == MODES[mode]))
        assert character and not character.narrative, "Only a new signed QA account may be seeded"
        male = mode == "victory"
        character.name = "Яромир" if male else "Мирослава" if mode == "retreat" else "Ива"
        character.customization_completed = True
        character.gender = CharacterGender.MALE if male else CharacterGender.FEMALE
        character.appearance = {"preset": "preset_m_hunter_0" if male else "preset_f_scout_0", "customized": True}
        character.hp = 5 if mode == "escape" else character.max_hp
        character.stamina = character.max_stamina
        character.narrative = {
            "version": "0.3.0", "room": "izba", "position": [185, 765], "revision": 0,
            "rest": int(time.time()),
            "edge": {"visited": ["starosta_cart"], "bag": {}, "key": False, "event": "overturned_cart_shishiga"},
            "narrative": {"chapter_completed": False, "active_stage": 3, "completed_stages": [1, 2],
                          "server_flags": ["onboarding142"]},
        }
        await db.commit()
    await engine.dispose()


asyncio.run(seed())

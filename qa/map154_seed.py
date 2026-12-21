"""Install a two-player public-presence checkpoint only in a local disposable DB."""
import asyncio
import json
import sys
import time
from uuid import UUID

from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.models.game import Character, CharacterGender, CharacterStatus, Item, ItemCategory, User

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_map154" and not engine.url.query
ID_M, ID_F = 1701540001, 1701540002


async def seed():
    players = {}
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(
            select(Character, User).join(User, User.id == Character.user_id)
            .where(Character.id.in_([UUID(v) for v in sys.argv[1:]]))
        )).all()
        assert {account.tg_id for _, account in rows} == {ID_M, ID_F}
        assert len({str(char.hut_id) for char, _ in rows}) == 1
        for char, account in rows:
            assert not char.narrative, "Only new disposable characters may be seeded"
            female = account.tg_id == ID_F
            position = (416, 753) if female else (241, 712)
            code = "hunter_spear" if female else "knotted_cudgel"
            preset = "preset_f_scout_0" if female else "preset_m_guardsman_0"
            char.name = "Мирослава" if female else "Яромир"
            char.onboarding_step = 5
            char.customization_completed = True
            char.gender = CharacterGender.FEMALE if female else CharacterGender.MALE
            char.appearance = {"preset": preset, "customized": True}
            char.status = CharacterStatus.IDLE
            char.has_chill = False
            char.room_location = "izba"
            char.hp, char.stamina = 92, 83
            char.pos_x, char.pos_y = position[0] / 540, position[1] / 960
            char.narrative = {
                "version": "0.3.0", "resident": True, "room": "izba", "position": list(position),
                "revision": 0, "rest": int(time.time()), "road_count": 1,
                "narrative": {"chapter_completed": True, "active_stage": 8, "completed_stages": list(range(1,9)),
                              "server_flags": ["first_night_survived"]},
            }
            db.add(Item(owner_char_id=char.id, hut_id=char.hut_id, category=ItemCategory.WEAPON,
                        template_code=code, equipped_slot="MAIN_HAND", quantity=1, quality_score=100,
                        durability=70, max_durability=100))
            players["female" if female else "male"] = {
                "id": str(char.id), "name": char.name, "preset": preset, "weapon": code,
                "gender": char.gender.value,
            }
        await db.commit()
    await engine.dispose()
    print(json.dumps(players, ensure_ascii=False))


asyncio.run(seed())

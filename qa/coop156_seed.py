"""Seed exactly three disposable signed players at the end of onboarding."""
import asyncio
import json
import sys
import time
from uuid import UUID

from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.models.game import Character, CharacterGender, CharacterStatus, User

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_coop156" and not engine.url.query
names = {1701560011: "Яромир", 1701560012: "Мирослава", 1701560013: "Молчун"}


async def seed():
    players = {}
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(
            select(Character, User).join(User, User.id == Character.user_id)
            .where(Character.id.in_([UUID(v) for v in sys.argv[1:]]))
        )).all()
        assert {a.tg_id for _, a in rows} == set(names)
        assert len({c.hut_id for c, _ in rows}) == 1
        for char, account in rows:
            assert not char.narrative, "QA may only seed newly created accounts"
            female = account.tg_id == 1701560012
            char.name = names[account.tg_id]
            char.customization_completed = True
            char.onboarding_step = 5
            char.gender = CharacterGender.FEMALE if female else CharacterGender.MALE
            char.appearance = {"preset": "preset_f_scout_0" if female else "preset_m_guardsman_0", "customized": True}
            char.status, char.room_location = CharacterStatus.IDLE, "izba"
            char.hp, char.stamina, char.has_chill = 92, 83, False
            char.narrative = {"version": "0.3.0", "resident": True, "room": "izba", "position": [185, 765],
                "revision": 0, "rest": int(time.time()), "road_count": 1,
                "narrative": {"chapter_completed": True, "active_stage": 8, "completed_stages": list(range(1,9)),
                              "server_flags": ["first_night_survived"]}}
            players[account.tg_id] = {"id": str(char.id), "name": char.name}
        await db.commit()
    await engine.dispose()
    print(json.dumps(players, ensure_ascii=False))


asyncio.run(seed())

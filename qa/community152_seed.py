"""Named two-player QA checkpoint; never connected to production."""
import asyncio
import json
import sys
import time
from uuid import UUID

from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character, CharacterGender, CharacterStatus, HutRoom, Item, ItemCategory, User

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_community152" and not engine.url.query
ID_M, ID_F = 1701520001, 1701520002


async def main():
    data = {}
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(Character, User).join(User, User.id == Character.user_id)
                                .where(Character.id.in_([UUID(v) for v in sys.argv[1:]])))).all()
        assert {u.tg_id for _, u in rows} == {ID_M, ID_F}
        assert len({c.hut_id for c, _ in rows}) == 1, "Fresh QA residents should share the allocated home"
        for c, u in rows:
            assert not c.narrative, "Do not replace an existing QA session"
            female = u.tg_id == ID_F
            position = (416, 753) if female else (241, 712)
            assert LIVING_IZBA_NAVMESH.is_point_walkable(position)
            c.name = "Мирослава" if female else "Яромир"
            c.onboarding_step = 5
            c.customization_completed = True
            c.gender = CharacterGender.FEMALE if female else CharacterGender.MALE
            c.appearance = {"preset": "preset_f_scout_0" if female else "preset_m_guardsman_0", "customized": True}
            c.status = CharacterStatus.IDLE
            c.has_chill = False
            c.room_location = "izba"
            c.pos_x, c.pos_y = position[0] / 540, position[1] / 960
            c.narrative = {
                "version": "0.3.0", "resident": True, "room": "izba", "position": list(position),
                "revision": 0, "rest": int(time.time()), "road_count": 1,
                "narrative": {"chapter_completed": True, "active_stage": 8, "completed_stages": list(range(1,9)),
                              "server_flags": ["first_night_survived"]},
            }
            weapon = Item(owner_char_id=c.id, hut_id=c.hut_id, category=ItemCategory.WEAPON,
                          template_code="hunter_spear" if female else "knotted_cudgel",
                          equipped_slot="MAIN_HAND", quantity=1, quality_score=100, durability=80, max_durability=100)
            db.add(weapon)
            shield = None
            if not female:
                shield = Item(owner_char_id=c.id, hut_id=c.hut_id, category=ItemCategory.ARMOR,
                              template_code="bark_buckler", equipped_slot="OFF_HAND", quantity=1,
                              quality_score=100, durability=70, max_durability=100)
                db.add(shield)
            await db.flush()
            data["female" if female else "male"] = {"id": str(c.id), "name": c.name, "preset": c.appearance["preset"],
                "weapon": weapon.template_code, "shieldId": str(shield.id) if shield else None}
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id == rows[0][0].hut_id, HutRoom.room_code == "cellar_1"))
        assert room is not None
        room.is_unlocked = True
        await db.commit()
    await engine.dispose()
    print(json.dumps(data, ensure_ascii=False))


asyncio.run(main())

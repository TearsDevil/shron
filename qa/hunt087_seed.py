"""Prepare synthetic chapter checkpoints for a short isolated hunt browser test."""
import asyncio
import sys
import time
from uuid import UUID

from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import mire063, ridge067
from app.models.game import Character, Item, ItemCategory, User

assert settings.bot_token == "123456:LOCAL_TEST_BOT" and ridge067.isolated(engine.url)
width = int(sys.argv[2])
assert width in {320, 390, 402}
actor = 1700870000 + width

async def main():
    async with AsyncSessionLocal() as db:
        char = await db.scalar(
            select(Character).join(User, User.id == Character.user_id)
            .where(Character.id == UUID(sys.argv[1]), User.tg_id == actor)
        )
        assert char and not char.bestiary084
        char.onboarding_step = 5
        now = int(time.time())
        ridge = ridge067.initial("restore")
        ridge.update(step="complete", choice="silent", bossDefeated=True, rewardGranted=True)
        char.narrative = {
            "version": "0.3.0", "resident": True, "room": "izba", "road_count": 8,
            "position": [185, 765], "revision": 0, "rest": now,
            "narrative": {"chapter_completed": True, "active_stage": 8, "completed_stages": list(range(1,9)),
                          "server_flags": ["first_night_survived"]},
            "mire060": {"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL",
                        "receipt":{"mireOutcome":"A_FULL"}},
            mire063.KEY: {**mire063.initial(), "readyForNext": True, "atHut": True,
                          "status": "complete", "decision": "restore",
                          "defeated": [mire063.BOSS], "rewardStatus": "granted"},
            ridge067.KEY: ridge,
        }
        for item, name, category, qty, slot, cap in (
            ("hunter_spear","Копьё межи",ItemCategory.WEAPON,1,"MAIN_HAND",55),
            ("hide_coat","Куртка ходока",ItemCategory.ARMOR,1,"BODY",55),
            ("field_wrap","Лыковая повязка",ItemCategory.CONSUMABLE,3,None,0),
            ("dry_branch","Сухой сук",ItemCategory.RESOURCE,4,None,0),
            ("bast","Лыко",ItemCategory.RESOURCE,4,None,0),
        ):
            db.add(Item(hut_id=char.hut_id, owner_char_id=char.id, template_code=item, category=category, quantity=qty,
                        genetics={"custom_name":name}, equipped_slot=slot, quality_score=55,
                        durability=cap,max_durability=cap))
        await db.commit()
    await engine.dispose()

asyncio.run(main())

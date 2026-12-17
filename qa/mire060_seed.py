"""Seed only a synthetic mobile fixture on a disposable localhost database."""
import asyncio
import os
import sys
import time
import uuid
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.game import Character, Item, ItemCategory

url = urlparse(os.environ["DATABASE_URL"])
assert url.hostname in ("localhost", "127.0.0.1") and url.path == "/craft_test"
assert os.environ["BOT_TOKEN"] == "123456:LOCAL_TEST_BOT"

async def run():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    try:
        async with async_sessionmaker(engine)() as db:
            hero = await db.get(Character, uuid.UUID(sys.argv[1]))
            assert hero.name == "Ратибор Тестовый"
            hero.onboarding_step = 5
            hero.hp, hero.stamina, hero.has_chill = int(sys.argv[2]), 100, False
            hero.narrative = {"version":"0.3.0","resident":True,"room":"izba","road_count":1,"revision":0,
                "position":[185,765],"rest":int(time.time()),"narrative":{"chapter_completed":True,
                "active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]}}
            db.add(Item(owner_char_id=hero.id,hut_id=hero.hut_id,template_code="knotted_cudgel",
                        category=ItemCategory.WEAPON,quantity=1,equipped_slot="MAIN_HAND",
                        durability=50,max_durability=50,quality_score=70))
            await db.commit()
    finally:
        await engine.dispose()

asyncio.run(run())

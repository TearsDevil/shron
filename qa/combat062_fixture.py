"""Synthetic mobile fixture. Refuses any shared/non-loopback database."""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.game import Character, Item, ItemCategory, User

ITEMS = (
    ("hunter_spear", ItemCategory.WEAPON, "MAIN_HAND", 26, 38, 1),
    ("hide_coat", ItemCategory.ARMOR, "BODY", 28, 38, 1),
    ("bark_buckler", ItemCategory.ARMOR, "OFF_HAND", 57, 70, 1),
    ("field_wrap", ItemCategory.CONSUMABLE, None, 1, 1, 2),
    ("tonic", ItemCategory.CONSUMABLE, None, 1, 1, 2),
    ("trail_ration", ItemCategory.CONSUMABLE, None, 1, 1, 1),
)


async def run():
    mode, telegram_id = sys.argv[1], int(sys.argv[2])
    db_url = os.environ["DATABASE_URL"]
    db = urlparse(db_url)
    assert os.getenv("APP_ENV") == "development"
    assert os.getenv("ENABLE_COMBAT_062_INVENTORY") in {"1", "true"}
    assert db.hostname in {"127.0.0.1", "localhost", "::1"}
    assert re.fullmatch(r"/shron_combat062(?:_[a-z0-9]+)*", db.path)
    assert not db.query and not db.fragment
    assert 1_700_000_000 <= telegram_id <= 1_999_999_999
    engine = create_async_engine(db_url)
    try:
        async with async_sessionmaker(engine)() as session:
            char = (await session.scalars(select(Character).join(User).where(User.tg_id == telegram_id))).one()
            assert char.name == "Ратибор (арена)"
            base = select(Item).where(Item.owner_char_id == char.id)
            rows = (await session.scalars(base)).all()
            if mode == "seed":
                codes = {i.template_code for i in rows}
                for code, category, slot, durability, maximum, qty in ITEMS:
                    if code not in codes:
                        session.add(Item(owner_char_id=char.id, hut_id=char.hut_id, template_code=code,
                                         category=category, equipped_slot=slot, durability=durability,
                                         max_durability=maximum, quantity=qty, quality_score=60))
                await session.commit()
            elif mode == "read":
                print(json.dumps({i.template_code: {"quantity": i.quantity, "id": str(i.id)} for i in rows}))
            else:
                raise RuntimeError("Unknown fixture mode")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())

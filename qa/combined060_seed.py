"""Add one expendable item to the signed synthetic combined mobile QA hero."""
import asyncio
import os
import sys
from urllib.parse import urlsplit

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.game import Character, Item, ItemCategory, User


async def seed():
    url = urlsplit(os.environ["DATABASE_URL"])
    if (
        os.environ.get("SHRON_COMBINED_QA") != "1"
        or os.environ.get("BOT_TOKEN") != "123456:LOCAL_TEST_BOT"
        or url.hostname != "127.0.0.1"
        or (url.port, url.path) not in ((55478, "/postgres"), (5432, "/shron_integration_test"))
    ):
        raise SystemExit("Combined QA requires the disposable loopback database")
    width = int(sys.argv[1])
    assert width in (320, 390, 402)
    async with AsyncSessionLocal() as db:
        hero = await db.scalar(select(Character).join(User, User.id == Character.user_id)
                               .where(User.tg_id == 980000 + width))
        assert hero and not await db.scalar(select(Item.id).where(
            Item.owner_char_id == hero.id, Item.template_code == "ash_dust"
        ))
        db.add(Item(owner_char_id=hero.id, hut_id=hero.hut_id, template_code="ash_dust",
                    category=ItemCategory.RESOURCE, quantity=1))
        await db.commit()


if __name__ == "__main__":
    asyncio.run(seed())

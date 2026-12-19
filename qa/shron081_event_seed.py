"""Disposable UI checkpoint; no application endpoint, save edit, or production target."""
import asyncio
import sys
from uuid import UUID

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import ridge067, survival
from app.models.game import Character

EVENT = "PROP_042_EVT_OE_01"
EXPECTED_ACTORS = {1700810320, 1700810390, 1700810402}


async def main():
    if not ridge067.isolated(engine.url) or settings.bot_token != "123456:LOCAL_TEST_BOT":
        raise RuntimeError("The SHR-DEV-081 smoke must use the named disposable loopback database")
    if survival.catalog[EVENT]["location"] != "overgrown_edge":
        raise RuntimeError("The published event no longer matches this checkpoint")
    async with AsyncSessionLocal() as db:
        character = await db.get(Character, UUID(sys.argv[1]))
        if character is None or character.onboarding_step != 5:
            raise RuntimeError("Invalid fixture character")
        await db.refresh(character, attribute_names=["user"])
        if character.user.tg_id not in EXPECTED_ACTORS or character.narrative.get("edge"):
            raise RuntimeError("Only a new synthetic smoke actor can be put at the checkpoint")
        character.narrative = {
            **character.narrative,
            "edge": {
                "area":"overgrown_edge", "phase":"day", "visited":[EVENT],
                "bag":{}, "notice":"", "sick":False, "stock":{}, "event":EVENT,
            },
        }
        await db.commit()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

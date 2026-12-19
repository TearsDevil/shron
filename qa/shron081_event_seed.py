"""Disposable UI checkpoint; no application endpoint, save edit, or production target."""
import asyncio
import sys
from uuid import UUID

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import ridge067, survival
from app.models.game import Character, HutRoom
from sqlalchemy import select

EVENT = "PROP_042_EVT_OE_01"
ILLUSTRATED_EVENT = "PROP_042_EVT_OE_04"
EXPECTED_ACTORS = {1700810320, 1700810390, 1700810402}


async def main():
    if not ridge067.isolated(engine.url) or settings.bot_token != "123456:LOCAL_TEST_BOT":
        raise RuntimeError("The SHR-DEV-081 smoke must use the named disposable loopback database")
    args = sys.argv[2:]
    event = ILLUSTRATED_EVENT if args == ["illustrated"] else EVENT
    if survival.catalog[event]["location"] != "overgrown_edge":
        raise RuntimeError("The published event no longer matches this checkpoint")
    async with AsyncSessionLocal() as db:
        character = await db.get(Character, UUID(sys.argv[1]))
        if character is None or character.onboarding_step != 5:
            raise RuntimeError("Invalid fixture character")
        await db.refresh(character, attribute_names=["user"])
        if character.user.tg_id not in EXPECTED_ACTORS or character.narrative.get("edge"):
            raise RuntimeError("Only a new synthetic smoke actor can be put at the checkpoint")
        if args == ["cellar"]:
            room = await db.scalar(select(HutRoom).where(
                HutRoom.hut_id == character.hut_id, HutRoom.room_code == "cellar_1",
            ))
            if room is None:
                raise RuntimeError("The synthetic shelter has no cellar")
            room.is_unlocked = True
            room.stations = {"workbench": 1}
            await db.commit()
            return
        if args not in ([], ["illustrated"]):
            raise RuntimeError("Unknown smoke checkpoint")
        character.narrative = {
            **character.narrative,
            "edge": {
                "area":"overgrown_edge", "phase":"day", "visited":[event],
                "bag":{}, "notice":"", "sick":False, "stock":survival.stock(await survival.inventory(db, character)), "event":event,
            },
        }
        await db.commit()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

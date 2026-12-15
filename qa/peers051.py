"""Create two disposable players in the CI loopback database only."""
import asyncio
import os
from urllib.parse import urlsplit
from secrets import randbelow

from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.game_data import game_data_manager
from app.domains.hut.service import _allocate_hut_with_lock, HutService
from app.domains.hut.hearth import COST
from app.models.game import HutRoom, User


async def main():
    url = urlsplit(str(settings.database_url))
    if os.environ.get("GITHUB_ACTIONS") != "true" or url.hostname not in ("localhost","127.0.0.1"):
        raise SystemExit("Only disposable CI PostgreSQL")
    await game_data_manager.reload("peer QA")
    ids = [1000000000+randbelow(500000000), 1500000000+randbelow(500000000)]
    async with AsyncSessionLocal() as db:
        assert not await db.scalar(select(User.id).where(User.tg_id.in_(ids)))
        chars = [(await HutService.get_or_create_player_session(db, uid, None, name))[1]
                 for uid,name in zip(ids,["Родан","Веста"])]
        house = await _allocate_hut_with_lock(db,0)
        house.shared_storage = {"dry_branch":COST}
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id==house.id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked = True
        for char, x in zip(chars,[185,415]):
            char.onboarding_step = 5
            char.customization_completed = True
            char.hut_id = house.id
            char.pos_x,char.pos_y = x/540,765/960
            char.narrative = {"resident":True,"position":[x,765],"revision":0}
        await db.commit()
    print(*ids)


asyncio.run(main())

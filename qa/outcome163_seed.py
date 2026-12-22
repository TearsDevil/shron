"""Populate one disposable signed UI hero; never operate on game saves."""
import asyncio
import os
import sys
import time
from uuid import UUID

from sqlalchemy import delete, select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.models.game import Character, CharacterStatus, Hut, HutRoom, Item, ItemCategory, ItemRarity, User

width=int(sys.argv[2])
assert width in {320,390,402}
assert (settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
        and engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067"
        and not engine.url.query)
actor=1701632000+width

async def main():
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).join(User,User.id==Character.user_id)
                             .where(Character.id==UUID(sys.argv[1]),User.tg_id==actor))
        assert char and not char.bestiary084
        char.onboarding_step=5
        char.customization_completed=True
        char.hp,char.stamina,char.status=85,76,CharacterStatus.IDLE
        char.pos_x,char.pos_y,char.room_location=185/540,765/960,"izba"
        char.narrative={"version":"0.3.0","resident":True,"room":"izba","position":[185,765],
                        "road_count":1,"revision":0,"rest":int(time.time()),
                        "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),
                                     "server_flags":["first_night_survived"]}}

        await db.execute(delete(Item).where(Item.owner_char_id==char.id))
        if width==320:
            db.add(Item(hut_id=char.hut_id,owner_char_id=char.id,template_code="spiked_club",category=ItemCategory.WEAPON,
                        quantity=1,quality_score=70,durability=50,max_durability=50,equipped_slot="MAIN_HAND",
                        genetics={"custom_name":"Шипованная дубина","stats":{"dmg_max":15}}))
        if len(sys.argv)>3 and sys.argv[3]=="long":
            # Isolated deterministic checkpoint of an already admitted route, not
            # a fabricated receipt: the next click executes the original event.
            from app.domains.world import expedition, survival
            from copy import deepcopy
            await db.flush()
            raw=deepcopy(char.narrative)
            items=await survival.inventory(db,char)
            edge=dict(area="overgrown_edge",phase="day",visited=[],bag={},event=None,
                journey094=dict(hpLost=0,staminaSpent=0,spent={}),stock=survival.stock(items),sick=False)
            expedition.start(raw,edge,"road:2:0",items)
            assert expedition.regions[edge["region"]]["id"]=="REG_045_ABANDONED_GRAVEYARD"
            edge.update(encounter="EVT_045_AG_01",visited=["EVT_045_AG_01"],notice="")
            char.narrative={**raw,"edge":edge}
        await db.commit()
    await engine.dispose()

asyncio.run(main())

"""Isolated QA data only. Keep canonical odds/commands and select the route's named checkpoint."""
import asyncio
import sys
import time
from uuid import UUID

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import expedition, ridge067, survival
from app.models.game import Character, CharacterStatus, User
from sqlalchemy import select

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and ridge067.isolated(engine.url) and not engine.url.query
width=int(sys.argv[2])
assert width in {320,390,402}
mode=sys.argv[3] if len(sys.argv)>3 else "home"
event="PROP_042_EVT_OE_01"

async def main():
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).join(User,User.id==Character.user_id)
                             .where(Character.id==UUID(sys.argv[1]),User.tg_id==1700940000+width))
        assert char and not char.bestiary084
        if mode=="home":
            # Exclusively QA repeat history: the next normal explore command can
            # select a real event with a guaranteed lawful branch outcome.
            others=[k for k,e in survival.catalog.items() if e["location"]=="overgrown_edge" and k!=event]
            char.onboarding_step=5
            char.hp,char.stamina,char.status=67,75,CharacterStatus.IDLE
            char.pos_x,char.pos_y,char.room_location=185/540,765/960,"izba"
            char.narrative={"version":"0.3.0","resident":True,"room":"izba","position":[185,765],
                            "road_count":1,"revision":0,"rest":int(time.time()),"recent":[others,others,others],
                            "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),
                            "server_flags":["first_night_survived"]}}
        elif mode=="enemy":
            # Deterministic encounter showcase, not a purported natural roll.
            raw=dict(char.narrative)
            edge=dict(raw["edge"])
            assert edge["region"]==expedition.regions.index(next(r for r in expedition.regions if r["id"]=="REG_045_ROTTEN_MIRE"))
            edge.update(foe=10,notice="Засада на тропе")
            raw["edge"]=edge
            char.narrative=raw
        else:
            assert False, mode
        await db.commit()
    await engine.dispose()

asyncio.run(main())

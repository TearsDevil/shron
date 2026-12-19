"""One disposable player per viewport: checkpoints for the 0.7.8 map proof."""
import asyncio
import sys
import time
from uuid import UUID

from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import mire063, ridge067
from app.models.game import Character, CharacterStatus, Item, ItemCategory, User

width=int(sys.argv[2])
assert width in {320,390,402}
assert (settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
        and engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067"
        and not engine.url.query and ridge067.isolated(engine.url))
actor=1700930000+width

async def main():
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).join(User,User.id==Character.user_id)
                             .where(Character.id==UUID(sys.argv[1]),User.tg_id==actor))
        assert char and not char.bestiary084
        char.onboarding_step=5
        char.hp,char.stamina,char.status=47,63,CharacterStatus.IDLE
        char.pos_x,char.pos_y,char.room_location=185/540,765/960,"izba"
        # Deliberately leave old pending rest potential: the former map button
        # would add both HP and stamina here, which the UI test must detect.
        base={"version":"0.3.0","resident":True,"room":"izba","position":[185,765],
              "road_count":{320:0,390:1,402:4}[width],"revision":0,"rest":int(time.time())-930,
              "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),
                           "server_flags":["first_night_survived"]}}
        if width==402:
            base["road_flags"]=["FLAG_045_MEZHA_CLUE_FOUND"]
            base["mire060"]={"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL",
                             "receipt":{"mireOutcome":"A_FULL"}}
            base[mire063.KEY]={**mire063.initial(),"readyForNext":True,"atHut":True,"status":"complete",
                               "decision":"restore","defeated":[mire063.BOSS],"rewardStatus":"granted"}
            base[ridge067.KEY]={**ridge067.initial("restore"),"step":"complete","away":False,
                                "choice":"silent","bossDefeated":True,"rewardGranted":True}
            db.add(Item(hut_id=char.hut_id,owner_char_id=char.id,template_code="hunter_spear",
                        category=ItemCategory.WEAPON,quantity=1,genetics={"custom_name":"Копьё межи"},
                        equipped_slot=None,quality_score=55,durability=55,max_durability=55))
        char.narrative=base
        await db.commit()
    await engine.dispose()

asyncio.run(main())

"""One-time old-save fixture for the technical smoke, never a natural-run helper."""
import asyncio
import os
import re
import sys
import time
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from app.models.game import Character, Hut, HutRoom, Item, ItemCategory, User

async def main():
    target = os.environ["DATABASE_URL"]
    d = urlparse(target)
    assert d.hostname=="127.0.0.1" and not d.query and re.fullmatch(r"/shron_release064_tech(?:_[a-z0-9_]+)?",d.path)
    assert os.environ.get("APP_ENV")=="production" and os.environ.get("BOT_TOKEN")=="123456:LOCAL_TEST_BOT"
    ident = UUID(sys.argv[1])
    stack = create_async_engine(target)
    try:
        async with async_sessionmaker(stack)() as db:
            char = await db.get(Character, ident)
            user = await db.get(User,char.user_id)
            assert user.tg_id in {1700641320,1700641390,1700641402} and not char.narrative
            char.onboarding_step=5
            if "--shelter-fixture" in sys.argv[2:]:
                cellar = await db.scalar(select(HutRoom).where(
                    HutRoom.hut_id == char.hut_id, HutRoom.room_code == "cellar_1"))
                assert cellar is not None
                cellar.is_unlocked = True
                char.hp, char.stamina = 60, 50
            if "--hearth071-fire" in sys.argv[2:]:
                hut = await db.get(Hut, char.hut_id)
                assert hut is not None
                hut.world_flags = {**hut.world_flags, "stove044": {"until": int(time.time()) + 900, "fires": 1}}
            char.customization_completed=True
            char.appearance={**char.appearance,"preset":"preset_f_herbalist_0"}
            char.narrative={"version":"0.3.0","resident":True,"room":"izba","road_count":2,"rest":int(time.time()),
                "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]},
                "mire060":{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL","receipt":{"mireOutcome":"A_FULL"}}}
            for code,category,slot,count in (
                ("knotted_cudgel",ItemCategory.WEAPON,"MAIN_HAND",1),("bast_lapti",ItemCategory.ARMOR,"BOOTS",1),
                ("field_wrap",ItemCategory.CONSUMABLE,None,1),("dry_branch",ItemCategory.RESOURCE,None,2)):
                db.add(Item(owner_char_id=ident,hut_id=char.hut_id,template_code=code,category=category,
                    equipped_slot=slot,quantity=count,quality_score=50,durability=35,max_durability=35,
                    genetics={"custom_name":{"knotted_cudgel":"Суковатая дубина","bast_lapti":"Крепкие онучи и лапти","field_wrap":"Лыковая повязка","dry_branch":"Сухой сук"}[code]}))
            await db.commit()
    finally:
        await stack.dispose()

if __name__=="__main__":
    asyncio.run(main())

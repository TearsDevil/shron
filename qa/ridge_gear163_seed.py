"""Only the explicit disposable local Ridge fixture; never a production save."""
import asyncio, time, sys
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import mire063, ridge067
from app.models.game import Character, CharacterStatus, Item, ItemCategory, User

assert engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067" and settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
async def main():
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).join(User).where(Character.id==UUID(sys.argv[1]),User.tg_id==int(sys.argv[2])))
        assert char and not char.customization_completed
        char.onboarding_step=5
        char.customization_completed=True
        char.status=CharacterStatus.IDLE
        char.hp,char.stamina=char.max_hp,char.max_stamina
        old=mire063.initial()
        old.update(status="complete",readyForNext=True,decision="restore",defeated=[mire063.BOSS],atHut=True)
        s=ridge067.initial("restore");s["step"]="supply"
        char.narrative={"version":"0.3.0","resident":True,"room":"izba","position":[185,765],"road_count":1,"revision":0,"rest":int(time.time()),"narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]},mire063.KEY:old,ridge067.KEY:s}
        for code,cat,slot,name in [
            ("knotted_cudgel",ItemCategory.WEAPON,"MAIN_HAND","Суковатая дубина"),
            ("rawhide_satchel",ItemCategory.ARMOR,"BACK","Укреплённая сума"),
            ("hide_coat",ItemCategory.ARMOR,"BODY","Куртка ходока"),
            ("ridge_watch_felt",ItemCategory.RESOURCE,None,"Войлок дозорных"),
            ("bast",ItemCategory.RESOURCE,None,"Лыко"),
        ]:
            db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=code,category=cat,equipped_slot=slot,
                        quantity=1,durability=50,max_durability=50,quality_score=60,genetics={"custom_name":name}))
        # In the old case demonstrate actual automatically corrected main-hand row,
        # not a new item with invented state. Keep weapon in bag until user equips.
        if sys.argv[3]=="legacy":
            weapon=next(row for row in db.new if isinstance(row,Item) and row.template_code=="knotted_cudgel")
            weapon.equipped_slot=None
            db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,template_code="ridge_wind_cloak",category=ItemCategory.TOOL,
                        equipped_slot="MAIN_HAND",quantity=1,durability=37,max_durability=100,quality_score=73,
                        genetics={"custom_name":"Ветровая накидка","ridgeCraft":True}))
        await db.commit()
    await engine.dispose()
asyncio.run(main())

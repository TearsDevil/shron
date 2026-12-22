"""Prepare two signed disposable heroes; no grant to live game saves."""
import asyncio,sys,time
from uuid import UUID
from sqlalchemy import select, delete, text
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import ridge067
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.domains.hut import needs170
from app.models.game import Character, CharacterGender, CharacterStatus, Hut, Item, ItemCategory, ItemRarity, User

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and not engine.url.query
assert engine.url.database == "shron_ui096" or ridge067.isolated(engine.url)

async def main():
    async with AsyncSessionLocal() as db:
        actors=[]
        for width,identity,name,gender in [(320,sys.argv[1],"Ива",CharacterGender.FEMALE),(390,sys.argv[2],"Яромир",CharacterGender.MALE)]:
            c=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(Character.id==UUID(identity),User.tg_id==1701700000+width))
            assert c
            c.onboarding_step=5
            c.customization_completed=True
            c.gender=gender;c.name=name
            c.appearance={**(c.appearance or {}),"preset":"preset_f_scout_0" if width==320 else "preset_m_hunter_0"}
            c.hp,c.stamina,c.status=55,41,CharacterStatus.IDLE
            p=LIVING_IZBA_NAVMESH.waypoints["wp_bed"]
            c.narrative={"version":"0.3.0","resident":True,"room":"izba","position":list(p),"road_count":2,"revision":0,"rest":int(time.time()),
                         "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]}}
            c.pos_x,c.pos_y,c.room_location=p[0]/540,p[1]/960,"izba"
            await db.execute(delete(Item).where(Item.owner_char_id==c.id))
            for code,qty in (("dry_branch",24),("bast",20),("rusty_nails",8)):
                db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=code,category=ItemCategory.RESOURCE,
                            quantity=qty,quality_score=50,durability=0,max_durability=0,rarity=ItemRarity.COMMON,genetics={}))
            actors.append(c)
        assert actors[0].hut_id==actors[1].hut_id
        h=await db.get(Hut,actors[0].hut_id)
        # Reproducible starting checkpoint: native allocator, no pre-made event.
        await db.execute(text("DELETE FROM public.shron_chronicle_state158 WHERE hut_id=:hut"),{"hut":h.id})
        h.name="Изба QA170";h.world_flags={**h.world_flags,needs170.KEY:{"next_at":int(sys.argv[3])+3600,"cursor":0}}
        await db.commit()
    await engine.dispose()
asyncio.run(main())

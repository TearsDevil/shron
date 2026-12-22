"""Two disposable, signed post-Mire/legacy Ridge saves for physical-room acceptance.
Materials are fixture stock, not a natural acquisition or production operation.
"""
import asyncio,sys,time
from uuid import UUID
from sqlalchemy import select,delete
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import mire063,ridge067
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character,CharacterGender,CharacterStatus,Hut,HutRoom,Item,ItemCategory,ItemRarity,User
from app.domains.hut.service import DEFAULT_ROOMS_ORDER,compute_msk_cycle

assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert ridge067.isolated(engine.url)
async def main():
    async with AsyncSessionLocal() as db:
        # A fresh house in the disposable DB avoids a previous suite filling a
        # shared allocation to ten members. Move only the two new signed
        # identities below, without touching any earlier fixture.
        phase,day,_=compute_msk_cycle()
        house=Hut(name="Изба QA172",phase=phase,day_number=day,season_chapter=1,door_hp=100,
                 door_max_hp=250,tunnel_level=1,shared_storage={"dry_branch":5,"bast":3,"wolf_fang":0,"rusty_nails":0},
                 peddler_stock={},world_flags={})
        db.add(house);await db.flush()
        for code in DEFAULT_ROOMS_ORDER:
            db.add(HutRoom(hut_id=house.id,room_code=code,is_unlocked=code=="cellar_1",
                           unlock_progress={},stations={"workbench":1} if code=="cellar_1" else {}))
        actors=[]
        for i in range(2):
            c=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(
                Character.id==UUID(sys.argv[1+i*2]),User.tg_id==int(sys.argv[2+i*2])))
            assert c and c.onboarding_step==0
            c.hut_id=house.id
            c.onboarding_step=5;c.customization_completed=True
            c.gender=CharacterGender.FEMALE if i==0 else CharacterGender.MALE
            c.name="Ива" if i==0 else "Яромир"
            c.appearance={**(c.appearance or {}),"preset":"preset_f_scout_0" if i==0 else "preset_m_hunter_0"}
            c.hp=c.max_hp;c.stamina=c.max_stamina;c.has_chill=False;c.status=CharacterStatus.IDLE
            p=LIVING_IZBA_NAVMESH.waypoints["wp_bed"]
            c.room_location="izba";c.pos_x=p[0]/540;c.pos_y=p[1]/960
            c.narrative={"version":"0.3.0","resident":True,"room":"izba","position":list(p),"road_count":8,
              "revision":0,"rest":int(time.time()),"narrative":{"chapter_completed":True,"active_stage":8,
              "completed_stages":list(range(1,9)),"server_flags":["first_night_survived","hatch_unlocked"]},
              "mire060":{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL","receipt":{"mireOutcome":"A_FULL"}},
              mire063.KEY:{**mire063.initial(),"readyForNext":True,"atHut":True,"status":"complete",
              "decision":"restore" if i==0 else "burn","defeated":[mire063.BOSS],"rewardStatus":"granted"}}
            if i:
                # The older resident has already completed Ridge: no repeated
                # boss, and the newly available floor branch remains personal.
                ridge=ridge067.initial("burn")
                ridge.update(step="complete",choice="silent",bossDefeated=True,rewardGranted=True,revision=68)
                c.narrative[ridge067.KEY]=ridge
            await db.execute(delete(Item).where(Item.owner_char_id==c.id))
            stock=(("dry_branch",24),("bast",15),("rusty_nails",10),("wolf_sinew",1),("rags",4),
                   ("wild_game",1),("raw_firewood",1),("wood_chips",4),("fresh_fish",1),("ash_dust",1)) if not i else (("rags",1),)
            for code,qty in stock:
                db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=code,category=ItemCategory.RESOURCE,
                           quantity=qty,quality_score=50,durability=0,max_durability=0,rarity=ItemRarity.COMMON,genetics={}))
            if not i:
                db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code="hunt_trophy_wolf_pelt",
                    category=ItemCategory.QUEST,quantity=1,quality_score=50,durability=0,max_durability=0,rarity=ItemRarity.FINE,
                    genetics={"huntTrophy":"slope_wolf"}))
            actors.append(c)
        assert actors[0].hut_id==actors[1].hut_id
        await db.commit()
    await engine.dispose()
asyncio.run(main())

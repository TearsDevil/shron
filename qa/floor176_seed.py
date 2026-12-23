"""Disposable fixture of two real signed older survivors after chapter V.
Only prior achievements and ordinary stocks are seeded before the epilogue.
All new stages, unlocks, production and decisions use the signed APIs."""
import asyncio,sys,time
from uuid import UUID
from sqlalchemy import select,delete
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import mire063,ridge067,floor172,grave173,floor174,memory175
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character,CharacterGender,CharacterStatus,Hut,HutRoom,Item,ItemCategory,ItemRarity,User
from app.domains.hut.service import DEFAULT_ROOMS_ORDER,compute_msk_cycle

assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert ridge067.isolated(engine.url)
async def main():
    async with AsyncSessionLocal() as db:
        phase,day,_=compute_msk_cycle()
        house=Hut(name="Изба QA176",phase=phase,day_number=day,season_chapter=1,door_hp=100,
                 door_max_hp=250,tunnel_level=1,shared_storage={"marsh_slime":2},
                 peddler_stock={},world_flags={})
        db.add(house);await db.flush()
        for code in DEFAULT_ROOMS_ORDER:
            db.add(HutRoom(hut_id=house.id,room_code=code,is_unlocked=code in {"cellar_1","butchery_2","smeltery_3"},
                           unlock_progress={},stations={"workbench":2} if code=="cellar_1" else {"forge174_restored":True} if code=="smeltery_3" else {}))
        for i in range(2):
            c=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(
                Character.id==UUID(sys.argv[1+i*2]),User.tg_id==int(sys.argv[2+i*2])))
            assert c and c.onboarding_step==0
            c.hut_id=house.id;c.onboarding_step=5;c.customization_completed=True
            c.gender=CharacterGender.FEMALE if i==0 else CharacterGender.MALE
            c.name="Ива" if i==0 else "Яромир"
            c.appearance={**(c.appearance or {}),"preset":"preset_f_scout_0" if i==0 else "preset_m_hunter_0"}
            c.hp=c.max_hp;c.stamina=c.max_stamina;c.has_chill=False;c.status=CharacterStatus.IDLE
            p=LIVING_IZBA_NAVMESH.waypoints["wp_bed"]
            c.room_location="izba";c.pos_x=p[0]/540;c.pos_y=p[1]/960
            decision="restore" if i==0 else "burn"
            ridge=ridge067.initial(decision)
            ridge.update(step="complete",choice="silent",bossDefeated=True,rewardGranted=True,revision=68)
            raw={"version":"0.3.0","resident":True,"room":"izba","position":list(p),"road_count":8,
              "revision":0,"rest":int(time.time()),"narrative":{"chapter_completed":True,"active_stage":8,
              "completed_stages":list(range(1,9)),"server_flags":["first_night_survived","hatch_unlocked"]},
              "mire060":{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL","receipt":{"mireOutcome":"A_FULL"}},
              mire063.KEY:{**mire063.initial(),"readyForNext":True,"atHut":True,"status":"complete",
              "decision":decision,"defeated":[mire063.BOSS],"rewardStatus":"granted","clues":list(mire063.REQUIRED)},
              ridge067.KEY:ridge,floor172.KEY:{"briefed":True,"marked":True,"visited":True,"ledger":True,
              "decision":"preserve" if i==0 else "share","reported":True}}
            grave=grave173.initial(raw);grave.update(step="complete",rewarded=True,smelteryRight=True,
                        ending="open" if i==0 else "sealed",completedStages=list(grave173.scenes()),revision=15)
            raw[grave173.KEY]=grave
            raw[floor174.KEY]={**{k:True for k in floor174.FLAGS},"decision":"keep" if not i else "question"}
            mem=memory175.initial(raw)
            mem.update(step="complete",ending="share" if not i else "question",rewarded=True,herbalistRight=True,away=False,
                       completedStages=list(memory175.scenes()))
            raw[memory175.KEY]=mem
            raw["sparks153"]={"version":1,"sparks":4,"heavy_wound_until":int(time.time())+3600*6,"last":{"id":"qa176-prior-wound-"+str(i),"severity":"heavy_wound"}}
            c.hp=max(1,c.max_hp-35)
            c.narrative=raw
            c.unlocked_recipes=["smith_hammer"]
            await db.execute(delete(Item).where(Item.owner_char_id==c.id))
            stock=(("marsh_slime",3),("dry_branch",20),("bast",14),("rags",12),("wolf_sinew",4),("hazel_wood",3),("bog_amber",4),("ash_dust",8),("bone",4),("wood_chips",4))
            for code,qty in stock:
                db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=code,category=ItemCategory.RESOURCE,
                           quantity=qty,quality_score=50,durability=0,max_durability=0,rarity=ItemRarity.COMMON,genetics={}))
        await db.commit()
    await engine.dispose()
asyncio.run(main())

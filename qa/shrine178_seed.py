"""Isolated previous-chapter fixtures. No material/item injection after the
signed chapter starts; the old heroes' ordinary equipped kits are prepared
beforehand, and all chapter outcomes use the actual API."""
import asyncio,sys,time
from uuid import UUID
from sqlalchemy import select,delete
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import mire063,ridge067,floor172,grave173,floor174,memory175,floor176,starosta177
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character,CharacterGender,CharacterStatus,Hut,HutRoom,Item,ItemCategory,ItemRarity,User
from app.domains.hut.service import DEFAULT_ROOMS_ORDER,compute_msk_cycle

assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert ridge067.isolated(engine.url)
async def main():
    key=UUID(sys.argv[1]); tg=int(sys.argv[2]); width=int(sys.argv[3])
    assert width in (320,390,402)
    async with AsyncSessionLocal() as db:
        c=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(Character.id==key,User.tg_id==tg))
        assert c and c.onboarding_step==0
        phase,day,_=compute_msk_cycle()
        house=Hut(name="Изба QA178",phase=phase,day_number=day,season_chapter=1,door_hp=100,
                 door_max_hp=250,tunnel_level=1,shared_storage={},peddler_stock={},world_flags={})
        db.add(house);await db.flush()
        for code in DEFAULT_ROOMS_ORDER:
            db.add(HutRoom(hut_id=house.id,room_code=code,is_unlocked=code in {"cellar_1","butchery_2","smeltery_3","herbalist_4"},
                           unlock_progress={},stations={"workbench":1} if code=="cellar_1" else {"forge174_restored":True} if code=="smeltery_3" else {"cauldron176_restored":True} if code=="herbalist_4" else {}))
        c.hut_id=house.id;c.onboarding_step=5;c.customization_completed=True
        c.gender=CharacterGender.FEMALE if width==320 else CharacterGender.MALE
        c.name="Ива" if width==320 else "Яромир"
        c.appearance={**(c.appearance or {}),"preset":"preset_f_scout_0" if width==320 else "preset_m_hunter_0",
                      "origin":"craftsman" if width==320 else "hunter"}
        c.hp=c.max_hp;c.stamina=c.max_stamina;c.has_chill=False;c.status=CharacterStatus.IDLE
        p=LIVING_IZBA_NAVMESH.waypoints["wp_bed"];c.room_location="izba";c.pos_x=p[0]/540;c.pos_y=p[1]/960
        decision="restore" if width==320 else "burn"
        ridge=ridge067.initial(decision);ridge.update(step="complete",choice="silent",bossDefeated=True,rewardGranted=True,revision=68)
        c.narrative={"version":"0.3.0","resident":True,"room":"izba","position":list(p),"road_count":8,
              "revision":0,"rest":int(time.time()),"narrative":{"chapter_completed":True,"active_stage":8,
              "completed_stages":list(range(1,9)),"server_flags":["first_night_survived","hatch_unlocked"]},
              "mire060":{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL","receipt":{"mireOutcome":"A_FULL"}},
              mire063.KEY:{**mire063.initial(),"readyForNext":True,"atHut":True,"status":"complete",
              "decision":decision,"defeated":[mire063.BOSS],"rewardStatus":"granted","clues":list(mire063.REQUIRED)},
              ridge067.KEY:ridge,floor172.KEY:{"briefed":True,"marked":True,"visited":True,"ledger":True,
              "decision":"preserve" if width==320 else "share","reported":True}}
        raw=dict(c.narrative)
        grave=grave173.initial(raw);grave.update(step="complete",rewarded=True,smelteryRight=True,
             ending="open" if width==320 else "sealed",completedStages=list(grave173.scenes()),revision=15)
        raw[grave173.KEY]=grave
        raw[floor174.KEY]={**{k:True for k in ("briefed","inspected","marked","opened","visited","surveyed","fired","produced","clue","reported")},
                           "decision":"keep" if width==320 else "question"}
        mem=memory175.initial(raw)
        mem.update(step="complete",ending="keep" if width==320 else "question",rewarded=True,
                   herbalistRight=True,away=False,encounterResolved=True,completedStages=list(memory175.scenes()),
                   clues=list(memory175.catalogue()["required_clues"]))
        raw[memory175.KEY]=mem
        raw[floor176.KEY]={**{k:True for k in floor176.FLAGS},"decision":"trust" if width==320 else "investigate"}
        # Prior VI is a validated preexisting save fixture; the separate signed backend
        # acceptance actually traverses all three VI endings before VII.
        previous=starosta177.initial(raw)
        ending={320:"guard",390:"witness",402:"inquiry"}[width]
        previous.update(step="complete",ending=ending,rewarded=True,shrineInquiryRight=True,
                        away=False,encounterResolved=True,completedStages=list(starosta177.scenes()),
                        clues=list(starosta177.catalogue()["required_clues"]))
        raw[starosta177.KEY]=previous
        raw["road_count"]=2
        c.narrative=raw
        await db.execute(delete(Item).where(Item.owner_char_id==c.id))
        # Ordinary catalogue gear on a survivor who has already beaten two bosses.
        # Neither enhanced stats nor story rewards/rare loot are minted mid-run.
        for code,category,slot,durability,qty in [
            ("hunter_spear",ItemCategory.WEAPON,"MAIN_HAND",55,1),
            ("bark_buckler",ItemCategory.ARMOR,"OFF_HAND",45,1),
            ("bast_lapti",ItemCategory.ARMOR,"BOOTS",35,1),
            ("field_wrap",ItemCategory.CONSUMABLE,None,1,2),
        ]:
            db.add(Item(hut_id=house.id,owner_char_id=c.id,template_code=code,category=category,
                equipped_slot=slot,quantity=qty,durability=durability,max_durability=durability,
                quality_score=55,rarity=ItemRarity.COMMON,genetics={}))
        await db.commit()
    await engine.dispose()
asyncio.run(main())

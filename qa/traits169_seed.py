"""Known checkpoints and a genuine pre-169 item for signed local UI QA only."""
import asyncio, sys, time
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.core.game_data import game_data_manager
from app.domains.world import mire063, ridge067
from app.domains.crafting import equipment160
from app.models.game import Character, CharacterGender, CharacterStatus, HutRoom, Item, ItemCategory, ItemRarity, User

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and ridge067.isolated(engine.url) and not engine.url.query
width = int(sys.argv[2]); assert width in (320,390)
actor = 1701690000 + width

async def main():
    cfg=await game_data_manager.reload("qa169")
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).join(User,User.id==Character.user_id)
                             .where(Character.id==UUID(sys.argv[1]),User.tg_id==actor))
        assert char and not char.customization_completed
        char.onboarding_step=5
        char.customization_completed=True
        char.gender=CharacterGender.MALE
        char.appearance={**(char.appearance or {}),"preset":"preset_m_hunter_0"}
        char.hp,char.stamina,char.status=char.max_hp,char.max_stamina,CharacterStatus.IDLE
        char.pos_x,char.pos_y,char.room_location=185/540,765/960,"izba"
        ridge=ridge067.initial("restore");ridge.update(step="complete",choice="silent",bossDefeated=True,rewardGranted=True)
        char.narrative={"version":"0.3.0","resident":True,"room":"izba","position":[185,765],
                        "road_count":8,"revision":0,"rest":int(time.time()),
                        "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]},
                        "mire060":{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL","receipt":{"mireOutcome":"A_FULL"}},
                        mire063.KEY:{**mire063.initial(),"readyForNext":True,"atHut":True,"status":"complete","decision":"restore","defeated":[mire063.BOSS],"rewardStatus":"granted"},ridge067.KEY:ridge}
        char.skills={**(char.skills or {}),"profession_tanner":{"exp":8,"level":2}}
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        assert room;room.is_unlocked=True;room.stations={"workbench":2}
        def add(code, cat, quantity=1,slot=None,genes=None,dur=0,rarity="COMMON",quality=55):
            db.add(Item(hut_id=char.hut_id,owner_char_id=char.id,template_code=code,category=ItemCategory[cat],quantity=quantity,
                        quality_score=quality,durability=dur,max_durability=dur,rarity=ItemRarity[rarity],equipped_slot=slot,
                        genetics=genes or {}))
        add("hunter_spear","WEAPON",slot="MAIN_HAND",dur=55,genes={"custom_name":"Копьё межи","stats":{"dmg_min":10,"dmg_max":14}})
        add("bark_buckler","ARMOR",slot="OFF_HAND",dur=50,genes={"custom_name":"Щиток из коры","stats":{"armor":3,"block_chance_pct":6}})
        old=equipment160.rows(cfg)["160_road_coat"];base=cfg.recipes_riddles.recipes[old.base]
        genes=equipment160._genetics(old,base);assert "trait169" not in genes # existing canonical item, no retrofit
        add(old.base,"ARMOR",slot="BODY",dur=old.durability,genes=genes,rarity=equipment160.STORAGE[old.rarity],quality=69)
        for code,qty in (("bog_oak",3),("rawhide_strap",2),("rusty_nails",5),("dry_branch",3),("bast",12)):
            add(code,"RESOURCE",qty)
        add("hunt_trophy_hunter_bone_hook","QUEST",genes={"custom_name":"Костяной крюк ловчего","huntTrophy":"pilot_marsh_hunter","huntRarity":"rare"},rarity="FINE")
        await db.commit()
    await engine.dispose()
asyncio.run(main())

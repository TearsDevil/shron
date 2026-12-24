"""Isolated checkpoint before a native fight. No writes after entering."""
import asyncio, sys, time, json
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import mire063, ridge067, ridge_weather067
from app.models.game import Character, CharacterGender, CharacterStatus, Item, ItemCategory, ItemRarity, User
assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_mire063_ridge067"
cid,preset,foe = UUID(sys.argv[1]),sys.argv[2],sys.argv[3]
async def run():
    async with AsyncSessionLocal() as db:
        char=await db.get(Character,cid)
        user=await db.get(User,char.user_id)
        assert 1860000000 <= user.tg_id < 1861000000
        char.customization_completed=True
        char.onboarding_step=5
        char.gender=CharacterGender.FEMALE if preset.startswith("preset_f_") else CharacterGender.MALE
        char.appearance={**(char.appearance or {}),"preset":preset}
        char.hp,char.stamina=char.max_hp,char.max_stamina
        char.status=CharacterStatus.EXPEDITION
        raw={"version":"0.3.0","resident":True,"room":"izba","road_count":8,"position":[185,765],"revision":0,"rest":int(time.time()),
             "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]},
             "mire060":{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL","receipt":{"mireOutcome":"A_FULL"}}}
        if foe=="hunt":
            char.status=CharacterStatus.IDLE
            raw[mire063.KEY]={**mire063.initial(),"readyForNext":True,"atHut":True,"status":"complete","decision":"restore","defeated":[mire063.BOSS],"rewardStatus":"granted"}
            state=ridge067.initial("restore")
            state.update(step="complete",choice="silent",bossDefeated=True,rewardGranted=True)
            raw[ridge067.KEY]=state
        elif foe=="deaf_bellringer":
            raw[mire063.KEY]={**mire063.initial(),"readyForNext":True,"atHut":True,"status":"complete","decision":"burn","defeated":[mire063.BOSS],"rewardStatus":"granted"}
            state=ridge067.initial("burn")
            state.update(step="tower_prep",away=True,revision=(12-cid.int%12)%12+48,weather=ridge_weather067.initial_weather(),clues=list(ridge067.CLUES),
                         approach="low",battleApproach="shelter",checkpoint="tower_prep")
            raw[ridge067.KEY]=state
        else:
            state=mire063.initial()
            state.update(status="prepare",atHut=False,activeEnemy=mire063.BOSS if foe=="gatekeeper" else foe,gear160=True)
            if foe=="gatekeeper":
                state.update(episode="sluice",discovered=True,defeated=["bog_wraith"],clues=sorted(mire063.REQUIRED))
            else:
                state.update(episode="backwater")
            raw[mire063.KEY]=state
        char.narrative=raw
        # Clear only overlapping starter clothing slots in this disposable fixture.
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all():
            if item.equipped_slot:item.equipped_slot=None
        data=json.loads((settings.game_data_dir/"recipes_riddles.json").read_text())["recipes"]
        for code in ("knotted_cudgel","bark_buckler","hide_coat","marsh_boots","smith_hammer","amber_ward_talisman","forest_snare","rawhide_satchel","ridge_wind_cloak"):
            r=data.get(code,{"name":"Ветровая накидка","category":"ARMOR","equipped_slot":"CLOAK","base_durability":100,"base_stats":{}})
            db.add(Item(hut_id=char.hut_id,owner_char_id=cid,template_code=code,quantity=1,category=ItemCategory(r["category"]),
                rarity=ItemRarity.COMMON,quality_score=100,equipped_slot=r["equipped_slot"],durability=r["base_durability"],max_durability=r["base_durability"],
                genetics={"stats":r["base_stats"],"custom_name":r["name"]}))
        await db.commit()
    await engine.dispose()
asyncio.run(run())

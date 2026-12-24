"""A disposable inventory fixture for signed equipment UI acceptance only."""
import asyncio,json,sys,time
from uuid import UUID
from sqlalchemy import delete,select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.models.game import Character,CharacterStatus,Hut,Item,ItemCategory,ItemRarity,User
assert settings.app_env=='development' and settings.bot_token=='123456:LOCAL_TEST_BOT'
assert engine.url.host=='127.0.0.1' and engine.url.database=='shron_mire063_ridge067' and not engine.url.query
cid,tg,preset=UUID(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
assert 1815000000<=tg<1816000000
assert preset in {'preset_m_wanderer_0','preset_f_scout_0','preset_f_herbalist_0','preset_f_fisher_0','preset_m_hunter_0','preset_m_guardsman_0','preset_m_fisherman_0','preset_f_craftsman_0','preset_f_leatherworker_0'}
async def main():
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(Character.id==cid,User.tg_id==tg))
        assert char and not char.bestiary084
        char.onboarding_step=5
        char.customization_completed=True
        char.gender=type(char.gender)('FEMALE' if preset.startswith('preset_f') else 'MALE')
        char.appearance={**(char.appearance or {}),'preset':preset}
        char.avatar_variant=3
        char.hp,char.stamina,char.status=71,76,CharacterStatus.IDLE
        char.pos_x,char.pos_y,char.room_location=185/540,765/960,'izba'
        char.narrative={'version':'0.3.0','resident':True,'room':'izba','position':[185,765],
            'road_count':1,'revision':0,'rest':int(time.time()),'narrative':{'chapter_completed':True,'active_stage':8,'completed_stages':list(range(1,9)),'server_flags':['first_night_survived']}}
        await db.execute(delete(Item).where(Item.owner_char_id==cid))
        recipes=json.loads((settings.game_data_dir/'recipes_riddles.json').read_text())['recipes']
        for code in ['ember_brand','hunter_spear','hide_coat','bark_buckler','bast_lapti','marsh_boots','ridge_wind_cloak','whetstone_strap','rawhide_satchel','smith_hammer','amber_ward_talisman','forest_snare']:
            rec=recipes.get(code,{'name':'Ветровая накидка','category':'ARMOR','base_durability':100,'base_stats':{}})
            genes={'custom_name':rec['name'],'stats':rec['base_stats']}
            if code=='ridge_wind_cloak':genes['ridgeCraft']=True
            db.add(Item(hut_id=char.hut_id,owner_char_id=cid,template_code=code,category=ItemCategory(rec['category']),
                        rarity=ItemRarity.COMMON,quantity=1,durability=rec['base_durability'],max_durability=rec['base_durability'],
                        quality_score=80,genetics=genes,equipped_slot=None))
        await db.commit()
    await engine.dispose()
asyncio.run(main())

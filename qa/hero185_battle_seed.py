"""Disposable prior-chapter identity and accessory fixture. No battle or loot reward injection."""
import asyncio,json,sys
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import ridge067,shrine178
from app.models.game import Character,Item,ItemCategory,ItemRarity
assert settings.app_env=='development' and settings.bot_token=='123456:LOCAL_TEST_BOT'
assert ridge067.isolated(engine.url) and engine.url.host=='127.0.0.1' and not engine.url.query
cid,preset,mode=UUID(sys.argv[1]),sys.argv[2],sys.argv[3]
assert preset in {'preset_m_wanderer_0','preset_m_hunter_0','preset_f_scout_0','preset_f_fisher_0','preset_f_herbalist_0','preset_m_guardsman_0','preset_m_fisherman_0','preset_f_craftsman_0','preset_f_leatherworker_0'}
assert mode in ('full','fall')
async def main():
    async with AsyncSessionLocal() as db:
        c=await db.get(Character,cid)
        assert c and shrine178.complete(shrine178.saved(c.narrative)) and 'leshy179' not in c.narrative
        assert c.gender.value==('FEMALE' if preset.startswith('preset_f_') else 'MALE')
        c.appearance={**(c.appearance or {}),'preset':preset}
        c.avatar_variant=3
        data=json.loads((settings.game_data_dir/'recipes_riddles.json').read_text())['recipes']
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==c.id,Item.equipped_slot=='MAIN_HAND'))).all():item.equipped_slot=None
        if mode=='fall':
            c.hp=3
            # Keep carried appearance of all new items; native fight with very low HP.
            # Armor/weapon deliberately removed from equipped slots, not deleted.
            for item in (await db.scalars(select(Item).where(Item.owner_char_id==c.id))).all():
                item.equipped_slot=None
        for code in ('ember_brand','smith_hammer','amber_ward_talisman','forest_snare','rawhide_satchel','ridge_wind_cloak'):
            recipe=data.get(code,{'name':'Ветровая накидка','category':'ARMOR','equipped_slot':'CLOAK','base_durability':100,'base_stats':{}})
            genes={'stats':recipe['base_stats'],'custom_name':recipe['name']}
            if code=='ridge_wind_cloak':genes['ridgeCraft']=True
            db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=code,quantity=1,
                category=ItemCategory(recipe['category']),rarity=ItemRarity.COMMON,quality_score=80,equipped_slot=recipe['equipped_slot'],
                durability=recipe['base_durability'],max_durability=recipe['base_durability'],genetics=genes))
        await db.commit()
    await engine.dispose()
asyncio.run(main())

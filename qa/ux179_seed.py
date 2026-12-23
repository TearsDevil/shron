"""Signed-disposable UI fixture for UX179; never points to production.
Only pre-event state is arranged. Accepted commands, loot and outcome are real.
"""
import asyncio, json, os, sys, time
from uuid import UUID
from sqlalchemy import delete, select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import survival
from app.models.game import Character, CharacterGender, CharacterStatus, Hut, HutPhase, HutRoom, Item, ItemCategory, ItemRarity, User

assert settings.app_env == 'development' and settings.bot_token == '123456:LOCAL_TEST_BOT'
assert engine.url.host == '127.0.0.1' and engine.url.database == 'shron_mire063_ridge067' and not engine.url.query
cid, tg, width, mode = UUID(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]),sys.argv[4]
assert width in (320,375,390,402,430)
assert mode in ('home','OE_12','OE_13')

async def main():
    async with AsyncSessionLocal() as db:
        c=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(Character.id==cid,User.tg_id==tg))
        assert c
        if mode!='home':
            raw=dict(c.narrative)
            edge=dict(raw['edge'])
            assert edge['area']=='overgrown_edge' and not edge.get('event')
            code='PROP_042_EVT_'+mode
            assert code in survival.catalog
            # Previous exploration baseline: three branches, two rags, so loss
            # (if selected by the native RNG) is observable. No future loot authored.
            if mode=='OE_13' and not edge['bag']:
                for material in ('dry_branch','bast','rags'):
                    survival.add_material(edge,material,3)
            edge.update(event=code,visited=[*edge.get('visited',[]),code],notice='')
            c.narrative={**raw,'edge':edge}
        else:
            assert c.onboarding_step==0
            c.onboarding_step=5;c.customization_completed=True
            female=width in (320,390,430)
            c.gender=CharacterGender.FEMALE if female else CharacterGender.MALE
            c.appearance={**(c.appearance or {}),'preset':'preset_f_herbalist_0' if female else 'preset_m_hunter_0'}
            c.hp,c.stamina,c.status=85,84,CharacterStatus.IDLE
            c.pos_x,c.pos_y,c.room_location=185/540,765/960,'izba'
            c.narrative={'version':'0.3.0','resident':True,'room':'izba','position':[185,765],'road_count':2,'revision':0,'rest':int(time.time()),
              'narrative':{'chapter_completed':True,'active_stage':8,'completed_stages':list(range(1,9)),'server_flags':['first_night_survived','hatch_unlocked','workbench_inspected','first_weapon_equipped']},
              'mire060':{'state':'goal','attempt':1,'clue':True,'outcome':'A_FULL','receipt':{'mireOutcome':'A_FULL'}}}
            hut=await db.get(Hut,c.hut_id)
            hut.season_chapter=1;hut.phase=HutPhase.DAY
            hut.shared_storage={'dry_branch':18,'bast':15,'rags':4,'wolf_sinew':4,'marsh_slime':4,'rusty_nails':4}
            room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut.id,HutRoom.room_code=='cellar_1'))
            assert room
            room.is_unlocked=True;room.stations={'workbench':1}
            await db.execute(delete(Item).where(Item.owner_char_id==c.id))
            data=json.loads((settings.game_data_dir/'recipes_riddles.json').read_text())['recipes']
            for code,slot,qty in [('knotted_cudgel','MAIN_HAND',1),('hide_coat','BODY',1),('bast_lapti','FEET',1),('bark_buckler','OFF_HAND',1),('hunter_spear',None,1),('field_wrap',None,2)]:
                recipe=data[code];durability=recipe.get('base_durability',1)
                db.add(Item(hut_id=hut.id,owner_char_id=c.id,template_code=code,category=ItemCategory(recipe['category']),rarity=ItemRarity.COMMON,
                    quantity=qty,quality_score=50,durability=durability,max_durability=durability,equipped_slot=recipe.get('equipped_slot') if slot else None,
                    genetics={'stats':recipe.get('base_stats',{})}))
            for code,qty in [('dry_branch',10),('bast',7),('rags',5),('wolf_sinew',3),('rusty_nails',3)]:
                db.add(Item(hut_id=hut.id,owner_char_id=c.id,template_code=code,category=ItemCategory.RESOURCE,quantity=qty))
        await db.commit()
    await engine.dispose()
asyncio.run(main())

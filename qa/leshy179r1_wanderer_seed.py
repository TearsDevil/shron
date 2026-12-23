"""Disposable signed old-save gear/team fixture for 179D. No VIII outcome,
health refund after a fight, reward, battle turn, or completion is injected.
"""
import asyncio,json,sys,time
from uuid import UUID
from sqlalchemy import delete,select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import ridge067,shrine178
from app.models.game import Character,Item,ItemCategory,ItemRarity
assert settings.app_env=='development' and settings.bot_token=='123456:LOCAL_TEST_BOT'
assert ridge067.isolated(engine.url) and engine.url.host=='127.0.0.1' and not engine.url.query
mode=sys.argv[1];ids=[UUID(x) for x in sys.argv[2:]]
assert mode in ('prepare','team','light','weak','worn','broken_coat','variant_coat','weak_coat','worn_coat','barefoot','lapti','boots','worn_lapti','worn_boots','broken_lapti','broken_boots','variant_lapti','variant_boots','weak_boots','base','coat_lapti','coat_boots','traveler','maximum','cloak_light','bagged','broken_traveler','unknown_traveler','duplicate_traveler')
async def main():
    async with AsyncSessionLocal() as db:
        chars=[await db.get(Character,cid) for cid in ids]
        assert all(chars)
        if mode=='weak':
            assert len(chars)==1 and 'leshy179' not in chars[0].narrative
            c=chars[0];c.hp=3;c.stamina=c.max_stamina
            await db.execute(delete(Item).where(Item.owner_char_id==c.id))
        elif mode in ('base','coat_lapti','coat_boots','traveler','maximum','cloak_light','bagged','broken_traveler','unknown_traveler','duplicate_traveler'):
            assert len(chars)==1 and 'leshy179' not in chars[0].narrative
            c=chars[0]
            recipes=json.loads((settings.game_data_dir/'recipes_riddles.json').read_text())['recipes']
            items=(await db.scalars(select(Item).where(Item.owner_char_id==c.id))).all()
            if mode=='base':
                for row in items:row.equipped_slot=None
            if mode in ('coat_lapti','cloak_light'):
                boot=next(i for i in items if i.template_code=='marsh_boots')
                recipe=recipes['bast_lapti'];boot.template_code='bast_lapti';boot.max_durability=recipe['base_durability'];boot.durability=boot.max_durability;boot.genetics={'stats':recipe['base_stats']}
            codes={
                'traveler':['whetstone_strap','rawhide_satchel'],
                'maximum':['ridge_wind_cloak','whetstone_strap','rawhide_satchel'],
                'cloak_light':['ridge_wind_cloak'],
                'bagged':['ridge_wind_cloak','whetstone_strap','rawhide_satchel'],
                'broken_traveler':['ridge_wind_cloak','whetstone_strap','rawhide_satchel'],
                'unknown_traveler':['ridge_wind_cloak','whetstone_strap','rawhide_satchel'],
                'duplicate_traveler':['ridge_wind_cloak','whetstone_strap','whetstone_strap','rawhide_satchel'],
            }.get(mode,[])
            for code in codes:
                if code=='ridge_wind_cloak':
                    slot='CLOAK';name='Ветровая накидка';durability=100;genetics={'custom_name':name,'ridgeCraft':True}
                else:
                    row=recipes[code];slot=row['equipped_slot'];name=row['name'];durability=row['base_durability'];genetics={'stats':row['base_stats'],'custom_name':name}
                # This is an old variant/renamed save, never an invented item
                # or a new visual identity. Native combat projection persists.
                if mode=='unknown_traveler':genetics['custom_name']='Добротный: '+name
                db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=code,category=ItemCategory.ARMOR,rarity=ItemRarity.COMMON,quality_score=80,quantity=1,
                    equipped_slot=None if mode=='bagged' else slot,durability=0 if mode=='broken_traveler' else durability,max_durability=durability,genetics=genetics))
        elif mode in ('barefoot','lapti','boots','worn_lapti','worn_boots','broken_lapti','broken_boots','variant_lapti','variant_boots','weak_boots'):
            assert len(chars)==1 and 'leshy179' not in chars[0].narrative
            c=chars[0]
            shoe=await db.scalar(select(Item).where(Item.owner_char_id==c.id,Item.template_code=='marsh_boots'))
            coat=await db.scalar(select(Item).where(Item.owner_char_id==c.id,Item.template_code=='hide_coat'))
            assert shoe and shoe.equipped_slot=='BOOTS' and coat and coat.equipped_slot=='BODY'
            if mode=='barefoot':
                shoe.equipped_slot=None
            else:
                code='bast_lapti' if mode.endswith('lapti') else 'marsh_boots'
                recipe=json.loads((settings.game_data_dir/'recipes_riddles.json').read_text())['recipes'][code]
                shoe.template_code=code
                shoe.max_durability=recipe['base_durability'];shoe.durability=shoe.max_durability
                shoe.genetics={'stats':recipe['base_stats']}
                if mode.startswith('worn_'):shoe.durability=1
                elif mode.startswith('broken_'):shoe.durability=0
                elif mode.startswith('variant_'):
                    variants=json.loads((settings.game_data_dir/'equipment160.json').read_text())['items']
                    variant=next(v for v in variants if v['id']==('160_firm_lapti' if code=='bast_lapti' else '160_raven_boots'))
                    shoe.rarity=ItemRarity.FINE
                    shoe.max_durability=variant['durability'];shoe.durability=shoe.max_durability
                    shoe.genetics={'custom_name':variant['name'],'stats':variant['stats'],'equipment160':variant['id']}
                elif mode=='weak_boots':
                    c.hp=3;c.stamina=c.max_stamina
        elif mode in ('broken_coat','variant_coat','weak_coat','worn_coat'):
            assert len(chars)==1 and 'leshy179' not in chars[0].narrative
            c=chars[0]
            item=await db.scalar(select(Item).where(Item.owner_char_id==c.id,Item.template_code=='hide_coat'))
            assert item and item.equipped_slot=='BODY'
            if mode=='broken_coat':item.durability=0
            elif mode=='worn_coat':item.durability=1
            elif mode=='weak_coat':
                c.hp=3
                c.stamina=c.max_stamina
            else:
                catalogue=json.loads((settings.game_data_dir/'equipment160.json').read_text())
                variant=next(v for v in catalogue['items'] if v['id']=='160_wolf_coat')
                item.rarity=ItemRarity.FINE
                item.durability=variant['durability'];item.max_durability=variant['durability']
                item.genetics={'custom_name':variant['name'],'stats':variant['stats'],'equipment160':variant['id']}
        elif mode=='worn':
            assert len(chars)==1 and 'leshy179' not in chars[0].narrative
            item=await db.scalar(select(Item).where(Item.owner_char_id==chars[0].id,Item.template_code=='iron_cleaver'))
            assert item and item.equipped_slot and item.durability>1
            item.durability=1
        elif mode=='light':
            for char in chars:
                assert 'leshy179' not in char.narrative
                for item in (await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.template_code.in_(['hide_coat','marsh_boots'])))).all():item.equipped_slot=None
        elif mode=='team':
            assert len(chars)==2
            a,b=chars
            assert 'leshy179' not in (a.narrative or {}) and 'leshy179' not in (b.narrative or {})
            b.hut_id=a.hut_id
            for item in (await db.scalars(select(Item).where(Item.owner_char_id==b.id))).all():item.hut_id=a.hut_id
        else:
            assert len(chars)==1
            c=chars[0];assert shrine178.complete(shrine178.saved(c.narrative)) and 'leshy179' not in c.narrative
            await db.execute(delete(Item).where(Item.owner_char_id==c.id))
            data=json.loads((settings.game_data_dir/'recipes_riddles.json').read_text())['recipes']
            c.hp=c.max_hp;c.stamina=c.max_stamina;c.has_chill=False
            c.narrative={**c.narrative,'rest':int(time.time()),'rest_s':0,'rest_h':0}
            for code in ('iron_cleaver','hide_coat','bark_buckler','marsh_boots','field_wrap'):
                recipe=data[code];durability=recipe.get('base_durability',1)
                db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=code,quantity=3 if code=='field_wrap' else 1,
                    category=ItemCategory(recipe['category']),rarity=ItemRarity.COMMON,quality_score=80,equipped_slot=recipe.get('equipped_slot'),
                    durability=durability,max_durability=durability,genetics={'stats':recipe.get('base_stats',{})}))
        await db.commit()
    await engine.dispose()
asyncio.run(main())

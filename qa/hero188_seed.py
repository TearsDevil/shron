"""Disposable development fixture only. Exact existing catalogue rows."""
import asyncio,json,sys
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.models.game import Character,Item,ItemCategory,ItemRarity
assert settings.app_env=='development' and settings.bot_token=='123456:LOCAL_TEST_BOT'
assert engine.url.host=='127.0.0.1' and engine.url.database=='shron_mire063_ridge067' and not engine.url.query
cid=UUID(sys.argv[1]);mode=sys.argv[2];assert mode in ('bag','bark_sign','160_bark_ward','160_frost_ward')
async def main():
 async with AsyncSessionLocal() as db:
  c=await db.get(Character,cid);assert c
  by={x['id']:x for x in json.load(open(settings.game_data_dir/'equipment160.json'))['items']}
  recipe=json.load(open(settings.game_data_dir/'recipes_riddles.json'))['recipes']['bark_sign']
  if mode!='bag':
   for x in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=='NECK'))).all():x.equipped_slot=None
  for code in ('bark_sign','160_bark_ward','160_frost_ward'):
   if mode!='bag' and code!=mode:continue
   v=by.get(code);base=v['base'] if v else code;name=v['name'] if v else recipe['name'];dur=v['durability'] if v else recipe['base_durability'];stats=v['stats'] if v else recipe['base_stats'];g={'stats':stats,'custom_name':name}
   if v:g.update(equipment160=code,equipment160Meta={'rarity':v['rarity'],'history':v['history'],'source':'Изготовление в мастерской' if code=='160_bark_ward' else 'Трофей','unique':bool(v.get('unique'))})
   db.add(Item(hut_id=c.hut_id,owner_char_id=cid,template_code=base,category=ItemCategory.ARMOR,rarity=ItemRarity.FINE,quality_score=80,quantity=1,equipped_slot='NECK' if mode!='bag' else None,durability=dur,max_durability=dur,genetics=g))
  await db.commit()
 await engine.dispose()
asyncio.run(main())

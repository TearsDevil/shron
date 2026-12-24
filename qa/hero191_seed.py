"""Only disposable local fixture; create existing variant rows, no new game item."""
import asyncio,json,sys
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.models.game import Character,Item,ItemCategory,ItemRarity
assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067" and not engine.url.query
cid=UUID(sys.argv[1]);mode=sys.argv[2];codes=("160_leech_spear","160_marsh_crusher","160_boundary_pike","160_watch_cleaver")
assert mode=="bag" or mode in codes
async def main():
 async with AsyncSessionLocal() as db:
  c=await db.get(Character,cid);assert c
  rows=json.loads((settings.game_data_dir/"equipment160.json").read_text())["items"];by={row["id"]:row for row in rows}
  if mode!="bag":
   for row in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))).all():row.equipped_slot=None
  for code in codes if mode=="bag" else [mode]:
   entry=by[code]
   db.add(Item(hut_id=c.hut_id,owner_char_id=cid,template_code=entry["base"],quantity=1,category=ItemCategory.WEAPON,rarity=ItemRarity.FINE,quality_score=80,equipped_slot=None if mode=="bag" else "MAIN_HAND",durability=entry["durability"],max_durability=entry["durability"],genetics={"stats":entry["stats"],"custom_name":entry["name"],"equipment160":entry["id"],"equipment160Meta":{"rarity":entry["rarity"],"history":entry["history"],"source":"Изготовление в мастерской"}}))
  await db.commit()
 await engine.dispose()
asyncio.run(main())

"""Only disposable local fixture; create existing variant rows, no new game item."""
import asyncio,json,sys
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.models.game import Character,Item,ItemCategory,ItemRarity
assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067" and not engine.url.query
cid=UUID(sys.argv[1]); mode=sys.argv[2];assert mode in ("bag","worn","cleaver")
async def main():
 async with AsyncSessionLocal() as db:
  c=await db.get(Character,cid);assert c
  rows=json.loads((settings.game_data_dir/"equipment160.json").read_text())["items"]
  by={row["id"]:row for row in rows}
  if mode=="cleaver":
   recipe=json.loads((settings.game_data_dir/"recipes_riddles.json").read_text())["recipes"]["iron_cleaver"]
   for row in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))).all():row.equipped_slot=None
   db.add(Item(hut_id=c.hut_id,owner_char_id=cid,template_code="iron_cleaver",category=ItemCategory.WEAPON,rarity=ItemRarity.COMMON,quality_score=80,quantity=1,equipped_slot="MAIN_HAND",durability=recipe["base_durability"],max_durability=recipe["base_durability"],genetics={"stats":recipe["base_stats"],"custom_name":recipe["name"]}))
  for code,slot in ([("160_hunter_buckler","OFF_HAND")] if mode=="cleaver" else [("160_grip_club","MAIN_HAND"),("160_hunter_buckler","OFF_HAND")]):
   entry=by[code];assert entry["rarity"] in ("UNCOMMON","RARE")
   if mode!="bag":
    slots=[slot]
    for row in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot.in_(slots)))).all():row.equipped_slot=None
   db.add(Item(hut_id=c.hut_id,owner_char_id=cid,template_code=entry["base"],quantity=1,
     category=ItemCategory.WEAPON if slot=="MAIN_HAND" else ItemCategory.ARMOR,rarity=ItemRarity.FINE,quality_score=80,equipped_slot=slot if mode!="bag" else None,
     durability=entry["durability"],max_durability=entry["durability"],genetics={"stats":entry["stats"],"custom_name":entry["name"],
     "equipment160":entry["id"],"equipment160Meta":{"rarity":entry["rarity"],"history":entry["history"],"source":"Изготовление в мастерской"}}))
  await db.commit()
 await engine.dispose()
asyncio.run(main())

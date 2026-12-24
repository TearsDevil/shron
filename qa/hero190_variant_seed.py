"""Only disposable local fixture; create existing variant rows, no new game item."""
import asyncio,json,sys
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.models.game import Character,Item,ItemCategory,ItemRarity
assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067" and not engine.url.query
cid=UUID(sys.argv[1]); mode=sys.argv[2];assert mode in ("bag","worn")
async def main():
 async with AsyncSessionLocal() as db:
  c=await db.get(Character,cid);assert c
  rows=json.loads((settings.game_data_dir/"equipment160.json").read_text())["items"]
  by={row["id"]:row for row in rows}
  for code,slot in [("160_road_coat","BODY"),("160_firm_lapti","BOOTS")]:
   entry=by[code];assert entry["rarity"]=="UNCOMMON"
   if mode=="worn":
    slots=[slot] if slot=="BODY" else ["FEET","BOOTS"]
    for row in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot.in_(slots)))).all():row.equipped_slot=None
   db.add(Item(hut_id=c.hut_id,owner_char_id=cid,template_code=entry["base"],quantity=1,
     category=ItemCategory.ARMOR,rarity=ItemRarity.FINE,quality_score=80,equipped_slot=slot if mode=="worn" else None,
     durability=entry["durability"],max_durability=entry["durability"],genetics={"stats":entry["stats"],"custom_name":entry["name"],
     "equipment160":entry["id"],"equipment160Meta":{"rarity":"UNCOMMON","history":entry["history"],"source":"Изготовление в мастерской"}}))
  await db.commit()
 await engine.dispose()
asyncio.run(main())

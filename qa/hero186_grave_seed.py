"""Isolated previous-chapter fixture only; no grants during the new story."""
import asyncio,sys,json
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import ridge067,grave173
from app.models.game import Character,Item,ItemCategory,ItemRarity
assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert ridge067.isolated(engine.url)
cid,preset=UUID(sys.argv[1]),sys.argv[2]
async def main():
    async with AsyncSessionLocal() as db:
        c=await db.get(Character,cid)
        assert c and grave173.eligible(c.narrative) and not grave173.saved(c.narrative)
        assert c.gender.value==("FEMALE" if preset.startswith("preset_f_") else "MALE")
        c.appearance={**c.appearance,"preset":preset}
        for i in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all():
            if i.equipped_slot=="BOOTS": i.equipped_slot=None
        data=json.loads((settings.game_data_dir/"recipes_riddles.json").read_text())["recipes"]
        for code in ("hide_coat","marsh_boots","smith_hammer","amber_ward_talisman","forest_snare","rawhide_satchel","ridge_wind_cloak"):
            r=data.get(code,{"name":"Ветровая накидка","category":"ARMOR","equipped_slot":"CLOAK","base_durability":100,"base_stats":{}})
            db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=code,quantity=1,category=ItemCategory(r["category"]),
                rarity=ItemRarity.COMMON,quality_score=55,equipped_slot=r["equipped_slot"],
                durability=r["base_durability"],max_durability=r["base_durability"],genetics={"stats":r["base_stats"],"custom_name":r["name"]}))
        await db.commit()
    await engine.dispose()
asyncio.run(main())

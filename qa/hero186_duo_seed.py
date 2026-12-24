"""Checkpoint two real signed test characters just before their own Mire fight."""
import asyncio
import json
import sys
import time
from uuid import UUID

from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import mire063 as story
from app.models.game import Character, CharacterGender, CharacterStatus, Item, ItemCategory, User

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_mire063_ridge067" and not engine.url.query
names = {1861570011: "Яромир", 1861570012: "Мирослава"}
foe = sys.argv[1]
assert foe in {"story_gatekeeper", "bog_wraith"}


async def seed():
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(Character, User).join(User, User.id == Character.user_id)
                .where(Character.id.in_([UUID(v) for v in sys.argv[2:]])))).all()
        assert {account.tg_id for _, account in rows} == set(names)
        assert len({c.hut_id for c, _ in rows}) == 1
        for char, account in rows:
            female = account.tg_id == 1861570012
            char.name = names[account.tg_id]
            char.customization_completed, char.onboarding_step = True, 5
            char.gender = CharacterGender.FEMALE if female else CharacterGender.MALE
            char.appearance = {"preset": "preset_f_leatherworker_0" if female else "preset_m_guardsman_0", "customized": True}
            char.status, char.room_location = CharacterStatus.EXPEDITION, "izba"
            char.hp, char.stamina, char.has_chill = char.max_hp, char.max_stamina, False
            checkpoint = story.initial()
            checkpoint.update(status="prepare", atHut=False, activeEnemy=foe,gear160=True)
            if foe == story.BOSS:
                checkpoint.update(episode="sluice", discovered=True, defeated=["bog_wraith"],
                                  clues=sorted(story.REQUIRED))
            else:
                checkpoint["episode"] = "backwater"
            raw = dict(char.narrative or {})
            assert "_coopBattle157" not in raw
            checkpoint["revision"] = int((raw.get(story.KEY) or {}).get("revision", -1)) + 1
            if not (await db.scalar(select(Item.id).where(Item.owner_char_id == char.id,
                             Item.template_code == "spiked_club").limit(1))):
                for code, slot, kind in (("spiked_club","MAIN_HAND",ItemCategory.WEAPON),
                                          ("bark_buckler","OFF_HAND",ItemCategory.ARMOR),
                                          ("field_wrap",None,ItemCategory.CONSUMABLE)):
                    db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=code,category=kind,
                                equipped_slot=slot,durability=50,max_durability=50,quality_score=90))
            recipes=json.loads((settings.game_data_dir/"recipes_riddles.json").read_text())["recipes"]
            for code in ("hide_coat","marsh_boots","rawhide_satchel","amber_ward_talisman"):
                if await db.scalar(select(Item.id).where(Item.owner_char_id==char.id,Item.template_code==code).limit(1)):continue
                r=recipes[code]
                for row in (await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.equipped_slot==r["equipped_slot"]))).all():row.equipped_slot=None
                db.add(Item(hut_id=char.hut_id,owner_char_id=char.id,template_code=code,quantity=1,category=ItemCategory(r["category"]),
                    quality_score=55,equipped_slot=r["equipped_slot"],durability=r["base_durability"],max_durability=r["base_durability"],genetics={"stats":r["base_stats"],"custom_name":r["name"]}))
            char.narrative = {**raw, "version": "0.3.0", "resident": True, "room": "izba",
                              "rest": int(time.time()), story.KEY: checkpoint}
        await db.commit()
    await engine.dispose()


asyncio.run(seed())

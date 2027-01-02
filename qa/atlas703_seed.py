"""Named two-player QA checkpoint; never connected to production."""
import asyncio
import json
import sys
import time
from uuid import UUID

from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character, CharacterGender, CharacterStatus, HutRoom, Item, ItemCategory, ItemRarity, User, Hut

assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_mire063_ridge067" and not engine.url.query
ID_M, ID_F = 1701520001, 1701520002


async def main():
    data = {}
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(Character, User).join(User, User.id == Character.user_id)
                                .where(Character.id.in_([UUID(v) for v in sys.argv[1:]])))).all()
        assert {u.tg_id for _, u in rows} == {ID_M, ID_F}
        assert len({c.hut_id for c, _ in rows}) == 1, "Fresh QA residents should share the allocated home"
        for c, u in rows:
            assert not c.narrative, "Do not replace an existing QA session"
            female = u.tg_id == ID_F
            position = (416, 753) if female else (241, 712)
            assert LIVING_IZBA_NAVMESH.is_point_walkable(position)
            c.name = "Мирослава" if female else "Яромир"
            c.onboarding_step = 5
            c.customization_completed = True
            c.gender = CharacterGender.FEMALE if female else CharacterGender.MALE
            c.appearance = {"preset": "preset_f_scout_0" if female else "preset_m_guardsman_0", "customized": True}
            c.status = CharacterStatus.IDLE
            c.has_chill = False
            c.room_location = "izba"
            c.pos_x, c.pos_y = position[0] / 540, position[1] / 960
            c.narrative = {
                "version": "0.3.0", "resident": True, "room": "izba", "position": list(position),
                "revision": 0, "rest": int(time.time()), "road_count": 1,
                "narrative": {"chapter_completed": True, "active_stage": 8, "completed_stages": list(range(1,9)),
                              "server_flags": ["first_night_survived"]},
            }
            recipes=json.loads((settings.game_data_dir/'recipes_riddles.json').read_text())['recipes']
            for code,slot in [('smith_hammer','BELT'),('hide_coat','BODY'),('iron_cleaver','MAIN_HAND'),('bast_lapti','BOOTS'),('rawhide_satchel','BACK'),('bark_buckler','OFF_HAND'),('amber_ward_talisman','NECK'),('forest_snare','TRINKET'),('hunter_spear',None),('whetstone_strap',None),('wolf_sinew',None),('field_wrap',None),('rags',None),('antivenom',None),('tonic',None),('dried_catch',None),('bone_hook',None),('marsh_slime',None),('wild_game',None),('ember_brand',None)]:
                rec=recipes.get(code,{'name':code,'category':'RESOURCE' if code in ('wolf_sinew','rags','bone_hook','marsh_slime','wild_game') else 'CONSUMABLE','base_durability':0,'base_stats':{}})
                dur=rec['base_durability']
                db.add(Item(owner_char_id=c.id,hut_id=c.hut_id,template_code=code,category=ItemCategory(rec['category']),rarity=ItemRarity.COMMON,quantity=1,durability=dur,max_durability=dur,quality_score=80,genetics={'custom_name':rec['name'],'stats':rec['base_stats']},equipped_slot=slot))
            await db.flush()
            data["female" if female else "male"] = {"id": str(c.id), "name": c.name, "preset": c.appearance["preset"]}
        hut=await db.get(Hut,rows[0][0].hut_id)
        hut.shared_storage={**(hut.shared_storage or {}),'wolf_sinew':2,'rags':3}
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id == rows[0][0].hut_id, HutRoom.room_code == "cellar_1"))
        assert room is not None
        room.is_unlocked = True
        await db.commit()
    await engine.dispose()
    print(json.dumps(data, ensure_ascii=False))


asyncio.run(main())

"""Populate one disposable signed UI hero; never operate on game saves."""
import asyncio
import sys
import time
from uuid import UUID

from sqlalchemy import delete, select
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.models.game import Character, CharacterStatus, Hut, HutRoom, Item, ItemCategory, ItemRarity, User

width=int(sys.argv[2])
assert width in {320,390,402}
assert (settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
        and engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067"
        and not engine.url.query)
actor=1701010000+width

async def main():
    async with AsyncSessionLocal() as db:
        char=await db.scalar(select(Character).join(User,User.id==Character.user_id)
                             .where(Character.id==UUID(sys.argv[1]),User.tg_id==actor))
        assert char and not char.bestiary084
        char.onboarding_step=5
        char.customization_completed=True
        if width == 390:
            char.appearance={**(char.appearance or {}),"preset":"preset_m_wanderer_0"}
        char.hp,char.stamina,char.status=71,76,CharacterStatus.IDLE
        char.pos_x,char.pos_y,char.room_location=185/540,765/960,"izba"
        char.narrative={"version":"0.3.0","resident":True,"room":"izba","position":[185,765],
                        "road_count":1,"revision":0,"rest":int(time.time()),
                        "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),
                                     "server_flags":["first_night_survived"]}}
        from app.domains.narrative import bestiary084
        bestiary084.observe(char, "bog_wraith", {}, won=True)
        for _ in range(3):
            bestiary084.observe_hunt(char, "bog_wraith", {}, won=True)
        char.biography_log = [*(char.biography_log or []),
            {"ts":"chapter_1","text":"Последний очаг. Первая ночь позади."},
            {"ts":"1735689600","text":"Возвращение. У межи найдены следы дозора."},
        ]
        hut=await db.get(Hut,char.hut_id)
        hut.world_flags={**(hut.world_flags or {}),"chronicle":["Дозор · Жители укрепили дверь на ночь."]}
        hut.shared_storage={"dry_branch":18,"bast":15,"bog_amber":8,"wolf_sinew":7,"iron_strip":5,"rags":4,
                            "ash_dust":5,"marsh_slime":4,"rusty_nails":4}
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hut.id,HutRoom.room_code=="cellar_1"))
        assert room
        room.is_unlocked=True
        room.stations={"workbench":1}
        await db.execute(delete(Item).where(Item.owner_char_id==char.id))
        names={"knotted_cudgel":"Суковатая дубина","hunter_spear":"Копьё межи","bast_lapti":"Крепкие лапти",
               "bark_buckler":"Щиток из коры","hide_coat":"Куртка ходока","field_wrap":"Лыковая повязка",
               "tonic":"Знахарский настой","dry_branch":"Сухой сук","bast":"Лыко","wood_chips":"Лучина",
               "iron_strip":"Железная полоса","bog_amber":"Болотный янтарь","wolf_sinew":"Волчья жила",
               "rags":"Ветошь","wolf_fang":"Волчий клык","ash_dust":"Зола","raw_firewood":"Сырые дрова",
               "marsh_slime":"Болотная слизь"}
        def item(code,cat,qty,quality=50,hp=50,rarity="COMMON",slot=None,gene=None):
            return Item(hut_id=hut.id,owner_char_id=char.id,template_code=code,category=ItemCategory[cat],
                        quantity=qty,quality_score=quality,durability=hp,max_durability=50,
                        rarity=ItemRarity[rarity],equipped_slot=slot,genetics={"custom_name":names[code],**(gene or {})})
        db.add_all([
            item("knotted_cudgel","WEAPON",1,35,16,slot="MAIN_HAND",gene={"stats":{"dmg_max":8}}),
            item("hunter_spear","WEAPON",1,58,32,rarity="FINE",gene={"stats":{"dmg_max":12}}),
            item("bast_lapti","ARMOR",1,45,38,slot="FEET"),
            item("bark_buckler","ARMOR",1,49,41,slot="OFF_HAND"),
            item("hide_coat","ARMOR",1,67,48,rarity="FINE"),
            item("field_wrap","CONSUMABLE",2),
            item("tonic","CONSUMABLE",1),
            *[item(code,"RESOURCE",qty) for code,qty in
              [("dry_branch",31),("bast",21),("wood_chips",14),("iron_strip",12),("bog_amber",7),
               ("wolf_sinew",4),("rags",7),("wolf_fang",2),("ash_dust",6),("raw_firewood",18),("marsh_slime",3)]]
        ])
        await db.commit()
    await engine.dispose()

asyncio.run(main())

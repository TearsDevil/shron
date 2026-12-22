"""Isolated test actors and synthetic proof events, never imported by the game."""
import asyncio
import sys
import time
from uuid import UUID

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import chronicle158
from app.models.game import Character, CharacterGender, Hut, HutRoom

assert settings.app_env == "development" and settings.enable_chronicle158
assert settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_mire063_coop157" and not engine.url.query


async def run():
    mode, raw_ids = sys.argv[1], sys.argv[2:]
    async with AsyncSessionLocal() as db:
        cs = [await db.get(Character,UUID(i)) for i in raw_ids]
        assert all(cs)
        if mode=="init":
            a,b,c=cs
            own,elsewhere=Hut(name="Сруб на гати"),Hut(name="Другой сруб")
            db.add_all([own,elsewhere]);await db.flush()
            db.add_all([HutRoom(hut_id=h.id,room_code="izba",is_unlocked=True) for h in (own,elsewhere)])
            for char,n,g,h,p in [
                (a,"Яромир",CharacterGender.MALE,own,"preset_m_hunter_0"),
                (b,"Мирослава",CharacterGender.FEMALE,own,"preset_f_scout_0"),
                (c,"Лада",CharacterGender.FEMALE,elsewhere,"preset_f_scout_0"),
            ]:
                char.name,char.gender,char.hut_id,char.appearance=n,g,h.id,{"preset":p,"customized":True}
                char.customization_completed=True
                char.onboarding_step=5
                char.room_location="izba"
                char.narrative={"resident":True,"version":"0.3.0","room":"izba","position":[185,765],
                                "rest":int(time.time()),"road_count":1,"revision":0,
                                "narrative":{"chapter_completed":True,"active_stage":8}}
                char.biography_log=[{"ts":"2026-12-01T10:00:00+00:00","text":"Первая личная запись Яромира."}]
            await chronicle158.record(db,"arrival",[a],"qa-arrival")
            await chronicle158.record(db,"boss",[a,b],"qa-boss",landmark="boss:story_gatekeeper")
            await chronicle158.record(db,"death",[b],"qa-death")
            await chronicle158.record(db,"return",[b],"qa-return",landmark="return")
        elif mode=="recognize162":
            # Only disposable stand characters: A has previously met both bosses.
            cs[0].bestiary084={"story_gatekeeper":{"encounters":1,"wins":1},
                                 "deaf_bellringer":{"encounters":1,"wins":1}}
        else:
            assert False,mode
        await db.commit()
    await engine.dispose()

asyncio.run(run())

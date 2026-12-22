"""Documented old progress shapes on a disposable local DB only.
Not a natural-run helper: the browser's new-player and first-cellar path
uses real signed story commands instead.
"""
import asyncio, sys, time
from uuid import UUID
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.models.game import Character
from app.domains.world import mire063, ridge067

assert ridge067.isolated(engine.url) and settings.bot_token == "123456:LOCAL_TEST_BOT"
async def main():
    key=UUID(sys.argv[1])
    phase=sys.argv[2]
    assert phase in {"forest","before_keeper","after_keeper","ridge","after_bell","complete"}
    async with AsyncSessionLocal() as db:
        character=await db.get(Character,key)
        assert character is not None
        character.onboarding_step=5
        character.customization_completed=True
        character.narrative={"version":"0.3.0","resident":True,"room":"izba","road_count":8 if phase!="forest" else 0,
            "position":[185,765],"revision":0,"rest":int(time.time()),
            "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),
            "server_flags":["first_night_survived","hatch_unlocked"]}}
        if phase!="forest":
            character.narrative["mire060"]={"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL",
                      "receipt":{"mireOutcome":"A_FULL"}}
            saved=mire063.initial()
            saved.update(readyForNext=True,atHut=True,status="complete",decision="restore",
                         defeated=[mire063.BOSS],rewardStatus="granted",clues=list(mire063.REQUIRED))
            if phase=="before_keeper":
                saved.update(status="investigation",episode="sluice",readyForNext=False,
                            decision=None,defeated=["bog_wraith"],rewardStatus="none",discovered=True)
            character.narrative[mire063.KEY]=saved
        if phase in {"ridge","after_bell","complete"}:
            state=ridge067.initial("restore")
            if phase=="ridge":state.update(step="paused",checkpoint="markers",visited=["ascent"])
            if phase=="after_bell":state.update(step="report",revision=67,choice="silent",bossDefeated=True)
            if phase=="complete":state.update(step="complete",revision=68,choice="silent",bossDefeated=True,rewardGranted=True)
            character.narrative[ridge067.KEY]=state
        await db.commit()
asyncio.run(main())

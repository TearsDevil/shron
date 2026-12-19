"""Simulate confirmed old progress on the explicit isolated UI test DB."""
import asyncio
import sys
import time
from uuid import UUID

from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import mire063,ridge067
from app.models.game import Character

assert ridge067.isolated(engine.url) and settings.bot_token=="123456:LOCAL_TEST_BOT"
async def main():
    key=UUID(sys.argv[1])
    decision=sys.argv[2]
    assert decision in ridge067.BRANCHES
    report_fixture = sys.argv[3:] == ["report"]
    mire_fixture = sys.argv[3:] == ["mire"]
    assert not sys.argv[3:] or report_fixture or mire_fixture
    async with AsyncSessionLocal() as db:
        character=await db.get(Character,key)
        assert character is not None
        character.onboarding_step=5
        character.narrative={"version":"0.3.0","resident":True,"room":"izba","road_count":8,
            "position":[185,765],"revision":0,"rest":int(time.time()),
            "narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),
            "server_flags":["first_night_survived"]},
            "mire060":{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL",
                       "receipt":{"mireOutcome":"A_FULL"}},
            mire063.KEY:{**mire063.initial(),"readyForNext":True,"atHut":True,"status":"complete",
                         "decision":decision,"defeated":[mire063.BOSS],"rewardStatus":"granted"}}
        if mire_fixture:
            # Legacy, pre-investigation save for the signed chapter HUD smoke only.
            values = dict(character.narrative)
            del values[mire063.KEY]
            character.narrative = values
            character.hp = 47
            character.stamina = 63
        if report_fixture:
            state=ridge067.initial(decision)
            state.update(step="report",revision=67,choice="silent",bossDefeated=True)
            character.narrative={**character.narrative,ridge067.KEY:state}
        await db.commit()
asyncio.run(main())

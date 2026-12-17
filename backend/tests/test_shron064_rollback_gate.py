"""Pure aggregate and actual drain/claim replay on a disposable Shron database."""
from pathlib import Path

import pytest
from sqlalchemy import text

from app.core.config import settings
from app.domains.world import mire063 as story
from app.models.game import Character
from .test_mire063 import get, isolated, player, post, run, items_by_code
from .test_package5_integration import test_client

pytestmark = pytest.mark.asyncio
SQL = Path(__file__).resolve().parents[2] / "qa" / "shron064_rollback_gate.sql"
# Run exactly the same aggregate expression inside an actual read-only DB session.
QUERY = SQL.read_text().split("READ ONLY;", 1)[1].rsplit("COMMIT;", 1)[0].strip()


async def gate(ss):
    async with ss() as db:
        await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
        return (await db.execute(text(QUERY))).mappings().one()


@pytest.mark.parametrize("old,overrides,edge,field", [
    ("active", None, None, "old_active_or_orphaned"),
    ("goal", None, {"mire":"return"}, "old_active_or_orphaned"),
    ("debrief", None, None, "old_unreported"),
    ("unknown", None, None, "old_unknown"),
    ("goal", {"status":"combat","atHut":False,"battle":{"status":"active"}}, None, "story_active_combat"),
    ("goal", {"status":"prepare","atHut":False}, None, "story_in_field_or_returning"),
    ("goal", {"status":"return","atHut":False}, None, "story_in_field_or_returning"),
    ("goal", {"status":"decision","rewardStatus":"earned"}, None, "story_unsettled"),
    ("goal", {"status":"report","rewardStatus":"earned"}, None, "story_unsettled"),
    ("goal", {"status":"pending","rewardStatus":"waiting"}, None, "story_unsettled"),
    ("goal", {"version":2}, None, "story_unknown"),
    ("goal", {"status":"complete","rewardStatus":"waiting"}, None, "story_unknown"),
])
async def test_gate_blocks_unsafe_states(isolated, old, overrides, edge, field):
    c,ss=isolated
    id,_=await player(c,ss)
    before=await gate(ss)
    async with ss() as db:
        char=await db.get(Character,id)
        raw={**char.narrative, "mire060":{**char.narrative["mire060"],"state":old}}
        if overrides is not None:
            raw[story.KEY]={**story.initial(),**overrides}
        if edge:
            raw["edge"]=edge
        char.narrative=raw
        await db.commit()
    after=await gate(ss)
    assert after[field]==before[field]+1
    assert not after["permits_0521"]
    if field.startswith("story_") or field=="old_unknown":
        assert not after["permits_060_if_old_handler_unchanged"]
    if field in {"old_active_or_orphaned","old_unreported"}:
        assert after["permits_060_if_old_handler_unchanged"]==before["permits_060_if_old_handler_unchanged"]
    # Clean this synthetic row for other comparisons.
    async with ss() as db:
        char=await db.get(Character,id)
        raw=dict(char.narrative)
        raw.pop("edge",None)
        raw.pop(story.KEY,None)
        raw["mire060"]={"state":"goal"}
        char.narrative=raw
        await db.commit()
    assert await gate(ss)==before


async def test_drain_closes_starts_but_honors_report_once(isolated, monkeypatch):
    c,ss=isolated
    id,h=await player(c,ss)
    before=await gate(ss)
    monkeypatch.setattr(settings, "mire063_mode", "drain")
    v=await get(c,h)
    assert v["status"]=="paused" and not v["choices"]
    assert (await post(c,h,v,"investigate")).status_code==409
    async with ss() as db:
        char=await db.get(Character,id)
        s=story.initial()
        s.update(status="report", episode="sluice", decision="restore", rewardStatus="earned")
        char.narrative={**char.narrative,story.KEY:s}
        await db.commit()
    assert (await gate(ss))["story_unsettled"]==before["story_unsettled"]+1
    earned=await get(c,h)
    assert {choice["id"] for choice in earned["choices"]}=={"report"}
    done=await run(c,h,earned,"report")
    assert done["rewardStatus"]=="granted" and done["status"]=="complete"
    replay=await post(c,h,earned,"report")
    assert replay.status_code==200 and not replay.json()["commandApplied"]
    assert (await items_by_code(ss,id))[story.TROPHY["code"]]==1
    assert await gate(ss)==before

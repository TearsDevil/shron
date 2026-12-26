"""230 guide and discovery projection: native signed isolated HTTP, no gameplay reward."""
from copy import deepcopy
import asyncio
import pytest
from sqlalchemy import text
from app.domains.world import fate201, tale_discovery215
from app.domains.narrative import voices_072 as voices
from app.models.game import Character
from app.core.config import settings
from .test_fate203_xp import activate
from .test_ridge067_integration import isolated
from .test_package5_integration import test_client
from .test_mire060 import make_hero, items_by_code


@pytest.mark.asyncio
async def test_existing_player_guide_retry_and_native_profile_agree(isolated,monkeypatch):
    activate(monkeypatch)
    monkeypatch.setattr(settings,"enable_fate215_discovery",True)
    client,sessions=isolated
    cid,headers=await make_hero(client,sessions)
    async def snapshot():
        r=await client.get("/hut/snapshot",headers=headers);assert r.status_code==200,r.text
        return r.json()["me"]
    async def profile():
        r=await client.get("/v201/character",headers=headers);assert r.status_code==200,r.text
        return r.json()
    first=await snapshot();before=await profile()
    progress=first["fate230_progress"]
    assert progress=={**{k:before[k] for k in ("level","xp","earned","unspent")},"guideSeen":False}
    assert progress["unspent"]>0
    assert first["fate230_knownTales"]==[]
    assert (await client.post("/v201/character/guide",json={},headers={})).status_code==401
    assert (await client.post("/v201/character/guide",json={"xp":100},headers=headers)).status_code==422
    inventory=await items_by_code(sessions,cid)
    async with sessions() as db:
        char=await db.get(Character,cid)
        state=deepcopy(char.narrative)
        skills=deepcopy(char.skills)
        grant_count=await db.scalar(text("SELECT COUNT(*) FROM shron_fate201_grant WHERE character_id=:id"),dict(id=cid))
    results=await asyncio.gather(*(client.post("/v201/character/guide",json={},headers=headers) for _ in range(2)))
    assert all(r.status_code==200 and r.json()=={"guideSeen":True} for r in results)
    assert (await snapshot())["fate230_progress"]=={**progress,"guideSeen":True}
    assert await profile()==before
    assert await items_by_code(sessions,cid)==inventory
    async with sessions() as db:
        char=await db.get(Character,cid)
        assert char.narrative=={**state,fate201.GUIDE230:True}
        assert char.skills==skills
        assert grant_count==await db.scalar(text("SELECT COUNT(*) FROM shron_fate201_grant WHERE character_id=:id"),dict(id=cid))
        # Test fixture establishes a known invitation (not gameplay reward).
        raw=deepcopy(char.narrative);tale_discovery215.remember(raw,tale_discovery215.FERRY)
        char.narrative=raw;await db.commit()
    after=await snapshot()
    assert after["fate230_knownTales"]==[{"id":tale_discovery215.FERRY,"title":"Обратный перевоз"}]
    assert after["fate230_progress"]["guideSeen"]


def test_optional_note_two_known_clues_and_chronicle():
    from uuid import uuid4
    available=dict.fromkeys(voices.SCENES,True)
    state=voices.saved({})
    def pick(s,scene,choice):
        return voices.choose(s,available,s["revision"],scene,choice,str(uuid4()))[0]
    state=pick(state,"meet_borislav","watch_note")
    first=voices.view(state,available)["quest"]
    assert first["status"]=="in_progress" and first["clues"]==[]
    assert "не назначение" in first["summary"]
    state=pick(state,"first_workbench","listen")
    assert voices.view(state,available)["quest"]["clues"]==["first_workbench"]
    assert [n["id"] for n in voices.completed_notes217({voices.KEY:state})]==["meet_borislav","first_workbench"]
    state=pick(state,"first_expedition","thank")
    final=voices.view(state,available)["quest"]
    assert final["status"]=="completed" and len(final["clues"])==2
    book=voices.completed_notes217({voices.KEY:state})
    assert [r["id"] for r in book]==["meet_borislav","first_workbench","first_expedition"]
    assert "Обе приметы" in book[0]["response"]
    declined=pick(voices.saved({}),"meet_borislav","decline_note")
    assert voices.view(declined,available)["quest"]["clues"]==[]


@pytest.mark.asyncio
async def test_early_guide_denied_and_legacy_invalid_progress_does_not_block_login(isolated,monkeypatch):
    from uuid import uuid4,UUID
    activate(monkeypatch)
    client,sessions=isolated
    login=await client.post("/auth/telegram",json={"dev_tg_id":uuid4().int%2**48})
    assert login.status_code==200,login.text
    me=login.json()["snapshot"]["me"]
    headers={"Authorization":"Bearer "+login.json()["access_token"]}
    assert me["onboarding_step"]==0
    assert me["fate230_progress"]==dict(level=1,xp=0,earned=0,unspent=0,guideSeen=False)
    assert (await client.post("/v201/character/guide",json={},headers=headers)).status_code==409
    async with sessions() as db:
        hero=await db.get(Character,UUID(me["id"]))
        assert fate201.GUIDE230 not in (hero.narrative or {})
        hero.skills={**hero.skills,fate201.KEY:{"schema":99,"opaque":"preserve"}}
        await db.commit()
    snapshot=await client.get("/hut/snapshot",headers=headers)
    assert snapshot.status_code==200,snapshot.text
    assert "fate230_progress" not in snapshot.json()["me"]
    async with sessions() as db:
        hero=await db.get(Character,UUID(me["id"]))
        assert hero.skills[fate201.KEY]=={"schema":99,"opaque":"preserve"}

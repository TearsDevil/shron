import asyncio
import json
import os
from uuid import uuid4

import pytest
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.domains.narrative import voices_072 as voices
from app.domains.world import mire063
from app.models.game import Character
from .test_mire060 import make_hero, items_by_code
from .test_package5_integration import test_client

PATH = "/v072/voices"


def test_scope_only_named_dev_disposable_postgres():
    expected = "postgresql+asyncpg://local@127.0.0.1/shron_voices072"
    for url, env, enabled, allowed in [
        (expected,"test",True,True), (expected,"production",True,False), (expected,"test",False,False),
        (expected.replace("127.0.0.1","localhost"),"test",True,False),
        (expected.replace("shron_voices072","postgres"),"test",True,False),
        (expected+"?host=remote","test",True,False),
    ]:
        assert voices.isolated(make_url(url), enabled=enabled, environment=env) is allowed


def test_finite_optional_note_replay_and_conflict():
    initial = voices.saved({"unknown_old_field":7})
    conditions = dict.fromkeys(voices.SCENES, True)
    assert voices.saved({voices.KEY: {"version":1,"revision":1,"heard":{"meet_borislav":"watch_note"},"operations":{"x":[0,[],"watch_note"]}}}) == initial
    op = str(uuid4())
    state, applied = voices.choose(initial,conditions,0,"meet_borislav","watch_note",op)
    assert applied and initial["revision"] == 0
    assert voices.view(state,conditions)["quest"]["status"]=="in_progress"
    refused,_=voices.choose(initial,conditions,0,"meet_borislav","decline_note",str(uuid4()))
    assert voices.view(refused,conditions)["quest"]["status"]=="declined"
    assert [l["speaker"] for l in voices.view(state,conditions)["scenes"][0]["lines"]]==["Герой","Борислав"]
    restored = json.loads(json.dumps(state))
    assert voices.choose(restored, conditions, 0, "meet_borislav", "watch_note", op) == (restored, False)
    with pytest.raises(ValueError):
        voices.choose(restored, conditions, 1, "first_workbench", "listen", op)
    assert voices.choose(restored, conditions, 0, "first_workbench", "listen", str(uuid4())) == (restored, False)
    for scene in ("first_workbench", "first_expedition"):
        restored, _ = voices.choose(restored,conditions,restored["revision"],scene,"listen",str(uuid4()))
    assert voices.view(restored,conditions)["quest"]["status"] == "completed"


@pytest.mark.asyncio
async def test_disposable_dialogues_revision_eligibility_and_no_economy(test_client,monkeypatch):
    parsed = make_url(os.environ["SHRON_TEST_DATABASE_URL"])
    if not voices.isolated(parsed, enabled=True, environment="test"):
        pytest.skip("Voices endpoint may only use its explicit disposable database")
    client, sessions = test_client
    monkeypatch.setattr(settings,"app_env","development")
    char_id,headers=await make_hero(client,sessions)
    monkeypatch.setattr(settings,"enable_voices072",False)
    assert (await client.get(PATH,headers=headers)).status_code==404
    monkeypatch.setattr(settings,"enable_voices072",True)
    payload=(await client.get(PATH,headers=headers)).json()
    assert payload["revision"]==0 and len(payload["scenes"])==5
    assert payload["scenes"][3]["status"]=="locked"
    async with sessions() as db:
        hero=await db.get(Character,char_id)
        original=dict(hero.narrative)
        vitals=(hero.hp,hero.stamina,hero.status)
    inventory=await items_by_code(sessions,char_id)
    async def post(scene,choice,rev,operation=None):
        return await client.post(PATH,headers=headers,json=dict(revision=rev,sceneId=scene,choiceId=choice,
                                                                operationId=operation or str(uuid4())))
    assert (await post("gatekeeper_return","listen",0)).status_code==409
    op=str(uuid4())
    replies=await asyncio.gather(post("meet_borislav","watch_note",0,op),post("meet_borislav","watch_note",0,op))
    assert [r.status_code for r in replies]==[200,200]
    assert sum(r.json()["applied"] for r in replies)==1
    assert not (await post("first_workbench","listen",0)).json()["applied"]
    assert (await post("first_workbench","listen",1)).json()["applied"]
    assert (await post("first_expedition","thank",2)).json()["quest"]["status"]=="completed"
    assert (await client.get(PATH,headers=headers)).json()["revision"]==3
    async with sessions() as db:
        hero=await db.get(Character,char_id)
        assert {k:v for k,v in hero.narrative.items() if k != voices.KEY} == original
        assert (hero.hp,hero.stamina,hero.status)==vitals
        state=mire063.initial(); state.update(status="investigation",atHut=False,discovered=True)
        hero.narrative={**hero.narrative,mire063.KEY:state}
        await db.commit()
    assert await items_by_code(sessions,char_id)==inventory
    assert (await post("gatekeeper_warning","listen",3)).json()["applied"]
    async with sessions() as db:
        hero=await db.get(Character,char_id)
        state={**hero.narrative[mire063.KEY],"status":"report","atHut":True,"defeated":[mire063.BOSS]}
        hero.narrative={**hero.narrative,mire063.KEY:state}
        await db.commit()
    final=(await post("gatekeeper_return","thank",4)).json()
    assert final["revision"]==5 and all(s["status"]=="completed" for s in final["scenes"])

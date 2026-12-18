import asyncio
import json
import os
from uuid import uuid4

import pytest
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.domains.narrative import voices_072 as voices
from app.domains.world import mire063, ridge067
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


def test_live_voice_opt_in_never_reuses_qa_admission():
    remote = make_url("postgresql+asyncpg://service@db.example.invalid/postgres?ssl=require")
    def allowed(url=remote, enabled=True, binding_scope="live", bot_token="123456:UNIT_TEST_PLACEHOLDER"):
        return voices.live(url, enabled=enabled, binding_scope=binding_scope, bot_token=bot_token)
    assert allowed()
    assert not allowed(enabled=False)
    assert not allowed(binding_scope="isolated")
    assert not allowed(binding_scope=None)
    assert not allowed(bot_token="")
    assert not allowed(bot_token="123456:LOCAL_TEST_BOT")
    for dsn in (
        "postgresql+asyncpg://service@127.0.0.1/postgres",
        "postgresql+asyncpg://service@[::ffff:127.0.0.1]/postgres",
        "postgresql+asyncpg://service@localhost./postgres",
        "postgresql+asyncpg://service@db.example.invalid/shron_voices072",
        "sqlite+aiosqlite:///prod.db",
    ):
        assert not allowed(make_url(dsn))
    assert not voices.isolated(remote, enabled=True, environment="production")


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


def test_stale_server_cannot_replace_optional_future_or_damaged_state():
    for payload in (None, {"version": True}, {"version": 2, "opaque": ["keep"]},
                    {"version": 1, "revision": 1, "heard": {"meet_borislav": "watch_note"},
                     "operations": {"op": [-1, "meet_borislav", "watch_note"]}}):
        raw={voices.KEY: payload}
        original=json.loads(json.dumps(raw))
        with pytest.raises(ValueError):
            voices.writable_saved(raw)
        assert raw==original
    assert voices.writable_saved({}) == voices.saved({})


def test_read_only_ridge_notices_require_real_local_milestones():
    s=ridge067.initial("restore")
    raw={ridge067.KEY:s}
    assert not voices.ridge_notices(raw)
    raw[mire063.KEY]={"status":"complete","atHut":True,"readyForNext":True,"decision":"restore","defeated":[mire063.BOSS]}
    s.update(away=True,step="markers",encounter="slope_wolf")
    assert not voices.ridge_notices(raw)
    s["encounter"]=None
    assert [n["id"] for n in voices.ridge_notices(raw)]==["ch2_marker_true"]
    s.update(step="ascent",weather={"sheltered":True})
    assert [n["id"] for n in voices.ridge_notices(raw)]==["ch2_shelter_wall"]
    s["step"]="tower_prep"
    assert not voices.ridge_notices(raw)
    s["clues"]=list(ridge067.CLUES)
    before=json.loads(json.dumps(raw))
    assert [n["id"] for n in voices.ridge_notices(raw)]==["ch2_boss_prefight"]
    assert raw==before
    s["battle"]={"status":"active"}
    assert not voices.ridge_notices(raw)


def test_witness_stance_hidden_without_authoritative_completion_and_no_old_story_effect():
    from types import SimpleNamespace
    old={"status":"complete","atHut":True,"readyForNext":True,"decision":"secret","defeated":[mire063.BOSS]}
    ridge=ridge067.initial("secret")
    hero=SimpleNamespace(id=uuid4(),narrative={mire063.KEY:old,ridge067.KEY:ridge},customization_completed=True)
    assert not voices.canonical(hero,ridge_enabled=True)[voices.WITNESS_SCENE]
    ridge.update(step="report",away=False,bossDefeated=True,clues=["watch_ledger"])
    assert not voices.canonical(hero)[voices.WITNESS_SCENE]
    avail=voices.canonical(hero,ridge_enabled=True)
    assert avail[voices.WITNESS_SCENE]
    before=json.loads(json.dumps(hero.narrative))
    for stance in ("with_consent","keep_private"):
        state,applied=voices.choose(voices.saved(hero.narrative),avail,0,voices.WITNESS_SCENE,stance,str(uuid4()))
        assert applied and state["heard"][voices.WITNESS_SCENE]==stance
        assert hero.narrative==before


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
    async with sessions() as db:
        hero=await db.get(Character,char_id)
        future={"version":2,"opaque":{"receipt":"remains"}}
        hero.narrative={**hero.narrative,voices.KEY:future}
        await db.commit()
    assert (await client.get(PATH,headers=headers)).status_code==200
    assert (await post("meet_borislav","watch_note",0)).status_code==409
    async with sessions() as db:
        hero=await db.get(Character,char_id)
        assert hero.narrative[voices.KEY]==future


def test_gatekeeper_voice_only_in_canonical_preparation():
    state=voices.saved({})
    available={"gatekeeper_warning":True}
    canonical=mire063.initial()
    canonical.update(status="prepare",atHut=False,discovered=True,activeEnemy=mire063.BOSS)
    for saved, speaker in [
        (canonical,"Гатейник"),
        ({**canonical,"activeEnemy":None},"Герой"),
        ({**canonical,"status":"investigation"},"Герой"),
        ({**canonical,"status":"combat"},"Герой"),
        ({**canonical,"atHut":True},"Герой"),
        ({**canonical,"defeated":[mire063.BOSS]},"Герой"),
    ]:
        result=voices.view(state,available,boss_nearby=voices.gatekeeper_prepared({mire063.KEY:saved}))
        scene=next(scene for scene in result["scenes"] if scene["id"]=="gatekeeper_warning")
        assert scene["lines"][0]["speaker"]==speaker
        assert {choice["id"] for choice in scene["choices"]}=={"listen","thank"}
        assert result["revision"]==0 and not result["applied"]

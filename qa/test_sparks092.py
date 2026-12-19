"""Pure and optional isolated HTTP/real PostgreSQL verification for the QA app."""
import asyncio
import os
import uuid
from urllib.parse import urlsplit

import httpx
import pytest

import sparks092_rules as r


def play(s, action, now=None):
    return r.apply(s,action,s["asOf"] if now is None else now,demo=True)


def spirits():
    s=r.initial(100)
    for _ in range(5): s=play(s,"demo_lethal")
    return s


def test_separated_outcomes_and_last_life():
    s=r.initial(100)
    for kind in ("injury","trauma","rescue","loot_loss"):
        s=play(s,"demo_"+kind)
        assert s["lastOutcome"]["kind"]==kind and s["sparks"]==5
    assert s["lastOutcome"]["lootLossPct"]==20
    s=spirits()
    assert s["sparks"]==0 and s["cycle"]==1 and s["readyAt"]==100+r.FREE
    with pytest.raises(r.Rejected): play(s,"demo_lethal")
    for task in r.TASKS:
        s=play(s,task)
        with pytest.raises(r.Rejected): play(s,task)
    assert s["readyAt"]==100+r.FLOOR and s["riteUnits"]==20 and s["rareTokens"]==1
    with pytest.raises(r.Rejected): play(s,"revive",s["readyAt"]-1)
    s=play(s,"revive",s["readyAt"])
    assert s["sparks"]==1 and s["lastOutcome"]["kind"]=="revived"
    with pytest.raises(r.Rejected): play(s,"revive")


def test_natural_timer_caps_without_double_tick_or_spirit_stockpiling():
    s=spirits()
    assert r.project(s,100+10*r.NATURAL)["sparks"]==0
    s=play(s,"revive",s["readyAt"])
    due=s["nextNaturalAt"]
    assert s["sparks"]==1 and r.project(s,due-1)["sparks"]==1
    assert r.project(s,due)["sparks"]==2
    assert r.project(s,due)["sparks"]==2 and s["sparks"]==1
    assert r.project(s,due+10*r.NATURAL)["sparks"]==3
    assert r.project(s,due+10*r.NATURAL)["nextNaturalAt"] is None
    s=play(s,"rite4",due+10*r.NATURAL)
    assert s["sparks"]==4 and s["riteUnits"]==12
    s=play(s,"rite5")
    assert s["sparks"]==5 and s["riteUnits"]==s["rareTokens"]==0
    with pytest.raises(r.Rejected): play(s,"rite5")
    s=play(play(play(s,"demo_lethal"),"demo_lethal"),"demo_lethal")
    due=s["nextNaturalAt"]
    s=play(s,"demo_lethal",s["asOf"]+r.HOUR)
    assert s["sparks"]==1 and s["nextNaturalAt"]==due


def test_cutoffs_are_monotonic_and_demo_gate_rejects():
    s=r.initial(100)
    for command in (*r.DEMO,*r.CLOCK_ACTIONS):
        with pytest.raises(r.Rejected): r.apply(s,command,100,demo=False)
    easy=r.proposed_outcome(region=0,enemy=0,hp=1,stamina=1,gear=1,escape=1,draw=.95)
    brutal=r.proposed_outcome(region=1,enemy=1,hp=0,stamina=0,gear=0,escape=0,draw=.95)
    assert easy=="rescue" and brutal=="death"


def test_real_postgres_revisions_reconnect_and_canonical_snapshot():
    if os.getenv("SHRON_SPARKS092_QA") != "1":
        pytest.skip("integration test requires explicitly opted-in disposable PostgreSQL")
    url=urlsplit(os.environ["DATABASE_URL"])
    assert url.hostname=="127.0.0.1" and url.path=="/shron_mire063_ridge067" and not url.query

    async def proof():
        from app.main import app as canonical
        # The imported regular application does not register either experimental route.
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=canonical),base_url="http://testserver") as ordinary:
            assert (await ordinary.get("/v092/sparks")).status_code==404
            assert (await ordinary.get("/experiments/five-sparks")).status_code==404
        from sparks092_app import app
        from app.core.database import engine
        from app.core.game_data import game_data_manager
        await game_data_manager.reload(trigger="pytest")
        transport=httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport,base_url="http://testserver") as c:
            assert (await c.get("/v092/sparks")).status_code==401
            login=await c.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int % (2**50),"dev_name":"Isolated 092"})
            assert login.is_success,login.text
            h={"Authorization":"Bearer "+login.json()["access_token"]}
            async def get(client=c):
                ans=await client.get("/v092/sparks",headers=h)
                assert ans.is_success and ans.headers["Cache-Control"]=="private, no-store"
                return ans.json()
            async def post(action,rev):
                return await c.post("/v092/sparks/command",json={"revision":rev,"action":action},headers=h)
            async def canon():
                res=await c.get("/hut/snapshot",headers=h)
                assert res.is_success,res.text
                me=res.json()["me"]
                return {k:me[k] for k in ("id","name","gender","hp","stamina","inventory","status") if k in me}
            unchanged=await canon()
            s=await get()
            assert s["sparks"]==5 and s["revision"]==0
            for _ in range(5):
                reply=await post("demo_lethal",s["revision"])
                assert reply.is_success,reply.text
                s=reply.json()
            assert not (await post("demo_lethal",s["revision"])).is_success
            assert s["spirit"] and s["sparks"]==0
            for action in r.TASKS:
                race=await asyncio.gather(post(action,s["revision"]),post(action,s["revision"]))
                assert all(x.is_success for x in race)
                assert sum(x.json()["applied"] for x in race)==1
                s=await get()
            assert len(s["usedTasks"])==4
            s=(await post("advance_12h",s["revision"])).json()
            assert s["canRevive"]
            source=s["revision"]
            race=await asyncio.gather(*(post("revive",source) for _ in range(3)))
            assert all(x.is_success for x in race)
            assert sum(x.json()["applied"] for x in race)==1
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://testserver") as reopened:
                s=await get(reopened)
                assert s["revision"]==source+1 and s["sparks"]==1 and s["lastOutcome"]["kind"]=="revived"
            assert (await post("revive",s["revision"])).status_code==409
            assert (await post("advance_48h",s["revision"])).json()["sparks"]==2
            assert await canon()==unchanged
        await engine.dispose()
    asyncio.run(proof())

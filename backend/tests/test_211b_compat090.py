"""Private 0.9 preserves old generation fences, never executes a reset."""
import asyncio
import uuid
from pathlib import Path
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from fastapi import HTTPException
from app.core.config import settings
from app.domains.auth.telegram import decode_session_token,owner_reset_history
from app.models.game import Character
from app.main import app,fate_release_readiness,health_check,ready
from tests.test_package5_integration import test_client,_build_signed_init_data


@pytest.mark.asyncio
async def test_generation_chain_auth_and_ws_without_reset(test_client,monkeypatch):
    client,sessions=test_client
    owner=uuid.uuid4().int%2**52; bot="100:LOCAL_CANDIDATE"
    for k,v in dict(bot_token=bot,app_env="development",secret_key="local-candidate-reset-test-strong",owner_reset211a_telegram_id=owner,enable_owner_reset211a=False,enable_owner_reset211b=False,five_sparks153_enabled=True,enable_decision_memory196=True).items(): monkeypatch.setattr(settings,k,v)
    monkeypatch.setattr("app.api.ws_hut.AsyncSessionLocal",sessions)
    body={"init_data":_build_signed_init_data(owner,"QA",bot)}
    async def login():
        r=await client.post("/auth/telegram",json=body);assert r.status_code==200,r.text
        return r.json()
    original=await login()
    cid=uuid.UUID(original["snapshot"]["me"]["id"]);hid=uuid.UUID(original["snapshot"]["hut"]["id"])
    initial=original["access_token"]
    assert "ownerReset211a" not in decode_session_token(initial)
    async with sessions() as db:
        char=await db.get(Character,cid);uid=char.user_id
        a,b,d=uuid.uuid4(),uuid.uuid4(),uuid.uuid4()
        await db.execute(text("INSERT INTO shron_owner_reset211a(id,user_id,character_id,before_state,after_state) VALUES(:i,:u,:c,'{}','{}')"),{"i":a,"u":uid,"c":cid})
        await db.commit()
    first=(await login())["access_token"];assert decode_session_token(first)["ownerReset211a"]==str(a)
    for ordinal,generation,prior in [(2,b,a),(3,d,b)]:
        async with sessions() as db:
            await db.execute(text("INSERT INTO shron_owner_reset211b(id,user_id,character_id,ordinal,prior_generation,before_state,after_state) VALUES(:i,:u,:c,:n,:p,'{}','{}')"),{"i":generation,"u":uid,"c":cid,"n":ordinal,"p":prior})
            await db.commit()
        latest=(await login())["access_token"]
        assert decode_session_token(latest)["ownerReset211a"]==str(generation)
        if ordinal==2:second=latest
    for stale in (initial,first,second):
        assert (await client.get("/hut/snapshot",headers={"Authorization":"Bearer "+stale})).status_code==401
        inbound,outbound=asyncio.Queue(),asyncio.Queue()
        await inbound.put({"type":"websocket.connect"})
        await app({"type":"websocket","path":f"/ws/hut/{hid}","headers":[],"query_string":b"","scheme":"ws","subprotocols":["shron",stale]},inbound.get,outbound.put)
        event=await outbound.get();assert event["type"]=="websocket.close" and event["code"]==4401
    h={"Authorization":"Bearer "+latest}
    assert (await client.get("/hut/snapshot",headers=h)).status_code==200
    # Fresh WebSocket authenticates against the same newest UUID.
    inbound,outbound=asyncio.Queue(),asyncio.Queue();await inbound.put({"type":"websocket.connect"})
    task=asyncio.create_task(app({"type":"websocket","path":f"/ws/hut/{hid}","headers":[],"query_string":b"","scheme":"ws","subprotocols":["shron",latest]},inbound.get,outbound.put))
    try:
        accept=await asyncio.wait_for(outbound.get(),5);assert accept["type"]=="websocket.accept"
    finally:
        await inbound.put({"type":"websocket.disconnect","code":1000});await asyncio.wait_for(task,5)
    assert (await client.get("/owner-reset/status",headers=h)).status_code==404
    assert (await client.post("/owner-reset/prepare",headers=h,json={})).status_code==404
    assert (await client.post("/owner-reset/confirm",headers=h,json={"token":"bad","confirmationText":"НАЧАТЬ ЗАНОВО"})).status_code==404
    async with sessions() as db:
        assert await owner_reset_history(db,uid)==(str(d),3)
        await db.execute(text("ALTER TABLE shron_owner_reset211b RENAME TO temp_211b_missing"))
        with pytest.raises(HTTPException) as exc:await owner_reset_history(db,uid)
        assert exc.value.status_code==503
        await db.rollback()
        # Even the latest B archive must not restore over an active Fate ledger.
        script=(Path(__file__).parents[2]/"ops/shron211b_owner_reset_restore.sql").read_text()
        block=script[script.index("DO $restore$"):script.index("COMMIT;")]
        await db.execute(text("SELECT set_config('shron.reset_backup_id',:i,true)"),{"i":str(d)})
        with pytest.raises(DBAPIError,match="0.8 schema"):await db.execute(text(block))
        await db.rollback()
        assert await owner_reset_history(db,uid)==(str(d),3)
    for a_flag,b_flag in ((True,False),(False,True),(True,True)):
        monkeypatch.setattr(settings,"enable_owner_reset211a",a_flag);monkeypatch.setattr(settings,"enable_owner_reset211b",b_flag)
        monkeypatch.setattr(settings,"app_env","production")
        with pytest.raises(HTTPException) as exc:fate_release_readiness()
        assert exc.value.status_code==503
        assert (await client.get("/owner-reset/status",headers=h)).status_code==404
    monkeypatch.setattr(settings,"enable_owner_reset211a",False);monkeypatch.setattr(settings,"enable_owner_reset211b",False)
    response=await health_check()
    assert response["ownerReset211a"] is False and response["ownerReset211b"] is False
    # Fresh isolated database for this compatibility test only. Production
    # startup must refuse a restored archive with omitted/mismatched owner ID.
    assert (await ready())["database_revision"]=="0005_fate201"
    for wrong in (0,owner+1):
        monkeypatch.setattr(settings,"owner_reset211a_telegram_id",wrong)
        with pytest.raises(HTTPException) as exc:await ready()
        assert exc.value.status_code==503 and "поколение" in exc.value.detail
    monkeypatch.setattr(settings,"owner_reset211a_telegram_id",owner)
    assert (await ready())["database_revision"]=="0005_fate201"

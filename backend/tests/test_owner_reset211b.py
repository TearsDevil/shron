"""Private repeated reset and exact restore on dedicated PostgreSQL only."""
import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from app.core.config import settings
from app.models.game import Character
from app.ws.manager import ws_manager
from tests.test_owner_reset211a import actors,login,snapshot
from tests.test_package5_integration import test_client

pytestmark=[pytest.mark.asyncio,pytest.mark.skipif(os.getenv("SHRON_OWNER_RESET211A_TEST")!="1",reason="Dedicated owner reset DB only")]

async def latest(db,uid):
    first=await db.scalar(text("SELECT to_jsonb(a) FROM shron_owner_reset211a a WHERE user_id=:u"),{"u":uid})
    rest=await db.scalar(text("SELECT coalesce(jsonb_agg(to_jsonb(b) ORDER BY ordinal),'[]') FROM shron_owner_reset211b b WHERE user_id=:u"),{"u":uid})
    return first,rest

async def restore(db,backup,file):
    script=(Path(__file__).parents[2]/"ops"/file).read_text()
    block=script[script.index("DO $restore$"):script.index("COMMIT;")]
    await db.execute(text("SELECT set_config('shron.reset_backup_id',:i,true)"),{"i":str(backup)})
    await db.execute(text(block))

async def test_three_generations_archive_integrity_native_rewards_and_restore(actors,monkeypatch):
    client,sessions,owner,h,cid,uid,hid,peer_h,peer,before=actors
    monkeypatch.setattr(settings,"enable_owner_reset211b",True)
    from app.main import ready,health_check
    from app.core.database import engine
    from fastapi import HTTPException
    assert (await ready())["database_revision"]=="0004_bestiary084"
    assert (await health_check())["ownerReset211b"] is True
    monkeypatch.setattr(settings,"owner_reset211a_telegram_id",owner+547)
    with pytest.raises(HTTPException) as exc:await ready()
    assert exc.value.status_code==503
    monkeypatch.setattr(settings,"owner_reset211a_telegram_id",owner)
    await engine.dispose()
    prior=None; archived=[];old_headers=[];old_tokens=[];item_ids=set()
    class Socket:
        def __init__(self):self.closed=[]
        async def accept(self,**kwargs):pass
        async def close(self,code):self.closed.append(code)
        async def send_json(self,_message):pass
    peer_ws=Socket();peer_sid=await ws_manager.connect(hid,peer,peer_ws)
    for count in range(1,4):
        status=await client.get("/owner-reset/status",headers=h)
        assert status.status_code==200,status.text
        assert status.json()=={"available":True,"eligible":True,"resetCount":count-1,"repeatEnabled":True}
        prep=await client.post("/owner-reset/prepare",json={},headers=h)
        assert prep.status_code==200,prep.text
        assert prep.json()["generation"]==count
        token={"token":prep.json()["token"],"confirmationText":prep.json()["confirmationText"]}
        old_headers.append(h);old_tokens.append(token)
        old_ws=Socket();await ws_manager.connect(hid,cid,old_ws)
        replies=await asyncio.gather(*(client.post("/owner-reset/confirm",headers=h,json=token) for _ in range(2)))
        assert sorted(r.status_code for r in replies)==[200,401],[r.text for r in replies]
        result=next(r.json() for r in replies if r.status_code==200);assert result["generation"]==count
        backup=uuid.UUID(result["backupId"])
        assert old_ws.closed==[4401] and peer_ws.closed==[]
        for stale in old_headers:
            assert (await client.get("/hut/snapshot",headers=stale)).status_code==401
            assert (await client.post("/hut/onboarding/stoke-stove",headers=stale,json={"choice":"DARING"})).status_code==401
        async with sessions() as db:
            first,rest=await latest(db,uid)
            rows=[first,*rest];assert len(rows)==count
            assert rows[:-1]==archived
            archived=rows
            row=rows[-1]
            assert uuid.UUID(row["id"])==backup
            if count>1:assert row["ordinal"]==count and row["prior_generation"]==str(prior)
            assert row["after_state"]["items"]==[] and row["after_state"]["character"]["onboarding_step"]==0
            ids={item["id"] for item in row["before_state"]["items"]}
            assert not ids.intersection(item_ids);item_ids.update(ids)
            assert await snapshot(db,uid,cid,hid,peer)==before
            if count==3:
                # Earlier generations must never be importable into latest.
                with pytest.raises(DBAPIError,match="no longer the latest generation"):
                    await restore(db,uuid.UUID(first["id"]),"shron211a_owner_reset_restore.sql")
                await db.rollback()
                with pytest.raises(DBAPIError,match="no longer the latest generation"):
                    await restore(db,uuid.UUID(rest[0]["id"]),"shron211b_owner_reset_restore.sql")
                await db.rollback()
                await restore(db,backup,"shron211b_owner_reset_restore.sql")
                assert await db.scalar(text("SELECT to_jsonb(c) FROM characters c WHERE id=:c"),{"c":cid})==row["before_state"]["character"]
                assert await db.scalar(text("SELECT COALESCE(jsonb_agg(to_jsonb(i) ORDER BY id),'[]') FROM items i WHERE owner_char_id=:c"),{"c":cid})==row["before_state"]["items"]
                assert await snapshot(db,uid,cid,hid,peer)==before
                with pytest.raises(DBAPIError,match="post-reset state has progressed"):
                    await restore(db,backup,"shron211b_owner_reset_restore.sql")
                await db.rollback()
                # Archive rows immutable even to normal owner of DB.
                with pytest.raises(DBAPIError,match="append-only"):
                    await db.execute(text("UPDATE shron_owner_reset211b SET ordinal=ordinal WHERE id=:i"),{"i":backup})
                await db.rollback()
                assert await latest(db,uid)==(first,rest)
        prior=backup
        h,new_c=await login(client,owner,"Владелец");assert new_c==cid
        for stale_token in old_tokens:
            assert (await client.post("/owner-reset/confirm",headers=h,json=stale_token)).status_code==409
        # Native old onboarding scout is a genuine per-game source; no duplicate
        # grant under concurrent requests. No transfer or shared mutation.
        if count<3:
            assert (await client.post("/hut/onboarding/stoke-stove",headers=h,json={"choice":"DARING"})).status_code==200
            assert (await client.post("/hut/onboarding/start-scout",headers=h)).status_code==200
            async with sessions() as db:
                char=await db.get(Character,cid);char.expedition_ends_at=datetime.now(timezone.utc)-timedelta(seconds=1);await db.commit()
            claims=await asyncio.gather(*(client.post("/hut/onboarding/claim-scout",headers=h) for _ in range(2)))
            assert sorted(r.status_code for r in claims)==[200,400],[r.text for r in claims]
            async with sessions() as db:
                assert await db.scalar(text("SELECT SUM(quantity) FROM items WHERE owner_char_id=:c"),{"c":cid})==7
                assert await snapshot(db,uid,cid,hid,peer)==before
    monkeypatch.setattr(settings,"enable_owner_reset211b",False)
    assert (await client.get("/owner-reset/status",headers=h)).json()["eligible"] is False
    assert (await client.get("/hut/snapshot",headers=h)).status_code==200
    assert (await client.get("/hut/snapshot",headers=old_headers[1])).status_code==401
    monkeypatch.setattr(settings,"enable_owner_reset211a",False)
    assert (await client.get("/owner-reset/status",headers=h)).status_code==404
    assert (await client.get("/hut/snapshot",headers=old_headers[0])).status_code==401
    # Missing B archive even with flag off must not revive an A generation.
    from app.domains.auth.telegram import owner_reset_history
    async with sessions() as db:
        await db.execute(text("ALTER TABLE shron_owner_reset211b RENAME TO temp_211b_missing"))
        with pytest.raises(HTTPException) as exc:await owner_reset_history(db,uid)
        assert exc.value.status_code==503
        await db.rollback()
    # After post-reset progress, even the latest archive restore is forbidden.
    async with sessions() as db:
        char=await db.get(Character,cid);char.hp=71;await db.commit()
        with pytest.raises(DBAPIError,match="post-reset state has progressed"):
            await restore(db,prior,"shron211b_owner_reset_restore.sql")
        await db.rollback()
        assert await db.scalar(text("SELECT hp FROM characters WHERE id=:c"),{"c":cid})==71
    await ws_manager.disconnect(hid,peer,peer_sid)

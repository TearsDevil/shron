"""Owner-only reset on a synthetic, isolated PostgreSQL with real Telegram HMAC."""
import asyncio
import json
import os
import time
import uuid
from pathlib import Path

import pytest
from sqlalchemy import text
from app.core.config import settings
from app.main import app
from app.models.game import Character, Item, ItemCategory
from tests.test_package5_integration import test_client, _build_signed_init_data

pytestmark=[pytest.mark.asyncio, pytest.mark.skipif(app.version.startswith("0.9"), reason="Legacy reset permanently disabled in Fate schema"), pytest.mark.skipif(os.getenv("SHRON_OWNER_RESET211A_TEST")!="1", reason="Dedicated isolated owner reset DB with private extension tables required")]

async def login(client,tg, name):
    r=await client.post("/auth/telegram",json={"init_data":_build_signed_init_data(tg,name,settings.bot_token)})
    assert r.status_code==200,r.text
    return {"Authorization":"Bearer "+r.json()["access_token"]},uuid.UUID(r.json()["snapshot"]["me"]["id"])


async def snapshot(db,uid,cid,hid,other):
    queries={
      "shared_hut":("SELECT to_jsonb(h) FROM huts h WHERE id=:hid",{"hid":hid}),
      "shared_rooms":("SELECT jsonb_agg(to_jsonb(r) ORDER BY r.id) FROM hut_rooms r WHERE hut_id=:hid",{"hid":hid}),
      "shared_items":("SELECT jsonb_agg(to_jsonb(i) ORDER BY i.id) FROM items i WHERE hut_id=:hid AND owner_char_id IS DISTINCT FROM :cid",{"hid":hid,"cid":cid}),
      "other":("SELECT to_jsonb(c) FROM characters c WHERE id=:other",{"other":other}),
      "user":("SELECT to_jsonb(u) FROM users u WHERE id=:uid",{"uid":uid}),
    }
    return {k:await db.scalar(text(q),p) for k,(q,p) in queries.items()}

@pytest.fixture
async def actors(test_client,monkeypatch):
    client,sessions=test_client
    owner=uuid.uuid4().int%2**52
    for key,val in {"app_env":"development","bot_token":"123456:LOCAL_RESET_ONLY","secret_key":"isolated-reset-tests-secret","owner_reset211a_telegram_id":owner,"enable_owner_reset211a":True}.items():
        monkeypatch.setattr(settings,key,val)
    headers,cid=await login(client,owner,"Владелец")
    peer_headers,peer=await login(client,owner+1,"Сосед")
    async with sessions() as db:
        char=await db.get(Character,cid)
        other=await db.get(Character,peer)
        other.hut_id=char.hut_id
        char.name="Старый герой"
        char.hp=72;char.stamina=44;char.has_chill=False;char.onboarding_step=8
        char.narrative={"revision":45,"position":[150,765],"progress":{"done":True}}
        char.bestiary084={"old":True}
        char.appearance={"preset":"preset_f_scout_0"}
        char.biography_log=[{"text":"Прошлое"}]
        char.skills={"crafting":{"level":3,"exp":19}}
        item=Item(owner_char_id=cid,hut_id=char.hut_id,template_code="oak_wood",category=ItemCategory.RESOURCE,quantity=3,genetics={"x":"y"})
        shared=Item(owner_char_id=None,hut_id=char.hut_id,template_code="oak_wood",category=ItemCategory.RESOURCE,quantity=13)
        db.add_all([item,shared]);await db.flush()
        await db.execute(text("""INSERT INTO shron_memory196(user_id,scope,location_id,location_label,story_id,story_label,stage_id,stage_label,decision_id,decision_label,variant,result,effects)
          VALUES(:u,'test','test','Тест','s','История','a','Этап','d','Выбор','r','Итог','[]')"""),{"u":char.user_id})
        await db.execute(text("INSERT INTO shron_memory_operation196(user_id,operation) VALUES(:u,'old-test')"),{"u":char.user_id})
        await db.commit()
        uid,hid=char.user_id,char.hut_id
        before=await snapshot(db,uid,cid,hid,peer)
    return client,sessions,owner,headers,cid,uid,hid,peer_headers,peer,before


async def test_owner_reset_auth_atomic_replay_and_isolation(actors,monkeypatch):
    client,sessions,owner,h,cid,uid,hid,peer_h,peer,before=actors
    assert (await client.get("/owner-reset/status",headers=peer_h)).status_code==404
    dev=await client.post("/auth/telegram",json={"dev_tg_id":owner})
    assert (await client.get("/owner-reset/status",headers={"Authorization":"Bearer "+dev.json()["access_token"]})).status_code==404
    assert (await client.get("/owner-reset/status",headers=h)).json()=={"available":True,"eligible":True}
    prep=(await client.post("/owner-reset/prepare",headers=h,json={})).json()
    body={"token":prep["token"],"confirmationText":prep["confirmationText"]}
    assert (await client.post("/owner-reset/confirm",headers=h,json={**body,"confirmationText":"нет"})).status_code==409
    assert (await client.post("/owner-reset/confirm",headers=h,json={**body,"token":body["token"]+"a"})).status_code==409
    from app.api.owner_reset211a import seal,unseal
    expired=seal({**unseal(body["token"]),"exp":int(time.time())-1})
    assert (await client.post("/owner-reset/confirm",headers=h,json={**body,"token":expired})).status_code==409
    # Owner sessions close without touching shared sockets.
    from app.ws.manager import ws_manager
    class Socket:
        def __init__(self):self.closed=[]
        async def accept(self,**kwargs):pass
        async def close(self,code):self.closed.append(code)
        async def send_json(self,_message):pass
    old_ws,peer_ws=Socket(),Socket()
    old_sid=await ws_manager.connect(hid,cid,old_ws)
    peer_sid=await ws_manager.connect(hid,peer,peer_ws)
    # Concurrent same token: exactly one reset, no extra archive or item grant.
    replies=await asyncio.gather(*(client.post("/owner-reset/confirm",headers=h,json=body) for _ in range(2)))
    assert sorted(r.status_code for r in replies)==[200,401],[r.text for r in replies]
    backup=next(r.json()["backupId"] for r in replies if r.status_code==200)
    assert (await client.get("/hut/snapshot",headers=h)).status_code==401
    assert (await client.post("/hut/onboarding/stoke-stove",headers=h,json={"choice":"DARING"})).status_code==401
    assert old_ws.closed==[4401] and peer_ws.closed==[]
    await ws_manager.disconnect(hid,peer,peer_sid)
    async with sessions() as db:
        char=await db.get(Character,cid)
        assert char.name=="Владелец" and char.onboarding_step==0 and char.has_chill
        assert char.narrative is None and char.bestiary084 is None
        assert await snapshot(db,uid,cid,hid,peer)==before
        record=(await db.execute(text("SELECT * FROM shron_owner_reset211a WHERE id=:i"),{"i":uuid.UUID(backup)})).mappings().one()
        assert record["before_state"]["character"]["hp"]==72
        assert record["before_state"]["items"][0]["quantity"]==3
        assert len(record["before_state"]["shron_memory196"])==1
        assert record["after_state"]["items"]==[]
        assert record["after_state"]["shron_memory196"]==[]
        # Real archive restore SQL body, within isolated transaction. Compare full
        # row JSON exact after restoration, shared rows byte-for-byte unchanged.
        script=(Path(__file__).parents[2]/"ops/shron211a_owner_reset_restore.sql").read_text()
        block=script[script.index("DO $restore$"):script.index("COMMIT;")]
        await db.execute(text("SELECT set_config('shron.reset_backup_id',:i,true)"),{"i":backup})
        await db.execute(text(block))
        assert await db.scalar(text("SELECT to_jsonb(c) FROM characters c WHERE id=:c"),{"c":cid})==record["before_state"]["character"]
        assert await db.scalar(text("SELECT jsonb_agg(to_jsonb(i) ORDER BY i.id) FROM items i WHERE owner_char_id=:c"),{"c":cid})==record["before_state"]["items"]
        assert await snapshot(db,uid,cid,hid,peer)==before
        await db.rollback()
    # New verified token gets fresh onboarding but cannot reset a second time.
    new_h,new_c=await login(client,owner,"Владелец")
    assert new_c==cid
    assert (await client.get("/owner-reset/status",headers=new_h)).json()["eligible"] is False
    assert (await client.post("/owner-reset/confirm",headers=new_h,json=body)).status_code==409
    assert (await client.post("/owner-reset/prepare",headers=new_h,json={})).status_code==409
    monkeypatch.setattr(settings,"enable_owner_reset211a",False)
    assert (await client.get("/owner-reset/status",headers=new_h)).status_code==404
    assert (await client.get("/hut/snapshot",headers=h)).status_code==401
    assert (await client.get("/hut/snapshot",headers=new_h)).status_code==200


async def test_owner_reset_stale_and_conflicting_state(actors,monkeypatch):
    client,sessions,owner,h,cid,uid,hid,peer_h,peer,before=actors
    prep=(await client.post("/owner-reset/prepare",headers=h,json={})).json()
    body={"token":prep["token"],"confirmationText":prep["confirmationText"]}
    async with sessions() as db:
        char=await db.get(Character,cid);char.hp=71;await db.commit()
    assert (await client.post("/owner-reset/confirm",headers=h,json=body)).status_code==409
    async with sessions() as db:
        sid=uuid.uuid4()
        await db.execute(text("""INSERT INTO shron_coop156(id,hut_id,a_id,b_id,story,region,status,created_at,expires_at)
          VALUES(:s,:h,:c,:p,'test','test','active',1,2)"""),{"s":sid,"h":hid,"c":cid,"p":peer})
        await db.commit()
    assert (await client.get("/owner-reset/status",headers=h)).json()["eligible"] is False
    assert (await client.post("/owner-reset/prepare",headers=h,json={})).status_code==409
    async with sessions() as db:
        assert not await db.scalar(text("SELECT EXISTS(SELECT 1 FROM shron_owner_reset211a WHERE user_id=:u)"),{"u":uid})
        assert await db.scalar(text("SELECT hp FROM characters WHERE id=:c"),{"c":cid})==71

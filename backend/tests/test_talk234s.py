"""QA066: native signed session, JSON history, same-hut authorization and WS replay."""
import asyncio
import json
import uuid

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.domains.hut.service import _allocate_hut_with_lock
from app.models.game import Character, Hut
from app.main import app
from tests.test_package5_integration import test_client, fresh_hut_per_test


@pytest.mark.asyncio
async def test_reply_authorization_idempotency_history(test_client, fresh_hut_per_test, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr("app.api.ws_hut.AsyncSessionLocal", sessions)
    players = [(await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % 2**51})).json()
               for _ in range(3)]
    ids = [uuid.UUID(p["snapshot"]["me"]["id"]) for p in players]
    async with sessions() as db:
        ahut = await db.scalar(select(Character.hut_id).where(Character.id == ids[0]))
        assert await db.scalar(select(Character.hut_id).where(Character.id == ids[1])) == ahut
        bhut = (await _allocate_hut_with_lock(db, 0)).id
        c = await db.get(Character, ids[2])
        c.hut_id = bhut
        await db.commit()

    def auth(i):
        return {"Authorization": "Bearer "+players[i]["access_token"]}

    async def post(i, *, hut=ahut, **kwargs):
        key = kwargs.pop("id", str(uuid.uuid4()))
        return await client.post(f"/hut/{hut}/talk", headers=auth(i), json={"id": key, **kwargs})

    tasks = []
    async def history_ws(i):
        inbound, outbound = asyncio.Queue(), asyncio.Queue()
        await inbound.put({"type": "websocket.connect"})
        scope = dict(type="websocket", path=f"/ws/hut/{ahut}", headers=[], query_string=b"",
                     scheme="ws", subprotocols=["shron",players[i]["access_token"]])
        task = asyncio.create_task(app(scope, inbound.get, outbound.put))
        tasks.append((task, inbound))
        async with asyncio.timeout(4):
            while True:
                event = await outbound.get()
                if event["type"] == "websocket.send":
                    msg = json.loads(event["text"])
                    if msg["type"] == "LETTERS":
                        return msg["payload"]

    async def mutate_line(key, **change):
        async with sessions() as db:
            h = await db.get(Hut, ahut, with_for_update=True)
            room = dict(h.world_flags["_talk"])
            room["lines"] = [({**line, **change} if line["id"] == key else line) for line in room["lines"]]
            h.world_flags = {**h.world_flags, "_talk": room}
            await db.commit()

    try:
        original = (await post(0,text="Мои дрова у двери")).json()
        assert "replyTo" not in original
        foreign = (await post(2,hut=bhut,text="Чужая изба")).json()
        assert (await post(1,text="Не могу видеть чужое", replyTo=foreign["id"])).status_code == 409
        assert (await post(2,text="Не могу видеть чужое", replyTo=original["id"])).status_code == 403
        assert (await post(1,text="Недоступное",replyTo=str(uuid.uuid4()))).status_code == 409
        assert (await post(1,text="Подделка",replyTo=original["id"],quote="Ложь")).status_code == 422
        first_id = str(uuid.uuid4())
        payload = {"id":first_id,"text":"Я заберу дрова", "replyTo":original["id"]}
        written = await post(1,**payload)
        assert written.status_code == 200, written.text
        first = written.json()
        assert first["replyTo"] == original["id"]
        assert set(first)=={"id","seq","sender","name","text","at","replyTo"}
        assert (await post(1,**payload)).json() == first
        assert (await post(1,id=first_id,text=payload["text"])).status_code == 409
        old = await history_ws(0)
        assert old == {"lines":[original,first],"through":first["seq"]}
        # No copied original text or name exists in the reply. Moderation
        # flags used here are synthetic, not a new user-accessible feature.
        await mutate_line(original["id"], hidden=True)
        assert (await post(0,text="Не отвечать скрытому",replyTo=original["id"])).status_code == 409
        fresh = await history_ws(0)
        assert fresh["lines"] == [first] and fresh["through"] == first["seq"]
        assert original["text"] not in json.dumps(fresh, ensure_ascii=False)
        # Retrying a committed command is safe even if its target disappears.
        assert (await post(1,**payload)).json() == first
        await mutate_line(original["id"],hidden=False,deleted=True)
        assert (await post(0,text="Не отвечать удалённому",replyTo=original["id"])).status_code == 409
        async with sessions() as db:
            h = await db.get(Hut, ahut, with_for_update=True)
            room = dict(h.world_flags["_talk"])
            room["lines"] = [first]   # as if the original aged out
            h.world_flags = {**h.world_flags, "_talk":room}
            await db.commit()
        assert (await post(0,text="Не отвечать старому",replyTo=original["id"])).status_code == 409
        assert (await post(1,**payload)).json() == first
        assert (await history_ws(1))["lines"]==[first]
        async with sessions() as db:
            house = await db.get(Hut, ahut)
            assert house.world_flags["_talk"]["lines"] == [first]
    finally:
        for task,q in tasks:
            if not task.done():
                await q.put({"type":"websocket.disconnect","code":1000})
        await asyncio.gather(*(task for task,q in tasks))

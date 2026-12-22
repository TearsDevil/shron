"""Signed ASGI commands and real row-lock races against disposable loopback PostgreSQL."""
import asyncio
import os
import uuid

import pytest
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.domains.combat import coop_battle157, coop_mire157
from app.domains.world import life153, mire063
from app.models.game import Character, CharacterStatus
from app.ws.manager import ws_manager
from tests.test_coop156_integration import BackSocket
from tests.test_package5_integration import _build_signed_init_data, test_client


@pytest.mark.asyncio
async def test_coop157_signed_concurrent_round_and_timeout(test_client, monkeypatch):
    assert make_url(os.environ["SHRON_TEST_DATABASE_URL"]).host == "127.0.0.1"
    assert make_url(os.environ["SHRON_TEST_DATABASE_URL"]).database.startswith("shron_mire063")
    client, dbs = test_client
    token = "123456:LOCAL_TEST_BOT"
    for key, value in {
        "bot_token": token, "app_env": "development", "enable_coop157": True,
        "five_sparks153_enabled": True, "mire063_mode": "on",
    }.items():
        monkeypatch.setattr(settings, key, value)
    stamp = [1_800_000_000]
    monkeypatch.setattr(coop_battle157, "clock", lambda: stamp[0])
    rows = []
    for name in ("Яромир", "Мирослава", "Молчун"):
        reply = await client.post("/auth/telegram", json={
            "init_data": _build_signed_init_data(uuid.uuid4().int % 2**50, name, token),
        })
        assert reply.status_code == 200, reply.text
        item = reply.json()
        rows.append((uuid.UUID(item["snapshot"]["me"]["id"]), {"Authorization": "Bearer " + item["access_token"]}))

    sessions = []
    async with dbs() as db:
        for i, (cid, _) in enumerate(rows):
            p = await db.get(Character, cid)
            p.onboarding_step = 5
            p.status = CharacterStatus.EXPEDITION
            state = mire063.initial()
            state.update(status="prepare", atHut=False, episode="backwater" if i < 2 else "sluice",
                         activeEnemy="bog_wraith" if i < 2 else mire063.BOSS)
            p.narrative = {mire063.KEY: state}
            sock = BackSocket()
            sid = await ws_manager.connect(p.hut_id, p.id, sock)
            sessions.append((p.hut_id, p.id, sid, sock))
        await db.commit()
    assert len({s[0] for s in sessions}) == 1

    async def get(i):
        r = await client.get("/coop157", headers=rows[i][1])
        assert r.status_code == 200, r.text
        return r.json()

    async def invite(i, j):
        return await client.post("/coop157/invite", json={"targetId": str(rows[j][0])}, headers=rows[i][1])

    async def act(i, sid, round_no, action):
        return await client.post("/coop157/command",
            json={"sessionId": sid, "round": round_no, "action": action}, headers=rows[i][1])

    try:
        assert (await invite(0, 2)).status_code == 409
        r = await asyncio.gather(invite(0, 1), invite(1, 0))
        assert sorted(x.status_code for x in r) == [200, 409], [x.text for x in r]
        sender = next(i for i, x in enumerate(r) if x.status_code == 200)
        recipient = 1 - sender
        sid = r[sender].json()["session"]["id"]
        assert (await get(2))["session"] is None
        assert not sessions[2][3].events
        assert sessions[recipient][3].events[-1] == {"type": "coop157:update", "payload": {}}
        assert (await act(2, sid, 0, "accept")).status_code == 409
        assert (await act(sender, sid, 0, "accept")).status_code == 409
        started = await act(recipient, sid, 0, "accept")
        assert started.status_code == 200, started.text
        s = started.json()["session"]
        assert (s["status"], s["round"], s["foe"]) == ("active", 1, "bog_wraith")
        assert "aidCharges" not in s["heroes"][0] and "attack" not in s["heroes"][0]
        results = await asyncio.gather(act(sender, sid, 1, "attack"), act(recipient, sid, 1, "defend"))
        assert all(x.status_code == 200 for x in results), [x.text for x in results]
        both = [(await get(i))["session"] for i in (0, 1)]
        assert all(x["round"] == 2 and x["enemyHp"] < x["enemyMaxHp"] for x in both)
        retry = await act(recipient, sid, 1, "defend")
        assert retry.status_code == 200 and retry.json()["session"]["round"] == 2
        pending = await act(sender, sid, 2, "attack")
        assert pending.status_code == 200 and pending.json()["session"]["ownReady"]
        assert not (await get(recipient))["session"]["ownReady"]
        stamp[0] += 29
        ended = (await get(recipient))["session"]
        assert ended["status"] == "expired" and ended["enemyHp"] == both[0]["enemyHp"]
        async with dbs() as db:
            for cid, _ in rows[:2]:
                char = await db.get(Character, cid)
                assert coop_mire157.KEY not in char.narrative
                assert char.narrative[mire063.KEY]["status"] == "prepare"
                assert not life153.spirit(char.narrative)
        stamp[0] += 46
        again = await invite(sender, recipient)
        assert again.status_code == 200, again.text
        declined = await act(recipient, again.json()["session"]["id"], 0, "decline")
        assert declined.status_code == 200 and declined.json()["session"]["status"] == "declined"
        stamp[0] += 46
        third = await invite(sender, recipient)
        third_id = third.json()["session"]["id"]
        assert (await act(recipient, third_id, 0, "accept")).status_code == 200
        retreats = await asyncio.gather(act(sender, third_id, 1, "retreat"),
                                        act(recipient, third_id, 1, "retreat"))
        assert all(x.status_code == 200 for x in retreats), [x.text for x in retreats]
        end = (await get(sender))["session"]
        assert end["status"] == "retreated"
        assert (await act(recipient, third_id, 1, "retreat")).json()["session"]["status"] == "retreated"
        async with dbs() as db:
            for cid, _ in rows[:2]:
                char = await db.get(Character, cid)
                assert coop_mire157.KEY not in char.narrative
                assert char.narrative[mire063.KEY]["attempt"] == 1
                assert "sparks153" not in char.narrative
    finally:
        for hut, char, sid, _ in sessions:
            await ws_manager.close_session(hut, char, sid)

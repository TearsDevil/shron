import asyncio
import json
import os
import uuid
from copy import deepcopy
from pathlib import Path
import pytest
from sqlalchemy.engine import make_url
from app.core.config import settings
from app.domains.world import coop156
from app.models.game import Character
from app.ws.manager import ws_manager
from tests.test_package5_integration import _build_signed_init_data, test_client, fresh_hut_per_test

class BackSocket:
    def __init__(self):
        self.events = []
    async def accept(self, **kw):
        pass
    async def send_json(self, msg):
        self.events.append(msg)
    async def close(self, **kw):
        pass

pytestmark = pytest.mark.skipif(
    os.getenv("ENABLE_COOP156", "").lower() != "true",
    reason="Requires explicit ENABLE_COOP156=true and isolated PostgreSQL with shron156_coop.sql",
)


@pytest.mark.asyncio
@pytest.mark.usefixtures("fresh_hut_per_test")
async def test_coop_signed_api(test_client, monkeypatch):
    client, dbs = test_client
    # The fixture creates three disposable characters. Never target remote data.
    assert make_url(os.environ["SHRON_TEST_DATABASE_URL"]).host in {"127.0.0.1", "localhost"}
    token = "123456:LOCAL_TEST_BOT"
    monkeypatch.setattr(settings, "bot_token", token)
    monkeypatch.setattr(settings, "app_env", "development")
    story = deepcopy(json.loads((Path(__file__).with_name("fixtures") / "coop156_pilot.json").read_text()))
    story["endings"]["END_CROSSING"]["chronicle"] = "Настил для QA выдержал."
    role_reports = ["Следопыт удержал опору.", "Светонос отметил тропу."]
    story["endings"]["END_CROSSING"]["results"] = role_reports
    story["stages"][1]["echoes"] = [{"requires":["rail_seen"],"text":"Перила видны в свете фонаря."}]
    monkeypatch.setattr(coop156, "stories", lambda: {story["id"]: story})
    stamp = [1_800_000_000]
    monkeypatch.setattr(coop156, "clock", lambda: stamp[0])
    rows = []
    for name in ("Яромир", "Мирослава", "Молчун"):
        reply = await client.post("/auth/telegram", json={
          "init_data":_build_signed_init_data(uuid.uuid4().int % 2**50, name, token),
        })
        assert reply.status_code == 200, reply.text
        item = reply.json()
        rows.append((uuid.UUID(item["snapshot"]["me"]["id"]), {"Authorization":"Bearer "+item["access_token"]}))

    sessions = []
    async with dbs() as db:
        for i, (id_, _) in enumerate(rows):
            char = await db.get(Character,id_)
            char.onboarding_step = 5
            char.narrative = {"resident": True, "road_count": 1 if i != 2 else 0,
                              "edge": {"region":0}, "position":[185,765], "room":"izba"}
            sock = BackSocket()
            sid = await ws_manager.connect(char.hut_id,char.id,sock)
            sessions.append((char.hut_id,char.id,sid,sock))
        await db.commit()
    assert len({sess[0] for sess in sessions}) == 1

    async def get(i):
        return await client.get("/coop156", headers=rows[i][1])
    async def invite(i,j):
        return await client.post("/coop156/invite",json={"regionId":"REG_045_BLACKWOODS","targetId":str(rows[j][0])},headers=rows[i][1])
    async def send(i,id_,action,stage=0,choice=None):
        data={"sessionId":id_,"stage":stage,"action":action}
        if choice is not None:
            data["choice"]=choice
        return await client.post("/coop156/command",json=data,headers=rows[i][1])

    try:
        replies = await asyncio.gather(invite(0,1), invite(1,0))
        assert sorted(r.status_code for r in replies) == [200,409], [r.text for r in replies]
        initiator = next(i for i,r in enumerate(replies) if r.status_code == 200)
        recipient = 1-initiator
        id_ = replies[initiator].json()["session"]["id"]
        assert (await get(2)).json()["session"] is None
        assert not sessions[2][3].events
        assert (await send(2,id_,"accept")).status_code == 409
        assert (await send(recipient,id_,"accept")).json()["session"]["status"] == "active"
        own = (await get(initiator)).json()["session"]
        partner = (await get(recipient)).json()["session"]
        assert own["privateText"] != partner["privateText"]
        assert partner["privateText"] not in json.dumps(own,ensure_ascii=False)
        await send(initiator,id_,"hint")
        assert "hint" not in own and "receivedHint" not in (await get(recipient)).json()["session"]
        async def pair(stage, choices, session_id=id_):
            req = await asyncio.gather(send(initiator,session_id,"choose",stage,choices[0]),
                                       send(recipient,session_id,"choose",stage,choices[1]))
            assert all(r.status_code == 200 for r in req), [r.text for r in req]
        await pair(0, ["mark_stable","lift_lamp"])
        assert "Перила видны в свете фонаря." in (await get(initiator)).json()["session"]["description"]
        await pair(1, ["cross_together","keep_light"])
        self_report = (await get(initiator)).json()["session"]["ending"]
        peer_report = (await get(recipient)).json()["session"]["ending"]
        assert peer_report["title"] == "Настил выдержал"
        assert [self_report["personal"], peer_report["personal"]] == role_reports
        assert role_reports[1] not in json.dumps(self_report, ensure_ascii=False)
        assert role_reports[0] not in json.dumps(peer_report, ensure_ascii=False)
        assert (await send(recipient,id_,"choose",1,"keep_light")).status_code == 200
        async with dbs() as db:
            for i, actor in enumerate((initiator, recipient)):
                char = await db.get(Character,rows[actor][0])
                entries = [x["text"] for x in char.biography_log]
                assert entries.count("Настил для QA выдержал. " + role_reports[i]) == 1
                assert not any(role_reports[1-i] in row for row in entries)
        stamp[0] += 61
        second = await invite(initiator,recipient)
        assert second.status_code == 200, second.text
        stamp[0] += 91
        assert (await get(recipient)).json()["session"]["status"] == "expired"
        third = await invite(initiator,recipient)
        assert third.status_code == 200, third.text
        new_id = third.json()["session"]["id"]
        assert (await send(recipient,new_id,"accept")).json()["session"]["status"] == "active"
        # Same final choice pair, different delayed flag from stage 0.
        await pair(0, ["probe_edge", "lift_lamp"], new_id)
        await pair(1, ["cross_together", "keep_light"], new_id)
        assert (await get(initiator)).json()["session"]["ending"]["title"] == "Сухая коса"
        stamp[0] += 61
        fourth = await invite(initiator,recipient)
        assert fourth.status_code == 200, fourth.text
        fourth_id = fourth.json()["session"]["id"]
        assert (await send(recipient,fourth_id,"decline")).json()["session"]["status"] == "declined"
        assert set(sessions[recipient][3].events[-1]) == {"type","payload"}
    finally:
        for hut, char, sid, _ in sessions:
            await ws_manager.close_session(hut,char,sid)

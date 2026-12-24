"""Regression through the same auth, WebSocket and commands as the Mini App."""
import asyncio
import json
import uuid

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.domains.hut.service import _allocate_hut_with_lock, resident_location
from app.domains.world import hunt087, mire063, ridge067
from app.main import app
from app.models.game import Character, CharacterGender, CharacterStatus, HutRoom, Item, ItemCategory
from app.ws.manager import ws_manager
from tests.test_package5_integration import _build_signed_init_data, test_client


@pytest.mark.asyncio
async def test_two_signed_community_sessions(test_client, monkeypatch):
    client, sessions = test_client
    token = "152001:TEST_BOT_TOKEN"
    monkeypatch.setattr(settings, "bot_token", token)
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr("app.api.ws_hut.AsyncSessionLocal", sessions)

    async def authenticate(name):
        response = await client.post("/auth/telegram", json={
            "init_data": _build_signed_init_data(uuid.uuid4().int % 2**50, name, token),
        })
        assert response.status_code == 200
        data = response.json()
        return uuid.UUID(data["snapshot"]["me"]["id"]), data["access_token"]

    male, female = await asyncio.gather(authenticate("Александр — QA"), authenticate("Следопытка — QA"))
    async with sessions() as db:
        hut = await _allocate_hut_with_lock(db, 0)
        room_id = hut.id
        cellar = await db.scalar(select(HutRoom).where(
            HutRoom.hut_id == hut.id, HutRoom.room_code == "cellar_1",
        ))
        cellar.is_unlocked = True
        item_id = uuid.uuid4()
        for (char_id, _), gender, preset in (
            (male, CharacterGender.MALE, "preset_m_wanderer_0"),
            (female, CharacterGender.FEMALE, "preset_f_scout_0"),
        ):
            char = await db.get(Character, char_id)
            char.hut_id, char.gender, char.onboarding_step = room_id, gender, 5
            char.pos_x, char.pos_y = 185 / 540, 765 / 960
            char.appearance = {"preset": preset, "origin": "private_origin", "motive": "private_motive"}
            char.narrative = {"resident": True, "position": [185, 765], "room": "izba", "revision": 0}
            char.customization_completed = True
        db.add(Item(id=item_id, owner_char_id=male[0], hut_id=room_id, template_code="knotted_cudgel",
                    category=ItemCategory.WEAPON, equipped_slot="MAIN_HAND",
                    genetics={"custom_name": "private_custom_name"}))
        await db.commit()

    tabs = []

    async def connect(identity):
        session = identity[1]
        inbound, outbound = asyncio.Queue(), asyncio.Queue()
        await inbound.put({"type": "websocket.connect"})
        scope = {"type": "websocket", "path": f"/ws/hut/{room_id}", "headers": [],
                 "query_string": b"", "scheme": "ws", "subprotocols": ["shron", session]}
        task = asyncio.create_task(app(scope, inbound.get, outbound.put))
        tabs.append((inbound, task))

        async def read(event):
            async with asyncio.timeout(4):
                while True:
                    message = await outbound.get()
                    if message["type"] == "websocket.accept":
                        if event == message["type"]:
                            return message
                        continue
                    assert message["type"] == "websocket.send", message
                    wire = json.loads(message["text"])
                    if wire["type"] == event:
                        return wire["payload"]

        async def ping(hidden):
            await inbound.put({"type": "websocket.receive", "text": json.dumps({"type": "PING", "hidden": hidden})})
            await read("PONG")

        async def close():
            await inbound.put({"type": "websocket.disconnect", "code": 1000})
            await task

        await read("websocket.accept")
        return read, ping, close

    try:
        read_a, ping_a, close_a = await connect(male)
        first = await read_a("HUT_SNAPSHOT")
        offline_b = next(row for row in first["residents"] if row["id"] == str(female[0]))
        assert offline_b["is_online"] is False
        assert "visual182" not in offline_b
        read_b, ping_b, close_b = await connect(female)
        seen_a = next(row for row in (await read_b("HUT_SNAPSHOT"))["residents"] if row["id"] == str(male[0]))
        seen_b = await read_a("PLAYER_JOINED")
        assert (seen_a["id"], seen_a["gender"], seen_a["appearance"]) == (
            str(male[0]), CharacterGender.MALE.value, {"preset": "preset_m_wanderer_0"},
        )
        assert (seen_b["id"], seen_b["gender"], seen_b["appearance"]) == (
            str(female[0]), CharacterGender.FEMALE.value, {"preset": "preset_f_scout_0"},
        )
        assert all(r["is_online"] and r["in_home"] and r["room_location"] == "izba" for r in (seen_a, seen_b))
        assert seen_a["equipment"] == [{"slot": "MAIN_HAND", "template_code": "knotted_cudgel"}]
        assert seen_a["visual182"] == {"weapon": {"code": "knotted_cudgel", "condition": 1},
                                        "shield": None, "armor": [], "visualAccessories": []}
        assert seen_b["visual182"] == {"weapon": None, "shield": None, "armor": [], "visualAccessories": []}
        assert "private_custom_name" not in repr(seen_a)
        assert "genetics" not in repr(seen_a) and str(item_id) not in repr(seen_a)
        assert not {"user_id", "tg_id", "inventory", "traits", "biography_log"} & set(seen_a)
        auth_b = {"Authorization": f"Bearer {female[1]}"}
        female_move = await client.post("/v030/command", headers=auth_b, json={"action": "stove", "revision": 0})
        assert female_move.status_code == 200, female_move.text
        other_walk = await read_a("WALK")
        assert other_walk["id"] == str(female[0]) and other_walk["path"] == female_move.json()["route"]
        auth_a = {"Authorization": f"Bearer {male[1]}"}
        equipment = await client.post("/crafting/equip", headers=auth_a, json={
            "item_id": str(item_id), "equip": False,
        })
        assert equipment.status_code == 200, equipment.text
        unequipped = await read_b("PLAYER_UPDATED")
        assert unequipped["equipment"] == []
        assert unequipped["visual182"]["weapon"] is None
        movement = await client.post("/v030/command", headers=auth_a, json={"action": "down", "revision": 0})
        assert movement.status_code == 200, movement.text
        walk = await read_b("WALK")
        assert walk["from"] == "izba" and walk["room"] == "cellar_1"
        assert walk["id"] == str(male[0]) and walk["rev"] == 1

        await ping_b(True)
        assert await read_a("PRESENCE") == {"id": str(female[0]), "away": True}
        await ping_b(False)
        assert await read_a("PRESENCE") == {"id": str(female[0]), "away": False}
        read_b2, _, close_b2 = await connect(female)
        assert next(r for r in (await read_b2("HUT_SNAPSHOT"))["residents"]
                    if r["id"] == str(male[0]))["room_location"] == "cellar_1"
        assert (await read_a("PLAYER_JOINED"))["id"] == str(female[0])
        await close_b()
        assert str(female[0]) in await ws_manager.get_online_char_ids(room_id)
        await close_b2()
        assert await read_a("PLAYER_OFFLINE") == {"char_id": str(female[0])}
        read_back, _, close_back = await connect(female)
        assert next(r for r in (await read_back("HUT_SNAPSHOT"))["residents"]
                    if r["id"] == str(male[0]))["is_online"]
        assert (await read_a("PLAYER_JOINED"))["id"] == str(female[0])
        await close_back()
        await close_a()
        assert await ws_manager.get_online_char_ids(room_id) == []
    finally:
        for inbound, task in tabs:
            if not task.done():
                await inbound.put({"type": "websocket.disconnect", "code": 1000})
        await asyncio.gather(*(task for _, task in tabs), return_exceptions=True)


@pytest.mark.parametrize("state", [
    {"edge": {"area": "road"}},
    {hunt087.KEY: {"status": "active"}},
    {mire063.KEY: {"atHut": False}},
    {ridge067.KEY: {"away": True}},
])
def test_expeditions_do_not_leave_a_ghost_in_the_hut(state):
    char = Character(narrative={"resident": True, **state}, room_location="izba",
                     onboarding_step=5, status=CharacterStatus.IDLE)
    assert resident_location(char) == ("izba", False, True)

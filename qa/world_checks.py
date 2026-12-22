import asyncio
import uuid
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.game_data import game_data_manager
from app.domains.combat.service import resolve_siege_wave_for_hut
from app.domains.hut.service import peddler_stock_for_day
from app.main import app
from app.models.game import Character, Hut, HutPhase, HutRoom, Item, ItemCategory

async def check():
    await game_data_manager.reload("world smoke")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://shron") as client:
        players = []
        for tg_id in (970004, 970005):
            res = await client.post("/auth/telegram", json={"dev_tg_id": tg_id})
            res.raise_for_status()
            players.append(res.json())
        ids = [uuid.UUID(player["snapshot"]["me"]["id"]) for player in players]
        hut_id = uuid.UUID(players[0]["snapshot"]["hut"]["id"])
        assert players[0]["snapshot"]["hut"]["id"] == players[1]["snapshot"]["hut"]["id"]

        def headers(player):
            return {"Authorization": "Bearer " + player["access_token"]}

        async with AsyncSessionLocal() as db:
            hut = await db.get(Hut, hut_id)
            hut.phase = HutPhase.DAY
            hut.day_number = 12
            hut.peddler_stock = peddler_stock_for_day()
            for id in ids:
                char = await db.get(Character, id)
                char.onboarding_step = 5
                char.has_chill = False
            db.add(Item(owner_char_id=ids[0], hut_id=hut_id, template_code="dry_branch",
                        category=ItemCategory.RESOURCE, quantity=4))
            await db.commit()
        with patch("app.api.hut.compute_msk_cycle", return_value=(HutPhase.DAY, 12, "")), patch("app.domains.hut.service.compute_msk_cycle", return_value=(HutPhase.DAY, 12, "")):
            exchange = await client.post("/hut/peddler/trade", headers=headers(players[0]),
                                         json={"template_code": "rusty_nails", "expected_day": 12, "expected_stock": 6})
            exchange.raise_for_status()
            snapshot = exchange.json()["snapshot"]
            assert snapshot["hut"]["peddler_stock"]["rusty_nails"]["stock"] == 5
            assert any(item["template_code"] == "rusty_nails" for item in snapshot["me"]["inventory"])
            assert all(item["template_code"] != "dry_branch" for item in snapshot["me"]["inventory"])

        async with AsyncSessionLocal() as db:
            hut = await db.get(Hut, hut_id)
            hut.phase = HutPhase.NIGHT
            rooms = (await db.scalars(select(HutRoom).where(HutRoom.hut_id == hut_id))).all()
            for room in rooms:
                if room.room_code in {"cellar_1", "butchery_2"}:
                    room.is_unlocked = True
            await db.commit()

        duty = await client.post("/night/duty", headers=headers(players[0]), json={"duty": "WATCH_GUARD"})
        duty.raise_for_status()
        assert duty.json()["snapshot"]["me"]["night_duty"] == "WATCH_GUARD"
        with patch("app.domains.expedition.tunnel.random.random", return_value=0.05):
            tunnel = await client.post("/night/tunnel", headers=headers(players[0]),
                                       json={"action": "SABOTAGE_LEADER"})
        tunnel.raise_for_status()
        assert tunnel.json()["result"]["sabotage_pct"] > 0
        async with AsyncSessionLocal() as db:
            first = await resolve_siege_wave_for_hut(db, hut_id, 3)
            assert first.get("threat") is not None
        async with AsyncSessionLocal() as db:
            assert await resolve_siege_wave_for_hut(db, hut_id, 3) == {"skipped": True}
        raid = {"boss_code": "zharovnik", "participant_char_ids": [str(id) for id in ids]}
        assert (await client.post("/night/raid", headers=headers(players[0]), json=raid)).status_code == 409
        for player in players:
            (await client.post("/night/raid-ready", headers=headers(player), json={"ready": True})).raise_for_status()
        result = await client.post("/night/raid", headers=headers(players[0]), json=raid)
        result.raise_for_status()
        assert len(result.json()["result"]["participants"]) == 2
        assert (await client.post("/night/raid", headers=headers(players[0]), json=raid)).status_code == 409
    print("World smoke: peddler transaction, duty, tunnel sabotage, siege idempotency and consenting two-player raid")
asyncio.run(check())

"""Signed ASGI commands and real row-lock races against disposable loopback PostgreSQL."""
import asyncio
import os
import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.domains.combat import coop_battle157, coop_mire157, duo157
from app.domains.world import life153, mire063
from app.models.game import Character, CharacterStatus, Item, ItemCategory
from app.ws.manager import ws_manager
from tests.test_coop156_integration import BackSocket
from tests.test_package5_integration import _build_signed_init_data, test_client, fresh_hut_per_test


def isolated_mire_database():
    url = os.getenv("SHRON_TEST_DATABASE_URL")
    if not url:
        return False
    parsed = make_url(url)
    return (parsed.host in {"localhost", "127.0.0.1"}
            and (parsed.database or "").startswith("shron_mire063_") and not parsed.query)


@pytest.mark.skipif(not isolated_mire_database(), reason="requires the isolated Mire test route; run SHR-DEV-157 CI")
@pytest.mark.asyncio
async def test_coop157_signed_concurrent_round_and_timeout(test_client, monkeypatch, fresh_hut_per_test):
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
        # Exact native boss checkpoint, genuine boss turns, complementary inputs.
        # Only the seed is fixed; this is the same engine used by the endpoint.
        real_initial = duo157.initial
        monkeypatch.setattr(duo157, "initial", lambda foe, heroes, **options: real_initial(foe, heroes, seed=2, **options))
        monkeypatch.setattr(settings, "enable_duo_balance159", True)

        async def boss_checkpoint():
            async with dbs() as db:
                for i in range(2):
                    char = await db.get(Character, rows[i][0])
                    char.hp = 5 if i == sender else 90
                    char.stamina = 60
                    char.status = CharacterStatus.EXPEDITION
                    state = mire063.initial()
                    state.update(status="prepare", atHut=False, episode="sluice", discovered=True,
                                 defeated=["bog_wraith"], clues=sorted(mire063.REQUIRED),
                                 activeEnemy=mire063.BOSS)
                    char.narrative = {**(char.narrative or {}), mire063.KEY: state}
                    if i == recipient:
                        db.add(Item(owner_char_id=char.id, hut_id=char.hut_id,
                                    template_code="field_wrap", category=ItemCategory.CONSUMABLE, quantity=1))
                await db.commit()

        async def boss_start():
            stamp[0] += 46
            await boss_checkpoint()
            response = await invite(sender, recipient)
            assert response.status_code == 200, response.text
            sid = response.json()["session"]["id"]
            r = await act(recipient, sid, 0, "accept")
            assert r.status_code == 200 and r.json()["session"]["intent"] == "heavy", r.text
            assert r.json()["session"]["balance159"] == 1
            assert "Замах" in r.json()["session"]["tacticalHint"]
            assert r.json()["session"]["costs"]["attack"] > 0
            # Disable rollout while a versioned encounter is in progress.
            monkeypatch.setattr(settings, "enable_duo_balance159", False)
            assert (await get(sender))["session"]["balance159"] == 1
            turns = await asyncio.gather(act(sender, sid, 1, "attack"), act(recipient, sid, 1, "defend"))
            assert all(x.status_code == 200 for x in turns), [x.text for x in turns]
            assert (await get(sender))["session"]["heroes"][0]["down"]
            monkeypatch.setattr(settings, "enable_duo_balance159", True)
            return sid

        rescued = await boss_start()
        result = await act(recipient, rescued, 2, "aid")
        assert result.status_code == 200, result.text
        assert any(e["type"] == "rescue" for e in result.json()["session"]["events"])
        assert (await get(sender))["session"]["canAct"]
        if settings.enable_chronicle158:
            async def chronicles(section="history"):
                responses = await asyncio.gather(*(client.get(
                    "/chronicle158", params={"section": section}, headers=rows[i][1]
                ) for i in (0, 1)))
                assert all(response.status_code == 200 for response in responses)
                aa, bb = (response.json() for response in responses)
                assert aa == bb
                return aa["entries"]

            def ours(entries, kind):
                participants = {str(r[0]) for r in rows[:2]}
                return [entry for entry in entries if entry["kind"] == kind and
                        any(a["id"] in participants for a in entry["actors"])]

            rescue_rows = ours(await chronicles(), "rescue")
            assert len(rescue_rows) == 1
            assert [a["id"] for a in rescue_rows[0]["actors"]] == [
                str(rows[recipient][0]), str(rows[sender][0])
            ]
            assert (await act(recipient, rescued, 2, "aid")).status_code == 200
            assert ours(await chronicles(), "rescue") == rescue_rows
        await asyncio.gather(act(sender, rescued, 3, "retreat"), act(recipient, rescued, 3, "retreat"))
        async with dbs() as db:
            assert not (await db.scalar(select(Item.quantity).where(
                Item.owner_char_id == rows[recipient][0], Item.template_code == "field_wrap")))
            hero = await db.get(Character, rows[sender][0])
            assert life153.public(hero.narrative)["sparks"] == 5

        lost = await boss_start()
        one_keeps_fighting = await act(recipient, lost, 2, "defend")
        assert one_keeps_fighting.status_code == 200, one_keeps_fighting.text
        assert one_keeps_fighting.json()["session"]["status"] == "active"
        assert one_keeps_fighting.json()["session"]["heroes"][0]["defeated"]
        end = await act(recipient, lost, 3, "retreat")
        assert end.status_code == 200 and end.json()["session"]["status"] == "defeat", end.text
        assert (await act(recipient, lost, 3, "retreat")).json()["session"]["status"] == "defeat"
        async with dbs() as db:
            hero = await db.get(Character, rows[sender][0])
            partner = await db.get(Character, rows[recipient][0])
            assert life153.public(hero.narrative)["sparks"] == 4
            assert life153.public(partner.narrative)["sparks"] == 5
            assert hero.narrative[mire063.KEY]["battle"]["status"] == "defeat"
            assert partner.narrative[mire063.KEY]["battle"]["status"] == "retreated"
        if settings.enable_chronicle158:
            deaths = ours(await chronicles("fallen"), "death")
            assert len(deaths) == 1
            assert [a["id"] for a in deaths[0]["actors"]] == [str(rows[sender][0])]
            assert "eventId" not in deaths[0] and "loss_percent" not in deaths[0]

            # A different native checkpoint tests a regular earned boss win.
            # Only setup (health, basic gear, already discovered boss) is seeded.
            await boss_checkpoint()
            async with dbs() as db:
                for cid, _ in rows[:2]:
                    hero = await db.get(Character, cid)
                    hero.hp, hero.stamina, hero.has_chill = hero.max_hp, hero.max_stamina, False
                    for code, slot, kind in (
                        ("spiked_club", "MAIN_HAND", ItemCategory.WEAPON),
                        ("bark_buckler", "OFF_HAND", ItemCategory.ARMOR),
                    ):
                        db.add(Item(owner_char_id=cid, hut_id=hero.hut_id, template_code=code,
                                    category=kind, equipped_slot=slot, quantity=1, quality_score=90,
                                    durability=50, max_durability=50))
                await db.commit()
            stamp[0] += 46
            offered = await invite(sender, recipient)
            assert offered.status_code == 200, offered.text
            won_id = offered.json()["session"]["id"]
            assert (await act(recipient, won_id, 0, "accept")).status_code == 200
            for _ in range(40):
                views = [(await get(i))["session"] for i in range(2)]
                if views[0]["status"] != "active":
                    break
                commands = []
                for i, view in enumerate(views):
                    allowed, pos = view["canAct"], view["heroIndex"]
                    if not allowed:
                        continue
                    me, other = view["heroes"][pos], view["heroes"][1-pos]
                    intent = view["intent"]
                    if "aid" in allowed and (other["down"] or other["hp"] < 15):
                        move = "aid"
                    elif intent == "heavy":
                        move = "distract" if "distract" in allowed and me["hp"] >= 25 and pos == 0 else "defend"
                    elif intent == "strike" and me["hp"] < 21:
                        move = "defend"
                    else:
                        move = "attack" if "attack" in allowed else "defend"
                    commands.append(act(i, won_id, view["round"], move))
                result = await asyncio.gather(*commands)
                assert all(x.status_code == 200 for x in result), [x.text for x in result]
            boss_result = (await get(sender))["session"]
            assert boss_result["status"] == "victory", boss_result
            observed = ours(await chronicles(), "victory")
            assert len(observed) == 1 and len(observed[0]["actors"]) == 2
            top_boss = ours(await chronicles("great"), "boss")
            assert len(top_boss) == 1 and top_boss[0]["landmark"] and len(top_boss[0]["actors"]) == 2
    finally:
        for hut, char, sid, _ in sessions:
            await ws_manager.close_session(hut, char, sid)

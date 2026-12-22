"""Full transactional path against a disposable migrated PostgreSQL."""
import asyncio
import uuid

import pytest

from app.core.config import settings
from app.domains.world import hunt087, life153, sparks153
from app.domains.combat import ridge_067
from app.models.game import Character, CharacterStatus, Item, ItemCategory
from tests.test_package5_integration import test_client


def test_loot_loss_excludes_private_items():
    bag = {"rags": {"qty": 8, "category": "RESOURCE", "name": "Ветошь"},
           "bog_oak": {"qty": 2, "category": "RESOURCE", "name": "Дуб"},
           "hunt_trophy_marsh_light": {"qty": 1, "category": "RESOURCE"},
           "chapter_key": {"qty": 1, "category": "QUEST"},
           "knotted_cudgel": {"qty": 1, "category": "WEAPON"}}
    loss = life153.take_journey_loot(bag, 40)
    assert sum(x["quantity"] for x in loss) == 4
    assert {q for q in bag if q not in {"rags", "bog_oak"}} == {"hunt_trophy_marsh_light", "chapter_key", "knotted_cudgel"}
    assert bag["rags"]["qty"] + bag["bog_oak"]["qty"] == 6


@pytest.mark.asyncio
async def test_hunt_death_replay_zero_spirit_and_timed_resurrection(test_client, monkeypatch):
    client, sessions = test_client
    t = [2_000_000_000]
    monkeypatch.setattr(settings, "five_sparks153_enabled", True)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(life153, "now", lambda: t[0])
    draws = [99, 32, 99, 0, 0, 0, 0]
    monkeypatch.setattr(life153, "randbelow", lambda _: draws[0])
    auth = (await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % 2**51})).json()
    assert auth["snapshot"]["me"]["sparks153"]["sparks"] == 5
    cid = uuid.UUID(auth["snapshot"]["me"]["id"])
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    async with sessions() as db:
        char = await db.get(Character, cid)
        char.onboarding_step = 5
        char.room_location = "izba"
        char.narrative = {"resident": True, "room": "izba", "position": [185, 765]}
        armor = Item(owner_char_id=cid, hut_id=char.hut_id, template_code="hide_coat",
                     category=ItemCategory.ARMOR, equipped_slot="BODY", quantity=1, durability=100, max_durability=100)
        db.add(armor)
        await db.flush()
        armor_id = armor.id
        await db.commit()

    async def hunt_turn(revision, action):
        return await client.post("/v087/hunt/command", headers=headers, json={"revision":revision, "action":action})

    async def seed_battle(revision):
        async with sessions() as db:
            char = await db.get(Character, cid)
            state = {**hunt087.current({}), "status":"active", "revision":revision, "region":"ridge",
                     "enemy":"slope_wolf", "gearRows":{}, "selected":{}, life153.MARK:True}
            state["battle"] = ridge_067.start("slope_wolf", hp=1, stamina=80, route="main", seed=0, style="balanced", supplies={}, weapon_condition=0)
            char.status = CharacterStatus.EXPEDITION
            char.narrative = {**char.narrative, hunt087.KEY: state}
            await db.commit()

    await seed_battle(1)
    retreated = await hunt_turn(1, "retreat")
    assert retreated.status_code == 200 and retreated.json()["sparks153"]["sparks"] == 5
    for i, (roll, kind, expected) in enumerate([(99,"wound",5), (32,"heavy_wound",5),
                    (99,"death",4), (0,"death",3), (0,"death",2), (0,"death",1), (0,"death",0)]):
        draws[0] = roll
        rev = 20 + i * 2
        await seed_battle(rev)
        copies = await asyncio.gather(hunt_turn(rev,"attack"), hunt_turn(rev,"attack"))
        assert all(r.status_code == 200 for r in copies), [r.text for r in copies]
        assert sum(r.json()["applied"] for r in copies) == 1
        for reply in copies:
            receipt = reply.json()
            assert receipt["status"] == "defeat"
            assert receipt["lifeOutcome153"]["severity"] == kind
            assert receipt["sparks153"]["sparks"] == expected
        if kind == "death":
            assert receipt["lifeOutcome153"]["epigraph"]

    async with sessions() as db:
        char = await db.get(Character, cid)
        armor = await db.get(Item, armor_id)
        assert armor.durability == 60 and armor.equipped_slot == "BODY"
        assert len(char.narrative[life153.REMAINS]) == 5
        assert {r["expiresAt"] - t[0] for r in char.narrative[life153.REMAINS]} == {72*3600}
        assert len({r["id"] for r in char.narrative[life153.REMAINS]}) == 5
        assert char.status == CharacterStatus.IDLE

    async def take_state():
        return (await client.get("/hut/snapshot", headers=headers)).json()["me"]["sparks153"]

    s = await take_state()
    assert s["spirit"] and s["returnAt"] == t[0] + 24*3600
    assert s["lastOutcome"]["epigraph"]
    blocked = await client.post("/v030/command", headers=headers, json={"action": "depart", "revision": 0})
    assert blocked.status_code == 409
    early = await client.post("/sparks153/action", headers=headers, json={"action":"resurrect","revision":s["commandRev"]})
    assert not early.json()["applied"]
    for i, action in enumerate(("hearth", "gather", "help", "prepare")):
        s = await take_state()
        body = {"action":action,"revision":s["commandRev"]}
        copies = await asyncio.gather(*(client.post("/sparks153/action",headers=headers,json=body) for _ in range(2)))
        assert all(r.status_code == 200 for r in copies), [r.text for r in copies]
        assert sum(r.json()["applied"] for r in copies) == 1
        assert (await take_state())["returnAt"] == t[0] + (21 - i*3)*3600

    t[0] += 12*3600
    rev = (await take_state())["commandRev"]
    body = {"action":"resurrect", "revision":rev}
    replies = await asyncio.gather(*(client.post("/sparks153/action",headers=headers,json=body) for _ in range(2)))
    assert sum(r.json()["applied"] for r in replies) == 1
    assert (await take_state())["sparks"] == 1
    t[0] += 96*3600
    assert (await take_state())["sparks"] == 3
    for target in (4, 5):
        async with sessions() as db:
            char = await db.get(Character, cid)
            for code, number in sparks153.ritual_cost(target).items():
                db.add(Item(hut_id=char.hut_id, owner_char_id=cid, template_code=code,
                            category=ItemCategory.QUEST if code.startswith("hunt_trophy") else ItemCategory.RESOURCE,
                            quantity=number))
            await db.commit()
        current = await take_state()
        body = {"action":f"ritual{target}", "revision":current["commandRev"]}
        copies = await asyncio.gather(*(client.post("/sparks153/action",headers=headers,json=body) for _ in range(2)))
        assert all(r.status_code == 200 for r in copies)
        assert sum(r.json()["applied"] for r in copies) == 1
        assert (await take_state())["sparks"] == target
        assert not {x["template_code"] for x in copies[0].json()["snapshot"]["me"]["inventory"]} & set(sparks153.ritual_cost(target))

    if settings.enable_chronicle158:
        response = await client.get("/chronicle158", headers=headers, params={"section": "fallen"})
        assert response.status_code == 200, response.text
        rows = [e for e in response.json()["entries"] if any(a["id"] == str(cid) for a in e["actors"])]
        assert [x["kind"] for x in rows] == ["return", *["death"] * 5]
        assert rows[0]["landmark"] is True
        assert all(not x["landmark"] for x in rows[1:])
        assert len({x["id"] for x in rows}) == 6

    monkeypatch.setattr(settings, "five_sparks153_enabled", False)
    assert (await take_state()) == {"enabled": False}
    monkeypatch.setattr(settings, "five_sparks153_enabled", True)
    assert (await take_state())["sparks"] == 5

"""Three independently authenticated players, one real death and one transfer."""
import asyncio
import json
import time
import uuid

import pytest
from sqlalchemy import select, text

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import legacy155, life153, survival
from app.models.game import Character, CharacterGender, Hut, HutRoom, Item, ItemCategory
from tests.test_package5_integration import test_client  # noqa: F401


@pytest.mark.asyncio
async def test_legacy155_loss_race_replay_and_story(test_client, monkeypatch):
    client, sessions = test_client
    event = "PROP_042_EVT_OE_13"
    stamp = [int(time.time())]
    monkeypatch.setattr(settings, "legacy155_enabled", True)
    monkeypatch.setattr(settings, "five_sparks153_enabled", True)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(life153, "now", lambda: stamp[0])
    monkeypatch.setattr(life153, "randbelow", lambda _: 0)
    native = survival.catalog[event]
    monkeypatch.setattr(survival, "pool", lambda *_args: [] if native["id"] in _args[1]["visited"] else [native])
    assert (await client.get("/health")).json()["legacy155"]

    async def player(name, *, female=False):
        auth = await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % 2**51})
        assert auth.status_code == 200, auth.text
        result = auth.json()
        cid = uuid.UUID(result["snapshot"]["me"]["id"])
        async with sessions() as db:
            c = await db.get(Character, cid)
            c.name, c.gender = name, CharacterGender.FEMALE if female else CharacterGender.MALE
            different_hut = Hut(name="Отдельная тестовая изба " + name)
            db.add(different_hut)
            await db.flush()
            c.hut_id = different_hut.id
            for room in game_data_manager.current.onboarding.starter_hut.rooms:
                db.add(HutRoom(hut_id=different_hut.id, room_code=room.room_code,
                               is_unlocked=room.is_unlocked_by_default,
                               stations=dict(room.default_stations)))
            c.onboarding_step, c.room_location = 5, "izba"
            c.narrative = {"resident": True, "position": [185, 765]}
            await db.commit()
        return cid, {"Authorization": f"Bearer {result['access_token']}"}

    async def read(p):
        res = await client.get("/v030/snapshot", headers=p[1])
        assert res.status_code == 200, res.text
        return res.json()

    async def act(p, action, revision=None):
        if revision is None:
            revision = (await read(p))["revision"]
        res = await client.post("/v030/command", headers=p[1], json={"action": action, "revision": revision})
        assert res.status_code == 200, res.text
        return res.json()

    async def reaches(p):
        await act(p, "depart")
        return await act(p, "explore")

    victim, first, second, third, full = [await player(name, female=i % 2 == 0) for i, name in enumerate(
        ["Мирослава", "Олег", "Снежана", "Ярополк", "Зоряна"])]
    early = await reaches(victim)
    assert early["edge"]["event"]["id"] == event and "remains155" not in early["edge"]
    async with sessions() as db:
        c = await db.get(Character, victim[0])
        bag = {
            "rags": {"qty": 8, "category": "RESOURCE", "name": "Ветошь"},
            "story_key": {"qty": 1, "category": "QUEST", "name": "Ключ QA"},
        }
        c.narrative = {**c.narrative, "edge": {**c.narrative["edge"], "bag": bag}}
        c.hp = 1
        armor = Item(owner_char_id=c.id, hut_id=c.hut_id, template_code="hide_coat", category=ItemCategory.ARMOR,
                    equipped_slot="BODY", durability=100, max_durability=100)
        db.add(armor)
        await db.flush()
        armor_id = armor.id
        await db.commit()
    all_rolls = survival.random.choices
    def pick(rows, **kwargs):
        if rows and "id" not in rows[0] and any(row.get("wound") for row in rows):
            return [next(row for row in rows if row.get("wound"))]
        return all_rolls(rows, **kwargs)
    monkeypatch.setattr(survival.random, "choices", pick)
    fallen = await act(victim, "c1", early["revision"])
    assert fallen["sparks153"]["sparks"] == 4, fallen
    summary = fallen["returnSummary"]
    ledger = summary["lifeOutcome153"]["loot"]
    assert ledger and set(x["code"] for x in ledger) == {"rags"}
    assert (await act(victim, "c1", early["revision"]))["sparks153"]["sparks"] == 4
    async with sessions() as db:
        owner = await db.get(Character, victim[0])
        assert (await db.get(Item, armor_id)).equipped_slot == "BODY"
        assert await db.scalar(select(Item.quantity).where(Item.owner_char_id == owner.id, Item.template_code == "story_key")) == 1
        row = (await db.execute(text("SELECT loc,event_key,loot FROM public.shron_remains155 WHERE owner_id=:id"),
                                {"id": owner.id})).one()
        assert row[:2] == ("trail:overgrown_edge", event)
        assert (json.loads(row.loot) if isinstance(row.loot,str) else row.loot) == ledger
        mine = {}
        await legacy155.offer(db, owner, owner.narrative, mine, loc=row.loc,event=event,now=stamp[0])
        assert not mine
        wrong = {}
        candidate = await db.get(Character, first[0])
        await legacy155.offer(db, candidate, {}, wrong, loc=row.loc,event="different_event",now=stamp[0])
        assert not wrong
        await legacy155.offer(db, candidate, {}, wrong, loc="trail:rotting_marsh",event=event,now=stamp[0])
        assert not wrong

    async with sessions() as db:
        c = await db.get(Character, full[0])
        for i in range(24):
            db.add(Item(owner_char_id=c.id, hut_id=c.hut_id, template_code=f"qa_filler{i}",
                        category=ItemCategory.CONSUMABLE, quantity=1))
        await db.commit()
    f = await reaches(full)
    assert (await act(full, legacy155.SEARCH, f["revision"]))["edge"]["remains155"]["status"] == "full"
    # The full bag did not claim anything. Reconnect creates no new action or selection.
    assert (await read(full))["edge"]["remains155"]["status"] == "full"

    a, b = await asyncio.gather(reaches(first), reaches(second))
    for view in [a,b]:
        public = view["edge"]["remains155"]
        assert public["name"] == "Мирослава" and public["status"] == "offered"
        assert set(public) <= {"name","cause","epitaph","description","ageHours","status","detail","loot"}
    invalid = await client.post("/v030/command", headers=first[1],
        json={"action": f"{legacy155.SEARCH}:{victim[0]}", "revision":a["revision"]})
    assert invalid.status_code >= 400
    won = await asyncio.gather(act(first,legacy155.SEARCH,a["revision"]),
                               act(second,legacy155.SEARCH,b["revision"]))
    assert sorted(r["edge"]["remains155"]["status"] for r in won) == ["claimed","empty"]
    winner, claimed, old = (first, won[0], a) if won[0]["edge"]["remains155"]["status"] == "claimed" else (second, won[1], b)
    assert claimed["edge"]["remains155"]["loot"] == ledger
    assert (await act(winner,legacy155.SEARCH,old["revision"]))["edge"]["remains155"]["loot"] == ledger
    empty = await reaches(third)
    passed = await act(third,legacy155.PASS,empty["revision"])
    assert passed["edge"]["remains155"]["status"] == "passed"
    # Native story choices remain intact after the optional panel and continue normally.
    assert (await act(third,"c1"))["revision"] == passed["revision"] + 1

    async with sessions() as db:
        all_owners = [first[0], second[0], third[0], full[0]]
        awards = (await db.scalars(select(Item).where(Item.owner_char_id.in_(all_owners),
                                                       Item.template_code == "rags"))).all()
        assert [(r.owner_char_id,r.quantity) for r in awards] == [(winner[0],ledger[0]["quantity"])]
        row = (await db.execute(text("SELECT claimed, loot FROM public.shron_remains155 WHERE owner_id=:id"),
                                {"id":victim[0]})).one()
        assert row.claimed and row.loot in ([], "[]")
        assert any("Наследие погибших" in e["text"] for e in (await db.get(Character,winner[0])).biography_log)

    stamp[0] += legacy155.TTL
    assert (await read(full))["edge"]["remains155"]["status"] == "expired"
    assert (await act(full, legacy155.SEARCH))["edge"]["remains155"]["status"] == "expired"
    newcomer = await player("Тест новой тропы")
    # Exact TTL includes reconnect and a fresh eligible transition.
    assert "remains155" not in (await reaches(newcomer))["edge"]


def test_chapter_only_resources_and_protected_types():
    rows = [{"code": code, "quantity": 1} for code in
            ("marsh_slime", "ridge_slate", "ridge_watch_felt", "ridge_bell_bronze",
             "quest_old_key", "hunt_trophy_marsh_light", "mire_gatekeeper_sign",
             "ridge_cracked_clapper", "knotted_cudgel", "unrecognised")]
    assert {x["code"] for x in legacy155.eligible_loot(rows)} == {
        "marsh_slime", "ridge_slate", "ridge_watch_felt", "ridge_bell_bronze"}

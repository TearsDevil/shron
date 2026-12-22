"""Atomic communal transfers through the game's authenticated API."""
import asyncio
import uuid

import pytest

from app.core.config import settings
from app.domains.hut.service import _allocate_hut_with_lock
from app.models.game import Character, Hut, Item, ItemCategory
from tests.test_package5_integration import test_client


@pytest.mark.asyncio
async def test_bulk_chest_exact_repeat_and_atomic(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    auth = (await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % 2**51})).json()
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    cid = uuid.UUID(auth["snapshot"]["me"]["id"])
    async with sessions() as db:
        hut = await _allocate_hut_with_lock(db, 0)
        char = await db.get(Character, cid)
        hid = hut.id
        char.hut_id, char.onboarding_step = hid, 5
        char.room_location = "izba"
        char.narrative = {"resident": True, "room": "izba"}
        for code, category, n, opts in (
            ("dry_branch", ItemCategory.RESOURCE, 2, {}),
            ("dry_branch", ItemCategory.RESOURCE, 3, {}),
            ("rags", ItemCategory.RESOURCE, 4, {}),
            ("bog_oak", ItemCategory.RESOURCE, 6, {}),
            ("knotted_cudgel", ItemCategory.WEAPON, 1, {"equipped_slot": "MAIN_HAND"}),
            ("test_bound_trophy", ItemCategory.RESOURCE, 1, {"genetics": {"huntTrophy":"mavka"}}),
        ):
            db.add(Item(hut_id=hid, owner_char_id=cid, template_code=code, category=category, quantity=n, **opts))
        await db.commit()

    async def get_state():
        return (await client.get("/hut/snapshot", headers=headers)).json()

    async def deposit(expected, rev=0, codes=None):
        return await client.post("/hut/community", headers=headers, json={
            "code": "deposit_bulk", "revision": rev, "materials": codes or list(expected), "quantities": expected,
        })

    old = await get_state()
    rev = old["hut"]["world_flags"].get("community_rev", 0)
    assert old["hut"]["bulk_deposit_materials"] == {"dry_branch": 5, "rags": 4, "bog_oak": 6}
    assert (await deposit({"dry_branch": 5, "rags": 4}, rev, ["rags", "rags"])).status_code == 422
    assert (await deposit({"dry_branch": 5, "rags": 3}, rev)).status_code == 409
    assert (await deposit({"dry_branch": 5, "knotted_cudgel": 1}, rev)).status_code == 409
    assert (await deposit({"dry_branch": 5, "test_bound_trophy": 1}, rev)).status_code == 409
    assert (await get_state())["hut"]["bulk_deposit_materials"] == old["hut"]["bulk_deposit_materials"]
    results = await asyncio.gather(deposit({"dry_branch": 5, "rags": 4}, rev),
                                   deposit({"dry_branch": 5, "rags": 4}, rev))
    assert sorted(r.status_code for r in results) == [200, 409]
    outcome = next(r.json() for r in results if r.status_code == 200)
    assert outcome["result"]["note"].endswith("9 шт.")
    state = outcome["snapshot"]
    assert state["hut"]["bulk_deposit_materials"] == {"bog_oak": 6}
    flags = state["hut"]["world_flags"]
    assert flags["ledger053"][0]["delta"] == {"dry_branch": 5, "rags": 4}
    assert flags["gifts"][str(cid)] == 9
    assert {i["template_code"] for i in state["me"]["inventory"]} == {"bog_oak", "knotted_cudgel", "test_bound_trophy"}

    async with sessions() as db:
        char = await db.get(Character, cid)
        char.narrative = {**char.narrative, "edge": {"route": "away"}}
        await db.commit()
    assert (await deposit({"bog_oak": 6}, rev+1)).status_code == 409
    async with sessions() as db:
        hut = await db.get(Hut, hid)
        assert hut.shared_storage["dry_branch"] == 5
        assert hut.shared_storage["rags"] == 4
        assert "bog_oak" not in hut.shared_storage


@pytest.mark.asyncio
async def test_real_named_grants_and_protected_story_resources(test_client, monkeypatch):
    """The live reward function writes custom_name even for ordinary stack labels."""
    from app.domains.combat.service import grant_item_to_character
    from app.domains.crafting.service import _add_resource_stack
    from app.core.game_data import game_data_manager
    from sqlalchemy import select

    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    auth = (await client.post("/auth/telegram", json={"dev_tg_id": uuid.uuid4().int % 2**51})).json()
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    cid = uuid.UUID(auth["snapshot"]["me"]["id"])
    async with sessions() as db:
        hut = await _allocate_hut_with_lock(db, 0)
        char = await db.get(Character, cid)
        hid = hut.id
        char.hut_id, char.onboarding_step = hid, 5
        char.room_location = "izba"
        char.narrative = {"resident": True, "room": "izba"}
        await grant_item_to_character(db, cid, hid, "bast", "RESOURCE", 2, "Лыко")
        await grant_item_to_character(db, cid, hid, "marsh_ore", "RESOURCE", 3, "Болотная руда")
        await _add_resource_stack(db, char, game_data_manager.current, "wood_chips", 4)
        await grant_item_to_character(db, cid, hid, "ridge_slate", "RESOURCE", 1, "Сланцевая пластина")
        db.add(Item(hut_id=hid, owner_char_id=cid, template_code="bog_oak", category=ItemCategory.RESOURCE,
                    quantity=1, genetics={"custom_name":"Морёный дуб", "unique":True}))
        await db.commit()

    snapshot = (await client.get("/hut/snapshot", headers=headers)).json()
    before = snapshot["hut"]["shared_storage"]
    rev = snapshot["hut"]["world_flags"].get("community_rev", 0)
    expected = {"bast":2, "marsh_ore":3, "wood_chips":4}
    assert snapshot["hut"]["bulk_deposit_materials"] == expected
    for code in ("ridge_slate", "bog_oak"):
        invalid = await client.post("/hut/community", headers=headers, json={"code":code,"revision":rev})
        assert invalid.status_code == 409, invalid.text
    request = {"code":"deposit_bulk","revision":rev,"materials":list(expected),"quantities":expected}
    answers = await asyncio.gather(*(client.post("/hut/community", headers=headers, json=request) for _ in range(2)))
    assert sorted(r.status_code for r in answers) == [200, 409]
    async with sessions() as db:
        hut = await db.get(Hut,hid)
        assert all(hut.shared_storage[k] == before.get(k,0)+n for k,n in expected.items())
        rows = (await db.scalars(select(Item).where(Item.owner_char_id==cid, Item.hut_id==hid))).all()
        assert {r.template_code for r in rows} == {"ridge_slate", "bog_oak"}

from __future__ import annotations

import asyncio
from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.combat_061 import inventory_enabled
from app.core.config import settings
from app.domains.combat import gear_062 as gear, sandbox_061 as combat
from app.models.game import Character, Item, ItemCategory
from .test_combat_061 import PATH, login, read
from .test_package5_integration import test_client


def profile_item(code, category, slot, score=60, durability=50):
    return SimpleNamespace(id=uuid.uuid4(), template_code=code, category=category, quantity=1, equipped_slot=slot,
                           quality_score=score, durability=durability, max_durability=50, genetics={})


def test_projected_gear_canonical_styles_and_opposing_doctrines():
    def weapon(code):
        return profile_item(code, "WEAPON", "MAIN_HAND")
    light = gear.build_loadout([weapon("hunter_spear")])
    medium = gear.build_loadout([weapon("iron_cleaver"), profile_item("bast_lapti", "ARMOR", "FEET")])
    heavy = gear.build_loadout([weapon("marsh_crusher"), profile_item("hide_coat", "ARMOR", "BODY"),
                                 profile_item("bark_buckler", "ARMOR", "OFF_HAND")])
    assert [g["damageType"] for g in (light, medium, heavy)] == ["pierce", "slash", "blunt"]
    assert [g["profile"] for g in (light, medium, heavy)] == ["quick", "balanced", "heavy"]
    assert light["initiative"] > heavy["initiative"] and light["stamina"] > heavy["stamina"]
    assert light["costs"]["dodge"] < heavy["costs"]["dodge"]
    assert heavy["armorPoints"] > light["armorPoints"]
    bulb = combat.advance(combat.initial(), "start", light, enemy_profile="bulwark")
    pressure = combat.advance(combat.initial(), "start", light, enemy_profile="pressure")
    assert bulb["intent"] == "brace" and pressure["intent"] == "strike"
    assert combat.view(bulb)["enemy"]["maxHp"] > combat.view(pressure)["enemy"]["maxHp"]
    empty = gear.build_loadout([profile_item("hunter_spear", "WEAPON", "MAIN_HAND", durability=0)])
    assert gear.show(empty, combat.initial(empty)["condition"])["damageType"] == "blunt"
    damaged_shield = gear.build_loadout([profile_item("hide_coat", "ARMOR", "BODY"),
        profile_item("bark_buckler", "ARMOR", "OFF_HAND", durability=0)])
    assert gear.show(damaged_shield, combat.initial(damaged_shield)["condition"])["defense"] > 0


def test_canonical_antidote_clears_a_temporary_encounter_effect():
    bout = combat.advance(combat.initial(), "start", gear.build_loadout([]), enemy_profile="bulwark")
    for action in ("attack", "guard", "attack", "attack"):
        bout = combat.advance(bout, action)
    assert combat.view(bout)["player"]["effects"][-1] == {
        "id": "poisoned", "label": "Отравление", "turnsRemaining": 2,
    }
    clean = combat.advance(bout, "use", consumable="antivenom")
    assert clean["round"] == bout["round"] + 1 and not clean["poison"]


def test_inventory_gate_requires_explicit_disposable_database_and_nonprod(monkeypatch):
    monkeypatch.setattr(settings, "enable_combat_061", True)
    monkeypatch.setattr(settings, "enable_combat_062_inventory", True)
    monkeypatch.setattr(settings, "app_env", "development")

    def binding(url):
        return SimpleNamespace(get_bind=lambda: SimpleNamespace(url=make_url(url)))

    safe = binding("postgresql+asyncpg://postgres@127.0.0.1:55468/shron_combat062_test")
    assert inventory_enabled(safe)
    for url in (
        "postgresql+asyncpg://postgres@127.0.0.1:55468/postgres",
        "postgresql+asyncpg://postgres@192.0.2.1:55468/shron_combat062",
        "postgresql+asyncpg://postgres@localhost:55468/shron_combat062",
        "postgresql+asyncpg://postgres@127.0.0.1:55468/shron_combat062?host=192.0.2.1",
    ):
        assert not inventory_enabled(binding(url))
    monkeypatch.setattr(settings, "app_env", "production")
    assert not inventory_enabled(safe)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "enable_combat_062_inventory", False)
    assert not inventory_enabled(safe)


@pytest.mark.asyncio
async def test_real_owned_stack_only_and_concurrent_consume(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "enable_combat_061", True)
    monkeypatch.setattr(settings, "enable_combat_062_inventory", True)
    async with sessions() as db:
        if not inventory_enabled(db):
            pytest.skip("Disposable loopback shron_combat062_* DB required for authorized debit tests")
    owner, headers = await login(client)
    stranger, _hoarded = await login(client)
    mine, foreign = uuid.uuid4(), uuid.uuid4()
    async with sessions() as db:
        for actor, row in ((owner,mine), (stranger,foreign)):
            char = await db.get(Character, actor)
            db.add(Item(id=row, owner_char_id=actor, hut_id=char.hut_id, category=ItemCategory.CONSUMABLE,
                        template_code="field_wrap", quantity=2))
        await db.commit()

    async def quantity(id):
        async with sessions() as db:
            item = await db.get(Item, id)
            return item.quantity if item else 0

    async def post(revision, action, **data):
        return await client.post(PATH+"/command", headers=headers, json={"revision":revision,"action":action,**data})

    ready = await read(client, headers)
    assert ready["inventoryEnabled"] and [entry["id"] for entry in ready["supplies"]] == [str(mine)]
    assert (await post(0,"start",itemIds=[str(foreign)])).status_code == 409
    assert (await post(0,"start",itemIds=[str(mine)]*3)).status_code == 409
    start = await post(0,"start",itemIds=[str(mine)]*2)
    assert start.status_code == 200 and start.json()["supplies"][0]["selected"] == 2
    assert await quantity(mine) == 2 and await quantity(foreign) == 2
    assert (await post(1,"use",itemId=str(mine))).status_code == 409  # full health
    assert (await post(1,"use",itemId=str(foreign))).status_code == 409
    hit = await post(1,"attack")
    assert hit.status_code == 200 and hit.json()["revision"] == 2

    class SyntheticCommitError(RuntimeError):
        pass

    async def fail_commit(db):
        await db.flush()  # send both updates to PostgreSQL, but never commit them
        raise SyntheticCommitError("synthetic transaction interruption")

    with monkeypatch.context() as fail:
        fail.setattr(AsyncSession, "commit", fail_commit)
        with pytest.raises(SyntheticCommitError):
            await post(2,"use",itemId=str(mine))
    assert await quantity(mine) == 2
    assert (await read(client, headers))["revision"] == 2
    first,replay = await asyncio.gather(*(post(2,"use",itemId=str(mine)) for _ in range(2)))
    assert first.status_code == replay.status_code == 200, (first.text,replay.text)
    result, retried = first.json(), replay.json()
    assert sorted([result.pop("commandApplied"), retried.pop("commandApplied")]) == [False, True]
    assert result == retried == await read(client, headers)
    assert result["revision"] == 3 and result["supplies"][0]["selected"] == 1
    events = result["turnEvents"]
    assert [(e["type"],e["amount"],e["before"],e["after"]) for e in events[:3]] == [
        ("item_debit", 1, 2, 1), ("heal", 13, 77, 90), ("damage", 29, 90, 61),
    ]
    assert [e["id"] for e in events] == [f"3:{i}" for i in range(len(events))]
    assert await quantity(mine) == 1 and await quantity(foreign) == 2
    # Guard/attacks from the ordinary arena never spend a second unit.
    retreat = await post(3,"retreat")
    assert retreat.status_code == 200 and retreat.json()["status"] == "retreated"
    assert await quantity(mine) == 1 and await quantity(foreign) == 2
    assert (await post(2,"use",itemId=str(mine))).json()["revision"] == 4
    assert await quantity(mine) == 1


@pytest.mark.asyncio
async def test_legacy_active_bout_still_has_training_toniks(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "enable_combat_061", True)
    owner, headers = await login(client)
    async with sessions() as db:
        char = await db.get(Character, owner)
        state = combat.advance(combat.advance(combat.initial(),"start"), "attack")
        # Make JSON representative of a saved 061 fight before the new schema.
        for key in ("rules", "poison", "selectedSupplies", "enemyProfile"):
            state.pop(key,None)
        char.narrative = {combat.KEY: state}
        await db.commit()
    loaded = await read(client, headers)
    assert not loaded["inventoryEnabled"] and loaded["player"]["tonics"] == 2
    advance = await client.post(PATH+"/command", headers=headers, json={"revision":2,"action":"tonic"})
    assert advance.status_code == 200, advance.text
    assert advance.json()["player"]["tonics"] == 1


def test_bulwark_counters_blunt_heavy_but_not_piercing_and_bandage_fades():
    def opened(code):
        weapon = profile_item(code, "WEAPON", "MAIN_HAND")
        return combat.advance(combat.initial(), "start", gear.build_loadout([weapon]), enemy_profile="bulwark")

    blunt, pierce = opened("marsh_crusher"), opened("hunter_spear")
    after_club = combat.advance(blunt, "heavy")
    after_spear = combat.advance(pierce, "heavy")
    assert after_club["hp"] < blunt["hp"]
    assert "контратак" in gear.DOCTYPE["bulwark"]["note"]
    assert after_spear["hp"] == pierce["hp"] and after_spear["enemyHp"] < after_club["enemyHp"]

    novice = combat.advance(combat.initial(), "start", gear.build_loadout([]))
    bruised = combat.advance(novice, "attack")
    wrapped = combat.advance(bruised, "use", consumable="field_wrap")
    assert combat.view(wrapped)["player"]["effects"] == [
        {"id": "covered", "label": "Прикрыт на следующий ход", "turnsRemaining": 1}
    ]
    assert not combat.view(combat.advance(wrapped, "attack"))["player"]["effects"]

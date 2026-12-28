"""Fixed equipment variants: real authenticated commands and native hunt IDs."""
import asyncio
from collections import Counter
import uuid

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import equipment160 as e
from app.domains.world import hunt_trophies088
from app.models.game import Character, HutRoom, Item, ItemCategory, ItemRarity
from .test_hunt087 import actor, get, go, hunt_response, local, send
from .test_mire060 import items_by_code
from .test_package5_integration import test_client
from .test_ridge067_integration import isolated

pytestmark = pytest.mark.asyncio


async def test_contract_legacy_mapping_and_finite_acquisitions():
    cfg = await game_data_manager.reload("equipment160")
    catalogue = e.rows(cfg)
    assert len(catalogue) == 24
    assert Counter(entry.rarity for entry in catalogue.values()) == {
        "UNCOMMON": 4, "RARE": 13, "EPIC": 5, "LEGENDARY": 1, "RELIC": 1}
    assert sum(entry.drop is not None for entry in catalogue.values()) == 3
    assert sum(entry.unique for entry in catalogue.values()) == 2
    from types import SimpleNamespace
    for old in ItemRarity:
        row = SimpleNamespace(rarity=old, genetics={})
        assert e.display(row) == e.OLD_DISPLAY[old.value]
    for entry in catalogue.values():
        base = cfg.recipes_riddles.recipes[entry.base]
        assert base.category in {"ARMOR", "WEAPON"}
        assert e.canonical(entry.id) == entry.base
        if entry.craft:
            assert sum(e._cost(entry).values()) > sum(e._cost(entry, upgrade=object()).values()) >= 3
            if entry.rarity != "UNCOMMON":
                from app.domains.hut.night230 import BONUSES,MATERIALS
                if entry.id in BONUSES:
                    assert sum(n for code,n in entry.craft.cost.items() if code in MATERIALS)==3
                    assert all(e._cost(entry,upgrade=object())[c]==n for c,n in entry.craft.cost.items() if c in MATERIALS)
                else: assert e.trophy_foes(entry)
            assert all(e._cost(entry, upgrade=object())[code] == n for code, n in entry.craft.cost.items()
                       if code.startswith("hunt_trophy_"))
        for foe in e.trophy_foes(entry):
            assert 0 < e.trophy_wins(foe) <= 15


async def prepare(sessions, cid, *, level=1, rank=1):
    async with sessions() as db:
        char = await db.get(Character, cid)
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id == char.hut_id, HutRoom.room_code == "cellar_1"))
        room.is_unlocked = True
        room.stations = {"workbench": level}
        char.skills = {**(char.skills or {}), "profession_smith": {"level": rank, "exp": 216 if rank > 1 else 0}}
        await db.commit()


async def give(sessions, cid, code, n, category=ItemCategory.RESOURCE, genetics=None):
    async with sessions() as db:
        char = await db.get(Character, cid)
        item = Item(owner_char_id=cid, hut_id=char.hut_id, category=category, template_code=code,
                    quantity=n, genetics=genetics or {}, durability=35, max_durability=35,
                    quality_score=40, rarity=ItemRarity.COMMON)
        db.add(item)
        await db.flush()
        item_id = item.id
        await db.commit()
        return item_id


async def book(client, headers):
    result = await client.get("/crafting/book", headers=headers)
    assert result.status_code == 200, result.text
    return result.json()


async def make(client, headers, recipe_id, version, **kw):
    return await client.post("/crafting/gear160", headers=headers,
                             json={"recipe_id": recipe_id, "version": version, **kw})


async def test_real_craft_upgrade_repair_salvage_and_no_spoilers(local, monkeypatch):
    client, sessions = local
    monkeypatch.setattr(settings, "enable_equipment160", True)
    cid, headers = await actor(client, sessions, mire=False, ridge=False)
    await prepare(sessions, cid)
    cfg = game_data_manager.current
    for code in ("dry_branch", "bast", "rawhide_strap", "rags", "ash_dust", "bog_oak"):
        await give(sessions, cid, code, 10)
    await give(sessions, cid, "knotted_cudgel", 1, ItemCategory.WEAPON,
               {"custom_name": "Старая рукоять", "stats": {"dmg_min": 4, "dmg_max": 8},
                "perks": [{"code": "plait_grip", "modifiers": {"stamina_cost_mult": -0.1}}]})
    current = await book(client, headers)
    entries = current["equipment160"]
    assert len(entries["recipes"]) == 10 and entries["locked_count"] == 14
    assert not entries["loot"]
    recipe = next(r for r in entries["recipes"] if r["id"] == "160_grip_club")
    assert recipe["ready"] and recipe["rarity"] == "UNCOMMON" and recipe["estimated_hunt_wins"] is None
    prior = await items_by_code(sessions, cid)
    responses = await asyncio.gather(*(make(client, headers, recipe["id"], current["inventory_version"]) for _ in range(2)))
    assert sorted(result.status_code for result in responses) == [200, 409]
    result = next(r.json() for r in responses if r.status_code == 200)
    item = result["result"]["items"][0]
    assert item["template_code"] == "knotted_cudgel" and item["display_rarity"] == "UNCOMMON"
    assert item["rarity"] == "FINE" and item["equipment160"]["id"] == recipe["id"]
    assert item["genetics"]["stats"] == recipe["stats"]
    assert recipe["quality"]["min"] <= item["quality_score"] <= recipe["quality"]["max"]
    assert item["durability"] == item["max_durability"] == recipe["durability"]
    after = await items_by_code(sessions, cid)
    assert after["dry_branch"] == prior["dry_branch"] - 2
    assert after["bast"] == prior["bast"] - 3
    # Canonical gear drops must remain independent rows, even if several
    # variants share the same template code.
    from app.domains.combat.service import grant_item_to_character
    async with sessions() as db:
        char = await db.get(Character, cid)
        await grant_item_to_character(db, cid, char.hut_id, "knotted_cudgel", "WEAPON", 1, "Найденная дубина")
        await db.commit()
    assert (await items_by_code(sessions, cid))["knotted_cudgel"] == after["knotted_cudgel"] + 1
    current = await book(client, headers)
    upgrade = next(row for row in current["equipment160"]["upgrades"]
                   if row["upgrade_item_name"] == "Старая рукоять")
    assert upgrade["id"] == recipe["id"]
    assert sum(r["quantity"] for r in upgrade["cost"]) == 4
    prior = await items_by_code(sessions, cid)
    made = await make(client, headers, upgrade["id"], current["inventory_version"],
                      upgrade_item_id=upgrade["upgrade_item_id"])
    assert made.status_code == 200, made.text
    improved = made.json()["result"]["items"][0]
    assert improved["id"] == upgrade["upgrade_item_id"] and improved["genetics"]["perks"][0]["code"] == "plait_grip"
    assert (await items_by_code(sessions, cid))["knotted_cudgel"] == prior["knotted_cudgel"]
    retry = await make(client, headers, upgrade["id"], (await book(client, headers))["inventory_version"],
                       upgrade_item_id=improved["id"])
    assert retry.status_code == 409
    eq = await client.post("/crafting/equip", headers=headers, json={"item_id": item["id"]})
    assert eq.status_code == 200 and eq.json()["result"]["equipped_slot"] == "MAIN_HAND"
    async with sessions() as db:
        physical = await db.get(Item, uuid.UUID(item["id"]))
        physical.durability = 1
        await db.commit()
    old_stock = await items_by_code(sessions, cid)
    repair = await client.post("/crafting/maintain", headers=headers, json={"item_id": item["id"]})
    assert repair.status_code == 200, repair.text
    repaired = next(i for i in repair.json()["snapshot"]["me"]["inventory"] if i["id"] == item["id"])
    assert repaired["genetics"]["stats"] == recipe["stats"] and repaired["equipment160"]["id"] == recipe["id"]
    assert repaired["durability"] == repaired["max_durability"]
    assert (await items_by_code(sessions, cid))["dry_branch"] == old_stock["dry_branch"] - 1
    assert (await client.post("/crafting/salvage", headers=headers, json={"item_id": item["id"]})).status_code == 400
    old_stock = await items_by_code(sessions, cid)
    salvage = await client.post("/crafting/salvage", headers=headers, json={"item_id": improved["id"]})
    assert salvage.status_code == 200, salvage.text
    assert salvage.json()["result"]["recovered_rare"] == []
    assert (await items_by_code(sessions, cid))["wood_chips"] == old_stock["wood_chips"] + 1
    assert (await client.post("/crafting/salvage", headers=headers, json={"item_id": improved["id"]})).status_code == 404
    monkeypatch.setattr(settings, "enable_equipment160", False)
    assert not (await book(client, headers))["equipment160"]["recipes"]
    snapshot = (await client.get("/hut/snapshot", headers=headers)).json()
    assert next(i for i in snapshot["me"]["inventory"] if i["id"] == item["id"])["display_rarity"] == "UNCOMMON"
    assert (await make(client, headers, recipe["id"], (await book(client, headers))["inventory_version"])).status_code == 409


async def test_real_named_legendary_craft_once_and_trophy_authentication(local, monkeypatch):
    client, sessions = local
    monkeypatch.setattr(settings, "enable_equipment160", True)
    cid, headers = await actor(client, sessions)
    await prepare(sessions, cid, level=3, rank=5)
    entry = e.rows(game_data_manager.current)["160_watch_cleaver"]
    for code, qty in entry.craft.cost.items():
        await give(sessions, cid, code, qty * 3)
    current = await book(client, headers)
    row = next(r for r in current["equipment160"]["recipes"] if r["id"] == entry.id)
    assert row["unique"] and not row["ready"]
    assert (await make(client, headers, entry.id, current["inventory_version"])).status_code == 409
    for foe, qty in e.trophy_foes(entry).items():
        trophy = hunt_trophies088.TROPHIES[foe]
        await give(sessions, cid, trophy.code, qty * 2, ItemCategory.QUEST, {"huntTrophy": "bog_wraith"})
    current = await book(client, headers)
    assert not next(r for r in current["equipment160"]["recipes"] if r["id"] == entry.id)["ready"]
    for foe, qty in e.trophy_foes(entry).items():
        trophy = hunt_trophies088.TROPHIES[foe]
        await give(sessions, cid, trophy.code, qty * 2, ItemCategory.QUEST, {"huntTrophy": foe})
    current = await book(client, headers)
    row = next(r for r in current["equipment160"]["recipes"] if r["id"] == entry.id)
    assert row["ready"]
    answer = await make(client, headers, entry.id, current["inventory_version"])
    assert answer.status_code == 200, answer.text
    item = answer.json()["result"]["items"][0]
    assert item["display_rarity"] == "LEGENDARY" and item["equipment160"]["protected"]
    current = await book(client, headers)
    assert not next(r for r in current["equipment160"]["recipes"] if r["id"] == entry.id)["ready"]
    assert (await make(client, headers, entry.id, current["inventory_version"])).status_code == 409
    assert (await client.post("/crafting/salvage", headers=headers, json={"item_id": item["id"]})).status_code == 409
    assert (await client.post("/crafting/salvage", headers=headers, json={"item_id": item["id"], "component": True,
                                       "version": current["inventory_version"]})).status_code == 409


async def test_real_hunt_pinned_reward_once_after_native_trophy(local, monkeypatch):
    from ._prepared_combat221 import equip, choose
    client, sessions = local
    monkeypatch.setattr(hunt_trophies088, "roll_percent", lambda: 0)
    cid, headers = await actor(client, sessions)
    await prepare(sessions, cid)
    await equip(sessions,cid,weapon_code="spiked_club")
    foe = "pilot_leech"
    async def fight():
        v = await get(client, headers)
        v = await go(client, headers, v, "ambush")
        for _ in range(25):
            if v["status"] != "active":
                break
            before = v
            step = choose(v["combat"],"hunt")
            results = await asyncio.gather(*(send(client, headers, before, step) for _ in range(2)))
            assert all(r.status_code == 200 for r in results)
            one, two = [r.json() for r in results]
            assert one["receipt"] == two["receipt"] if one["status"] != "active" else one["revision"] == two["revision"]
            assert sum(r["applied"] for r in (one, two)) == 1
            v = one if one["applied"] else two
        assert v["status"] == "victory", v
        return v
    async def heal_reset():
        # This reward/replay contract isolates three fresh, prepared battles.
        # Repair the exact equipped UUIDs; do not generate or replace items.
        await equip(sessions,cid,repair=True)
    monkeypatch.setattr(settings, "enable_equipment160", False)
    await go(client, headers, await get(client, headers), "start", enemyId=foe)
    monkeypatch.setattr(settings, "enable_equipment160", True)
    ended = await fight()
    assert not any(row.get("kind") == "equipment" for row in ended["receipt"]["loot"])
    await go(client, headers, ended, "dismiss")
    await heal_reset()
    await go(client, headers, await get(client, headers), "start", enemyId=foe)
    monkeypatch.setattr(settings, "enable_equipment160", False)
    ended = await fight()
    gear = [row for row in ended["receipt"]["loot"] if row.get("kind") == "equipment"]
    assert len(gear) == 1 and gear[0]["variant"] == "160_leech_spear"
    snapshot = (await client.get("/hut/snapshot", headers=headers)).json()
    spear = next(i for i in snapshot["me"]["inventory"] if (i.get("equipment160") or {}).get("id") == gear[0]["variant"])
    assert spear["display_rarity"] == "RARE" and spear["template_code"] == "hunter_spear"
    assert (await client.post("/crafting/salvage", headers=headers, json={"item_id": spear["id"]})).status_code == 409
    await go(client, headers, ended, "dismiss")
    await heal_reset()
    monkeypatch.setattr(settings, "enable_equipment160", True)
    await go(client, headers, await get(client, headers), "start", enemyId=foe)
    ended = await fight()
    assert not any(row.get("kind") == "equipment" for row in ended["receipt"]["loot"])
    assert (await items_by_code(sessions, cid))["hunter_spear"] == 1


async def test_every_fixed_recipe_can_be_made_at_a_real_workbench(local, monkeypatch):
    client, sessions = local
    monkeypatch.setattr(settings, "enable_equipment160", True)
    cid, headers = await actor(client, sessions)
    await prepare(sessions, cid, level=3, rank=10)
    cfg = game_data_manager.current
    from app.domains.crafting import mastery
    from app.domains.world import hunt_trophies088
    async with sessions() as db:
        char = await db.get(Character, cid)
        char.skills = {**(char.skills or {}), **{
            "profession_"+profession: {"level":10,"exp":mastery.thresholds[-1]}
            for profession in mastery.rules["names"]}}
        await db.commit()
    entries = [entry for entry in cfg.equipment160.items if entry.craft]
    costs = Counter()
    for entry in entries:
        costs.update(entry.craft.cost)
    by_code = {t.code: foe for foe,t in hunt_trophies088.TROPHIES.items()}
    for code, n in costs.items():
        await give(sessions, cid, code, n, ItemCategory.QUEST if code in by_code else ItemCategory.RESOURCE,
                   {"huntTrophy": by_code[code]} if code in by_code else {})
    actual = []
    for entry in entries:
        current = await book(client, headers)
        row = next(r for r in current["equipment160"]["recipes"] if r["id"] == entry.id)
        assert row["ready"], row
        response = await make(client, headers, entry.id, current["inventory_version"])
        assert response.status_code == 200, response.text
        actual.append(response.json()["result"]["items"][0])
    assert len(actual) == 21
    for item in actual:
        entry = e.rows(cfg)[item["equipment160"]["id"]]
        assert item["template_code"] == entry.base and item["genetics"]["stats"] == entry.stats


@pytest.mark.parametrize("foe,variant,rarity", [
    ("bell_raven","160_raven_boots","RARE"),("frost_wanderer","160_frost_ward","RELIC"),
])
async def test_remaining_native_hunt_rewards(local, monkeypatch, foe, variant, rarity):
    client, sessions = local
    monkeypatch.setattr(settings, "enable_equipment160", True)
    monkeypatch.setattr(hunt_trophies088, "roll_percent", lambda: 0)
    cid, headers = await actor(client, sessions)
    await prepare(sessions, cid)
    v = await go(client, headers, await get(client, headers), "start", enemyId=foe)
    v = await go(client, headers, v, "ambush")
    for _ in range(25):
        if v["status"] != "active":
            break
        v = await go(client, headers, v, hunt_response(v, foe))
    assert v["status"] == "victory", v
    assert [row["variant"] for row in v["receipt"]["loot"] if row.get("kind") == "equipment"] == [variant]
    snapshot = (await client.get("/hut/snapshot", headers=headers)).json()
    item = next(i for i in snapshot["me"]["inventory"] if (i.get("equipment160") or {}).get("id") == variant)
    assert item["display_rarity"] == rarity
    assert item["equipment160"]["protected"]
    assert (await client.post("/crafting/salvage", headers=headers, json={"item_id":item["id"]})).status_code == 409

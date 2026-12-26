"""Career add-ons reuse existing XP, inventory and the road transaction."""
import asyncio
from collections import Counter
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import mastery, professions132 as p, workshop125 as workshop
from app.domains.narrative import residents124
from app.domains.world import expedition, secrets131 as secrets, survival
from app.models.game import Character, HutRoom, Item, ItemCategory
from tests.test_package5_integration import test_client, fresh_hut_per_test
from ._home_clock229 import fixed_home_clock229,initialized_legacy_home229
from tests.test_secrets131 import DAY, hero
from tests.test_weather130 import road


def test_catalogue_and_three_progress_stages_for_all_professions():
    assert set(p.CATALOG) == set(mastery.rules["names"])
    assert len(p.BY_TRACE) == len(workshop.PRACTICE_RECIPES) == 7
    assert {row["resident"] for row in p.CATALOG.values()} == set(residents124.PEOPLE)
    for job, data in p.CATALOG.items():
        scene = secrets.by_id[data["scene"]]
        assert "riddle" not in scene and "reward" not in scene
        assert data["hint"] and data["result"] and data["dialogue"]
        char = hero()
        for xp, stage, target in [(0, "Ученик", 8), (8, "Подмастерье", 20),
                                   (20, "Умелец", 36), (216, "Умелец", None)]:
            if xp:
                mastery.train(char, job, xp-mastery.experience(char, job))
            row = next(r for r in p.progress(char) if r["id"] == job)
            assert (row["xp"], row["stage"], row["target"]) == (xp, stage, target)
            topics = p.topics(char, data["resident"])
            assert any(t["id"] == job for t in topics) == (xp >= 8)
        mastery.train(char, job, 99)
        assert mastery.experience(char, job) == 216


async def test_professional_recipe_cost_never_undercuts_legacy_recipe():
    cfg = await game_data_manager.reload("professions132")
    signatures = set()
    for job, data in p.CATALOG.items():
        spec = data["recipe"]
        baseline = workshop.RECIPES[spec["reference"]]
        practice = workshop.PRACTICE_RECIPES["practice132_" + job]
        assert not baseline.get("resident") and baseline.get("qty", 1) == 1
        assert practice["out"] == baseline["out"] and practice.get("qty", 1) == 1
        assert cfg.recipes_riddles.recipes[practice["out"]].category == ItemCategory.CONSUMABLE
        assert Counter(practice["cost"]) == Counter(baseline["cost"]) + Counter({spec["extra"]: 1})
        assert all(cfg.get_material(code) and code not in workshop.TROPHIES for code in practice["cost"])
        signature = tuple(sorted(practice["cost"].items()))
        assert signature not in signatures
        signatures.add(signature)
        assert workshop.unlocked(hero(), practice, 1)
        trained = hero(skills={f"profession_{job}": {"exp": 20}})
        assert not workshop.unlocked(trained, practice, 1)
        trained.narrative["edge"] = {"road": True}
        assert workshop.unlocked(trained, practice, 1)


@pytest.mark.parametrize("job", tuple(p.CATALOG))
async def test_road_technique_first_action_normal_fallback_and_replay(job, monkeypatch):
    stage = secrets.by_id[p.CATALOG[job]["scene"]]
    chain = next(chain for chain in secrets.chains if stage in chain["stages"])
    index = chain["stages"].index(stage)
    region = chain["region"]
    n = next(i for i, area in enumerate(expedition.regions) if area["id"] == region)
    edge = road(secrets131=True, mastery132=True, region=n, solved=0, visited=[], bag={})
    raw = {"edge": edge, "revision": 15, "road_count": 8, "road_flags": ["EXISTING"],
           secrets.STATE: [entry["id"] for entry in chain["stages"][:index]]}
    key = f"profession_{job}"
    char = hero(narrative=deepcopy(raw), skills={key: {"exp": 8, "level": 2}})
    novice = hero(narrative=deepcopy(raw))
    db = AsyncMock()
    monkeypatch.setattr(survival, "inventory", AsyncMock(return_value=[]))
    monkeypatch.setattr(expedition.weather130, "conditions", lambda: DAY)
    assert secrets.offer(char, raw, edge, region, DAY)[1] == p.CATALOG[job]["hint"]
    assert secrets.offer(novice, raw, edge | {"solved": 1}, region, DAY)
    assert not p.technique(char, edge | {"mastery132": False}, stage)
    previous = deepcopy(char.narrative)
    await survival.advance(db, char, secrets.opening(stage))
    opened = char.narrative["edge"]
    assert "technique132" not in str(secrets.present(opened, stage, novice))
    professional = secrets.action_id(stage, "technique132")
    assert professional in [choice["id"] for choice in secrets.present(opened, stage, char)["choices"]]
    await survival.advance(db, char, professional)
    assert char.narrative["edge"]["bag"] == {}
    assert char.narrative["edge"]["visited"] == previous["edge"]["visited"]
    assert (char.hp, char.stamina) == (80, 24)
    assert char.narrative["road_flags"] == ["EXISTING"]
    assert mastery.experience(char, job) == 10
    with pytest.raises(HTTPException):
        await survival.advance(db, char, professional)
    assert mastery.experience(char, job) == 10 and db.commit.await_count == 2

    novice.narrative["edge"]["solved"] = 1
    await survival.advance(db, novice, secrets.opening(stage))
    with pytest.raises(HTTPException):
        await survival.advance(db, novice, professional)
    await survival.advance(db, novice, secrets.action_id(stage, "inspect"))
    assert mastery.experience(novice, job) == p.FIELD_XP


async def test_professional_recipe_concurrent_http_earns_paid_xp_once(test_client, monkeypatch, fresh_hut_per_test, fixed_home_clock229):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    auth = await client.post("/auth/telegram", json={"dev_tg_id": uuid4().int % 2**51})
    assert auth.status_code == 200
    user = auth.json()
    headers = {"Authorization": "Bearer " + user["access_token"]}
    cid = UUID(user["snapshot"]["me"]["id"])
    async with sessions() as db:
        char = await db.get(Character, cid)
        char.onboarding_step = 5
        char.narrative = {"resident": True, "revision": 7, "unchanged": "test"}
        char.skills = {"profession_smith": {"level": 3, "exp": 20}}
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id == char.hut_id, HutRoom.room_code == "cellar_1"))
        room.is_unlocked = True
        room.stations = {"workbench": 1}
        for code, n in {"rags": 5, "bast": 5, "scrap_metal": 5}.items():
            item = await db.scalar(select(Item).where(Item.owner_char_id == cid, Item.template_code == code))
            if item is None:
                item = Item(owner_char_id=cid, hut_id=char.hut_id, template_code=code, category=ItemCategory.RESOURCE)
                db.add(item)
            item.quantity = n
        await db.commit()
    book = (await client.get("/crafting/book", headers=headers)).json()
    rows = {r["id"]: r for r in book["workshop125"]["recipes"]}
    assert rows["practice132_smith"]["ready"] and rows["practice132_smith"]["practice132"]["xp"] == 4
    assert rows["practice132_fisher"]["lock"]
    req = dict(recipe_id="practice132_smith", version=book["inventory_version"])
    results = await asyncio.gather(*[client.post("/crafting/provisions", json=req, headers=headers) for _ in range(2)])
    assert sorted(result.status_code for result in results) == [200, 409]
    response = next(result.json() for result in results if result.status_code == 200)
    assert len(response["result"]["items"]) == 1
    assert response["result"]["items"][0]["genetics"]["stats"] == {"heal": 15}
    me = response["snapshot"]["me"]
    assert next(row for row in me["professions132"] if row["id"] == "smith")["xp"] == 24
    assert {i["template_code"]: i["quantity"] for i in me["inventory"] if i["template_code"] in {"rags", "bast", "scrap_metal"}} == {"rags": 3, "bast": 4, "scrap_metal": 4}
    async with sessions() as db:
        char = await db.get(Character, cid)
        assert char.narrative == initialized_legacy_home229({"resident": True, "revision": 7, "unchanged": "test"},fixed_home_clock229)

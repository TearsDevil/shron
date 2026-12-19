"""Rare trophy specification and real settlement transport."""
import asyncio

import pytest
from sqlalchemy import select

from app.domains.world import hunt_trophies088 as trophies, hunt087
from app.models.game import Character, Item, ItemCategory, ItemRarity
from .test_hunt087 import actor, get, go, hunt_response, local, send
from .test_mire060 import items_by_code
from .test_package5_integration import test_client
from .test_ridge067_integration import isolated

ODDS = {
    "slope_wolf":14, "pilot_leech":12, "bell_raven":10, "pilot_marsh_hunter":10,
    "mavka":9, "boundary_guard":8, "bog_wraith":7, "frost_wanderer":6, "lost_watchman":8,
}


@pytest.mark.parametrize("foe,chance", ODDS.items())
def test_exact_odds_boundary_and_15th_consecutive_win(monkeypatch, foe, chance):
    assert set(ODDS) == set(trophies.TROPHIES) == set(hunt087.REGIONS)
    assert trophies.TROPHIES[foe].chance == chance
    raw = {}
    monkeypatch.setattr(trophies, "roll_percent", lambda: chance - 1)
    first = trophies.outcome(raw, foe)
    assert first["kind"] == "trophy" and first["guaranteed"] is False
    assert trophies.misses(raw, foe) == 0
    monkeypatch.setattr(trophies, "roll_percent", lambda: chance)
    for count in range(1, 15):
        assert trophies.outcome(raw, foe) is None
        assert trophies.misses(raw, foe) == count
    other = next(key for key in ODDS if key != foe)
    assert trophies.misses(raw, other) == 0
    monkeypatch.setattr(trophies, "roll_percent", lambda: pytest.fail("Guaranteed win must not roll"))
    guaranteed = trophies.outcome(raw, foe)
    assert guaranteed["guaranteed"] is True and guaranteed["quantity"] == 1
    assert trophies.misses(raw, foe) == 0
    assert trophies.misses(raw, other) == 0


@pytest.mark.asyncio
async def test_real_hunt_pity_awards_once_bag_private_bestiary_and_not_donatable(local, monkeypatch):
    c, ss = local
    who, headers = await actor(c, ss)
    foe, other = "slope_wolf", "mavka"
    trophy = trophies.TROPHIES[foe]
    async with ss() as db:
        char = await db.get(Character, who)
        char.narrative = {**char.narrative, trophies.KEY:{foe:14, other:7}}
        await db.commit()
    state = await get(c,headers)
    assert next(row for row in state["enemies"] if row["id"] == foe)["trophyProgress"]["misses"] == 14
    state = await go(c,headers,state,"start",enemyId=foe)
    state = await go(c,headers,state,"abort")
    assert state["trophyProgress"]["misses"] == 14 and state["receipt"] == {"loot":[]}
    state = await go(c,headers,state,"dismiss")
    state = await go(c,headers,state,"start",enemyId=foe)
    state = await go(c,headers,state,"ambush")
    for _ in range(25):
        if state["status"] != "active":
            break
        before=state
        terminal_action = hunt_response(state, foe)
        responses = await asyncio.gather(*(send(c, headers, before, terminal_action) for _ in range(2)))
        assert all(r.status_code == 200 for r in responses)
        views = [r.json() for r in responses]
        assert sum(bool(row["applied"]) for row in views) == 1
        assert all(row["revision"] == before["revision"] + 1 for row in views)
        state = next(row for row in views if row["applied"])
        if state["status"] == "victory":
            assert views[0]["receipt"] == views[1]["receipt"] == state["receipt"]
    assert state["status"] == "victory", state
    drop = [row for row in state["receipt"]["loot"] if row.get("kind") == "trophy"]
    assert drop == [{"code":trophy.code, "name":trophy.name, "quantity":1, "kind":"trophy",
                    "rarity":"rare", "guaranteed":True}]
    assert state["trophyProgress"]["misses"] == 0 and state["trophyProgress"]["owned"] == 1
    assert next(row for row in state["enemies"] if row["id"] == other)["trophyProgress"]["misses"] == 7
    replay = await asyncio.gather(*(send(c,headers,before,terminal_action) for _ in range(2)))
    assert all(r.status_code == 200 and not r.json()["applied"] and r.json()["receipt"] == state["receipt"]
               for r in replay)
    assert (await items_by_code(ss,who))[trophy.code] == 1
    inventory=(await c.get("/hut/snapshot",headers=headers)).json()["me"]["inventory"]
    item = next(row for row in inventory if row["template_code"] == trophy.code)
    assert item["name"] == trophy.name and item["genetics"]["huntTrophy"] == foe
    book = (await c.get("/v084/bestiary",headers=headers)).json()
    page = next(row for row in book["entries"] if row["id"] == foe)
    assert page["huntTrophy"] == state["trophyProgress"] and "trophy" not in page
    assert all("huntTrophy" not in row for row in book["entries"] if not row["known"])
    async with ss() as db:
        char=await db.get(Character,who)
        row=await db.scalar(select(Item).where(Item.owner_char_id==who,Item.template_code==trophy.code))
        assert row.category is ItemCategory.QUEST and row.rarity is ItemRarity.FINE
        await db.refresh(char, attribute_names=["hut"])
        revision=(char.hut.world_flags or {}).get("community_rev",0)
        stock_before=dict(char.hut.shared_storage)
    rejected=await c.post("/hut/community",headers=headers,json={"revision":revision,"code":trophy.code})
    assert rejected.status_code == 409
    async with ss() as db:
        char=await db.get(Character,who)
        await db.refresh(char, attribute_names=["hut"])
        assert char.hut.shared_storage == stock_before
    assert (await items_by_code(ss,who))[trophy.code] == 1

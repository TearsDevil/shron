from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.domains.world import expedition as x
from app.domains.world.chronicle097 import public_chronicle
from app.models.game import ItemCategory


LANTERN, CACHE = "EVT_122_MIRE_LANTERN", "EVT_122_MIRE_CACHE"
GUIDED, SEEN = "FLAG_122_LANTERN_GUIDED", "FLAG_122_MIRE_CACHE_SEEN"
MIRE = next(i for i, r in enumerate(x.regions) if r["id"] == "REG_045_ROTTEN_MIRE")


def road(**more):
    return dict(area="overgrown_edge", region=MIRE, mode=0, limit=3, solved=0, camps=0, wounds=0,
                bleed=False, curse=0, sick=False, phase="day", visited=[], bag={}, stock={},
                notice="", progress122=True, routes=[MIRE], gear=[], supplies=[], **more)


def hero(**more):
    return SimpleNamespace(hp=70, max_hp=90, stamina=40, biography_log=[], **more)


def item(code, category, qty, *, slot=None, durability=0):
    return SimpleNamespace(id=code, template_code=code, category=category, quantity=qty,
                           equipped_slot=slot, durability=durability, max_durability=50, genetics={})


@pytest.mark.asyncio
async def test_bait_consumes_once_preserves_encounter_and_credits_journey(monkeypatch):
    ch = hero()
    db = SimpleNamespace(delete=AsyncMock())
    bait = item("trail_ration", ItemCategory.CONSUMABLE, 1)
    weaker_preference = item("dried_catch", ItemCategory.CONSUMABLE, 2)
    arr = [weaker_preference, bait]
    monkeypatch.setattr(x.core, "inventory", AsyncMock(return_value=arr))
    e = road(foe=14, encounter=LANTERN, journey094={"spent": {}})
    e["bag"] = {"bast": {"qty": 2}}
    await x.advance(db, ch, {}, e, "ambush_bait")
    assert e["foe"] == 0 and e["encounter"] == LANTERN and e["solved"] == 0
    assert e["bag"]["bast"]["qty"] == 2 and weaker_preference.quantity == 2
    assert ch.stamina == 40 and e["journey094"]["spent"] == {"trail_ration": 1}
    db.delete.assert_awaited_once_with(bait)
    with pytest.raises(HTTPException):
        await x.advance(db,ch,{},e,"ambush_bait")
    db.delete.assert_awaited_once()

def test_food_is_not_an_option_for_stone_watchers():
    edge = road(foe=9, encounter="EVT_045_SM_08", ambush122Kit={"bait":"trail_ration","armor":False})
    edge["region"] = next(i for i, r in enumerate(x.regions) if r["id"] == "REG_045_STONE_MEZHA")
    assert x.ambush_choices122(hero(), edge) == []


@pytest.mark.asyncio
async def test_armour_escape_uses_current_condition_and_health_without_combat(monkeypatch):
    db = SimpleNamespace(delete=AsyncMock())
    ch = hero()
    armour = item("hide_coat", ItemCategory.ARMOR, 1, slot="BODY", durability=3)
    arr = [armour]
    monkeypatch.setattr(x.core, "inventory", AsyncMock(return_value=arr))
    e = road(foe=14, encounter=LANTERN)
    e["bleed"] = True
    with pytest.raises(HTTPException):
        await x.advance(db,ch,{},e,"ambush_armor")
    e["bleed"] = False
    await x.advance(db,ch,{},e,"ambush_armor")
    assert (e["encounter"], e["foe"], armour.durability, ch.stamina, ch.hp) == (LANTERN,0,0,34,70)
    db.delete.assert_not_awaited()


@pytest.mark.asyncio
async def test_optional_two_scene_chain_has_real_tradeoffs_and_no_repeat(monkeypatch):
    ch = hero()
    db = SimpleNamespace(delete=AsyncMock())
    raw = {"road_count":1}
    e = road(encounter=LANTERN)
    ids = lambda r, edge: {item["id"] for item in x.pool(r,edge,MIRE)}
    assert LANTERN in ids(raw,e) and CACHE not in ids(raw,e)
    legacy = {key:value for key,value in e.items() if key!="progress122"}
    assert LANTERN not in ids(raw,legacy)
    ch.stamina = 5
    with pytest.raises(HTTPException):
        await x.resolve(db,ch,raw,e,[],"c1")
    assert e["encounter"] == LANTERN and e["solved"] == 0 and not ch.biography_log
    ch.stamina = 40
    await x.resolve(db,ch,raw,e,[],"c1")
    assert ch.stamina == 34 and GUIDED in raw["road_flags"] and not e["bag"]
    assert CACHE in ids(raw,e) and LANTERN not in ids(raw,e)
    assert "янтарной" in public_chronicle(raw,{"roads":{"completed":1}})["discovery"]

    monkeypatch.setattr(x.core,"inventory",AsyncMock(return_value=[]))
    monkeypatch.setattr(x.random,"random",lambda: .99)
    e["visited"] = [LANTERN]
    await x.advance(db,ch,raw,e,f"path:{MIRE}")
    assert e["encounter"] == CACHE, "found marker is not a second random grind"
    await x.resolve(db,ch,raw,e,[],"c2")
    assert SEEN in raw["road_flags"] and CACHE not in ids(raw,e)
    assert e["solved"] == 2 and e["bag"]["bast"]["qty"] == 1
    assert len(ch.biography_log) == 2
    assert "discovery" not in public_chronicle(raw,{"roads":{"completed":1}})


def test_old_runtime_can_read_and_return_instead_of_crashing_on_new_id():
    state = road(encounter=CACHE)
    state["visited"] = [LANTERN, CACHE]
    x.store_scene(state)
    assert state.get("encounter") is None and state["scene122"] == CACHE
    current = deepcopy(state)
    x.restore_scene(current)
    assert current["encounter"] == CACHE and not current.get("scene122")
    # The older runtime may have moved on in the meanwhile; never reinsert stale content.
    state["visited"].append("EVT_045_R1A_RM_02")
    x.restore_scene(state)
    assert not state.get("encounter")


def test_book_uses_only_public_or_already_earned_facts():
    raw = {"road_count": 1, "road_flags":["FLAG_122_LANTERN_HEARD"]}
    before = deepcopy(raw)
    book = public_chronicle(raw,{"edge":{"road":True,"paths":[]}})
    assert book["objective"] == "return"
    assert book["detail"].startswith("Доступных троп")
    assert "discovery" not in book
    assert public_chronicle(raw,{"edge":{"road":True,"enemy":5,"ambushChoices":[{}]}})["detail"].startswith("Выбери")
    assert raw == before

from app.domains.world import expedition as x
from app.domains.world import survival
import pytest
from fastapi import HTTPException
from types import SimpleNamespace


def test_links_and_choices():
    assert len(x.events)==82 and len(x.kit)==25
    assert {key for key in x.events if key.startswith("EVT_122_")} == {"EVT_122_MIRE_LANTERN", "EVT_122_MIRE_CACHE"}
    for r in x.regions:
        legacy = sum(e["region_id"]==r["id"] and e["id"] not in x.SCENES_122 for e in x.events.values())
        assert legacy == 10
    assert all(x.events[key]["region_id"] == "REG_045_ROTTEN_MIRE" for key in x.SCENES_122)
    for event in x.events.values():
        for c in event["choices"]:
            assert set(x.price(c)) <= survival.materials.keys()
            assert abs(sum(o["probability"] for o in c["outcomes"])-1)<1e-6
            for o in c["outcomes"]:
                assert all(x.cfg["loot"][k] in survival.materials for k in o.get("loot_gain",[]))
                assert not o.get("injury") or o["injury"] in x.cfg["wounds"]


def test_map_previews_tell_existing_rules_without_mutating_save():
    from copy import deepcopy
    raw = {"road_count": 4, "road_flags": ["FLAG_045_SAVED_MIRE_TRAVELER"],
           "rescue_turn": 1, "edge": {"region": 7, "mode": 1, "encounter": "pending"}}
    original = deepcopy(raw)
    mapped = x.plan(raw)["regions"]
    assert raw == original
    assert [r["name"] for r in mapped] == [r["name"] for r in x.regions]
    assert sorted(r["step"] for r in mapped if r["main"]) == list(range(1, 6))
    assert {r["step"] for r in mapped if not r["main"]} == {2, 3}
    for actual, preview in zip(x.regions, mapped):
        assert preview["lock"] == x.lock(raw, actual)
        assert preview["countNeeded"] == actual["need"]
        assert preview["purpose"] and len(preview["loot"]) == 3
        assert {it["code"] for it in preview["loot"]} <= x.regional_loot(actual["id"])
        assert all(it["name"] == survival.materials[it["code"]]["name"] for it in preview["loot"])
    assert mapped[6]["clueRequired"] and not mapped[6]["clueFound"] and mapped[6]["lock"]
    assert not mapped[7]["lock"]
    raw["road_flags"].append("FLAG_045_MEZHA_CLUE_FOUND")
    assert x.plan(raw)["regions"][6]["clueFound"]
    assert not x.plan(raw)["regions"][6]["lock"]
    assert x.saga.hints(raw,x.regions) == x.plan(raw)["hints"]
    for region_id, hint in x.saga.hint_entries(raw, x.regions):
        targets = [i for i, r in enumerate(x.regions) if r["id"] == region_id]
        if targets:
            assert hint in mapped[targets[0]]["hints"]


@pytest.mark.parametrize("phase",["day","night"])
def test_starter_routes(phase):
    raw={}
    edge=dict(phase=phase,visited=[])
    x.start(raw,edge,"road:0:0",[])
    assert len(list(x.pool(raw,edge,0)))>=3
    assert x.destinations(raw,edge)==[0]
    for n in (1,2,3,4,5,6,7):
        with pytest.raises(HTTPException):
            x.start(raw,edge,f"road:{n}:0",[])
    raw["road_count"]=8
    assert x.lock(raw,x.regions[6])
    assert not x.prepared([],4)
    edge["solved"]=edge["limit"]
    assert not x.destinations(raw,edge)


def test_delayed_once():
    raw={"road_flags":["FLAG_045_SAVED_MIRE_TRAVELER"]}
    edge={"solved":3,"limit":3,"bag":{}}
    char=SimpleNamespace(stamina=50)
    for _ in range(5):
        x.settle(char,raw,edge,False)
    assert raw["road_count"]==5 and edge["bag"]["bog_amber"]["qty"]==1
    x.settle(char,raw,edge,True)
    assert raw["road_count"]==5


@pytest.mark.asyncio
async def test_every_regional_outcome(monkeypatch):
    # Exercise real spending, rewards, injury and stock for each authored roll.
    from app.models.game import ItemCategory
    for event in x.events.values():
        for choice in event["choices"]:
            for outcome in choice["outcomes"]:
                costs=x.price(choice)
                items=[SimpleNamespace(category=ItemCategory.RESOURCE,template_code=k,quantity=v+1,
                                       equipped_slot=None) for k,v in costs.items()]
                edge=dict(encounter=event["id"],solved=0,wounds=0,bag={},curse=0)
                raw=dict(road_flags=choice.get("required_flags",[])+choice.get("available_if_any_flags",[]))
                char=SimpleNamespace(hp=100,stamina=100,biography_log=[])
                monkeypatch.setattr(x.random,"choices",lambda *a,**kw:[outcome])
                await x.resolve(None,char,raw,edge,items,choice["id"])
                assert edge["solved"]==1 and edge["encounter"] is None
                assert all(i.quantity==1 for i in items)
                assert char.hp>0 and char.stamina>=0
                assert set(edge["bag"]) <= survival.materials.keys()
                assert bool(char.biography_log) == (event["id"] in x.SCENES_122)


@pytest.mark.asyncio
async def test_camp_gate_and_fight(monkeypatch):
    from app.models.game import ItemCategory
    char=SimpleNamespace(hp=60,stamina=20,max_stamina=100)
    supplies=[SimpleNamespace(category=ItemCategory.RESOURCE,template_code="dry_branch",quantity=2,equipped_slot=None)]
    edge=dict(visited=["a","b","c"],mode=1,camps=0,region=0,foe=0)
    await x.use(None,char,{},edge,supplies,"camp")
    with pytest.raises(HTTPException):
        await x.use(None,char,{},edge,supplies,"camp")
    assert char.stamina==45 and supplies[0].quantity==1
    async def inventory(*args):
        return supplies
    monkeypatch.setattr(survival,"inventory",inventory)
    edge.update(foe=12,encounter="pending")
    await x.advance(None,char,{},edge,"strike")
    assert 0 < edge["foe"] < 12 and char.hp<60
    with pytest.raises(HTTPException):
        await x.advance(None,char,{},edge,"c1")
    while edge["foe"]:
        await x.advance(None,char,{},edge,"strike")
    assert edge["encounter"]=="pending"


def test_long_campaign_and_equipment_gates():
    from app.models.game import ItemCategory
    raw = {}
    hero = SimpleNamespace(stamina=80)
    edge = dict(solved=3,limit=3,bag={})
    for count in range(1,101):
        x.settle(hero,raw,edge,False)
        assert raw["road_count"]==count
        assert bool(x.lock(raw,x.regions[-1])) == (count < x.regions[-1]["need"])
    assert x.lock(raw,x.regions[-2])
    raw["road_flags"].append("FLAG_045_MEZHA_CLUE_FOUND")
    assert all(not x.lock(raw,r) for r in x.regions)
    blade=SimpleNamespace(category=ItemCategory.WEAPON,equipped_slot="weapon",durability=1,template_code="spiked_club")
    coat=SimpleNamespace(category=ItemCategory.ARMOR,equipped_slot="body",durability=1)
    assert x.prepared([blade,coat],4)
    coat.durability=0
    assert x.prepared([blade,coat],3) and not x.prepared([blade,coat],4)
    blade.durability=0
    assert not x.prepared([blade,coat],3)
    x.settle(hero,raw,edge,True)
    assert raw["road_count"]==100


def test_advanced_hero_can_start_original_shrine_route_only_with_working_armor():
    from app.models.game import ItemCategory

    # An existing hero has four completed routes and the clue from the Stone Boundary.
    raw = {"road_count": 4, "road_flags": ["FLAG_045_MEZHA_CLUE_FOUND"]}
    index = 6  # Same command index as before the new map.
    shrine = x.plan(raw)["regions"][index]
    assert x.regions[index]["id"] == "REG_045_SHATTERED_IDOL_SHRINE"
    assert shrine["tier"] == 4 and shrine["clueRequired"] and shrine["clueFound"] and not shrine["lock"]

    blade = SimpleNamespace(category=ItemCategory.WEAPON, equipped_slot="weapon",
                            quantity=1, durability=3, max_durability=10, template_code="spiked_club", genetics={})
    coat = SimpleNamespace(category=ItemCategory.ARMOR, equipped_slot="body",
                           quantity=1, durability=3, max_durability=10, template_code="hide_coat", genetics={})
    supplies = [SimpleNamespace(category=ItemCategory.RESOURCE, template_code=code,
                                quantity=3, equipped_slot=None)
                for code in sorted({item["material"] for item in x.kit.values()})]

    edge = {"phase": "night", "visited": []}
    x.start(raw, edge, "road:6:0", [blade, coat, *supplies])
    assert edge["region"] == index and edge["mode"] == 0
    assert x.destinations(raw, edge) == [index]

    coat.durability = 0
    for gear in ([blade], [blade, coat]):
        blocked = {"phase": "night", "visited": []}
        with pytest.raises(HTTPException, match="броня"):
            x.start(raw, blocked, "road:6:0", [*gear, *supplies])
        assert blocked == {"phase": "night", "visited": []}

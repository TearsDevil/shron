from app.domains.world import expedition as x
from app.domains.world import survival
import pytest
from fastapi import HTTPException
from types import SimpleNamespace


def test_links_and_choices():
    assert len(x.events)==80 and len(x.kit)==25
    for r in x.regions:
        assert sum(e["region_id"]==r["id"] for e in x.events.values())==10
    for event in x.events.values():
        for c in event["choices"]:
            assert set(x.price(c)) <= survival.materials.keys()
            assert abs(sum(o["probability"] for o in c["outcomes"])-1)<1e-6
            for o in c["outcomes"]:
                assert all(x.cfg["loot"][k] in survival.materials for k in o.get("loot_gain",[]))
                assert not o.get("injury") or o["injury"] in x.cfg["wounds"]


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
                char=SimpleNamespace(hp=100,stamina=100)
                monkeypatch.setattr(x.random,"choices",lambda *a,**kw:[outcome])
                await x.resolve(None,char,raw,edge,items,choice["id"])
                assert edge["solved"]==1 and edge["encounter"] is None
                assert all(i.quantity==1 for i in items)
                assert char.hp>0 and char.stamina>=0
                assert set(edge["bag"]) <= survival.materials.keys()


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

"""Directed 207 wear checks; use real catalogue and domain resolver."""
from types import SimpleNamespace
import pytest
from app.models.game import ItemCategory
from app.domains.world import expedition as road, survival
from app.domains.crafting import mastery

def row(code,cat,slot,condition=35,qty=1):
    return SimpleNamespace(template_code=code, category=ItemCategory(cat), equipped_slot=slot,
                           quantity=qty, durability=condition, max_durability=condition,
                           quality_score=50, genetics={"stats":{"dmg_max":9}} if cat=="WEAPON" else {})

def kit(code="knotted_cudgel"):
    return [row(code,"WEAPON","MAIN_HAND"),row("hide_coat","ARMOR","BODY"),
            row("bast_lapti","ARMOR","BOOTS"),row("bark_buckler","ARMOR","OFF_HAND"),
            row("smith_hammer","TOOL","BELT"),row("amber_ward_talisman","ARMOR","NECK")]

def values(items): return [i.durability for i in items]

@pytest.mark.parametrize("code", ["knotted_cudgel","spiked_club","ember_brand","160_grip_club"])
def test_wear_by_usage(code):
    items=kit(code)
    road.wear(items)
    assert values(items)==[35]*6
    road.wear(items,movement=True)
    assert values(items)==[35,35,34,35,35,35]
    road.wear(items,weapon=True,armor=True)
    assert values(items)==[34,34,34,35,35,35]
    road.wear(items,extra=100,armor=True)
    assert values(items)==[34,0,34,35,35,35]

@pytest.mark.asyncio
async def test_authored_resin_hazard_does_not_destroy_unrelated_gear(monkeypatch):
    event=road.events["EVT_045_R1A_BW_01"]
    choice=event["choices"][0]
    outcome=choice["outcomes"][1]
    items=kit()
    supplies=[row(k,"RESOURCE",None,qty=v+1) for k,v in road.price(choice).items()]
    char=SimpleNamespace(hp=100,stamina=100,biography_log=[],skills={})
    edge=dict(encounter=event["id"],solved=0,wounds=0,bag={},curse=0)
    monkeypatch.setattr(road.random,"choices",lambda *a,**kw:[outcome])
    monkeypatch.setattr(mastery,"train",lambda *a:None)
    await road.resolve(None,char,{},edge,items+supplies,choice["id"])
    assert values(items)==[35]*6 # expensive chisel kit is not a real equipped club
    assert edge["solved"]==1 and edge["bag"]

@pytest.mark.asyncio
async def test_short_choice_passive_and_weapon_and_explicit_break(monkeypatch):
    monkeypatch.setattr(mastery,"train",lambda *a:None)
    monkeypatch.setattr(survival.random,"random",lambda:1)
    def ch():return SimpleNamespace(hp=100,max_hp=100,stamina=80,max_stamina=100,traits={},skills={})
    def edge(e): return dict(area=e["location"],phase="day",bag={},stock={"dry_branch":8,"bast":8},event=e["id"])
    items=kit()
    e=survival.catalog["PROP_042_EVT_OE_02"]
    c=e["choices"][0]
    monkeypatch.setattr(survival.random,"choices",lambda *a,**kw:[c["possible_outcomes"][0]])
    await survival.resolve(None,ch(),{},edge(e),c,items=items)
    assert values(items)==[35]*6
    c=e["choices"][1]
    monkeypatch.setattr(survival.random,"choices",lambda *a,**kw:[{}])
    await survival.resolve(None,ch(),{},edge(e),c,items=items)
    assert values(items)==[34,35,35,35,35,35]
    monkeypatch.setattr(survival.random,"choices",lambda *a,**kw:[{"gear_wear":{"slot":"MAIN_HAND","amount":7}}])
    await survival.resolve(None,ch(),{},edge(e),c,items=items)
    assert values(items)==[27,35,35,35,35,35]  # 7, not 8

@pytest.mark.asyncio
async def test_final_blow_no_phantom_damage(monkeypatch):
    items=kit()
    char=SimpleNamespace(hp=60,stamina=20,max_stamina=100)
    edge=dict(visited=[],mode=1,camps=0,region=0,foe=1,encounter="pending")
    monkeypatch.setattr(road.random,"randint",lambda *a:6)
    # This unit resolver has no DB. Keep real 0.9 victory XP call observable
    # without pretending the synthetic object has a persistence transaction.
    from app.domains.world import xp203
    awards=[]
    async def award(db, hero, kind, identity):
        assert hero is char
        awards.append((kind,identity))
    monkeypatch.setattr(xp203,"award",award)
    await road.advance(None,char,{},edge,"strike",items=items)
    assert not edge["foe"] and char.hp==60
    assert values(items)==[34,35,35,35,35,35]
    assert awards==[("enemy","road:"+road.regions[0]["id"])]

from .test_package5_integration import test_client  # noqa:F401

@pytest.mark.asyncio
async def test_http_wear_receipt_and_replay(test_client, monkeypatch):
    import asyncio
    import time
    import uuid
    from app.core.config import settings
    from app.models.game import Character, Hut, Item
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    uid=uuid.uuid4().int % (2**51-1) + 1
    auth=await client.post("/auth/telegram",json={"dev_tg_id":uid})
    assert auth.status_code==200,auth.text
    data=auth.json(); cid=uuid.UUID(data["snapshot"]["me"]["id"])
    headers={"Authorization":"Bearer "+data["access_token"]}
    async with sessions() as db:
        char=await db.get(Character,cid)
        hut=await db.get(Hut,char.hut_id);hut.season_chapter=1
        char.onboarding_step=5
        char.hp=char.max_hp;char.stamina=char.max_stamina
        char.narrative={"resident":True,"room":"izba","position":[185,765],"revision":0,"rest":int(time.time())}
        rows=[Item(owner_char_id=cid,hut_id=char.hut_id,template_code=i.template_code,
                   category=i.category,equipped_slot=i.equipped_slot,quantity=1,durability=i.durability,
                   max_durability=i.max_durability,quality_score=50,genetics=i.genetics) for i in kit()]
        db.add_all(rows);await db.flush();ids=[i.id for i in rows];await db.commit()
    async def command(revision,action):
        r=await client.post("/v030/command",headers=headers,json={"revision":revision,"action":action})
        assert r.status_code==200,r.text
        return r.json()
    state=await command(0,"depart")
    # Use an authored direct weapon outcome while preserving the native route,
    # revision, identity, transaction and replay handling.
    event=survival.catalog["PROP_042_EVT_OE_02"]
    choice=event["choices"][1]
    result=next(o for o in choice["possible_outcomes"] if not o.get("gear_wear") and not o.get("gear_break_risk"))
    with monkeypatch.context() as m:
        m.setattr(survival.random,"choices",lambda *a,**kw:[event])
        state=await command(state["revision"],"explore")
    assert state["edge"]["event"]["id"]==event["id"]
    with monkeypatch.context() as m:
        m.setattr(survival.random,"choices",lambda *a,**kw:[result])
        m.setattr(survival.random,"random",lambda:1)
        a,b=await asyncio.gather(command(state["revision"],choice["id"]),
                                 command(state["revision"],choice["id"]))
    assert a["revision"]==b["revision"]==state["revision"]+1
    assert a["edge"]["decisionResult163"]==b["edge"]["decisionResult163"]
    changes=a["edge"]["decisionResult163"]["changes"]
    club=next(c for c in changes if c["kind"]=="gear" and c["code"]=="knotted_cudgel")
    assert (club["before"],club["after"],club["delta"])==(35,34,-1)
    async with sessions() as db:
        exact=[await db.get(Item,i) for i in ids]
        assert [i.id for i in exact]==ids
        assert exact[0].durability==34 and exact[2].durability==34 # one strike, one explore
        assert all(i.durability==35 for i in exact[3:])

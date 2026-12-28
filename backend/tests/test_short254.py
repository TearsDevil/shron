"""Directed native pricing checks; synthetic prior saves, real signed transport.

Only an authored outcome is selected deterministically. All fee, resource,
state, repair, receipt and replay work stays in the actual native resolver.
"""
from copy import deepcopy
from uuid import UUID,uuid4
import asyncio,time
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import survival, relic252 as relic
from app.domains.crafting import equipment160 as equipment
from app.models.game import Character,Item,ItemCategory,ItemRarity
from .test_package5_integration import test_client,fresh_hut_per_test,_build_signed_init_data
from .test_mire060 import game_view,command,ok,items_by_code

pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")


async def signed_resident(c,dbs,monkeypatch):
    monkeypatch.setattr(settings,"app_env","production")
    monkeypatch.setattr(settings,"bot_token","123456:SHRON254_SYNTHETIC")
    r=await c.post("/auth/telegram",json={"init_data":_build_signed_init_data(uuid4().int%2**50+1,"Испытатель",settings.bot_token)})
    assert r.status_code==200,r.text
    data=r.json();cid=UUID(data["snapshot"]["me"]["id"]);h={"Authorization":"Bearer "+data["access_token"]}
    async with dbs() as db:
        ch=await db.get(Character,cid)
        ch.onboarding_step=5
        ch.hp=95;ch.stamina=ch.max_stamina
        ch.narrative={"version":"0.3.0","resident":True,"room":"izba","road_count":8,
                      "position":[185,765],"revision":0,"rest":int(time.time()),
                      "narrative":{"chapter_completed":True,"active_stage":8,
                                  "completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]}}
        for code in ("dry_branch","bast"):
            db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.RESOURCE,
                        template_code=code,quantity=5))
        await db.commit()
    return cid,h


def add_gear(db,ch,raw,code,durability=None,awake=False):
    cfg=game_data_manager.current
    if code.startswith("250_"):
        d=relic.DATA[code]
        item=relic.new_item(ch,code,cfg.recipes_riddles.recipes[d["base"]])
        item.equipped_slot=d["slot"]
        if awake:
            for _ in range(3):assert relic.trigger(ch,item)
        relic.mutable(raw)["claims"][code]=str(item.id)
    else:
        d=equipment.rows(cfg)[code];base=cfg.recipes_riddles.recipes[d.base]
        item=Item(owner_char_id=ch.id,hut_id=ch.hut_id,template_code=d.base,
                  category=ItemCategory(base.category),quantity=1,equipped_slot=base.equipped_slot,
                  quality_score=60,durability=d.durability,max_durability=d.durability,
                  rarity=ItemRarity(equipment.STORAGE[d.rarity]),genetics=equipment._genetics(d,base))
    if durability is not None:item.durability=durability
    db.add(item);return item


async def seed_old_event(dbs,cid,code,energy,kit=(),curses=(),fever=0,sick=False,awake=()):
    """No new price cache: pin a real authored 042 event on an old active road."""
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
        for row in rows:
            if row.equipped_slot:row.equipped_slot=None
        for key in kit:add_gear(db,ch,raw,key,awake=key in awake)
        raw["edge"].update(event=code,phase="day",visited=[code],sick=sick,fever=fever)
        if curses:
            raw["fate201Conditions"]={"step":0,"curses":{k:{"until_step":100,"until_at":int(time.time())+600}
                                                        for k in curses},"cooldowns":{}}
        ch.narrative=raw;ch.stamina=energy;await db.commit()


def fixed_outcome(monkeypatch,event,choice,index):
    opts=next(c["possible_outcomes"] for c in survival.catalog[event]["choices"] if c["id"]==choice)
    original=survival.random.choices
    monkeypatch.setattr(survival.random,"choices",lambda population,*a,**kw:[opts[index]] if population==opts else original(population,*a,**kw))
    monkeypatch.setattr(survival.random,"random",lambda:0.999999)


def fee(public,choice):
    return next(x["stamina_cost"] for x in public["edge"]["event"]["choices"] if x["id"]==choice)


async def state(dbs,cid):
    async with dbs() as db:
        ch=await db.get(Character,cid)
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid).order_by(Item.id))).all()
        return dict(stamina=ch.stamina,hp=ch.hp,narrative=deepcopy(ch.narrative),
                    inventory=[(str(x.id),x.quantity,x.durability,deepcopy(x.genetics)) for x in rows])


@pytest.mark.asyncio
@pytest.mark.parametrize("kit,curses,fever,sick,relic_enabled,expected",[
    ((),(),0,False,True,10),
    (("160_quiet_step",),(),0,False,True,8),
    (("160_quiet_step","160_reed_coat"),(),0,False,True,8),
    (("160_quiet_step","160_reed_coat"),("sleepless","ash_thirst"),.25,True,True,13),
    (("250_boots","250_axe"),("sleepless","ash_thirst"),0,False,True,9),
    (("250_boots","250_axe"),("sleepless","ash_thirst"),0,False,False,11),
])
async def test_exact_fee_refusal_admission_receipt_and_replay(test_client,monkeypatch,kit,curses,fever,sick,relic_enabled,expected):
    c,dbs=test_client
    # Prepare physical relic state with feature enabled; disabling later must
    # not charge, discount, delete or alter the saved relic.
    monkeypatch.setattr(settings,"enable_relic252",True)
    cid,h=await signed_resident(c,dbs,monkeypatch)
    await ok(c,h,await game_view(c,h),"depart:overgrown_edge")
    event="PROP_042_EVT_OE_05";action="c1"
    await seed_old_event(dbs,cid,event,expected-1,kit,curses,fever,sick,awake=("250_boots","250_axe"))
    monkeypatch.setattr(settings,"enable_relic252",relic_enabled)
    fixed_outcome(monkeypatch,event,action,1) # actual wound/armor wear, no extra stamina loss
    old=await state(dbs,cid)
    v=await game_view(c,h)
    assert v["edge"]["energy"]==expected-1 and fee(v,action)==expected
    assert await state(dbs,cid)==old # GET is read-only for a journey
    denied=await command(c,h,v["revision"],action)
    assert denied.status_code==409,denied.text
    assert await state(dbs,cid)==old
    async with dbs() as db:
        ch=await db.get(Character,cid);ch.stamina=expected;await db.commit()
    v=await game_view(c,h)
    assert fee(v,action)==expected
    replies=await asyncio.gather(command(c,h,v["revision"],action),command(c,h,v["revision"],action))
    assert all(r.status_code==200 for r in replies),[r.text for r in replies]
    result=replies[0].json()
    assert result["revision"]==v["revision"]+1 and result["edge"]["energy"]==0
    assert all(r.json()["edge"]["decisionResult163"]==result["edge"]["decisionResult163"] for r in replies)
    receipt=result["edge"]["decisionResult163"]
    assert next(x["delta"] for x in receipt["changes"] if x["kind"]=="stamina")==-expected
    after=await state(dbs,cid)
    assert after["stamina"]==0
    assert after["narrative"]["edge"]["journey094"]["staminaSpent"]==expected
    # Both POST requests and future stale requests settle exactly once.
    assert (await command(c,h,v["revision"],action)).status_code==200
    assert await state(dbs,cid)==after


@pytest.mark.asyncio
@pytest.mark.parametrize("event,choice,index,expected_fee,expected_after",[
    ("PROP_042_EVT_OE_12","c2",0,5,7), # actual +15 recovery becomes +7 with sleepless
    ("PROP_042_EVT_OE_05","c1",0,9,15),# actual extra −4 loss under ash becomes −5
])
async def test_authored_outcome_is_not_a_gear_refund(test_client,monkeypatch,event,choice,index,expected_fee,expected_after):
    c,dbs=test_client
    monkeypatch.setattr(settings,"enable_relic252",True)
    cid,h=await signed_resident(c,dbs,monkeypatch)
    await ok(c,h,await game_view(c,h),"depart:overgrown_edge")
    start=expected_fee if index==0 and event.endswith("12") else 29
    await seed_old_event(dbs,cid,event,start,("160_quiet_step","160_reed_coat"),("sleepless","ash_thirst"))
    fixed_outcome(monkeypatch,event,choice,index)
    v=await game_view(c,h);assert fee(v,choice)==expected_fee
    after=await ok(c,h,v,choice);assert after["edge"]["energy"]==expected_after
    assert next(x["delta"] for x in after["edge"]["decisionResult163"]["changes"] if x["kind"]=="stamina")==expected_after-start


@pytest.mark.asyncio
async def test_real_boot_wear_break_and_refresh_no_persisted_quote(test_client,monkeypatch):
    c,dbs=test_client
    monkeypatch.setattr(settings,"enable_relic252",True)
    cid,h=await signed_resident(c,dbs,monkeypatch)
    v=await ok(c,h,await game_view(c,h),"depart:overgrown_edge")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        item=add_gear(db,ch,raw,"160_quiet_step",durability=1)
        raw["edge"].update(phase="day",event=None,visited=[])
        ch.narrative=raw;await db.flush();iid=item.id;await db.commit()
    event=survival.catalog["PROP_042_EVT_OE_01"]
    original=survival.random.choices
    monkeypatch.setattr(survival.random,"choices",lambda choices,*a,**kw:[event] if event in choices else original(choices,*a,**kw))
    v=await ok(c,h,await game_view(c,h),"explore")
    assert v["edge"]["event"]["id"]==event["id"] and fee(v,"c1")==8
    async with dbs() as db:
        item=await db.get(Item,iid);assert item.durability==0
        # A legacy save may have a repaired real row on re-open: quote must
        # refresh from that row even at the same journey revision.
        item.durability=item.max_durability;await db.commit()
    fresh=await game_view(c,h)
    assert fresh["revision"]==v["revision"]
    assert fee(fresh,"c1")==6
    fixed_outcome(monkeypatch,event["id"],"c1",0)
    before=fresh["edge"]["energy"];after=await ok(c,h,fresh,"c1")
    assert after["edge"]["energy"]==before-6


@pytest.mark.asyncio
async def test_actual_250b_payment_wakes_only_used_relic_once(test_client,monkeypatch):
    c,dbs=test_client
    monkeypatch.setattr(settings,"enable_relic252",True)
    cid,h=await signed_resident(c,dbs,monkeypatch)
    await ok(c,h,await game_view(c,h),"depart:overgrown_edge")
    low="PROP_042_EVT_OE_01"
    await seed_old_event(dbs,cid,low,2,("250_boots","250_ward"))

    async def uses():
        async with dbs() as db:
            boots=await db.get(Item,relic.item_id(cid,"250_boots"))
            ward=await db.get(Item,relic.item_id(cid,"250_ward"))
            return relic.state(boots)["uses"],relic.state(ward)["uses"]

    # Two-point fee rounds to zero thrift even with both, so only ward used.
    fixed_outcome(monkeypatch,low,"c3",0)
    v=await game_view(c,h);assert fee(v,"c3")==2
    v=await ok(c,h,v,"c3")
    assert await uses()==(0,1)
    # Pin real 042 events in the directed synthetic journey; use signed
    # native commands for all costs, outcomes and awakening transitions.
    for index,(event,choice) in enumerate(((low,"c1"),("PROP_042_EVT_OE_05","c2"),("PROP_042_EVT_OE_07","c2"))):
        async with dbs() as db:
            ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);ch.stamina=6
            raw["edge"].update(event=event,visited=[event]);ch.narrative=raw;await db.commit()
        fixed_outcome(monkeypatch,event,choice,0)
        prior=await game_view(c,h)
        assert fee(prior,choice)==6
        v=await ok(c,h,prior,choice)
        assert await uses()==(index+1,min(3,index+2))
        replay=await command(c,h,prior["revision"],choice)
        assert replay.status_code==200 and await uses()==(index+1,min(3,index+2))
        assert v["edge"]["energy"]==0
    # Awakened boots keep exact thrift, but halve genuine recovery on
    # following decisions. The reduction of the fee is not that recovery.
    event="PROP_042_EVT_OE_12"
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);ch.stamina=4
        raw["edge"].update(event=event,visited=[event]);ch.narrative=raw;await db.commit()
    fixed_outcome(monkeypatch,event,"c2",0)
    prior=await game_view(c,h);assert fee(prior,"c2")==4
    v=await ok(c,h,prior,"c2")
    assert v["edge"]["energy"]==7 and await uses()==(3,3)


def test_all_042_nominal_quotes_keep_rounding_surcharges_and_cap():
    from math import ceil
    from .test_curse202 import hero
    for event in survival.catalog.values():
        for choice in event["choices"]:
            nominal=choice["action_cost"].get("stamina",0)
            for thrift in (0,.08,.14,.20,.25):
                for fever in (0,.25):
                    for sick in (False,True):
                        edge={"fever":fever,"sick":sick}
                        billed=ceil(nominal*(1+fever))+int(sick)-round(nominal*thrift)
                        assert survival.cost(edge,choice,hero(),thrift=thrift)==billed
                        assert survival.cost(edge,choice,hero("sleepless"),thrift=thrift)==billed
                        assert survival.cost(edge,choice,hero("ash_thirst","sleepless"),thrift=thrift)==billed+bool(billed)

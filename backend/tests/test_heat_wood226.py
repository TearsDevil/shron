"""Directed 226A/B tests: pure time, economy byproduct map, native locks and bag."""
import asyncio
import time
from types import SimpleNamespace
import pytest
from app.core.config import settings
from app.domains.world import survival, expedition, wood226
from app.domains.hut import hearth, stores, peddler168
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character, Hut, CharacterStatus
from .test_mire060 import make_hero, command, game_view, items_by_code
from .test_package5_integration import test_client, fresh_hut_per_test

pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")
NOW = 2_000_000_000

@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setattr(settings, "enable_stove222", True)
    monkeypatch.setattr(settings, "enable_wood226", True)

def char(hp=20, stamina=10):
    return SimpleNamespace(hp=hp, max_hp=100, stamina=stamina,max_stamina=105,
                           status=CharacterStatus.IDLE, skills={}, narrative={})

@pytest.mark.parametrize("left,duration", [(0,480),(1,480),(50,450),(150,390),(299,301),(300,300),(20000,300)])
def test_sleep_thermal(left,duration,enabled):
    flags={"stove044":{"until":NOW+left}}
    assert hearth.sleep_duration(flags,NOW)==duration
    assert hearth.public(flags,NOW)["sleepSeconds"]==duration
    c=char();raw={}
    survival.bed_rest_action(c,raw,NOW,"bed_sleep",hearth_flags=flags)
    assert raw["bed_sleep_until"]==NOW+duration and raw["bed_sleep_duration226"]==duration
    # Extra heat or disabling flag cannot move an already accepted deadline.
    assert survival.bed_rest_state(raw,NOW+duration-1)["sleepSeconds"]==1
    with pytest.raises(Exception):survival.bed_rest_action(c,raw,NOW+duration-1,"bed_collect",hearth_flags=flags)
    survival.bed_rest_action(c,raw,NOW+duration,"bed_collect")
    assert (c.hp,c.stamina)==(100,105) and "bed_sleep_duration226" not in raw

def test_heavy_recovery_and_sleepless_preserved(enabled,monkeypatch):
    monkeypatch.setattr(settings,"enable_fate201",True)
    c=char();raw={"recover_until":NOW+600, "fate201Conditions":{"step":0,
        "curses":{"sleepless":{"until_step":10000,"until_at":NOW+86400}}}}
    c.narrative=raw
    survival.bed_rest_action(c,raw,NOW,"bed_sleep",hearth_flags={"stove044":{"until":NOW+3600}})
    assert raw["bed_sleep_until"]==NOW+600
    raw.pop("recover_until")
    from app.domains.world import curse202
    monkeypatch.setattr(curse202,"active_codes",lambda *a,**k:{"sleepless"})
    survival.bed_rest_action(c,raw,NOW+600,"bed_collect")
    assert c.hp==100 and c.stamina==57  # 10 + floor(95/2), not bypassed.
    raw.clear();c.hp=20;c.stamina=10
    survival.bed_rest_action(c,raw,NOW,"bed_nap")
    assert (c.hp,c.stamina)==(30,20)
    assert raw["bed_cooldown_until"]==NOW+300

def test_hearth_intensities_history_and_resource_atomicity(enabled):
    flags={}; stock={"dry_branch":2,"raw_firewood":1,"wood_chips":3}
    hearth.change(flags,stock,"fuel_wood",NOW)
    assert stock=={"dry_branch":2,"raw_firewood":0,"wood_chips":3}
    with pytest.raises(ValueError):hearth.change(flags,stock,"fuel",NOW)
    hearth.change(flags,stock,"ignite",NOW)
    for seconds,intensity in [(0,"strong"),(900,"normal"),(hearth.BURN-1200,"weak"),(hearth.BURN-300,"dying"),(hearth.BURN,"cold")]:
        pub=hearth.public(flags,NOW+seconds,stock)
        assert pub["intensity"]==intensity
        assert pub["seconds"]==hearth.BURN-seconds
    t=NOW+hearth.BURN+100
    hearth.change(flags,stock,"fuel_chips",t);hearth.change(flags,stock,"ignite",t)
    assert stock["wood_chips"]==0 and stock["dry_branch"]==2
    # Rest crosses both fires; poll cadence and reconnect produce identical heat
    # despite replacing the latest until value.
    one={"rest":NOW-100};many=one.copy();total=hearth.warmth(flags,one,t+400)
    a=hearth.warmth(flags,many,NOW+hearth.BURN);many["rest"]=NOW+hearth.BURN
    b=hearth.warmth(flags,many,t+400)
    assert total==a+b==(hearth.BURN+400)*hearth.BONUS//100
    pub=hearth.public(flags,t,stock)
    assert pub["firesUntilRepair"]==hearth.LIMIT-2
    # Legacy fallback is still usable even without alternative wood.
    assert stores.allowance({},{"dry_branch":2,"raw_firewood":1},
        SimpleNamespace(id="test", status=CharacterStatus.IDLE,room_location="izba",narrative={} ))["reserve"]==1
    assert stores.allowance({},{"dry_branch":2},
        SimpleNamespace(id="test", status=CharacterStatus.IDLE,room_location="izba",narrative={} ))["reserve"]==3

@pytest.mark.asyncio
async def test_salvage_contract_and_map(enabled):
    from app.core.game_data import game_data_manager
    await game_data_manager.reload(trigger="test")
    for (event_id,choice_id,index),(material,count,prose) in wood226.SALVAGE.items():
        event=expedition.events[event_id];choice=next(c for c in event["choices"] if c["id"]==choice_id)
        outcome=choice["outcomes"][index]
        assert outcome["probability"]>0 and not outcome.get("injury") and material in survival.materials and 1<=count<=3
        assert wood226.reward({},event,choice,outcome) is None
        assert wood226.reward({"wood226":True},event,choice,outcome)==(material,count,prose)
        for i,o in enumerate(choice["outcomes"]):
            if (event_id,choice_id,i) not in wood226.SALVAGE:
                assert wood226.reward({"wood226":True},event,choice,o) is None
    assert len({expedition.events[e]["region_id"] for e,_,_ in wood226.SALVAGE})==7
    assert wood226.MARK not in {}
    assert peddler168.stock_for_day(1)["raw_firewood"]["price_code"]=="bast"
    assert peddler168.stock_for_day(2)["raw_firewood"]["price_qty"]==2
    assert peddler168.stock_for_day(2)["dry_branch"]["price_code"]=="bog_amber"

async def put_at_bed(sessions,uid,hp=20,stamina=10):
    async with sessions() as db:
        c=await db.get(Character,uid);c.hp=hp;c.stamina=stamina
        c.narrative={**c.narrative,"rest":int(time.time()),"position":list(LIVING_IZBA_NAVMESH.waypoints["wp_bed"])}
        h=await db.get(Hut,c.hut_id);h.world_flags={**h.world_flags,"stove044":{}}
        h.shared_storage={"dry_branch":2,"raw_firewood":1,"wood_chips":3}; await db.commit()
        return h.id

@pytest.mark.asyncio
async def test_native_cold_warm_sleep_and_fuel_revision(test_client,enabled):
    client,sessions=test_client;uid,h=await make_hero(client,sessions,hp=20)
    hid=await put_at_bed(sessions,uid)
    initial=await game_view(client,h)
    r=await command(client,h,initial["revision"],"bed_sleep");assert r.status_code==200,r.text
    cold=r.json();assert cold["bedRest"]["duration"]==480
    hut=(await client.get("/hut/snapshot",headers=h)).json()["hut"]
    rev=hut["world_flags"].get("community_rev",0)
    # A different resident may heat the house; the sleeping resident cannot.
    assert (await client.post("/hut/community",headers=h,json={"code":"fuel","revision":rev})).status_code==409
    peer,peer_headers=await make_hero(client,sessions,hp=100)
    async with sessions() as db:
        c=await db.get(Character,peer)
        assert c.hut_id==hid
    async def stock(code,revision):
        return await client.post("/hut/community",headers=peer_headers,json={"code":code,"revision":revision})
    racers=await asyncio.gather(stock("fuel_wood",rev),stock("fuel",rev))
    assert sorted(x.status_code for x in racers)==[200,409]
    hut=next(x.json()["snapshot"]["hut"] for x in racers if x.status_code==200)
    assert hut["hearth"]["state"]=="prepared"
    assert sum(hut["shared_storage"][k] for k in ("dry_branch","raw_firewood")) in (1,2)
    if hut["shared_storage"]["raw_firewood"]==0:assert hut["shared_storage"]["dry_branch"]==2
    else:assert hut["shared_storage"]["dry_branch"]==0
    rev=hut["world_flags"]["community_rev"]
    racers=await asyncio.gather(stock("ignite",rev),stock("ignite",rev))
    assert sorted(x.status_code for x in racers)==[200,409]
    hit=next(x.json()["snapshot"]["hut"] for x in racers if x.status_code==200)
    assert hit["hearth"]["intensity"]=="strong" and hit["hearth"]["sleepSeconds"]==300
    # Existing sleep remains cold deadline despite subsequent warmth.
    assert (await game_view(client,h))["bedRest"]["duration"]==480
    # Advance only synthetic clock state to demonstrate collection and duplicate denial.
    async with sessions() as db:
        c=await db.get(Character,uid)
        c.narrative={**c.narrative,"bed_sleep_until":int(time.time())-1}
        await db.commit()
    s=await game_view(client,h)
    r1,r2=await asyncio.gather(command(client,h,s["revision"],"bed_collect"),command(client,h,s["revision"],"bed_collect"))
    assert r1.status_code==r2.status_code==200 and r1.json()["revision"]==r2.json()["revision"]
    assert r1.json()["bedRest"]["sleepUntil"]==0
    denied=await command(client,h,r1.json()["revision"],"bed_collect")
    assert denied.status_code==409
    # New warm sleep, blocked outing, and unchanged scheduled deadline.
    async with sessions() as db:
        c=await db.get(Character,uid);c.hp=20;c.stamina=80
        c.narrative={**c.narrative,"rest":int(time.time()),"bed_cooldown_until":0}
        await db.commit()
    s=await game_view(client,h);s=(await command(client,h,s["revision"],"bed_sleep")).json()
    assert s["bedRest"]["duration"]==300
    r=await command(client,h,s["revision"],"depart");assert r.status_code==409,r.text
    still=await game_view(client,h)
    assert still["bedRest"]["sleepUntil"]==s["bedRest"]["sleepUntil"] and not still["bedRest"]["interrupted"]

@pytest.mark.asyncio
async def test_native_swamp_wood_once_and_real_deposit(test_client,enabled,monkeypatch):
    client,sessions=test_client;uid,h=await make_hero(client,sessions,hp=100)
    # This is a directed mid-campaign admission fixture; not a new character
    # world traversal. Use real route/start/choice/return/deposit commands.
    monkeypatch.setattr(settings,"enable_world_progression222",False)
    monkeypatch.setattr(settings,"enable_adventure164",False)
    monkeypatch.setattr(expedition.saga,"offer",lambda *a:[])
    target=expedition.events["EVT_045_R1A_RM_04"]
    original=expedition.random.choice
    def choice(rows):
        if target in rows:return target
        return original(rows)
    monkeypatch.setattr(expedition.random,"choice",choice)
    monkeypatch.setattr(expedition.random,"random",lambda:.999)
    before=await items_by_code(sessions,uid)
    state=await game_view(client,h)
    r=await command(client,h,state["revision"],"depart:road:1:0");assert r.status_code==200,r.text
    s=r.json()
    r=await command(client,h,s["revision"],"path:1");assert r.status_code==200,r.text
    s=r.json();assert s["edge"]["event"]["id"]==target["id"],s["edge"]["event"]
    a,b=await asyncio.gather(command(client,h,s["revision"],"c3"),command(client,h,s["revision"],"c3"))
    assert a.status_code==b.status_code==200,a.text
    assert a.json()["revision"]==b.json()["revision"]
    assert a.json()["edge"]["bag"]["dry_branch"]["qty"]==2
    s=a.json()
    a,b=await asyncio.gather(command(client,h,s["revision"],"home"),command(client,h,s["revision"],"home"))
    assert a.status_code==b.status_code==200 and a.json()["revision"]==b.json()["revision"]
    assert (await items_by_code(sessions,uid))["dry_branch"]==before["dry_branch"]+2
    snap=(await client.get("/hut/snapshot",headers=h)).json()["hut"]
    rev=snap["world_flags"].get("community_rev",0)
    reply=await client.post("/hut/community",headers=h,json={"code":"dry_branch","revision":rev})
    assert reply.status_code==200
    assert (await items_by_code(sessions,uid))["dry_branch"]==before["dry_branch"]+1

@pytest.mark.asyncio
async def test_native_incidental_stop_after_two_events_once(test_client,enabled,monkeypatch):
    client,sessions=test_client;uid,h=await make_hero(client,sessions,hp=100)
    monkeypatch.setattr(settings,"enable_world_progression222",False)
    monkeypatch.setattr(settings,"enable_adventure164",False)
    monkeypatch.setattr(expedition.saga,"offer",lambda *a:[])
    from app.models.game import HutPhase
    monkeypatch.setattr("app.domains.hut.service.compute_msk_cycle",lambda:(HutPhase.DAY,4,""))
    monkeypatch.setattr(expedition.random,"random",lambda:.999)
    target=[expedition.events["EVT_045_R1A_RM_04"]]
    original=expedition.random.choice
    monkeypatch.setattr(expedition.random,"choice",lambda rows:target[0] if target[0] in rows else original(rows))
    before=await items_by_code(sessions,uid)
    s=await game_view(client,h)
    async def perform(code,expected=200):
        nonlocal s
        r=await command(client,h,s["revision"],code)
        assert r.status_code==expected,(code,r.text)
        if expected==200:s=r.json()
    await perform("depart:road:1:0")
    await perform(wood226.GATHER,409)
    await perform("path:1")
    await perform(wood226.GATHER,409)
    await perform("c3")
    assert s["edge"]["solved"]==1 and "woodGather226" not in s["edge"]
    target[0]=expedition.events["EVT_045_R1A_RM_03"]
    await perform("path:1");await perform("c3")
    assert s["edge"]["solved"]==2
    assert s["edge"]["woodGather226"]["cost"]==6
    bag=s["edge"]["bag"]["dry_branch"]["qty"];energy=s["selfVitals"]["stamina"]
    r1,r2=await asyncio.gather(command(client,h,s["revision"],wood226.GATHER),command(client,h,s["revision"],wood226.GATHER))
    assert r1.status_code==r2.status_code==200
    s=r1.json();assert r1.json()["revision"]==r2.json()["revision"]
    assert s["edge"]["solved"]==2 and s["edge"]["bag"]["dry_branch"]["qty"]==bag+2
    assert s["selfVitals"]["stamina"]==energy-6 and "woodGather226" not in s["edge"]
    result=s["edge"]["decisionResult163"]
    assert r2.json()["edge"]["decisionResult163"]==result
    assert {(r["kind"],r.get("code"),r["delta"]) for r in result["changes"]}=={
        ("bag","dry_branch",2),("stamina",None,-6)}
    assert "Сухой сук +2" not in result["text"]  # measured exactly once in effects
    await perform(wood226.GATHER,409)
    await perform("home")
    assert (await items_by_code(sessions,uid))["dry_branch"]==before["dry_branch"]+bag+2

@pytest.mark.asyncio
async def test_native_alternative_f2_debit_actual_confirmed_quote(test_client,enabled):
    from app.domains.world import floor172
    from app.models.game import HutRoom
    from .test_floor172 import fixture,read,command as floor_command
    from sqlalchemy import select
    client,ss=test_client
    hid,players=await fixture(client,ss,("mire","mire"),prepared=True,partial=True)
    (a,ha),(b,hb)=players
    async with ss() as db:
        house=await db.get(Hut,hid);house.shared_storage={**house.shared_storage,"dry_branch":6,"raw_firewood":3,"hazel_rod":3}
        await db.commit()
    sa,sb=await asyncio.gather(read(client,ha),read(client,hb))
    for st in (sa,sb):
        data=st["butchery172"];assert data["canUnlock"]
        rows={c["code"]:c for c in data["cost"]}
        assert rows["raw_firewood"]["needed"]==3 and rows["hazel_rod"]["needed"]==3 and rows["dry_branch"]["needed"]==14
    ra,rb=await asyncio.gather(floor_command(client,ha,sa,"floor172:unlock",floorQuote=sa["butchery172"]["quote"]),
                               floor_command(client,hb,sb,"floor172:unlock",floorQuote=sb["butchery172"]["quote"]))
    assert ra.status_code==rb.status_code==200,ra.text
    async with ss() as db:
        house=await db.get(Hut,hid)
        assert all(house.shared_storage[k]==0 for k in ("dry_branch","raw_firewood","hazel_rod"))
        assert house.world_flags["community_rev"]==8
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hid,HutRoom.room_code==floor172.ROOM))
        paid=room.unlock_progress["floor172_paid"]
        assert paid["dry_branch"]+paid["raw_firewood"]+paid["hazel_rod"]==20

@pytest.mark.asyncio
async def test_native_peddler_trade_bast_and_amber_not_branches(test_client,enabled,monkeypatch):
    from app.models.game import HutPhase,Item,ItemCategory
    client,ss=test_client
    cycle=lambda:(HutPhase.DAY,4,"")
    monkeypatch.setattr("app.api.hut.compute_msk_cycle",cycle)
    monkeypatch.setattr("app.domains.hut.service.compute_msk_cycle",cycle)
    monkeypatch.setattr(settings,"enable_world_progression222",False)
    uid,h=await make_hero(client,ss,roads=1,hp=100)
    async with ss() as db:
        c=await db.get(Character,uid);house=await db.get(Hut,c.hut_id)
        house.phase=HutPhase.DAY;house.day_number=4
        house.world_flags={**house.world_flags,peddler168.KEY:{}}
        peddler168.initialize_day(house,4)
        db.add(Item(hut_id=house.id,owner_char_id=uid,template_code="bog_amber",category=ItemCategory.RESOURCE,quantity=4))
        await db.commit()
    start=await items_by_code(ss,uid)
    stock=(await client.get("/hut/snapshot",headers=h)).json()["hut"]["peddler_stock"]
    for code,pay in (("raw_firewood","bast"),("dry_branch","bog_amber")):
        offer=stock[code];assert offer["price_code"]==pay and offer["price_qty"]==2
        body={"template_code":code,"expected_day":4,"expected_stock":offer["stock"]}
        a,b=await asyncio.gather(*(client.post("/hut/peddler/trade",headers=h,json=body) for _ in range(2)))
        assert sorted(r.status_code for r in (a,b))==[200,409],(a.text,b.text)
    end=await items_by_code(ss,uid)
    assert end["dry_branch"]==start["dry_branch"]+1 and end["raw_firewood"]==start["raw_firewood"]+1
    assert end["bast"]==start["bast"]-2 and end["bog_amber"]==start["bog_amber"]-2

@pytest.mark.asyncio
async def test_real_first_tutorial_fire_226_is_one_hut_once(test_client,enabled,monkeypatch):
    from .test_first_evening224 import enter
    from .test_prologue217 import execute, getstate
    from uuid import UUID
    client,ss=test_client
    async def before_lit():
        _,h,me,s=await enter(client,monkeypatch,sessions=ss)
        for act in ("approach_stove142","where_am_i","go_stove","confirm_stove","stove_inspected",
                    "tinder_collected","firewood_collected"):
            s=await execute(client,h,s,act)
        return h,UUID(me["id"]),s
    a,uid,s=await before_lit()
    async with ss() as db:
        c=await db.get(Character,uid);hid=c.hut_id;house=await db.get(Hut,hid);stock=dict(house.shared_storage)
        assert "stove044" not in house.world_flags
        start_rev=house.world_flags.get("community_rev",0)
    # Two requests of the same accepted native tutorial command cannot start
    # a second blaze or spend inventory; replay returns same revision.
    r1,r2=await asyncio.gather(command(client,a,s["revision"],"stove_lit"),command(client,a,s["revision"],"stove_lit"))
    assert r1.status_code==r2.status_code==200
    assert r1.json()["revision"]==r2.json()["revision"] and r1.json()["personalStove224"]=="BURNING"
    assert (await getstate(client,a))["revision"]==r1.json()["revision"]
    async with ss() as db:
        house=await db.get(Hut,hid);first=dict(house.world_flags["stove044"])
        assert first["fires"]==1 and first["tutorial226"] and abs(first["until"]-(int(time.time())+hearth.BURN))<=2
        assert house.shared_storage==stock and house.world_flags["community_rev"]==start_rev+1
    # The next actual new neighbor's intro sees a warm shared fire.
    b,second,s=await before_lit()
    async with ss() as db:assert (await db.get(Character,second)).hut_id==hid
    assert s["personalStove224"]=="BURNING"
    s=await execute(client,b,s,"stove_lit")
    async with ss() as db:
        house=await db.get(Hut,hid);assert house.world_flags["stove044"]==first
        assert house.world_flags["community_rev"]==start_rev+1 and house.shared_storage==stock
        # Simulated elapsed clock only, not a new game grant.
        expired={**first,"until":int(time.time())-1}
        house.world_flags={**house.world_flags,"stove044":expired};await db.commit()
    # Third actual onboarding does not reignite even an expired hearth.
    c,third,s=await before_lit()
    async with ss() as db:assert (await db.get(Character,third)).hut_id==hid
    assert s["personalStove224"]=="COLD"
    await execute(client,c,s,"stove_lit")
    async with ss() as db:
        house=await db.get(Hut,hid);assert house.world_flags["stove044"]==expired
        assert house.world_flags["community_rev"]==start_rev+1 and house.shared_storage==stock

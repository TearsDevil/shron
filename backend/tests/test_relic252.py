"""Directed native transactions for the 250B owner-bound relics."""
from copy import deepcopy
from itertools import product
import time, uuid
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import relic252 as r, curse202, fate201, expedition
from app.domains.crafting import equipment160, economy167, mastery
from app.domains.combat import gear_062
from app.models.game import Character, Item
from .test_mire060 import make_hero, game_view, ok, command
from .test_package5_integration import test_client, fresh_hut_per_test
pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")

def row_for(char,code):
    return r.new_item(char,code,game_data_manager.current.recipes_riddles.recipes[r.DATA[code]["base"]])

@pytest.mark.asyncio
async def test_authored_four_native_paths_binding_and_repair(monkeypatch,test_client):
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client
    cid,h=await make_hero(c,dbs,roads=9,arm=True)
    async with dbs() as db:
        ch=await db.get(Character,cid)
        for code in r.DATA:
            row=row_for(ch,code)
            assert row.id==r.item_id(ch.id,code) and r.state(row)
            assert row.equipped_slot is None and equipment160.is_protected(row)
            assert equipment160.display(row)=="RELIC"
            assert economy167.salvage_policy(row)=="protected"
            assert economy167.repair_quote(row,game_data_manager.current)=={}
            row.durability=0
            base=game_data_manager.current.recipes_riddles.recipes[row.template_code]
            assert economy167.repair_quote(row,game_data_manager.current)=={k:2*n for k,n in base.repair_cost.items()}
            row.equipped_slot=r.DATA[code]["slot"];row.durability=1
            r.bind(ch,[row])
            for i in range(3):
                assert not r.local_codes(ch)
                assert r.trigger(ch,row)
            assert r.local_codes(ch)=={r.DATA[code]["curse"]}
            row.durability=0;assert not r.local_codes(ch)
            row.durability=1;assert r.local_codes(ch)
            for phase in ("scene","choice"):
                if phase=="scene":r.update(row,phase=phase)
                else:r.update(row,phase=phase,branch="b")
            r.update(row,phase="free")
            assert set(mastery.stats(row))==set(r.DATA[code]["clean"])
            assert gear_062.stats_for(row)==r.DATA[code]["clean"]
            assert not r.local_codes(ch)
            row.owner_char_id=uuid.uuid4()
            assert r.state(row) is None
            assert not r.local_codes(ch)
            assert gear_062.stats_for(row)=={}
        assert "fate201Conditions" not in (ch.narrative or {})
        await db.rollback()

@pytest.mark.asyncio
async def test_real_native_discovery_awaken_and_cleanse_race(monkeypatch,test_client):
    import asyncio
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client
    cid,h=await make_hero(c,dbs,roads=8)
    v=await ok(c,h,await game_view(c,h),"depart:road:0:0")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        s=r.mutable(raw);s["counts"][r.REGIONS["250_axe"]]=2;s["misses"][r.REGIONS["250_axe"]]=8
        ch.narrative=raw;await db.commit()
    # Mandatory story weights remain unchanged; choose a truly free path in this test fixture.
    monkeypatch.setattr(expedition.saga,"offer",lambda *a,**k: [])
    monkeypatch.setattr(expedition.progression222,"trace_event",lambda *a,**k:None)
    v=await ok(c,h,await game_view(c,h),"path:0")
    event=v["edge"]["event"]
    assert event["id"]=="250_axe" and "Взять" in event["choices"][0]["label"]
    revision=v["revision"]
    a,b=await asyncio.gather(command(c,h,revision,r.PREFIX+"take"),command(c,h,revision,r.PREFIX+"take"))
    assert [a.status_code,b.status_code]==[200,200]
    async with dbs() as db:
        ch=await db.get(Character,cid);rows=list((await db.scalars(select(Item).where(Item.owner_char_id==cid))).all())
        issued=[i for i in rows if r.code_of(i)=="250_axe"]
        assert len(issued)==1 and issued[0].equipped_slot is None and r.state(issued[0])["uses"]==0
        # Prepare a deterministic actual native ambush, not a random-route claim.
        for i in rows:i.equipped_slot=None
        blade=issued[0];blade.equipped_slot="MAIN_HAND";blade.durability=78
        raw=deepcopy(ch.narrative);raw["edge"].update(foe=200);ch.narrative=raw
        ch.stamina=20;ch.hp=100;await db.commit()
    v=await game_view(c,h)
    for idx in range(3):
        before=v
        assert before["edge"]["strikeCost"]==2
        v=await ok(c,h,v,"strike")
        replay=await command(c,h,before["revision"],"strike")
        assert replay.status_code==200
        assert replay.json()["revision"]==v["revision"]
        async with dbs() as db:
            ch=await db.get(Character,cid);blade=await db.get(Item,r.item_id(cid,"250_axe"))
            assert r.state(blade)["uses"]==idx+1
            assert blade.durability==77-idx
            assert fate201.CONDITIONS not in ch.narrative
    assert v["edge"]["strikeCost"]==3
    assert "пробуд" in v["edge"]["decisionResult163"]["text"] or "пробуд" in v["edge"].get("notice","")
    # Return and resume at the next free path, even with the item taken off.
    v=await ok(c,h,v,"home")
    async with dbs() as db:
        ch=await db.get(Character,cid);blade=await db.get(Item,r.item_id(cid,"250_axe"));blade.equipped_slot=None;ch.stamina=100;await db.commit()
    v=await ok(c,h,await game_view(c,h),"depart:road:0:0")
    v=await ok(c,h,v,"path:0")
    assert v["edge"]["event"]["id"]=="250_axe"
    assert len(v["edge"]["event"]["choices"])==2 and all(x["id"]!=r.PREFIX+"c" for x in v["edge"]["event"]["choices"])
    v=await ok(c,h,v,r.PREFIX+"a")
    assert [x["id"] for x in v["edge"]["event"]["choices"]]==[r.PREFIX+"free",r.PREFIX+"keep"]
    v=await ok(c,h,v,"home")
    v=await ok(c,h,v,"depart:road:0:0");v=await ok(c,h,v,"path:0")
    assert [x["id"] for x in v["edge"]["event"]["choices"]]==[r.PREFIX+"free",r.PREFIX+"keep"]
    before=v;v=await ok(c,h,v,r.PREFIX+"free")
    assert (await command(c,h,before["revision"],r.PREFIX+"free")).status_code==200
    assert (await command(c,h,v["revision"],r.PREFIX+"keep")).status_code==409
    async with dbs() as db:
        ch=await db.get(Character,cid);blade=await db.get(Item,r.item_id(cid,"250_axe"));assert r.state(blade)["phase"]=="free"
        assert blade.genetics["stats"]=={"dmg_min":14,"dmg_max":21}
        assert r.state(blade)["seq"]==6 and fate201.CONDITIONS not in ch.narrative

@pytest.mark.asyncio
async def test_local_curses_set_merge_and_flag_off(monkeypatch,test_client):
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client;cid,h=await make_hero(c,dbs)
    async with dbs() as db:
        ch=await db.get(Character,cid);blade=row_for(ch,"250_axe")
        blade.equipped_slot="MAIN_HAND";r.bind(ch,[blade])
        for _ in range(3):r.trigger(ch,blade)
        raw=deepcopy(ch.narrative);raw[fate201.CONDITIONS]={"step":0,"curses":{"ash_thirst":{"until_step":100,"until_at":int(time.time())+600}},"cooldowns":{}}
        ch.narrative=raw
        assert curse202.stamina(ch,-10)==-11
        assert len(curse202.public_curses(ch,[blade]))==1
        monkeypatch.setattr(settings,"enable_relic252",False)
        assert not r.local_codes(ch)
        assert curse202.stamina(ch,-10)==-11 # global remains
        assert mastery.stats(blade)=={}
        assert r.state(blade)["uses"]==3
        await db.rollback()

@pytest.mark.asyncio
@pytest.mark.parametrize("code,branch,ending",list(product(r.DATA,("a","b","c"),("free","keep"))))
async def test_all_authored_endings_real_road_commands(test_client,monkeypatch,code,branch,ending):
    c,dbs=test_client
    monkeypatch.setattr(settings,"enable_relic252",True)
    monkeypatch.setattr(settings,"enable_fate201",True)
    monkeypatch.setattr(settings,"fate201_secret","r"*40)
    monkeypatch.setattr(expedition.saga,"offer",lambda *a,**k: [])
    monkeypatch.setattr(expedition.progression222,"trace_event",lambda *a,**k:None)
    cid,h=await make_hero(c,dbs,roads=10,arm=True,hp=100)
    idx=next(i for i,row in enumerate(expedition.regions) if row["id"]==r.REGIONS[code])
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        p=fate201.profile(ch);p["xp"]=5000;p["allocated"][r.STAT[code]]=4;fate201.set_profile(ch,p)
        s=r.mutable(raw);s["counts"][r.REGIONS[code]]=2
        # Guarantee the exact authored introductory encounter for this directed case.
        s["pending"][r.REGIONS[code]]=code
        ch.narrative=raw;await db.commit()
    v=await ok(c,h,await game_view(c,h),f"depart:road:{idx}:0")
    v=await ok(c,h,v,f"path:{idx}");assert v["edge"]["event"]["id"]==code
    v=await ok(c,h,v,r.PREFIX+"take")
    v=await ok(c,h,v,"home")
    async with dbs() as db:
        ch=await db.get(Character,cid);i=await db.get(Item,r.item_id(cid,code))
        # Isolate all authored branch checks from stochastic combats. Actual
        # three-strike activation and individual costs are tested separately.
        for j in range(3):r.trigger(ch,i)
        ch.stamina=100;await db.commit()
    v=await ok(c,h,await game_view(c,h),f"depart:road:{idx}:0")
    v=await ok(c,h,v,f"path:{idx}");assert v["edge"]["event"]["id"]==code
    assert [x["id"] for x in v["edge"]["event"]["choices"]]==[r.PREFIX+x for x in ("a","b","c")]
    v=await ok(c,h,v,r.PREFIX+branch)
    assert r.DATA[code]["paths"][branch][1] in v["edge"]["event"]["description"]
    v=await ok(c,h,v,r.PREFIX+ending)
    assert r.DATA[code]["paths"][branch][2 if ending=="free" else 3] in v["edge"]["decisionResult163"]["text"]
    async with dbs() as db:
        item=await db.get(Item,r.item_id(cid,code));assert r.state(item)["branch"]==branch
        assert r.state(item)["phase"]==ending and r.state(item)["seq"]==6
        assert item.genetics["stats"]==r.DATA[code]["clean" if ending=="free" else "power"]

@pytest.mark.asyncio
async def test_boot_and_ward_pay_actual_road_event_then_recover_and_break(test_client,monkeypatch):
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client;cid,h=await make_hero(c,dbs,roads=9,hp=100)
    v=await ok(c,h,await game_view(c,h),"depart:road:0:1")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);s=r.mutable(raw)
        for code in ("250_boots","250_ward"):
            row=row_for(ch,code);row.equipped_slot=r.DATA[code]["slot"]
            db.add(row);s["claims"][code]=str(row.id)
        ch.narrative=raw;ch.stamina=80;await db.commit()
    for _ in range(3):
        async with dbs() as db:
            ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
            # Authored C3 paid road choice: deterministic six forces.
            raw["edge"].update(encounter="EVT_045_BW_03",visited=["EVT_045_BW_03"],foe=0)
            ch.narrative=raw;await db.commit()
        v=await game_view(c,h);before=v["edge"]["energy"]
        v=await ok(c,h,v,"c3");assert before-v["edge"]["energy"]==4
    async with dbs() as db:
        ch=await db.get(Character,cid);boot=await db.get(Item,r.item_id(cid,"250_boots"));ward=await db.get(Item,r.item_id(cid,"250_ward"))
        r.bind(ch,[boot,ward]);assert r.state(boot)["uses"]==r.state(ward)["uses"]==3
        assert curse202.recover(ch,11)==5 and curse202.damage(ch,10)==12
        ward.durability=0;assert curse202.damage(ch,10)==10
        assert curse202.recover(ch,11)==5
        await db.rollback()

@pytest.mark.asyncio
async def test_shield_awakens_on_real_retaliation_including_last_wear(test_client,monkeypatch):
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client;cid,h=await make_hero(c,dbs,roads=9,hp=100)
    v=await ok(c,h,await game_view(c,h),"depart:road:0:0")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);s=r.mutable(raw)
        shield=row_for(ch,"250_shield");shield.equipped_slot="OFF_HAND";shield.durability=3
        db.add(shield);s["claims"]["250_shield"]=str(shield.id)
        raw["edge"]["foe"]=200;ch.narrative=raw;ch.stamina=40;await db.commit()
    v=await game_view(c,h)
    for _ in range(3):v=await ok(c,h,v,"strike")
    async with dbs() as db:
        ch=await db.get(Character,cid);shield=await db.get(Item,r.item_id(cid,"250_shield"));r.bind(ch,[shield])
        assert r.state(shield)["phase"]=="awake" and shield.durability==0
        assert curse202.wear(ch,4)==4
        shield.durability=1;assert curse202.wear(ch,4)==5
        await db.rollback()

@pytest.mark.asyncio
async def test_real_native_custody_and_repair_bound_item(test_client,monkeypatch):
    import asyncio
    from app.domains.world import fate200,custody201
    from app.models.game import HutRoom,ItemCategory
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client;cid,h=await make_hero(c,dbs,roads=8,hp=100)
    ident=r.item_id(cid,"250_shield")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);s=r.mutable(raw)
        item=row_for(ch,"250_shield");item.equipped_slot="OFF_HAND"
        for _ in range(3):r.trigger(ch,item)
        item.durability=4;db.add(item);s["claims"]["250_shield"]=str(item.id)
        run={"story":"ADV_201_WOLF","step":3,"custody":{}}
        fate200.capture_items(ch,run,[item]);assert item.equipped_slot is None
        await custody201.sync_custody(db,ch,[item],run["custody"])
        ch.narrative=raw;await db.commit()
    async with dbs() as db:
        ch=await db.get(Character,cid)
        assert not (await db.scalars(select(Item).where(Item.id==ident))).all()
        rows=await custody201.owned_items_for_custody(db,ch)
        item=next(i for i in rows if i.id==ident)
        run={"story":"ADV_201_WOLF","step":4,"custody":await custody201.load_custody(db,ch)}
        assert fate200.lose_items(ch,run,[item])==0
        assert fate200.return_items(ch,run,[item])==1
        await custody201.sync_custody(db,ch,rows,run["custody"])
        assert r.state(item)["uses"]==3
        item.equipped_slot=None
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==ch.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True;room.stations={"workbench":1}
        for material in game_data_manager.current.recipes_riddles.recipes[item.template_code].repair_cost:
            db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code=material,category=ItemCategory.RESOURCE,quantity=30))
        await db.commit()
    q=(await c.get("/crafting/book",headers=h)).json()
    body={"item_id":str(ident),"version":q["inventory_version"]}
    result=await asyncio.gather(*[c.post("/crafting/maintain",headers=h,json=body) for _ in range(2)])
    assert sorted(x.status_code for x in result)==[200,409],[x.text[:300] for x in result]
    async with dbs() as db:
        item=await db.get(Item,ident);assert item.durability==item.max_durability and r.state(item)["uses"]==3 and r.state(item)["phase"]=="awake"
    rejected=await c.post("/crafting/salvage",headers=h,json={"item_id":str(ident),"confirm_valuable":True})
    assert rejected.status_code==409

@pytest.mark.asyncio
async def test_short_trail_native_relic_offer_and_refuse(test_client,monkeypatch):
    from app.domains.world import survival
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client;cid,h=await make_hero(c,dbs,roads=7)
    v=await ok(c,h,await game_view(c,h),"depart:overgrown_edge")
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);s=r.mutable(raw)
        s["counts"][r.REGIONS["250_ward"]]=2;s["pending"][r.REGIONS["250_ward"]]="250_ward";ch.narrative=raw
        await db.commit()
    # Fix only the native selection to a known ordinary non-campaign event.
    original=survival.pool
    def free(raw,edge,energy):return [e for e in original(raw,edge,energy) if e["id"] not in survival.stages]
    monkeypatch.setattr(survival,"pool",free)
    v=await ok(c,h,await game_view(c,h),"explore")
    assert v["edge"]["event"]["id"]=="250_ward"
    v=await ok(c,h,v,r.PREFIX+"leave")
    v=await ok(c,h,v,"home")
    async with dbs() as db:
        ch=await db.get(Character,cid);state=r.ledger(ch.narrative)
        assert state["decline"]["250_ward"]==5 and "250_ward" not in state["claims"]
        assert not await db.get(Item,r.item_id(cid,"250_ward"))

@pytest.mark.asyncio
async def test_tactical_local_ash_quote_reject_and_no_global_ledger(test_client,monkeypatch):
    from app.domains.combat import fate201_magic,ridge_067
    monkeypatch.setattr(settings,"enable_relic252",True)
    c,dbs=test_client;cid,h=await make_hero(c,dbs,roads=9,hp=100)
    async with dbs() as db:
        ch=await db.get(Character,cid);blade=row_for(ch,"250_axe");blade.equipped_slot="MAIN_HAND"
        for _ in range(3):r.trigger(ch,blade)
        r.bind(ch,[blade])
        kit=gear_062.build_loadout([blade],gear160=True)
        b=ridge_067.start(ridge_067.BOSS,hp=90,stamina=40,gear_loadout=kit,weapon_condition=blade.durability)
        b["weaponItemId"]=str(blade.id);b["gearRows"]={"weapon":str(blade.id)}
        b["stamina"]=ridge_067._cost(b,"attack")
        raw=deepcopy(ch.narrative)
        attack=next(a for a in fate201_magic.choice_rows(ch,[blade],b) if a["id"]=="attack")
        assert attack["cost"]==b["stamina"]+1 and not attack["enabled"]
        with pytest.raises(ValueError):
            await fate201_magic.advance_locked(db,ch,raw,[blade],b,"attack")
        b["stamina"]+=1
        result=await fate201_magic.advance_locked(db,ch,raw,[blade],b,"attack")
        assert fate201.CONDITIONS not in raw and result["revision"]==b["revision"]+1
        await db.rollback()

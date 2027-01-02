"""Directed native transactions on disposable PostgreSQL; no production data."""
import asyncio
import uuid
from sqlalchemy import select
from sqlalchemy.orm import selectinload
import pytest
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import cudgel266 as c, economy167
from app.models.game import Character,HutRoom,Item,ItemCategory,ItemRarity
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero

pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")

async def test_native_lifecycle(test_client,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_cudgel266",True)
    cid,h=await make_hero(client,sessions,arm=False)
    cid2,h2=await make_hero(client,sessions,arm=False)
    async with sessions() as db:
        char=await db.get(Character,cid)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True
        char.unlocked_recipes=["knotted_cudgel"]
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.template_code.in_(["dry_branch","bast"])))).all()
        ids={}
        for item in rows:
            item.quantity=20
            ids[item.template_code]=str(item.id)
        db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code="bog_amber",category=ItemCategory.RESOURCE,quantity=4))
        await db.commit()
    async def get(headers=h):
        r=await client.get("/crafting/legacy266",headers=headers)
        assert r.status_code==200,r.text
        return r.json()
    async def send(body,headers=h):
        return await client.post("/crafting/legacy266",headers=headers,json=body)
    async def request(action,i,parts=(),headers=h):
        return dict(action=action,itemId=i,partIds=list(parts),version=(await get(headers))["version"],requestId=str(uuid.uuid4()),confirm=True)
    async def craft():
        body=dict(base_item_id=ids["dry_branch"],binding_item_id=ids["bast"],version=(await get())["version"])
        r=await client.post("/crafting/craft",headers=h,json=body)
        assert r.status_code==200 and r.json()["result"]["outcome"]=="SUCCESS",r.text
        repeat=await client.post("/crafting/craft",headers=h,json=body)
        assert repeat.status_code==409,repeat.text
    for _ in range(4):await craft()
    p=await get();assert len(p["items"])==4 and p["family"]["xp"]>1
    assert {i["cudgelAppearance267"] for i in p["items"]}=={"base"} # no quality-based appearance
    # Successful contexts are directly seeded through the authoritative hook:
    # actual scene/native hunt validation is a separate suite.
    ids=[r["id"] for r in p["items"]]
    async with sessions() as db:
        ch=await db.scalar(select(Character).where(Character.id==cid).options(selectinload(Character.items)).with_for_update())
        for wid in ids:
            item=next(i for i in ch.items if str(i.id)==wid)
            item.rarity=ItemRarity.COMMON
            item.genetics={**item.genetics,"equipment160":{}}
            item.durability=10
            item.equipped_slot="MAIN_HAND"
            for j in range(3):
                assert c.record_use(ch,f"directed:{wid}:{j}","проверка")
                assert not c.record_use(ch,f"directed:{wid}:{j}","проверка")
            item.equipped_slot=None
        await db.commit()
    # Full bag: donor replaced by one provenance UUID, no capacity expansion.
    async with sessions() as db:
        ch=await db.get(Character,cid)
        for _ in range(24):
            db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code="wood_chips",category=ItemCategory.RESOURCE,quantity=1))
        await db.commit()
    # ownership denial does not consume any material.
    foreign=await request("donate",ids[1],headers=h2)
    assert (await send(foreign,headers=h2)).status_code in (404,409)
    d1=await request("donate",ids[1])
    a,b=await asyncio.gather(send(d1),send(d1))
    assert a.status_code==b.status_code==200,(a.text,b.text)
    part1=a.json()["result"]["partId"]
    assert part1==b.json()["result"]["partId"]
    assert len((await get())["parts"])==1
    endpoint=f"/crafting/item-passport/{ids[0]}"
    before_notice=await client.get(endpoint,headers=h)
    assert before_notice.status_code==200 and before_notice.json()["propertyNotice"] is None
    assert (await client.get(endpoint,headers=h2)).status_code==404
    up=await request("upgrade",ids[0],[part1])
    monkeypatch.setattr(settings,"enable_cudgel266_new_naming",False)
    paused=await get();assert not next(i for i in paused["items"] if i["id"]==ids[0])["canUpgrade"]
    assert (await send(up)).status_code==409 and (await get())["parts"]==paused["parts"]
    monkeypatch.setattr(settings,"enable_cudgel266_new_naming",True)
    u=await send(up);assert u.status_code==200,u.text
    monkeypatch.setattr(settings,"enable_cudgel266_new_naming",False)
    assert (await send(up)).status_code==200
    assert next(i for i in (await get())["items"] if i["id"]==ids[0])["trait"]==c.TRAIT
    assert next(i for i in u.json()["items"] if i["id"]==ids[0])["cudgelAppearance267"]=="donor"
    assert next(i for i in u.json()["snapshot"]["me"]["inventory"] if i["id"]==ids[0])["cudgelAppearance267"]=="donor"
    confirmed=await client.get(endpoint,headers=h)
    assert confirmed.status_code==200 and confirmed.json()["propertyNotice"]["name"]==c.TRAIT
    uuid.UUID(confirmed.json()["propertyNotice"]["eventId"])
    assert (await client.get(endpoint,headers=h)).json()==confirmed.json()
    assert "donors" not in str(confirmed.json()) and "threshold" not in str(confirmed.json()) and "noticeOwner" not in str(confirmed.json())
    named_history=next(i for i in (await get())["items"] if i["id"]==ids[0])["history"]
    assert not any({"noticeOwner","eventId","propertyId"} & row.keys() for row in named_history)
    # Admission is closed; existing earned receipt, donor manufacture and repair still work.
    # Legendary piece does not enter generic salvage or bypass priced repair.
    assert (await client.post("/crafting/salvage",headers=h,json={"item_id":ids[0]})).status_code==409
    assert (await client.post("/crafting/maintain",headers=h,json={"item_id":ids[0]})).status_code==409
    donor_ids=[]
    for i in ids[2:]:
        r=await send(await request("donate",i));assert r.status_code==200,r.text
        donor_ids.append(r.json()["result"]["partId"])
    duplicate=await request("repair",ids[0],[donor_ids[0],donor_ids[0]])
    assert (await send(duplicate)).status_code==409
    async with sessions() as db:
        row=await db.get(Item,uuid.UUID(ids[0]));row.durability=0;await db.commit()
    assert next(i for i in (await get())["items"] if i["id"]==ids[0])["cudgelAppearance267"]=="donor" # broken still same biography
    equip=await client.post("/crafting/equip",headers=h,json={"item_id":ids[0],"equip":True})
    assert equip.status_code==200,equip.text
    rep=await request("repair",ids[0],donor_ids)
    x,y=await asyncio.gather(send(rep),send(rep))
    assert x.status_code==y.status_code==200,(x.text,y.text)
    assert x.json()["result"]==y.json()["result"]
    p=await get()
    assert p["parts"]==[] and len(p["items"])==1
    assert p["items"][0]["id"]==ids[0] and p["items"][0]["repairs"]==1
    assert p["items"][0]["cudgelAppearance267"]=="donor"
    assert len(p["items"][0]["uses"])==3 and p["items"][0]["durability"]==p["items"][0]["maxDurability"]
    async with sessions() as db:
        ch=await db.scalar(select(Character).where(Character.id==cid).options(selectinload(Character.items)))
        assert c.has_voids(ch)
        row=next(i for i in ch.items if str(i.id)==ids[0]);row.durability-=1
        await db.commit()
        assert sum(i.quantity for i in ch.items if i.template_code=="bog_amber")==2
    repaired=await client.get(endpoint,headers=h)
    assert repaired.status_code==200 and repaired.json()["history"]["repairs"]==1
    assert repaired.json()["propertyNotice"]==confirmed.json()["propertyNotice"]
    assert repaired.json()["itemId"]==ids[0]
    monkeypatch.setattr(settings,"enable_cudgel266",False)
    assert not (await get())["enabled"]
    assert (await send(rep)).status_code==404
    async with sessions() as db:
        row=await db.get(Item,uuid.UUID(ids[0]))
        assert c.PART not in economy167.repair_quote(row,game_data_manager.current)
        assert c.named(row)
        from app.domains.hut.service import serialize_item
        assert "cudgelAppearance267" not in serialize_item(row)

async def test_paid_catalyst_and_transfer(test_client,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_cudgel266",True)
    cid,h=await make_hero(client,sessions,arm=False)
    cid2,h2=await make_hero(client,sessions,arm=False)
    async with sessions() as db:
        char=await db.get(Character,cid)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True
        room.stations={"workbench":2}
        char.unlocked_recipes=["knotted_cudgel"]
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.template_code.in_(["dry_branch","bast"])))).all()
        ids={}
        for i in rows:ids[i.template_code]=str(i.id)
        amber=Item(owner_char_id=cid,hut_id=char.hut_id,template_code="bog_amber",category=ItemCategory.RESOURCE,quantity=1)
        db.add(amber)
        char.skills={**char.skills,c.META:{"units":0,"crafts":{},"paidAttempts":9,"failedAttempts":9}}
        await db.flush()
        aid=str(amber.id)
        await db.commit()
    async def get(headers=h):
        r=await client.get("/crafting/legacy266",headers=headers)
        assert r.status_code==200,r.text
        return r.json()
    body=dict(base_item_id=ids["dry_branch"],binding_item_id=ids["bast"],version=(await get())["version"])
    ordinary=await client.post("/crafting/craft",headers=h,json=body)
    assert ordinary.status_code==200,ordinary.text
    p=await get()
    async with sessions() as db:
        fam=c.family(await db.get(Character,cid));assert fam["failedAttempts"]==9 and fam["paidAttempts"]==9
    only=p["items"][0]
    assert (await client.post("/crafting/salvage",headers=h,json={"item_id":only["id"]})).status_code==409
    body.update(catalyst_item_id=aid,version=p["version"])
    paid=await client.post("/crafting/craft",headers=h,json=body)
    assert paid.status_code==200,paid.text
    p=await get();named=next(i for i in p["items"] if i["trait"])
    async with sessions() as db:
        fam=c.family(await db.get(Character,cid));assert fam["paidAttempts"]==10 and fam["failedAttempts"]==0
    assert (await client.post("/crafting/craft",headers=h,json=body)).status_code==409
    async with sessions() as db:
        original=await db.get(Item,uuid.UUID(named["id"]))
        second=await db.get(Character,cid2)
        original.owner_char_id=cid2;original.hut_id=second.hut_id
        await db.commit()
    assert not any(i["id"]==named["id"] for i in (await get())["items"])
    moved=next(i for i in (await get(h2))["items"] if i["id"]==named["id"])
    assert moved["trait"]==c.TRAIT and moved["author"]==named["author"] and moved["origin"]==named["origin"]

async def test_weighted_memory_distinct_sources_no_retroactive_data(test_client,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_cudgel266",True)
    cid,h=await make_hero(client,sessions,arm=False)
    async with sessions() as db:
        char=await db.get(Character,cid)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True
        item=Item(owner_char_id=cid,hut_id=char.hut_id,template_code=c.CODE,category=ItemCategory.WEAPON,
                  durability=35,max_durability=35,equipped_slot="MAIN_HAND",quantity=1)
        db.add(item);await db.flush();wid=item.id;await db.commit()
    async with sessions() as db:
        ch=await db.scalar(select(Character).where(Character.id==cid).options(selectinload(Character.items)).with_for_update())
        item=next(i for i in ch.items if i.id==wid)
        # No invented creation date/pre-existing biography on legacy item.
        assert not c.meta(item).get("createdAt") and c.meta(item)["experienceUnits"]==0
        # Same context even with changed category/increment must not pay again.
        for j in range(8):
            assert c.record_use(ch,f"battle:{j}","road",category="ordinary",location="Лес",opponent="Волк")
            assert not c.record_use(ch,f"battle:{j}","road",category="unique")
        for cat,amount in (("dangerous",3),("adventure",5),("rescue",7),("boss",10),("critical",5),("unique",15)):
            assert c.record_use(ch,f"case:{cat}","fixture",category=cat,location="Топь")
        # ordinary 3+1.5+0.5 = 5; other weights 45; rank 1 (20)
        value=c.meta(item)
        assert value["experienceUnits"]==200 and c.lifetime_rank(value["experienceUnits"])==1
        assert value["counts"]["ordinary"]==8 and value["counts"]["unique"]==1
        assert value["visited"]=={"Лес":8,"Топь":6} and value["opponents"]=={"Волк":8}
        assert c.record_result(ch,item,"battle:0","victory",opponent="Волк")
        assert not c.record_result(ch,item,"battle:0","defeat",opponent="Волк")
        assert not c.record_result(ch,item,"unknown","victory",opponent="Волк")
        assert len(value["uses"])==3 and c.family(ch)["units"]==4
        assert c.record_break(item,35,0,source="fixture")
        assert not c.record_break(item,35,0,source="fixture")
        item.durability=0
        assert not c.record_use(ch,"broken","road")
        item.durability=35
        assert c.record_repair(item,0,source="fixture")
        assert c.record_break(item,35,0,source="another fixture")
        item.durability=0
        await db.commit()
    p=await client.get("/crafting/legacy266",headers=h)
    r=next(i for i in p.json()["items"] if i["id"]==str(wid))
    assert r["experience"]==50 and r["ageHours"] is None and r["breaks"]==2 and r["repairs"]==1
    assert len(r["history"])==19 and r["history"][0]["kind"]=="Впервые учтён у владельца" and r["lifetimeRank"]==1
    assert r["victories"]=={"Волк":1} and r["results"]=={"victory":1}
    assert r["milestones"] and r["milestones"][0]["rank"]==1
    assert "seen" not in r and "sources" not in r

async def test_named_choices_are_exclusive_and_native(test_client,monkeypatch):
    from app.domains.crafting import mastery
    from app.domains.combat import gear_062
    from app.domains.world import fate200
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_cudgel266",True)
    cid,h=await make_hero(client,sessions,arm=False)
    async with sessions() as db:
        ch=await db.get(Character,cid)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==ch.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True
        ids=[]
        for _ in range(4):
            i=Item(owner_char_id=cid,hut_id=ch.hut_id,template_code=c.CODE,category=ItemCategory.WEAPON,
                   durability=35,max_durability=35,quantity=1,genetics={"stats":{"dmg_min":5,"dmg_max":9}})
            db.add(i);await db.flush();ids.append(str(i.id))
        db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code="bog_amber",category=ItemCategory.RESOURCE,quantity=2))
        await db.commit()
    async with sessions() as db:
        ch=await db.scalar(select(Character).where(Character.id==cid).options(selectinload(Character.items)).with_for_update())
        for wid in ids:
            i=next(x for x in ch.items if str(x.id)==wid)
            i.equipped_slot="MAIN_HAND"
            for j in range(3):assert c.record_use(ch,f"trial:{wid}:{j}","road",opponent="Волк")
            i.equipped_slot=None
        i=next(x for x in ch.items if str(x.id)==ids[1])
        assert c.record_repair(i,25)
        await db.commit()
    async def get():
        r=await client.get("/crafting/legacy266",headers=h)
        assert r.status_code==200,r.text
        return r.json()
    async def act(action,i,parts=(),trait=None):
        body=dict(action=action,itemId=i,partIds=list(parts),version=(await get())["version"],requestId=str(uuid.uuid4()),confirm=True)
        if trait:body["traitId"]=trait
        return await client.post("/crafting/legacy266",headers=h,json=body)
    p=await get()
    a=next(x for x in p["items"] if x["id"]==ids[0]);b=next(x for x in p["items"] if x["id"]==ids[1])
    assert {t["id"] for t in a["propertyOptions"]}=={"voids","true_swing"}
    assert {t["id"] for t in b["propertyOptions"]}==set(c.TRAITS)
    parts=[]
    for i in ids[2:]:
        r=await act("donate",i);assert r.status_code==200,r.text
        parts.append(r.json()["result"]["partId"])
    assert (await act("upgrade",ids[0],[parts[0]],"long_service")).status_code==409
    assert (await act("upgrade",ids[0],[parts[0]],"true_swing")).status_code==200
    assert (await act("upgrade",ids[0],[parts[1]],"long_service")).status_code==409
    assert (await act("upgrade",ids[1],[parts[1]],"long_service")).status_code==200
    async with sessions() as db:
        swing=await db.get(Item,uuid.UUID(ids[0]));service=await db.get(Item,uuid.UUID(ids[1]))
        assert mastery.stats(swing)["dmg_min"]==6 and fate200.stats(swing)["dmg_max"]==10
        assert swing.genetics["stats"]=={"dmg_min":5,"dmg_max":9}
        assert gear_062.stats_for(service)["wear_reduction_pct"]==15
        service.equipped_slot="MAIN_HAND"
        kit=gear_062.build_loadout([service],gear160=True)
        assert gear_062.wear_cost(kit,{"weapon":100,"armor":None},4)==3
        assert c.named(swing) and c.named(service) and c.trait_id(service)=="long_service"
        assert c.trait_id(service)!="voids"
        swing.durability=0
        assert mastery.stats(swing)["dmg_max"]==9
        monkeypatch.setattr(settings,"enable_cudgel266",False)
        assert gear_062.stats_for(service).get("wear_reduction_pct",0)==0
        assert economy167.salvage_policy(service)=="protected"

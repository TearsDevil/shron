"""Herbalist's physical room, signed native mutations and old-state safety."""
from __future__ import annotations

import asyncio
import time
from copy import deepcopy

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.domains.world import floor172, floor174, floor176 as f, memory175, life153
from app.domains.world.navigation_030 import DEFAULT_SMELTERY_3_NAVMESH as lower, DEFAULT_HERBALIST_4_NAVMESH as nav
from app.models.game import Character,Hut,HutRoom,Item,ItemCategory,ItemRarity
from .test_floor174 import fixture as old_fixture, travel
from .test_floor172 import read, step, command
from .test_package5_integration import test_client


@pytest.fixture(autouse=True)
def switch(monkeypatch):
    for key in ("enable_floor172","enable_floor174","enable_floor176","enable_memory175","enable_grave173","five_sparks153_enabled"):
        monkeypatch.setattr(settings,key,True)
    for key in ("enable_coop156","enable_coop157"):
        monkeypatch.setattr(settings,key,False)
    monkeypatch.setattr(settings,"app_env","development")


def test_room_mesh_payment_credit_and_wound():
    for mesh in (lower,nav):
        for a in mesh.waypoints.values():
            assert mesh.is_point_walkable(a)
            for b in mesh.waypoints.values():
                route=mesh.find_path(a,b)
                assert route and all(mesh.segment_clear(x,y) for x,y in zip(route,route[1:]))
    for blocked in ((115,800),(412,750),(133,680),(420,840),(20,600)):
        assert not nav.is_point_walkable(blocked)
    progress={"eternal_ember":1,"marsh_slime":2,f.CREDIT_KEY:1}
    rows=f.payment({"marsh_slime":3},{"marsh_slime":2},progress)
    assert rows[0]["credit"]==2 and rows[0]["fromOwn"]==0 and rows[0]["missing"]==0
    assert rows[1]["legacyCredit"]==0 and rows[1]["fromShared"]==3 and rows[1]["fromOwn"]==2
    assert f.payment({},{"marsh_slime":5},{f.CREDIT_KEY:99})[0]["workCredit"]==2
    assert f.credit_cost(2)=={"dry_branch":6}
    now=life153.now()
    raw={"sparks153":{"sparks":3,"heavy_wound_until":now+4*3600,"last":{"severity":"heavy_wound","id":"real:1"}}}
    assert f.wound(raw,now)["after"]==now+2*3600
    assert f.wound({**raw,f.KEY:{"treatedWound":"real:1"}},now) is None
    assert f.wound({**raw,"sparks153":{**raw["sparks153"],"sparks":0}},now) is None
    assert f.wound(raw,now+3601) is None


async def fixture(client,ss,endings=("keep","share","question",None),*,paid=False):
    hid,players=await old_fixture(client,ss,tuple("release" if end else None for end in endings),opened=True)
    async with ss() as db:
        house=await db.get(Hut,hid);house.season_chapter=1
        house.shared_storage={"dry_branch":8,"marsh_slime":3}
        for room in (await db.scalars(select(HutRoom).where(HutRoom.hut_id==hid))).all():
            if room.room_code==floor174.ROOM:
                room.is_unlocked=True
                room.stations={**room.stations,"forge174_restored":True}
            if room.room_code==f.ROOM:
                room.is_unlocked=paid
                room.unlock_progress={"eternal_ember":1,"marsh_slime":2,"old":"preserved"}
        for (cid,_),end in zip(players,endings):
            ch=await db.get(Character,cid)
            if not end:continue
            raw=deepcopy(ch.narrative)
            raw[floor174.KEY]={k:True for k in floor174.FLAGS}|{"decision":"share"}
            raw[memory175.KEY]={**memory175.initial(raw),"step":"complete","rewarded":True,
                               "herbalistRight":True,"ending":end,"completedStages":list(memory175.scenes())}
            raw["test176_sentinel"]="preserved"
            ch.narrative=raw
            ch.unlocked_recipes=["field_wrap"]
            for code,qty,genetics in (("marsh_slime",2,{}),("eternal_ember",100,{"unique":True}),
                                       ("rags",5,{}),("wolf_sinew",4,{}),("hazel_rod",2,{}),("bog_amber",1,{}),
                                       ("wood_chips",2,{}),("ash_dust",1,{})):
                db.add(Item(hut_id=hid,owner_char_id=cid,template_code=code,quantity=qty,
                            category=ItemCategory.RESOURCE,genetics=genetics,rarity=ItemRarity.COMMON))
        await db.commit()
    return hid,players


async def approach(client,ss,pair):
    cid,h=pair
    s=await read(client,h)
    assert s["herbalist176"]["eligible"]
    s=await step(client,h,s,"floor176:brief")
    for action in ("down","down2","down3","floor176:inspect"):
        s=await travel(client,ss,pair,s,action)
    return await step(client,h,s,"floor176:mark")


async def descend(client,ss,pair,s):
    cid,h=pair
    s=await travel(client,ss,pair,s,"down4")
    assert s["room"]==f.ROOM and s["herbalist176"]["visited"]
    s=await travel(client,ss,pair,s,"floor176:station:healer")
    s=await step(client,h,s,"floor176:survey")
    return await travel(client,ss,pair,s,"floor176:station:cauldron")


async def book(client,h):
    r=await client.get("/crafting/book",headers=h)
    assert r.status_code==200,r.text
    return r.json()


async def make(client,h,code,version):
    return await client.post("/crafting/provisions",headers=h,json={"recipe_id":code,"version":version})


@pytest.mark.asyncio
async def test_two_players_partial_legacy_credit_pay_restore_and_real_medicine(test_client,monkeypatch):
    c,ss=test_client
    hid,(a,b,third,new)=await fixture(c,ss)
    assert not (await read(c,new[1]))["herbalist176"]["eligible"]
    assert (await command(c,new[1],await read(c,new[1]),"floor176:brief")).status_code==409
    snap=(await c.get("/hut/snapshot",headers=a[1])).json()
    assert snap["hut"]["short_graveyard_176"]
    assert not (await c.get("/hut/snapshot",headers=new[1])).json()["hut"]["short_graveyard_176"]
    s=await read(c,a[1])
    assert (await command(c,a[1],s,"depart:ancient_sanctum")).status_code==409
    s=await step(c,a[1],s,"depart:burnt_graveyard")
    assert s["edge"]["area"]=="burnt_graveyard"
    await step(c,a[1],s,"home")
    sa,sb,st=[await approach(c,ss,p) for p in (a,b,third)]
    assert len({s["herbalist176"]["briefText"] for s in (sa,sb,st)})==3
    assert sa["herbalist176"]["cost"][0]["credit"]==1 and sa["herbalist176"]["creditUnits"]==1
    assert sa["herbalist176"]["creditCost"][0]["needed"]==3
    assert not sa["herbalist176"]["canCredit"]
    sa,sb=[await travel(c,ss,p,s,"floor174:station:forge174") for p,s in ((a,sa),(b,sb))]
    sa,sb=[await read(c,p[1]) for p in (a,b)]
    assert all(s["herbalist176"]["canCredit"] for s in (sa,sb))
    assert (await command(c,a[1],sa,"floor176:credit",floorQuote="0"*32)).status_code==409
    result=await asyncio.gather(*(command(c,p[1],s,"floor176:credit",floorQuote=s["herbalist176"]["creditQuote"]) for p,s in ((a,sa),(b,sb))))
    assert all(r.status_code==200 for r in result),[(r.status_code,r.text) for r in result]
    sa,sb=[r.json() for r in result]
    async with ss() as db:
        house=await db.get(Hut,hid); room=await f.load_room(db,await db.get(Character,a[0]))
        assert room.unlock_progress[f.CREDIT_KEY]==1 and house.shared_storage["dry_branch"]==5
        assert house.season_chapter==1
        items=(await db.scalars(select(Item).where(Item.hut_id==hid,Item.template_code=="eternal_ember"))).all()
        assert sum(i.quantity for i in items)==300 and all(i.genetics.get("unique") for i in items)
    sa,sb=[await travel(c,ss,p,s,"floor176:inspect") for p,s in ((a,sa),(b,sb))]
    sa,sb=[await read(c,p[1]) for p in (a,b)]
    assert all(s["herbalist176"]["canUnlock"] for s in (sa,sb))
    result=await asyncio.gather(*(command(c,p[1],s,"floor176:unlock",floorQuote=s["herbalist176"]["quote"]) for p,s in ((a,sa),(b,sb))))
    assert all(r.status_code==200 for r in result),[(r.status_code,r.text) for r in result]
    sa,sb=[r.json() for r in result]
    async with ss() as db:
        house=await db.get(Hut,hid);ro=await f.load_room(db,await db.get(Character,a[0]))
        assert house.shared_storage["marsh_slime"]==0 and ro.unlock_progress["floor176_paid"]==f.COST
        assert ro.unlock_progress["old"]=="preserved" and house.season_chapter==4
        assert not await db.scalar(select(HutRoom.is_unlocked).where(HutRoom.hut_id==hid,HutRoom.room_code=="sanctum_5"))
        items=(await db.scalars(select(Item).where(Item.hut_id==hid,Item.template_code=="marsh_slime"))).all()
        assert sum(i.quantity for i in items)==4
    sa,sb=[await descend(c,ss,p,s) for p,s in ((a,sa),(b,sb))]
    sa,sb=[await read(c,p[1]) for p in (a,b)]
    result=await asyncio.gather(*(command(c,p[1],s,"floor176:restore",floorQuote=s["herbalist176"]["restoreQuote"]) for p,s in ((a,sa),(b,sb))))
    assert all(r.status_code==200 for r in result),[(r.status_code,r.text) for r in result]
    sa,sb=[r.json() for r in result]
    assert all(s["herbalist176"]["fired"] and s["herbalist176"]["restored"] for s in (sa,sb))
    async with ss() as db:
        assert (await db.get(Hut,hid)).shared_storage["dry_branch"]==4
    ca=await book(c,a[1])
    assert (await make(c,a[1],"washed_rag_wrap",ca["inventory_version"])).status_code==409
    r=await make(c,a[1],"charcoal_filter",ca["inventory_version"])
    assert r.status_code==200,r.text
    assert (await make(c,a[1],"charcoal_filter",ca["inventory_version"])).status_code==409
    assert (await read(c,a[1]))["herbalist176"]["produced"] and not (await read(c,b[1]))["herbalist176"]["produced"]
    assert (await make(c,b[1],"leech_filter",(await book(c,b[1]))["inventory_version"])).status_code==409
    sa=await read(c,a[1])
    sa=await travel(c,ss,a,sa,"floor176:station:healer")
    ca=await book(c,a[1])
    made=await make(c,a[1],"washed_rag_wrap",ca["inventory_version"])
    assert made.status_code==200,made.text
    # Native base recipe uses exactly the existing slot identities, rank and
    # cost (two ordinary bast), not a newly invented batch formula.
    async with ss() as db:
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==a[0],Item.template_code=="bast"))).all()
        native=next(i for i in rows if not i.genetics and i.quantity>=2)
        bast,before_bast=native.id,native.quantity
    ca=await book(c,a[1])
    official=next(r for r in ca["unlocked_recipes"] if r["recipe_code"]=="field_wrap")
    assert official["slots"]["base"]["code"]==official["slots"]["binding"]["code"]=="bast"
    actual=await c.post("/crafting/craft",headers=a[1],json={"version":ca["inventory_version"],
                         "base_item_id":str(bast),"binding_item_id":str(bast)})
    assert actual.status_code==200,actual.text
    assert (await read(c,a[1]))["room"]==f.ROOM
    async with ss() as db:
        item=await db.get(Item,bast)
        assert (item.quantity if item else 0)==before_bast-2
        ch=await db.get(Character,a[0]);raw=dict(ch.narrative)
        due=life153.now()+8*3600
        raw["sparks153"]={"version":1,"sparks":3,"heavy_wound_until":due,
                          "last":{"severity":"heavy_wound","id":"qa176:test-wound","message":"Ранение"}}
        ch.narrative=raw;await db.commit()
    sa=await read(c,a[1])
    assert sa["herbalist176"]["canTreat"] and sa["herbalist176"]["treatmentAfter"]==due-7200
    treated=await command(c,a[1],sa,"floor176:treat",floorQuote=sa["herbalist176"]["treatmentQuote"])
    assert treated.status_code==200,treated.text
    replay=await command(c,a[1],sa,"floor176:treat",floorQuote=sa["herbalist176"]["treatmentQuote"])
    assert replay.status_code==200
    sa=treated.json()
    assert not sa["herbalist176"]["canTreat"]
    async with ss() as db:
        ch=await db.get(Character,a[0]);sparks=ch.narrative["sparks153"]
        assert sparks["sparks"]==3 and sparks["heavy_wound_until"]==due-7200
        assert memory175.complete(memory175.saved(ch.narrative)) and ch.narrative["test176_sentinel"]=="preserved"
    sa=await travel(c,ss,a,sa,"floor176:station:shelf")
    sa=await step(c,a[1],sa,"floor176:archive")
    sa=await travel(c,ss,a,sa,"floor176:station:ledger")
    sa=await step(c,a[1],sa,"floor176:clue")
    assert "Пульса не нащупал" in sa["herbalist176"]["clueText"]
    sa=await step(c,a[1],sa,"floor176:decision:trust")
    for action in ("up4","up3","up2","up"):
        sa=await travel(c,ss,a,sa,action)
    sa=await step(c,a[1],sa,"floor176:report")
    assert sa["herbalist176"]["reported"] and "Лечили тебя здесь" in sa["herbalist176"]["reportText"]
    monkeypatch.setattr(settings,"enable_floor174",False)
    sb=await read(c,b[1])
    assert sb["room"]==floor172.ROOM
    async with ss() as db:
        assert (await f.load_room(db,await db.get(Character,b[0]))).is_unlocked
        assert memory175.complete(memory175.saved((await db.get(Character,b[0])).narrative))


@pytest.mark.asyncio
async def test_old_paid_room_never_recharges_and_flag_off(test_client,monkeypatch):
    c,ss=test_client
    hid,(p,)=await fixture(c,ss,("question",),paid=True)
    s=await approach(c,ss,p)
    assert s["herbalist176"]["open"] and s["herbalist176"]["opened"] and not s["herbalist176"]["cost"]
    s=await step(c,p[1],s,"floor176:unlock")
    s=await descend(c,ss,p,s)
    async with ss() as db:
        assert (await db.get(Hut,hid)).shared_storage=={"dry_branch":8,"marsh_slime":3}
    monkeypatch.setattr(settings,"enable_floor176",False)
    s=await read(c,p[1])
    assert s["room"]==floor174.ROOM and not s["herbalist176"]["enabled"]
    async with ss() as db:
        assert (await f.load_room(db,await db.get(Character,p[0]))).is_unlocked


@pytest.mark.parametrize("prior,decision,report_fragment",[
    ("keep","question","Врал? Умолчал"),
    ("share","hide","Борислав не узнаёт"),
    ("question","investigate","лишь о порядке старых смен"),
])
@pytest.mark.asyncio
async def test_prior_branch_private_reactions_and_cascade(test_client,monkeypatch,prior,decision,report_fragment):
    import json
    c,ss=test_client
    hid,(p,)=await fixture(c,ss,(prior,),paid=True)
    s=await read(c,p[1])
    assert "Пульса не нащупал" not in json.dumps(s,ensure_ascii=False)
    s=await approach(c,ss,p)
    assert "clueText" not in s["herbalist176"] and "archiveText" not in s["herbalist176"]
    assert not f.campaign_facts({"floor176":{"briefed":True}})["clues"]
    assert "прежнее лечение" not in f.campaign_facts({"floor176":{"briefed":True}})["recap"]
    s=await descend(c,ss,p,s)
    s=await read(c,p[1])
    s=await step(c,p[1],s,"floor176:restore",floorQuote=s["herbalist176"]["restoreQuote"])
    assert "clueText" not in s["herbalist176"]
    assert (await command(c,p[1],s,"floor176:report")).status_code==409
    s=await travel(c,ss,p,s,"floor176:station:healer")
    b=await book(c,p[1])
    r=await make(c,p[1],"sinew_wrap",b["inventory_version"])
    assert r.status_code==200,r.text
    s=await read(c,p[1])
    s=await travel(c,ss,p,s,"floor176:station:shelf")
    s=await step(c,p[1],s,"floor176:archive")
    assert "clueText" not in s["herbalist176"] and "archiveText" in s["herbalist176"]
    s=await travel(c,ss,p,s,"floor176:station:ledger")
    s=await step(c,p[1],s,"floor176:clue")
    assert {v["id"] for v in s["herbalist176"]["decisions"]}==set(f.DECISIONS)
    s=await step(c,p[1],s,"floor176:decision:"+decision)
    assert (await command(c,p[1],s,"floor176:decision:trust")).status_code==409
    for action in ("up4","up3","up2","up"):
        s=await travel(c,ss,p,s,action)
    s=await step(c,p[1],s,"floor176:report")
    assert s["herbalist176"]["reported"] and report_fragment in s["herbalist176"]["reportText"]
    assert (await step(c,p[1],s,"floor176:report"))["revision"]==s["revision"]
    async with ss() as db:
        char=await db.get(Character,p[0])
        assert memory175.saved(char.narrative)["ending"]==prior and f.personal(char.narrative)["decision"]==decision
        assert sum(r["ts"]=="floor176:report" for r in char.biography_log)==1
        facts=f.campaign_facts(char.narrative)
        assert facts["progress"]=={"done":12,"total":12}
        assert any("Пульса не нащупал" in row["text"] for row in facts["clues"])
    for action in ("down","down2","down3","down4"):
        s=await travel(c,ss,p,s,action)
    monkeypatch.setattr(settings,"enable_floor172",False)
    s=await read(c,p[1])
    assert s["room"]=="cellar_1" and not s["herbalist176"]["enabled"]
    async with ss() as db:
        char=await db.get(Character,p[0])
        assert f.personal(char.narrative)["reported"] and (await f.load_room(db,char)).is_unlocked

"""Settlement contracts using disposable PostgreSQL and native API commands."""
import asyncio
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
import time

import pytest
from sqlalchemy import select, text

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.hut import needs170 as n
from app.domains.hut import service
from app.models.game import Character,Hut,HutRoom,Item,ItemCategory,ItemRarity
from app.ws.manager import ws_manager
from .test_package5_integration import test_client


@pytest.fixture
async def settlement_client(test_client):
    client,ss=test_client
    async with ss() as db:
        if not await db.scalar(text("SELECT to_regclass('public.shron_chronicle_entry158') IS NOT NULL")):
            pytest.skip("SHR-DEV-170: isolated PostgreSQL with 158 SQL required")
    return client,ss

PATH="/hut/needs170"
DAY=int(datetime(2026,12,22,12,tzinfo=timezone.utc).timestamp())


@pytest.fixture
def clock(monkeypatch):
    stamp=[DAY]
    monkeypatch.setattr(n,"now",lambda:stamp[0])
    monkeypatch.setattr(settings,"enable_needs170",True)
    monkeypatch.setattr(settings,"enable_chronicle158",True)
    monkeypatch.setattr(settings,"enable_coop156",False)
    monkeypatch.setattr(settings,"enable_coop157",False)
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    return stamp


async def identity(client):
    response=await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**52,"dev_name":"QA170"})
    assert response.status_code==200,response.text
    data=response.json()
    return uuid.UUID(data["snapshot"]["me"]["id"]),{"Authorization":"Bearer "+data["access_token"]}


async def fixture(client,ss,count=2):
    players=[await identity(client) for _ in range(count)]
    async with ss() as db:
        house=Hut(name="Needs170 test",world_flags={"keep":"unchanged"})
        db.add(house);await db.flush()
        for room in game_data_manager.current.onboarding.starter_hut.rooms:
            db.add(HutRoom(hut_id=house.id,room_code=room.room_code,
                           is_unlocked=room.is_unlocked_by_default,stations=dict(room.default_stations)))
        for index,(ident,_) in enumerate(players):
            ch=await db.get(Character,ident);ch.hut_id=house.id;ch.onboarding_step=5
            ch.customization_completed=True;ch.name=f"Житель{index+1}"
            ch.room_location="izba";ch.narrative={};ch.biography_log=[{"ts":"old","text":"Старая запись"}]
            for code,qty,genetics,rarity,slot,kind in (
                ("dry_branch",30,{},ItemRarity.COMMON,None,ItemCategory.RESOURCE),
                ("bast",30,{},ItemRarity.COMMON,None,ItemCategory.RESOURCE),
                ("rusty_nails",30,{},ItemRarity.COMMON,None,ItemCategory.RESOURCE),
                ("bast",20,{"unique":True},ItemRarity.COMMON,None,ItemCategory.RESOURCE),
                ("bast",20,{},ItemRarity.FINE,None,ItemCategory.RESOURCE),
                ("bast",20,{},ItemRarity.COMMON,"MAIN_HAND",ItemCategory.RESOURCE),
                ("bast",20,{},ItemRarity.COMMON,None,ItemCategory.QUEST),
            ):
                db.add(Item(hut_id=house.id,owner_char_id=ident,template_code=code,quantity=qty,
                            category=kind,genetics=genetics,rarity=rarity,equipped_slot=slot))
        await db.commit()
        return house.id,players


async def read(client,headers):
    response=await client.get(PATH,headers=headers)
    assert response.status_code==200,response.text
    assert response.headers["cache-control"]=="private, no-store"
    return response.json()


async def give(client,headers,event,code,quantity,request=None):
    return await client.post(PATH+"/contribute",headers=headers,
        json={"event_id":event,"code":code,"quantity":quantity,"request_id":request or str(uuid.uuid4())})


@pytest.mark.asyncio
async def test_catalogue_scale_and_protection(clock):
    cfg=await game_data_manager.reload("needs170")
    assert len(n.DEFINITIONS)==8 and cfg.balance.hut.max_players==10
    for d in n.DEFINITIONS.values():
        assert d.success and d.partial and d.failure and d.npc and d.cause
        assert set(d.needs)<={"dry_branch","bast","rusty_nails"}
        assert all(cfg.get_material(code) for code in d.needs)
        assert n.targets(d,1)==d.needs
        assert n.targets(d,1)==n.targets(d,0)
        assert n.targets(d,25)==n.targets(d,10)
        values=[sum(n.targets(d,k).values()) for k in (1,2,5,10)]
        assert values==sorted(values) and values[-1]<=4*values[0]
        goal=n.targets(d,1)
        assert n.outcome(goal,{})=="failed" and n.outcome(goal,goal)=="success"
    item=SimpleNamespace(category=ItemCategory.RESOURCE,quantity=1,equipped_slot=None,
                template_code="dry_branch",genetics={"custom_name":"Сухой сук"},rarity=ItemRarity.COMMON)
    assert n.usable(item)
    for field,val in (("rarity",ItemRarity.FINE),("category",ItemCategory.QUEST),
                      ("genetics",{"unique":True}),("equipped_slot","MAIN_HAND")):
        row=SimpleNamespace(**{**vars(item),field:val})
        assert not n.usable(row)


@pytest.mark.asyncio
async def test_concurrent_last_unit_retry_and_community_isolation(settlement_client,clock,monkeypatch):
    client,ss=settlement_client
    hut,players=await fixture(client,ss,3)
    outsider,other=await fixture(client,ss,1)
    (a,ha),(b,hb),(c,hc)=players
    # Two visible eligible present; hidden third resident and all other registered
    # users do not increase the fixed goal. Later join cannot enlarge it.
    visible=[str(a),str(b),str(c)]
    async def online(h): return visible if h==hut else []
    monkeypatch.setattr(ws_manager,"get_online_char_ids",online)
    monkeypatch.setattr(ws_manager,"away",lambda h,i:str(i)==str(c))
    first=(await read(client,ha))["event"]
    assert first["activeCount"]==2
    assert {r["code"]:r["target"] for r in first["needs"]}==n.targets(n.DEFINITIONS["barn_fire"],2)
    assert next(r for r in first["needs"] if r["code"]=="bast")["owned"]==30
    visible.remove(str(b))
    assert (await read(client,hb))["event"]["activeCount"]==2
    ident=first["id"]
    outsider_result=await give(client,other[0][1],ident,"bast",1)
    assert outsider_result.status_code==409
    # Same request twice concurrently: one inventory decrease, both successful
    # acknowledgement. Different signature using same request ID rejected.
    request=str(uuid.uuid4())
    dup=await asyncio.gather(give(client,ha,ident,"dry_branch",2,request),
                            give(client,ha,ident,"dry_branch",2,request))
    assert [r.status_code for r in dup]==[200,200],[r.text for r in dup]
    assert (await give(client,ha,ident,"bast",1,request)).status_code==409
    current=(await read(client,ha))["event"]
    branch=next(r for r in current["needs"] if r["code"]=="dry_branch")
    assert current["myContribution"]==2 and branch["owned"]==28
    assert branch["collected"]==2
    branch_left=branch["target"]-2
    assert (await give(client,hb,ident,"dry_branch",branch_left)).status_code==200
    bast_left=next(r for r in current["needs"] if r["code"]=="bast")["target"]
    # Two competitors want the exact last amount. Only one can pay.
    race=await asyncio.gather(give(client,ha,ident,"bast",bast_left),
                              give(client,hb,ident,"bast",bast_left))
    assert sorted(r.status_code for r in race)==[200,409],[r.text for r in race]
    done=(await read(client,hb))["event"]
    assert done["status"]=="success" and sum(p["quantity"] for p in done["participants"])==sum(r["target"] for r in done["needs"])
    assert done["effect"]["text"].startswith("Следующая короткая передышка")
    assert done["npcLine"]!=first["npcLine"]
    assert done["id"]==ident
    for headers in (ha,hb):
        details=(await read(client,headers))["event"]
        assert details["reward"]["eligible"]
        reward=await asyncio.gather(*[client.post(PATH+"/reward",headers=headers,json={"event_id":ident}) for _ in range(2)])
        assert all(r.status_code==200 for r in reward),[r.text for r in reward]
        assert reward[-1].json()["state"]["event"]["reward"]["claimed"]
    async with ss() as db:
        house=await db.get(Hut,hut)
        assert house.world_flags["keep"]=="unchanged" and house.shared_storage=={}
        paid=0
        for char_id in (a,b):
            ch=await db.get(Character,char_id)
            assert len([r for r in ch.biography_log if r.get("needs170")])==1
            assert ch.biography_log[0]["text"]=="Старая запись"
            rows=(await db.scalars(select(Item).where(Item.owner_char_id==char_id,Item.hut_id==hut,
                                                      Item.template_code=="bast"))).all()
            assert sorted(i.quantity for i in rows if not n.usable(i))==[20,20,20,20]
            paid+=30-sum(i.quantity for i in rows if n.usable(i))
        assert paid==bast_left
        entries=(await db.execute(text("SELECT inscription FROM shron_chronicle_entry158 WHERE hut_id=:h ORDER BY id"),{"h":hut})).scalars().all()
        assert len(entries)==3 and "Амбар" in entries[0] and "половины" in entries[1] and "Участников: 2" in entries[2]
    book=await client.get("/chronicle158",headers=hb)
    assert book.status_code==200 and len(book.json()["entries"])==3
    assert "Амбар" not in (await client.get("/chronicle158",headers=other[0][1])).text
    snap=(await client.get("/hut/snapshot",headers=ha)).json()
    assert n.KEY not in snap["hut"]["world_flags"] and not snap["hut"]["needs170"]["active"]


@pytest.mark.asyncio
async def test_expiry_partial_failure_disable_and_late_reward(settlement_client,clock,monkeypatch):
    client,ss=settlement_client
    hut,[(a,ha)]=await fixture(client,ss,1)
    first=(await read(client,ha))["event"]; ident=first["id"]
    assert first["activeCount"]==1
    assert (await give(client,ha,ident,"dry_branch",3)).status_code==200
    # A disabled feature neither charges nor abandons accumulated contributions.
    monkeypatch.setattr(settings,"enable_needs170",False)
    assert not (await read(client,ha))["enabled"]
    assert (await give(client,ha,ident,"bast",1)).status_code==409
    clock[0]+=n.DURATION
    monkeypatch.setattr(settings,"enable_needs170",True)
    late=await give(client,ha,ident,"bast",2)
    assert late.status_code==409
    partial=(await read(client,ha))["event"]
    assert partial["status"]=="partial" and "+5 сил" in partial["effect"]["text"]
    assert next(r for r in partial["needs"] if r["code"]=="bast")["owned"]==30
    # Calm period, including day changes. Reopen/restart reads preserve outcome.
    clock[0]+=n.CALM-1
    result=(await read(client,ha))["event"]
    assert result["id"]==ident and result["status"]=="partial"
    clock[0]+=1
    second=(await read(client,ha))
    assert second["event"]["code"]=="wolves" and second["event"]["id"]!=ident
    assert second["pendingRewards"][0]["eventId"]==ident
    response=await client.post(PATH+"/reward",headers=ha,json={"event_id":ident})
    assert response.status_code==200 and response.json()["state"]["pendingRewards"]==[]
    assert (await client.post(PATH+"/reward",headers=ha,json={"event_id":ident})).status_code==200
    clock[0]+=n.DURATION
    failed=(await read(client,ha))["event"]
    assert failed["status"]=="failed" and failed["npcLine"]!=second["event"]["npcLine"]
    assert not failed["reward"]["eligible"] and "передышки нет" in failed["effect"]["text"]
    async with ss() as db:
        row=await db.get(Character,a)
        assert row.hp==100 and row.stamina==100
        assert not row.narrative.get("sparks153") and len(row.biography_log)==2
        house=await db.get(Hut,hut)
        assert house.shared_storage=={} and house.world_flags["keep"]=="unchanged"


@pytest.mark.asyncio
async def test_real_native_nap_effect_once_and_no_spirit(settlement_client,clock,monkeypatch):
    client,ss=settlement_client
    hut,[(a,ha)]=await fixture(client,ss,1)
    event=(await read(client,ha))["event"]
    for row in event["needs"]:
        result=await give(client,ha,event["id"],row["code"],row["target"])
        assert result.status_code==200,result.text
    # Use real time for native rest, but seed the outcome validity relative to
    # actual runtime so this test is reproducible regardless of CI date.
    stamp=int(time.time())
    from app.domains.world import survival
    from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
    bed=list(LIVING_IZBA_NAVMESH.waypoints["wp_bed"])
    async with ss() as db:
        house=await db.get(Hut,hut)
        flags=n.saved(house);flags["event"]["effect_until"]=stamp+n.BENEFIT;n.store(house,flags)
        ch=await db.get(Character,a);ch.hp=70;ch.stamina=10
        ch.narrative={"resident":True,"position":bed,"room":"izba","rest":stamp,"revision":0}
        await db.commit()
    async def nap():
        snap=(await client.get("/v030/snapshot",headers=ha)).json()
        result=await client.post("/v030/command",headers=ha,json={"action":"bed_nap","revision":snap["revision"]})
        assert result.status_code==200,result.text
        return result.json()
    await nap()
    async with ss() as db:
        ch=await db.get(Character,a)
        assert ch.stamina==40 and ch.hp==80 and ch.narrative[n.NAP_KEY]==event["id"]
        ch.stamina=10;ch.hp=70
        raw=dict(ch.narrative);raw.pop("bed_cooldown_until",None);raw["rest"]=int(time.time());ch.narrative=raw
        await db.commit()
    await nap()
    async with ss() as db:
        ch=await db.get(Character,a)
        assert ch.stamina==30 and ch.hp==80
        ch.narrative={**ch.narrative,"sparks153":{"sparks":0}}
        await db.commit()
    assert not (await read(client,ha))["canContribute"]


@pytest.mark.asyncio
async def test_no_start_for_old_or_hidden_players(settlement_client,clock,monkeypatch):
    client,ss=settlement_client
    hut,[(a,ha)]=await fixture(client,ss,1)
    async with ss() as db:
        ch=await db.get(Character,a);ch.onboarding_step=1;await db.commit()
    assert (await read(client,ha))["event"] is None
    async with ss() as db:
        h=await db.get(Hut,hut)
        assert n.KEY not in h.world_flags
        ch=await db.get(Character,a);ch.onboarding_step=5;await db.commit()
    # Night is calm even when a real eligible player asks.
    clock[0]+=86400
    assert (await read(client,ha))["event"] is None


@pytest.mark.asyncio
async def test_scheduler_expires_without_players_and_restart_resume(settlement_client,clock,monkeypatch):
    client,ss=settlement_client
    hut,[(a,ha)]=await fixture(client,ss,1)
    first=(await read(client,ha))["event"]
    async def offline(_): return []
    monkeypatch.setattr(ws_manager,"get_online_char_ids",offline)
    from app.scheduler import msk_cycle
    monkeypatch.setattr(msk_cycle,"AsyncSessionLocal",ss)
    clock[0]+=n.DURATION
    # Native scheduled job settles a deadline even without HTTP or WebSockets.
    await msk_cycle.process_settlement_expiry()
    async with ss() as db:
        h=await db.get(Hut,hut)
        assert n.saved(h)["event"]["status"]=="failed"
        assert n.saved(h)["next_at"]==clock[0]+n.CALM
        count=await db.scalar(text("SELECT count(*) FROM shron_chronicle_entry158 WHERE hut_id=:h"),{"h":hut})
        assert count==2
    # Same job after restart / duplicate scheduler tick has nothing to repeat.
    await msk_cycle.process_settlement_expiry()
    assert (await read(client,ha))["event"]["id"]==first["id"]
    async with ss() as db:
        count=await db.scalar(text("SELECT count(*) FROM shron_chronicle_entry158 WHERE hut_id=:h"),{"h":hut})
        assert count==2


@pytest.mark.asyncio
async def test_pending_shared_adventure_cannot_spend_in_active_scene(settlement_client,clock,monkeypatch):
    client,ss=settlement_client
    hut,[(a,ha),(b,hb)]=await fixture(client,ss,2)
    first=(await read(client,ha))["event"]
    # The existing active-member table is used, not a second multiplayer flag.
    monkeypatch.setattr(settings,"enable_coop156",True)
    from app.domains.world import coop156
    monkeypatch.setattr(coop156,"stories",lambda:{"fixture":{}})
    pair=uuid.uuid4()
    async with ss() as db:
        await db.execute(text("""
            INSERT INTO public.shron_coop156(id,hut_id,a_id,b_id,story,region,status,created_at,expires_at)
            VALUES (:id,:h,:a,:b,'fixture','shelter','active',:now,:exp)"""),
            {"id":pair,"h":hut,"a":a,"b":b,"now":int(time.time()),"exp":int(time.time())+600})
        # The schema keeps one real member lock per actor.
        await db.execute(text("INSERT INTO public.shron_coop_actor156(char_id,session_id) VALUES (:a,:id),(:b,:id)"),
                          {"a":a,"b":b,"id":pair})
        await db.commit()
    assert not (await read(client,ha))["canContribute"]
    denied=await give(client,ha,first["id"],"dry_branch",1)
    assert denied.status_code==409
    assert (await read(client,hb))["event"]["myContribution"]==0

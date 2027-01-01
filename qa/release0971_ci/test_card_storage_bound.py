"""Production-mode signed storage release on disposable fenced PostgreSQL.
Run with qa/release659/storage_bound.py; never consume a production DB URL."""
import asyncio, os, uuid
from pathlib import Path
from copy import deepcopy
from urllib.parse import urlparse
import asyncpg
import pytest
from httpx import AsyncClient,ASGITransport
from sqlalchemy import select,text,func
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.core.game_data import game_data_manager
from app.domains.world import storage_room648 as room, storage612, life153, sparks153
from app.models.game import Character,Item,Hut,HutRoom,ItemCategory,ItemRarity
from app.main import app
from .test_package5_integration import _build_signed_init_data

P="/hut/personal-storage612"
ROOT=Path(__file__).resolve().parents[2]
def synthetic(name):
    raw=os.environ.get(name)
    if not raw:pytest.skip("Use isolated storage659 runner")
    u=urlparse(raw)
    assert u.hostname=="127.0.0.1" and u.path=="/shron_storage659_qa" and 55450<=u.port<=55469
    return raw

async def resident(c,name):
    auth=_build_signed_init_data(uuid.uuid4().int%2**52,name,settings.bot_token)
    response=await c.post("/auth/telegram",json={"init_data":auth,"campaign_protocol":228})
    assert response.status_code==200,response.text
    data=response.json();a=uuid.UUID(data["snapshot"]["me"]["id"])
    async with AsyncSessionLocal() as db:
        ch=await db.scalar(select(Character).where(Character.id==a).with_for_update())
        ch.onboarding_step=5;ch.hp=89;ch.room_location="cellar_1"
        from app.domains.world.navigation_030 import DEFAULT_CELLAR_1_NAVMESH
        ch.narrative={"resident":True,"room":"cellar_1","position":list(DEFAULT_CELLAR_1_NAVMESH.waypoints["wp_workbench"])}
        cellar=await room.room(db,ch,"cellar_1");cellar.is_unlocked=True
        await db.commit()
    return a,{"Authorization":"Bearer "+data["access_token"]},ch.hut_id

async def story(c,h):
    r=await c.get("/v030/snapshot",headers=h);assert r.status_code==200,r.text
    return r.json()
async def walk(c,h,action,goal=None,status=200):
    before=await story(c,h);body={"action":action,"revision":before["revision"]}
    if goal is not None:body["goal"]=list(goal)
    r=await c.post("/v030/command",headers=h,json=body);assert r.status_code==status,(action,r.text)
    out=r.json()
    if status==200 and out.get("route"):
        from math import dist
        secs=sum(dist(a,b) for a,b in zip(out["route"],out["route"][1:]))*.0035
        await asyncio.sleep(secs+.06)
    return out
async def action(c,h,op,item=None,key=None,status=200):
    data={"action":op,"request_id":str(key or uuid.uuid4())}
    if item is not None:data["item_id"]=str(item)
    r=await c.post(P+"/action",headers=h,json=data);assert r.status_code==status,(op,r.text)
    return r.json()

async def migrate(admin,digest):
    async with admin.transaction():
        await admin.execute("SET LOCAL lock_timeout='8s'")
        await admin.execute("SELECT set_config('shron.storage659_authorized','storage659-release',true)")
        await admin.execute("SELECT set_config('shron.storage659_marker_digest',$1,true)",digest)
        await admin.execute((ROOT/"ops/shron612_storage.sql").read_text())
async def fingerprints(admin):
    out={}
    for r in await admin.fetch("SELECT schemaname,tablename FROM pg_tables WHERE schemaname='public' AND tablename<>'alembic_version' OR schemaname='shron_campaign228' ORDER BY 1,2"):
        n,t=r["schemaname"],r["tablename"]
        if t.startswith("shron_storage612"):continue
        out[(n,t)]=tuple(await admin.fetchrow(f"SELECT count(*),encode(sha256(convert_to(coalesce(string_agg(to_jsonb(x)::text,E'\\n' ORDER BY to_jsonb(x)::text),''),'UTF8')),'hex') FROM {n}.{t} x"))
    return out

@pytest.mark.asyncio
async def test_card663_and_storage612_bound_migration_and_hidden_supply(monkeypatch):
    """One true fenced storage/card interaction, not broad previous storage retest."""
    import random
    from app.domains.world import survival
    from app.domains.combat import cards483,release560,gear663,cards389
    from app.core.game_data import game_data_manager
    admin_url=synthetic("SHRON659_SYNTHETIC_ADMIN")
    assert settings.app_env=="production" and not storage612.flags_on()
    admin=await asyncpg.connect(admin_url)
    try:
        await game_data_manager.reload(trigger="storage-card663-synthetic")
        async with AsyncClient(transport=ASGITransport(app=app),base_url="http://testserver",timeout=40) as c:
            before=await c.get("/ready");assert before.status_code==200 and before.json()["database_revision"]=="0005_fate201"
            assert not (await c.get("/health")).json()["card663"]
            a,ha,hid=await resident(c,"Синтетический карты и закрома")
            async with AsyncSessionLocal() as db:
                ch=await db.get(Character,a)
                ch.narrative={**ch.narrative,"version":"0.3.0","road_count":4,"narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived"]}}
                from app.core.game_data import game_data_manager
                r=game_data_manager.current.recipes_riddles.recipes['knotted_cudgel']
                weapon=Item(owner_char_id=a,hut_id=hid,template_code='knotted_cudgel',category=ItemCategory.WEAPON,quantity=1,equipped_slot='MAIN_HAND',quality_score=50,rarity=ItemRarity.COMMON,durability=r.base_durability,max_durability=r.base_durability,genetics={'stats':dict(r.base_stats)})
                stored=Item(owner_char_id=a,hut_id=hid,template_code='field_wrap',category=ItemCategory.CONSUMABLE,quantity=1,quality_score=50,rarity=ItemRarity.COMMON,durability=1,max_durability=1,genetics={'stats':{'heal':15}})
                carried=Item(owner_char_id=a,hut_id=hid,template_code='field_wrap',category=ItemCategory.CONSUMABLE,quantity=1,quality_score=50,rarity=ItemRarity.COMMON,durability=1,max_durability=1,genetics={'stats':{'heal':16}})
                db.add_all([weapon,stored,carried]);await db.flush();stored_id,carried_id=stored.id,carried.id;await db.commit()
            marker=(await fingerprints(admin))[("shron_campaign228","world")][1]
            await migrate(admin,marker)
            for flag in ("enable_storage_room648","enable_personal_storage612","enable_card560_ambient","enable_card663_release"):
                monkeypatch.setattr(settings,flag,True)
            ready=await c.get("/ready");assert ready.status_code==200 and ready.json()["database_revision"]=="0006_storage612",ready.text
            health=(await c.get("/health")).json();assert all(health[k] for k in ("storageRoom648","storage612","card663","village588","tikhovodie268","tales275","depth288","depth284"))
            await walk(c,ha,"storage648:enter");await walk(c,ha,"walk",room.POINTS[0]);await action(c,ha,"claim");await action(c,ha,"deposit",stored_id)
            original=await admin.fetchval("SELECT to_jsonb(x)::text FROM items x WHERE id=$1",stored_id)
            assert original and await admin.fetchval("SELECT count(*) FROM shron_storage612_item WHERE item_id=$1",stored_id)==1
            await walk(c,ha,"storage648:exit");await walk(c,ha,"up")
            async with AsyncSessionLocal() as db:
                ch=await db.get(Character,a);rows=await survival.inventory(db,ch)
                assert stored_id not in [i.id for i in rows] and carried_id in [i.id for i in rows]
                for seed in range(1,100):
                    s=cards483.start(ch,rows,seed,road=True,enemy='ordinary',enemy_hp=10,enemy_rules=release560.SPECS['REG_045_BLACKWOODS'][-1],magic=False)
                    if any(s['cards'][k]=='band' and cards389.legal(s,k) for k in s['hand']):break
            # Choose existing legal ambient event and encounter seed.
            original_choice=random.choice
            monkeypatch.setattr("app.domains.world.expedition.random.random",lambda:0)
            monkeypatch.setattr("app.domains.world.expedition.random.choice",lambda seq:next((x for x in seq if isinstance(x,dict) and x.get("id","").startswith(("EVT_045_BW_","EVT_045_R1A_BW_"))),original_choice(seq)))
            monkeypatch.setattr("app.domains.combat.road431.secrets.randbits",lambda n:seed)
            v=await walk(c,ha,"depart:road:0:0");v=await walk(c,ha,"path:0")
            b=v["edge"]["card431"];assert b["nativeAdapterVersion"]==gear663.VERSION
            async with AsyncSessionLocal() as db:
                ch=await db.get(Character,a);s=ch.narrative["edge"]["cardRoad431"]["battle"]
                refs={s["six439"]["refs"][k] for k,r in enumerate(s["six439"]["roles"]) if r=="supply"}
                assert refs=={str(carried_id)}
            card=next(x for x in b["hand"] if x["code"]=="band" and x["enabled"])
            v=await walk(c,ha,"card431:play:"+card["id"])
            assert await admin.fetchval("SELECT count(*) FROM items WHERE id=$1",carried_id)==0
            assert await admin.fetchval("SELECT to_jsonb(x)::text FROM items x WHERE id=$1",stored_id)==original
            assert await admin.fetchval("SELECT count(*) FROM shron_storage612_item WHERE item_id=$1",stored_id)==1
            await walk(c,ha,"card431:retreat");await walk(c,ha,"home")
            health_after=(await c.get("/health")).json();assert all(health_after[k] for k in ("storageRoom648","storage612","card663","village588","tikhovodie268","tales275","depth288","depth284"))
    finally:await admin.close()

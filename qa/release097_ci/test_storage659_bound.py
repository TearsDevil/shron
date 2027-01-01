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
async def test_bound_bridge_migration_release_native_storage(monkeypatch):
    admin_url=synthetic("SHRON659_SYNTHETIC_ADMIN");writer_url=synthetic("SHRON659_SYNTHETIC_WRITER")
    assert settings.app_env=="production" and not storage612.flags_on()
    admin=await asyncpg.connect(admin_url)
    try:
        await game_data_manager.reload(trigger="storage659-synthetic")
        async with AsyncClient(transport=ASGITransport(app=app),base_url="http://testserver",timeout=40) as c:
            ready=await c.get("/ready");assert ready.status_code==200,ready.text
            assert ready.json()["database_revision"]=="0005_fate201"
            old_health=(await c.get("/health")).json()
            assert not old_health["storage612"] and not old_health["storageRoom648"] and all(old_health[k] for k in ("village588","tales275","tikhovodie268","depth284","depth288"))
            a,ha,hid=await resident(c,"Старый испытатель");b,hb,hid2=await resident(c,"Сосед")
            assert hid==hid2
            async with AsyncSessionLocal() as db:
                gear=Item(owner_char_id=a,hut_id=hid,template_code="knotted_cudgel",category=ItemCategory.WEAPON,quantity=1,
                          quality_score=71,rarity=ItemRarity.FINE,durability=13,max_durability=44,
                          genetics={"custom_name":"Именная дубина","cudgel266":{"author":"Мастер","repairs":4}})
                mat=Item(owner_char_id=a,hut_id=hid,template_code="bast",category=ItemCategory.RESOURCE,quantity=8)
                db.add_all([gear,mat]);await db.flush();gid,mid=gear.id,mat.id;await db.commit()
            base_item=(await admin.fetchrow("SELECT to_jsonb(x)::text FROM items x WHERE id=$1",gid))[0]
            assert (await c.get(P,headers=ha)).status_code==404
            assert (await c.get(P+"/scene",headers=ha)).status_code==404
            await walk(c,ha,"storage648:enter",status=404)
            monkeypatch.setattr(settings,"enable_storage_room648",True)
            assert (await c.get("/ready")).status_code==503
            monkeypatch.setattr(settings,"enable_personal_storage612",True)
            assert (await c.get("/ready")).status_code==503
            monkeypatch.setattr(settings,"enable_storage_room648",False)
            monkeypatch.setattr(settings,"enable_personal_storage612",False)
            # Non-owner operator role (not superuser) and actual old progress.
            assert not await admin.fetchval("SELECT rolsuper FROM pg_roles WHERE rolname=current_user")
            before=await fingerprints(admin);assert len(before)==22
            marker=before[("shron_campaign228","world")][1]
            with pytest.raises(asyncpg.PostgresError):await migrate(admin,"incorrect_digest")
            assert await admin.fetchval("SELECT to_regclass('public.shron_storage612_chest')") is None
            # Actual long-lived bridge transaction holds campaign lock; DDL
            # waits. A new transaction in SAME session must see 0006.
            async with AsyncSessionLocal() as db:
                assert (await db.get(Item,gid)).id==gid
                assert await storage612.async_mode(db)==storage612.BRIDGE
                task=asyncio.create_task(migrate(admin,marker))
                await asyncio.sleep(.2)
                assert not task.done()
                await db.commit()
                await task
                assert await storage612.async_mode(db)==storage612.REVISION
                assert (await db.get(Item,gid)).quantity==1
            assert await fingerprints(admin)==before
            assert await admin.fetchval("SELECT count(*) FROM pg_tables WHERE schemaname='public'")==25
            assert await admin.fetchval("SELECT count(*) FROM pg_trigger WHERE tgname='campaign228_fence' AND tgenabled='A'")==25
            assert await admin.fetchval("SELECT count(*) FROM pg_policies WHERE schemaname='public' AND tablename LIKE 'shron_storage612_%'")==3
            assert not await admin.fetchval("""SELECT EXISTS(SELECT 1 FROM pg_roles r CROSS JOIN pg_class c
                      WHERE r.rolname IN ('anon','authenticated','service_role','authenticator','stray659')
                        AND c.oid IN ('public.shron_storage612_chest'::regclass,'public.shron_storage612_item'::regclass,'public.shron_storage612_receipt'::regclass)
                        AND has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))""")
            assert not await admin.fetchval("SELECT has_table_privilege('writer228','public.alembic_version','UPDATE')")
            assert not await admin.fetchval("SELECT has_table_privilege('writer228','public.shron_storage612_receipt','UPDATE,DELETE')")
            ready=await c.get("/ready");assert ready.status_code==200 and ready.json()["database_revision"]=="0006_storage612",ready.text
            assert (await c.get(P,headers=ha)).status_code==404
            assert (await c.get("/hut/snapshot",headers=ha)).status_code==200
            # Same signed old session after migration; C and existing booleans unchanged.
            off_health=(await c.get("/health")).json()
            assert all(old_health[k]==off_health[k] for k in old_health if isinstance(old_health[k],bool))
            monkeypatch.setattr(settings,"enable_storage_room648",True)
            monkeypatch.setattr(settings,"enable_personal_storage612",True)
            ready=await c.get("/ready");assert ready.status_code==200,ready.text
            active=(await c.get("/health")).json()
            assert active["storageRoom648"] and active["storage612"]
            assert all(active[k]==off_health[k] for k in off_health if isinstance(off_health[k],bool) and k not in {"storageRoom648","storage612"})
            await walk(c,ha,"storage648:enter")
            await walk(c,hb,"storage648:enter")
            await walk(c,ha,"walk",room.POINTS[0]);await walk(c,hb,"walk",room.POINTS[1])
            await action(c,ha,"claim");await action(c,hb,"claim")
            key=uuid.uuid4()
            # Abandon an accepted but uncommitted command: neither membership
            # nor receipt persists. Exact signed retry commits once.
            from app.api.personal_storage612 import Command
            from app.domains.hut import personal_storage612 as service
            async with AsyncSessionLocal() as db:
                actor=await db.get(Character,a)
                await service.command(db,actor.user_id,Command(action="deposit",item_id=gid,request_id=key))
            assert (await c.get(P+f"/receipt/{key}",headers=ha)).status_code==404
            assert await admin.fetchval("SELECT count(*) FROM shron_storage612_item WHERE item_id=$1",gid)==0
            first,second=await asyncio.gather(action(c,ha,"deposit",gid,key),action(c,ha,"deposit",gid,key))
            assert {first["receipt"]["replayed"],second["receipt"]["replayed"]}=={True,False}
            await action(c,hb,"withdraw",gid,status=404)
            await action(c,ha,"show",gid)
            public=(await c.get(P,headers=hb)).json();assert str(gid) not in str(public) and public["slots"][0]["display"][0]["name"]=="Именная дубина"
            own=(await c.get(P,headers=ha)).json()["own"]["items"][0]
            assert own["history"]["creator"]=="Мастер" and own["genetics"]=={}
            assert (await c.get(P+f"/receipt/{key}",headers=hb)).status_code==404
            assert (await c.get(P+f"/receipt/{key}",headers=ha)).status_code==200
            assert (await c.get("/v030/wisdom266",headers=ha)).status_code==200
            wisdom=(await c.get("/v030/wisdom266",headers=ha)).json()
            assert any(r["id"]=="storage648" for r in wisdom["rules"])
            ack=await c.post("/v030/wisdom266",headers=ha,json={"id":"storage648","disposition":"skipped"})
            assert ack.status_code==200 and any(r["id"]=="storage648" and r["status"]=="skipped" for r in ack.json()["history"])
            # Actual SQL writer cannot bypass the campaign fence without stamp.
            direct=await asyncpg.connect(writer_url)
            try:
                with pytest.raises(asyncpg.InsufficientPrivilegeError):await direct.execute("DELETE FROM public.shron_storage612_item WHERE item_id=$1",gid)
                with pytest.raises(asyncpg.InsufficientPrivilegeError):await direct.execute("CREATE TABLE public.cannot659(x int)")
                with pytest.raises(asyncpg.InsufficientPrivilegeError):await direct.execute("ALTER TABLE public.items DISABLE TRIGGER shron612_item_write_guard")
            finally:await direct.close()
            async with AsyncSessionLocal() as db:
                assert await db.get(Item,gid) is None # exact ORM read hidden
                # A raw native UPDATE would fail independently of the read filter.
                with pytest.raises(Exception):
                    await db.execute(text("UPDATE public.items SET durability=1 WHERE id=:i"),{"i":gid})
                await db.rollback()
            # Existing ordinary consumers cannot get a hidden UUID even via
            # the trusted native custody inventory. No private trade engine.
            from app.domains.world import custody201
            async with AsyncSessionLocal() as db:
                ch=await db.get(Character,a)
                assert gid not in [x.id for x in await custody201.owned_items_for_custody(db,ch)]
            assert str(gid) not in (await c.get("/hut/snapshot",headers=ha)).text
            assert str(gid) not in (await c.get("/crafting/book",headers=ha)).text
            for path,body in (("/crafting/equip",{"item_id":str(gid),"equip":True}),
                              ("/crafting/salvage",{"item_id":str(gid),"confirm_valuable":True})):
                assert (await c.post(path,headers=ha,json=body)).status_code in (404,409)
            # Other native actors are directed into the actual already-open
            # room to test concurrent capacity, not repeat the proved walk.
            others=[await resident(c,"Житель "+str(i)) for i in range(8)]
            assert all(r[2]==hid for r in others)
            async with AsyncSessionLocal() as db:
                for ident,_,_ in others:
                    ch=await db.get(Character,ident);ch.room_location=room.ROOM
                    ch.narrative={**ch.narrative,"room":room.ROOM,"position":list(room.BENCH)}
                await db.commit()
            claims=await asyncio.gather(*(action(c,h,"claim") for _,h,_ in others))
            assert {r["receipt"]["slot"] for r in claims}==set(range(3,11))
            outsider,ho,other_hut=await resident(c,"Другая изба")
            assert other_hut!=hid
            # Directed overfill fixture, not a change in native ten-person
            # allocation: an eleventh synthetic character cannot claim.
            async with AsyncSessionLocal() as db:
                ch=await db.get(Character,outsider);ch.hut_id=hid;ch.room_location=room.ROOM
                ch.narrative={**ch.narrative,"room":room.ROOM,"position":list(room.BENCH)}
                await db.commit()
            await action(c,ho,"claim",status=409)
            cap,hcap,_=others[0]
            async with AsyncSessionLocal() as db:
                rows=[Item(owner_char_id=cap,hut_id=hid,template_code="dry_branch",category=ItemCategory.RESOURCE,quantity=i+1) for i in range(31)]
                db.add_all(rows);await db.flush();ids=[r.id for r in rows];await db.commit()
            for uid in ids[:29]: await action(c,hcap,"deposit",uid)
            requests=[c.post(P+"/action",headers=hcap,json={"request_id":str(uuid.uuid4()),"action":"deposit","item_id":str(uid)}) for uid in ids[29:]]
            caprace=await asyncio.gather(*requests)
            assert sorted(r.status_code for r in caprace)==[200,409]
            assert (await c.get(P,headers=hcap)).json()["own"]["used"]==30
            for uid in ids[:5]: await action(c,hcap,"show",uid)
            await action(c,hcap,"show",ids[5],status=409)
            # Actual merchant payment inventory and common chest cannot
            # consume a stored code. Directed withdraw the one non-stored
            # resource by ordinary contribution, then attempt again.
            await walk(c,hcap,"storage648:chest")
            snapshot=(await c.get("/hut/snapshot",headers=hcap)).json()
            rev=snapshot["hut"]["world_flags"].get("community_rev",0)
            unshelved=next(uid for uid,r in zip(ids[29:],caprace) if r.status_code==409)
            async with AsyncSessionLocal() as db:
                loose=await db.get(Item,unshelved);loose.quantity=1;await db.commit()
            con=await c.post("/hut/community",headers=hcap,json={"revision":rev,"code":"dry_branch"})
            assert con.status_code==200,con.text
            rev=(await c.get("/hut/snapshot",headers=hcap)).json()["hut"]["world_flags"].get("community_rev",0)
            no_stock=await c.post("/hut/community",headers=hcap,json={"revision":rev,"code":"dry_branch"})
            assert no_stock.status_code==409,no_stock.text
            # Directed DAY merchant fixture with the actual native catalogue
            # offer. Only stored dry_branch remains; actual trade endpoint
            # must refuse payment and preserve merchant stock/UUID.
            from app.models.game import HutPhase
            from app.domains.hut import peddler168
            import app.api.hut as hut_api
            async with AsyncSessionLocal() as db:
                house=await db.get(Hut,hid);day=house.day_number
                house.phase=HutPhase.DAY
                offer=peddler168.stock_for_day(day)["rusty_nails"]
                house.peddler_stock={**(house.peddler_stock or {}),"rusty_nails":offer}
                await db.commit()
            with monkeypatch.context() as patch:
                patch.setattr(hut_api,"compute_msk_cycle",lambda:(HutPhase.DAY,day,0))
                trade=await c.post("/hut/peddler/trade",headers=hcap,json={"template_code":"rusty_nails","expected_day":day,"expected_stock":offer["stock"]})
                assert trade.status_code==400 and "сырья" in trade.text,trade.text
            async with AsyncSessionLocal() as db:
                assert (await db.get(Hut,hid)).peddler_stock["rusty_nails"]["stock"]==offer["stock"]
            await walk(c,hcap,"storage648:bench")
            # Full return bag rejects withdrawal; no quantity/UUID movement.
            async with AsyncSessionLocal() as db:
                db.add_all([Item(owner_char_id=cap,hut_id=hid,template_code="bast",category=ItemCategory.RESOURCE,quantity=1) for _ in range(25)])
                await db.commit()
            await action(c,hcap,"withdraw",ids[0],status=409)
            await action(c,hcap,"release",status=409)
            saved_exact=await admin.fetchval("SELECT to_jsonb(x)::text FROM items x WHERE id=$1",ids[0])
            # Directed one-spark state, then actual native death adapter.
            async with AsyncSessionLocal() as db:
                ch=await db.scalar(select(Character).where(Character.id==cap).with_for_update())
                raw=deepcopy(ch.narrative);raw[sparks153.KEY]={"sparks":1}
                outcome=await life153.defeat(db,ch,raw,{life153.MARK:True},key="storage659:synthetic:death",encounter="boss",
                          place="Полигон",cause="Смертельное поражение",roll_override=0,loot_roll_override=0)
                assert outcome["lost_spark"] and raw[sparks153.KEY]["sparks"]==0
                ch.narrative=raw;await db.commit()
            await action(c,hcap,"withdraw",ids[0],status=409)
            assert await admin.fetchval("SELECT to_jsonb(x)::text FROM items x WHERE id=$1",ids[0])==saved_exact
            assert await admin.fetchval("SELECT owner_char_id FROM shron_storage612_chest WHERE hut_id=$1 AND slot=3",hid)==cap or await admin.fetchval("SELECT count(*) FROM shron_storage612_chest WHERE owner_char_id=$1",cap)==1
            assert await admin.fetchval("SELECT count(*) FROM shron_storage612_item WHERE item_id=$1",ids[0])==1
            monkeypatch.setattr(settings,"enable_storage_room648",False)
            monkeypatch.setattr(settings,"enable_personal_storage612",False)
            assert (await c.get("/ready")).status_code==200
            await action(c,hcap,"withdraw",ids[0],status=409)
            assert await admin.fetchval("SELECT to_jsonb(x)::text FROM items x WHERE id=$1",ids[0])==saved_exact
            await action(c,ha,"show",gid,status=409)
            await action(c,ha,"hide",gid)
            await walk(c,ha,"storage648:exit")
            await walk(c,ha,"bench")
            await action(c,ha,"withdraw",gid)
            await action(c,ha,"release")
            assert (await admin.fetchrow("SELECT to_jsonb(x)::text FROM items x WHERE id=$1",gid))[0]==base_item
            assert await admin.fetchval("SELECT count(*) FROM shron_storage612_item WHERE item_id=$1",gid)==0
            assert (await c.get(P,headers=ha)).status_code==404
            assert (await c.get(P+f"/receipt/{key}",headers=ha)).status_code==200
    finally:
        await admin.close()
        await engine.dispose()

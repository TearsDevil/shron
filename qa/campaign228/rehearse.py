#!/usr/bin/env python3
"""Real disposable PG17 cutover rehearsal, never accepts DB URLs or bot credentials."""
from __future__ import annotations
import argparse, asyncio, base64, hashlib, hmac, json, os, secrets, socket, subprocess, sys, tempfile, time, uuid
from pathlib import Path
from urllib.parse import urlencode
import asyncpg
import httpx
import websockets

ROOT=Path(__file__).resolve().parents[2]
OPS=("shron155_remains.sql","shron156_coop.sql","shron157_battles.sql","shron158_chronicle.sql",
     "shron196_decision_memory.sql","shron211a_owner_reset.sql","shron211b_owner_reset_generations.sql")
OLD="shron_228_old_qa"
NEW="shron_mire063_ridge067"
OLD_COPY="shron_228_old_restore"
NEW_COPY="shron_228_new_restore"
OWNER=1299999228
UIDS=[uuid.uuid4() for _ in range(3)]
CHARS=[uuid.uuid4() for _ in range(2)]
HUT=uuid.uuid4()
WORLD=uuid.uuid4()
EPOCH=2
START=int(time.time())-2
DB_PW, OLD_PW, NEW_PW=(secrets.token_urlsafe(27) for _ in range(3))
SECRET=secrets.token_urlsafe(48)
BOT="0000000000:"+secrets.token_urlsafe(32)  # app.run_telegram explicitly skips this prefix
ACCOUNT_COLS=("id","tg_id","username","first_name","created_at")
REPORT={}
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--pg-bin",required=True,type=Path)
p.add_argument("--port",default=55456,type=int)
p.add_argument("--http-port",default=18456,type=int)
p.add_argument("--report",required=True,type=Path)
a=p.parse_args()
assert 55450<=a.port<=55469 and 18450<=a.http_port<=18479
assert not a.report.exists()
PG=a.pg_bin.resolve()
assert all((PG/x).is_file() for x in ("initdb","pg_ctl","pg_dump","pg_restore"))
for loc in (ROOT,ROOT/"backend",ROOT/"frontend"):
    assert not any(x.name!=".env.example" for x in loc.glob(".env*"))
for port in (a.port,a.http_port):
    with socket.socket() as test:test.bind(("127.0.0.1",port))
ENV={k:os.environ[k] for k in ("PATH","HOME","LANG","LC_ALL","TMPDIR") if k in os.environ}
ENV.update(PGPASSWORD=DB_PW, LD_LIBRARY_PATH=str(PG.parent/"lib"), PYTHONPATH=str(ROOT/"backend"),
           APP_ENV="development",SECRET_KEY=SECRET,FATE201_SECRET=secrets.token_urlsafe(48),BOT_TOKEN=BOT,
           WEBAPP_URL="",REDIS_URL="unix:///tmp/nonexistent-campaign228-qa.sock",
           GAME_DATA_DIR=str(ROOT/"game_data"),GAME_DATA_AUTO_WATCH="false",OWNER_RESET211A_TELEGRAM_ID=str(OWNER),
           ENABLE_OWNER_RESET211A="false",ENABLE_OWNER_RESET211B="false",FIVE_SPARKS153_ENABLED="true",
           ENABLE_FIRST_EVENING224="true",ENABLE_ORIGIN222="true",ENABLE_WORLD_PROGRESSION222="true",
           ENABLE_WEAR222="true",ENABLE_ELITE226="true",ENABLE_STOVE222="true",ENABLE_WOOD226="true",ENABLE_SIEGE226="true",ENABLE_WORLD_STORIES227="true",ENABLE_DECISION_MEMORY196="true",ENABLE_FATE201="true",ENABLE_FATE209="true",
           ENABLE_FATE212="true",ENABLE_FATE213="true",ENABLE_FATE215_DISCOVERY="true",
           ENABLE_COOP156="true",ENABLE_COOP157="true",ENABLE_CHRONICLE158="true",LEGACY155_ENABLED="true",
           ENABLE_MIRE063_LIVE="false",MIRE063_MODE="on",ENABLE_RIDGE067="true",
           ENABLE_FATE213_RELIC="false",ENABLE_FATE210_LAST_FERRY="false",ENABLE_ADVENTURE164="true",
           ENABLE_EQUIPMENT160="true",ENABLE_GEAR160="true",ENABLE_COMBAT_062_INVENTORY="true",
           ENABLE_RUNE193="true",ENABLE_FLOOR194="true",ENABLE_FLOOR194_CHARGE="true",
           ENABLE_LESHY179="true",ENABLE_LESHY179_ART_READY="true")

def uri(db,role="postgres"):
    pw={"postgres":DB_PW,"old228":OLD_PW,"writer228":NEW_PW}[role]
    return f"postgresql://{role}:{pw}@127.0.0.1:{a.port}/{db}"

def run(args,env=ENV,**kw):
    subprocess.run([str(x) for x in args],env=env,check=True,timeout=90,**kw)

async def create():
    c=await asyncpg.connect(uri("postgres"))
    try:
        version=await c.fetchval("SHOW server_version_num")
        assert version=="170012",version
        REPORT["postgres_version"]=version
        await c.execute("CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role BYPASSRLS; CREATE ROLE authenticator; CREATE ROLE unexpected_reader229; GRANT anon,authenticated,service_role TO authenticator")
        await c.execute(f"CREATE ROLE old228 LOGIN PASSWORD '{OLD_PW}'; CREATE ROLE writer228 LOGIN PASSWORD '{NEW_PW}'")
        for db in (OLD,NEW,OLD_COPY,NEW_COPY):
            await c.execute(f"CREATE DATABASE {db}")
            await c.execute(f"REVOKE CONNECT ON DATABASE {db} FROM PUBLIC")
        await c.execute(f"GRANT CONNECT ON DATABASE {OLD} TO old228")
    finally:await c.close()

async def install(db):
    c=await asyncpg.connect(uri(db))
    try:
        for name in OPS:
            await c.execute((ROOT/"ops"/name).read_text())
    finally:await c.close()

def migrate(db,head):
    env={**ENV,"DATABASE_URL":uri(db)}
    run([sys.executable,"-m","alembic","upgrade","0004_bestiary084"],env,cwd=ROOT/"backend",stdout=subprocess.DEVNULL)
    asyncio.run(install(db))
    if head:
        run([sys.executable,"-m","alembic","upgrade","0005_fate201"],env,cwd=ROOT/"backend",stdout=subprocess.DEVNULL)

async def digest(c,marker=False):
    data={}
    for rel in await c.fetch("SELECT schemaname,tablename FROM pg_tables WHERE schemaname='public' OR schemaname LIKE 'shron_recovery_qa229_%' OR schemaname LIKE 'snapshot_qa229_%' OR ($1 AND schemaname='shron_campaign228') ORDER BY 1,2",marker):
        key=rel["schemaname"]+"."+rel["tablename"]
        rows=await c.fetch(f"SELECT to_jsonb(t)::text AS j FROM {key} t ORDER BY 1")
        data[key]={"rows":len(rows),"sha256":hashlib.sha256("\n".join(x["j"] for x in rows).encode()).hexdigest()}
    sequences={}
    for rel in await c.fetch("SELECT n.nspname,c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind='S' AND (n.nspname='public' OR n.nspname LIKE 'shron_recovery_qa229_%' OR n.nspname LIKE 'snapshot_qa229_%') ORDER BY 1,2"):
        key=rel["nspname"]+"."+rel["relname"];sequences[key]=dict(await c.fetchrow(f"SELECT last_value,is_called FROM {key}"))
    acl=[tuple(x) for x in await c.fetch("""SELECT n.nspname,c.relname,c.relrowsecurity,c.relforcerowsecurity,(SELECT string_agg(coalesce(grantee::regrole::text,'PUBLIC')||':'||grantor::regrole::text||':'||privilege_type||':'||is_grantable::text,',' ORDER BY grantee::regrole::text,grantor::regrole::text,privilege_type) FROM aclexplode(coalesce(c.relacl,acldefault(CASE WHEN c.relkind='S' THEN 's'::"char" ELSE 'r'::"char" END,c.relowner)))),r.rolname
     FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace JOIN pg_roles r ON r.oid=c.relowner
     WHERE (n.nspname='public' OR n.nspname LIKE 'shron_recovery_qa229_%' OR n.nspname LIKE 'snapshot_qa229_%' OR ($1 AND n.nspname='shron_campaign228')) AND c.relkind IN ('r','S','p') ORDER BY 1,2""",marker)]
    policies=[tuple(x) for x in await c.fetch("""SELECT schemaname,tablename,policyname,permissive,roles::text,cmd,qual,with_check FROM pg_policies
    WHERE schemaname='public' OR schemaname LIKE 'shron_recovery_qa229_%' OR schemaname LIKE 'snapshot_qa229_%' OR ($1 AND schemaname='shron_campaign228') ORDER BY 1,2,3""",marker)]
    triggers=[tuple(x) for x in await c.fetch("""SELECT n.nspname,c.relname,t.tgname,t.tgenabled,pg_get_triggerdef(t.oid)
      FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace
      WHERE NOT t.tgisinternal AND (n.nspname='public' OR n.nspname LIKE 'shron_recovery_qa229_%' OR n.nspname LIKE 'snapshot_qa229_%' OR ($1 AND n.nspname='shron_campaign228')) ORDER BY 1,2,3""",marker)]
    schema_acl=[tuple(x) for x in await c.fetch("""SELECT n.nspname,r.rolname,
      (SELECT string_agg(coalesce(grantee::regrole::text,'PUBLIC')||':'||grantor::regrole::text||':'||privilege_type||':'||is_grantable::text,',' ORDER BY grantee::regrole::text,grantor::regrole::text,privilege_type)
       FROM aclexplode(coalesce(n.nspacl,acldefault('n',n.nspowner))))
     FROM pg_namespace n JOIN pg_roles r ON r.oid=n.nspowner
     WHERE n.nspname='public' OR n.nspname LIKE 'shron_recovery_qa229_%' OR n.nspname LIKE 'snapshot_qa229_%' OR ($1 AND n.nspname='shron_campaign228') ORDER BY 1""",marker)]
    return {"tables":data,"sequences":sequences,"acl":acl,"schema_acl":schema_acl,"rls_policies":policies,"triggers":triggers}

async def seed_historical_archives(c):
    # Synthetic representative historical corpus matching only observed counts,
    # never copied from real backups or made up real data. Every table is
    # nonempty so accidental public-only backup can no longer pass.
    recovery=(6,18,6)
    snapshots=(6,6,7,9,3,10,10,6,6,6,6,9,6,9,17,18,19)
    async with c.transaction():
        for prefix,counts in (("shron_recovery_qa229",recovery),("snapshot_qa229",snapshots)):
            for i,count in enumerate(counts):
                namespace=f"{prefix}_{i:02d}"
                await c.execute(f"CREATE SCHEMA {namespace}; REVOKE ALL ON SCHEMA {namespace} FROM PUBLIC")
                for j in range(count):
                    rel=f"{namespace}.fixture_{j:02d}"
                    await c.execute(f"CREATE TABLE {rel} (id uuid PRIMARY KEY, payload jsonb NOT NULL); ALTER TABLE {rel} ENABLE ROW LEVEL SECURITY; REVOKE ALL ON {rel} FROM PUBLIC")
                    await c.execute(f"INSERT INTO {rel}(id,payload) VALUES($1,$2)",uuid.uuid4(),json.dumps({"synthetic":True,"archive":i,"table":j}))
    assert sum(recovery)+sum(snapshots)==183

async def seed_old(c):
    # Synthetic representative fixture, NOT actual gameplay grants.
    for i,uid in enumerate(UIDS):
        await c.execute("INSERT INTO users(id,tg_id,username,first_name) VALUES($1,$2,$3,$4)",uid,OWNER+i,"qa"+str(i),"Испытатель "+str(i))
    await c.execute("""INSERT INTO huts(id,name,phase,day_number,season_chapter,door_hp,door_max_hp,tunnel_level,shared_storage,peddler_stock,world_flags)
      VALUES($1,'Старая изба','NIGHT',9,8,147,250,4,'{"dry_branch":63,"wood_chips":42}','{"saved":1}','{"raid_ready":{"fixture":true},"stove044":{"until":9999999999}}')""",HUT)
    await c.execute("INSERT INTO hut_rooms(id,hut_id,room_code,is_unlocked,unlock_progress,stations) VALUES($1,$2,'sanctum_5',true,'{\"paid\":true}','{}')",uuid.uuid4(),HUT)
    for i,cid in enumerate(CHARS):
        await c.execute("""INSERT INTO characters(id,user_id,hut_id,name,avatar_variant,gender,appearance,customization_completed,
          room_location,pos_x,pos_y,hp,max_hp,stamina,max_stamina,has_chill,status,night_duty,skills,traits,unlocked_recipes,narrative,onboarding_step,
          expedition_ends_at,biography_log,bestiary084)
          VALUES($1,$2,$3,'Прежний герой',0,'FEMALE','{"customized":true}',true,'sanctum_5',0.4,0.6,25,100,35,110,true,
          'EXPEDITION','WATCH_GUARD','{"crafting":{"level":5}}','{"fixture":true}','["knotted_cudgel"]','{"resident":true,"floor194Paid":true,"edge":{"area":"forest"},"life153":{"sparks":1}}',5,
          clock_timestamp()+interval '1 hour','["old history"]','{"seen":["fixture"]}')""",cid,UIDS[i],HUT)
    for owner in (CHARS[0],None):
        await c.execute("""INSERT INTO items(id,owner_char_id,hut_id,template_code,category,quantity,durability,max_durability,quality_score,rarity,genetics)
          VALUES($1,$2,$3,'dry_branch','RESOURCE',7,1,1,50,'COMMON','{}')""",uuid.uuid4(),owner,HUT)
    now=int(time.time())
    c1,c2=CHARS
    co,ba=uuid.uuid4(),uuid.uuid4()
    await c.execute("""INSERT INTO shron_coop156(id,hut_id,a_id,b_id,story,region,status,stage,state,created_at,expires_at)
      VALUES($1,$2,$3,$4,'fixture','forest','active',2,'{"choice":"pending"}',$5,$6)""",co,HUT,c1,c2,now,now+3600)
    await c.executemany("INSERT INTO shron_coop_actor156(char_id,session_id) VALUES($1,$2)",[(c1,co),(c2,co)])
    await c.execute("""INSERT INTO shron_coop_battle157(id,hut_id,a_id,b_id,foe,status,round_no,state,created_at,expires_at)
      VALUES($1,$2,$3,$4,'fixture','active',2,'{"move":"pending"}',$5,$6)""",ba,HUT,c1,c2,now,now+3600)
    await c.executemany("INSERT INTO shron_coop_battle_actor157(char_id,session_id) VALUES($1,$2)",[(c1,ba),(c2,ba)])
    await c.execute("INSERT INTO shron_chronicle_state158(hut_id,head,tallies) VALUES($1,1,'{}')",HUT)
    await c.execute("""INSERT INTO shron_chronicle_entry158(hut_id,id,kind,source_key,inscription,actors)
      VALUES($1,1,'rescue','qa-old','Старый след','["fixture"]')""",HUT)
    await c.execute("""INSERT INTO shron_memory196(user_id,scope,location_id,location_label,story_id,story_label,stage_id,stage_label,decision_id,decision_label,variant,result,effects)
      VALUES($1,'fixture','forest','Лес','qa','Память','s','Сцена','d','Выбор','r','Старый итог','[]')""",UIDS[0])
    await c.execute("INSERT INTO shron_memory_operation196(user_id,operation) VALUES($1,'old-claim')",UIDS[0])
    await c.execute("""INSERT INTO shron_remains155(owner_id,death_key,loc,happened,expires,alias,gender,cause,epitaph,loot)
      VALUES($1,'old-loss','forest',$2,$3,'Старый путник','female','fixture','Память','[]')""",UIDS[0],now,now+259200)
    a_id,b_id=uuid.uuid4(),uuid.uuid4()
    await c.execute("""INSERT INTO shron_owner_reset211a(id,user_id,character_id,before_state,after_state)
      VALUES($1,$2,$3,'{"generation":"original"}','{"generation":"first"}')""",a_id,UIDS[0],c1)
    await c.execute("""INSERT INTO shron_owner_reset211b(id,user_id,character_id,ordinal,prior_generation,before_state,after_state)
      VALUES($1,$2,$3,2,$4,'{"generation":"first"}','{"generation":"second"}')""",b_id,UIDS[0],c1,a_id)
    await c.execute("GRANT USAGE ON SCHEMA public TO old228; GRANT SELECT,UPDATE ON public.characters TO old228")

async def transfer(c,accounts):
    async with c.transaction():
        await c.execute("SELECT pg_advisory_xact_lock(228202612)")
        marker=await c.fetchval("SELECT to_regclass('shron_campaign228.world') IS NOT NULL")
        if marker:
            row=await c.fetchrow("SELECT campaign_id,epoch,starts_at,state FROM shron_campaign228.world WHERE singleton")
            assert tuple(row)[:3]==(WORLD,EPOCH,START) and row["state"] in ("prepared","active")
            # Verify account continuity only, never overwrite legitimately changed names.
            for old in accounts:
                current=await c.fetchrow("SELECT id,tg_id FROM users WHERE id=$1 OR tg_id=$2",old[0],old[1])
                assert tuple(current)==tuple(old[:2])
            return False
        assert not await c.fetchval("SELECT EXISTS(SELECT 1 FROM characters) OR EXISTS(SELECT 1 FROM huts) OR EXISTS(SELECT 1 FROM items)")
        for old in accounts:
            await c.execute("INSERT INTO users(id,tg_id,username,first_name,created_at) VALUES($1,$2,$3,$4,$5) ON CONFLICT(id) DO NOTHING",*tuple(old))
            current=await c.fetchrow("SELECT id,tg_id,username,first_name,created_at FROM users WHERE id=$1",old[0])
            assert tuple(current)==tuple(old)
        return True

async def prepare(c):
    async with c.transaction():
        for key,value in {"expected_database":NEW,"writer":"writer228","id":str(WORLD),"epoch":str(EPOCH),"started_at":str(START)}.items():
            await c.execute("SELECT set_config($1,$2,true)","shron.prepare228_"+key,value)
        await c.execute((ROOT/"ops/shron228_world_fence.sql").read_text())

async def activate(c):
    async with c.transaction():
        await c.execute("SELECT pg_advisory_xact_lock(228202612)")
        row=await c.fetchrow("SELECT campaign_id,epoch,starts_at,state FROM shron_campaign228.world WHERE singleton")
        assert tuple(row)[:3]==(WORLD,EPOCH,START)
        if row["state"]=="active":return False
        assert row["state"]=="prepared"
        assert await c.execute("UPDATE shron_campaign228.world SET state='active',activated_at=clock_timestamp() WHERE singleton AND state='prepared'")=="UPDATE 1"
        return True

def dump_restore(db,target,folder):
    archive=folder/f"{db}.dump"
    run([PG/"pg_dump","-h","127.0.0.1","-p",a.port,"-U","postgres","-Fc","-f",archive,db],stdout=subprocess.DEVNULL)
    archive.chmod(0o600)
    run([PG/"pg_restore","-h","127.0.0.1","-p",a.port,"-U","postgres","-d",target,"--single-transaction","--exit-on-error",archive],stdout=subprocess.DEVNULL)
    return hashlib.sha256(archive.read_bytes()).hexdigest()

def sign_init(tg,stamp):
    pairs={"auth_date":str(stamp),"user":json.dumps({"id":tg,"first_name":"Испытатель"},separators=(",",":"))}
    raw="\n".join(f"{k}={v}" for k,v in sorted(pairs.items()))
    key=hmac.new(b"WebAppData",BOT.encode(),hashlib.sha256).digest()
    pairs["hash"]=hmac.new(key,raw.encode(),hashlib.sha256).hexdigest()
    return urlencode(pairs)

def old_bearer(uid,tg):
    data={"sub":str(uid),"tg":tg,"exp":int(time.time())+3600,"auth":"telegram"}
    raw=json.dumps(data,separators=(",",":"),sort_keys=True).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")+"."+base64.urlsafe_b64encode(hmac.new(SECRET.encode(),raw,hashlib.sha256).digest()).decode().rstrip("=")

def runtime_env(db=NEW,**extra):
    return {**ENV,"DATABASE_URL":uri(db,"writer228"),"CAMPAIGN228_ID":str(WORLD),
            "CAMPAIGN228_EPOCH":str(EPOCH),"CAMPAIGN228_STARTED_AT":str(START),**extra}

async def start_server(folder,env):
    log=(folder/"runtime.log").open("ab")
    process=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port",str(a.http_port)],
                             env=env,cwd=ROOT/"backend",stdout=log,stderr=log)
    log.close()
    try:
        async with httpx.AsyncClient(trust_env=False,base_url=f"http://127.0.0.1:{a.http_port}",timeout=10) as client:
            for _ in range(150):
                if process.poll() is not None:break
                try:
                    r=await client.get("/ready")
                    if r.status_code==200:return process
                except httpx.TransportError:pass
                await asyncio.sleep(.2)
        raise AssertionError("runtime not ready; sanitized log:\n"+(folder/"runtime.log").read_text()[-5000:])
    except BaseException:
        process.terminate();process.wait(timeout=10)
        raise

def stop_server(process):
    if process and process.poll() is None:
        process.terminate()
        try:process.wait(timeout=15)
        except subprocess.TimeoutExpired:process.kill();process.wait(timeout=10);raise

def scheduler_probe(expected, **extra):
    source=f"""
import asyncio
from fastapi import HTTPException
from app.scheduler.msk_cycle import process_midnight_phase_switch,process_settlement_expiry,process_siege_wave
from app.core.game_data import game_data_manager
from app.core.database import engine
async def go():
 await game_data_manager.reload(trigger='qa228-synthetic-scheduler')
 for task in (lambda:process_midnight_phase_switch(notify=False),process_settlement_expiry,lambda:process_siege_wave(3,notify=False)):
  try:await task()
  except HTTPException as e:
   assert {expected!r}=='blocked' and e.status_code==503
  else:
   assert {expected!r}=='active'
 await engine.dispose()
asyncio.run(go())
"""
    run([sys.executable,"-c",source],runtime_env(**extra),cwd=ROOT/"backend",stdout=subprocess.DEVNULL)

async def deny_sql(uri_,query):
    c=await asyncpg.connect(uri_)
    try:
        try:await c.execute(query)
        except asyncpg.InsufficientPrivilegeError:return
        raise AssertionError("unbound SQL was not denied")
    finally:await c.close()

async def native(folder):
    old=await asyncpg.connect(uri(OLD))
    new=await asyncpg.connect(uri(NEW))
    control=await asyncpg.connect(uri("postgres"))
    old_writer=None; process=None
    try:
        await seed_old(old)
        await seed_historical_archives(old)
        old_writer=await asyncpg.connect(uri(OLD,"old228"))
        assert await old_writer.fetchval("SELECT hp FROM characters LIMIT 1")==25
        # Freeze the old source: revoke login access and terminate connections.
        # In a real deployment prior writers must be drained before this step.
        await control.execute(f"REVOKE CONNECT ON DATABASE {OLD} FROM old228")
        assert await control.fetchval("SELECT pg_terminate_backend($1)",old_writer.get_server_pid())
        await asyncio.sleep(.1)
        try:await old_writer.execute("UPDATE characters SET hp=100")
        except (asyncpg.InterfaceError,asyncpg.PostgresError):pass
        else:raise AssertionError("old in-flight writer was not fenced")
        try:stale=await asyncpg.connect(uri(OLD,"old228"))
        except asyncpg.InsufficientPrivilegeError:pass
        else:await stale.close();raise AssertionError("old role reconnected to archive")
        old_before=await digest(old)
        assert sum(k.startswith("public.") for k in old_before["tables"])==18
        assert len(old_before["tables"])==201 and len(old_before["sequences"])==2 and all(r["rows"] for r in old_before["tables"].values())
        assert len(old_before["schema_acl"])==21
        old_sha=dump_restore(OLD,OLD_COPY,folder)
        old_restore=await asyncpg.connect(uri(OLD_COPY))
        try:
            restored_data=await digest(old_restore)
            differences={k:(old_before[k],restored_data[k]) for k in old_before if old_before[k]!=restored_data[k]}
            assert not differences,differences
        finally:await old_restore.close()
        # The entire old account set (including one offline without character) is retained.
        accounts=await old.fetch("SELECT id,tg_id,username,first_name,created_at FROM users ORDER BY id")
        assert await transfer(new,accounts)
        assert await transfer(new,accounts)
        assert await new.fetchval("SELECT count(*) FROM users")==3
        # Emulate historical/hosted Supabase automatic REST grants; do not
        # assume project defaults secure migrated base tables. No payload reads.
        await new.execute("GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA public TO anon,authenticated,service_role,authenticator,PUBLIC; GRANT USAGE,SELECT,UPDATE ON ALL SEQUENCES IN SCHEMA public TO anon,authenticated,service_role,authenticator,PUBLIC")
        await new.execute("ALTER DEFAULT PRIVILEGES GRANT ALL ON TABLES TO anon,authenticated,service_role,authenticator; ALTER DEFAULT PRIVILEGES GRANT EXECUTE ON FUNCTIONS TO anon,authenticated,service_role,authenticator")
        await new.execute("CREATE SCHEMA snapshot_qa229_forbidden")
        try:
            await prepare(new)
        except asyncpg.RaiseError as exc:
            assert "historical archive schema" in str(exc)
        else:
            raise AssertionError("target imported an old archive")
        await new.execute("DROP SCHEMA snapshot_qa229_forbidden")  # empty synthetic fixture only
        await prepare(new)
        assert not await new.fetchval("""SELECT EXISTS(
            SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace CROSS JOIN pg_roles r
            WHERE n.nspname IN ('public','shron_campaign228') AND c.relkind IN ('r','p','S')
              AND r.rolname IN ('anon','authenticated','service_role','authenticator') AND
              CASE WHEN c.relkind='S' THEN has_sequence_privilege(r.oid,c.oid,'USAGE,SELECT,UPDATE')
                   ELSE has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') END)""")
        assert await new.fetchval("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='r' AND c.relrowsecurity")==22

        assert not await transfer(new,accounts)
        # Readiness and every DB write must fail while marker prepared.
        await deny_sql(uri(NEW,"writer228"),f"SET shron.campaign228='{WORLD}:{EPOCH}'; UPDATE users SET first_name='denied'")
        assert await activate(new) and not await activate(new)
        assert not await transfer(new,accounts)
        try:forbidden=await asyncpg.connect(uri(OLD,"writer228"))
        except asyncpg.InsufficientPrivilegeError:pass
        else:await forbidden.close();raise AssertionError("new role can read archive")
        # Old binary/worker connects to new DB but lacks per-transaction stamp.
        await deny_sql(uri(NEW,"writer228"),"UPDATE users SET first_name='old binary'")
        await deny_sql(uri(NEW,"writer228"),"UPDATE shron_campaign228.world SET state='archived'")
        await deny_sql(uri(NEW,"writer228"),"ALTER TABLE public.users DISABLE TRIGGER campaign228_fence")
        await deny_sql(uri(NEW,"writer228"),"SET shron.campaign228='wrong'; DELETE FROM users")
        scheduler_probe("active")
        scheduler_probe("blocked",CAMPAIGN228_EPOCH=str(EPOCH-1))
        process=await start_server(folder,runtime_env())
        async with httpx.AsyncClient(trust_env=False,base_url=f"http://127.0.0.1:{a.http_port}",timeout=20) as client:
            health=(await client.get("/health")).json()
            required=("campaign228","firstEvening224","origin222","worldProgression222","wear222","stove222","wood226","siege226","elite226","worldStories227")
            assert all(health.get(k) is True for k in required),{k:health.get(k) for k in required}
            REPORT["effective_release_flags"]={k:health[k] for k in required}
            async def auth(tg):
                r=await client.post("/auth/telegram",json={"init_data":sign_init(tg,int(time.time())),"campaign_protocol":228})
                assert r.status_code==200,(r.status_code,r.text[:200])
                return r.json()
            def header(value):return {"Authorization":"Bearer "+value["access_token"]}
            async def state(ad):
                r=await client.get("/v030/snapshot",headers=header(ad))
                assert r.status_code==200;return r.json()
            async def step(ad,st,action,**kw):
                r=await client.post("/v030/command",headers=header(ad),json={"revision":st["revision"],"action":action,**kw})
                assert r.status_code==200,(action,r.status_code,r.text[:200]);return r.json()
            assert (await client.post("/auth/telegram",json={"init_data":sign_init(OWNER,int(time.time()))})).status_code==426
            assert (await client.post("/auth/telegram",json={"init_data":sign_init(OWNER,START-1),"campaign_protocol":228})).status_code==401
            await new.execute("GRANT SELECT ON public.users TO anon")
            try:
                assert (await client.get("/ready")).status_code==503
            finally:
                await new.execute("REVOKE SELECT ON public.users FROM anon")
            assert (await client.get("/ready")).status_code==200
            await new.execute("GRANT SELECT ON public.users TO unexpected_reader229")
            try:
                assert (await client.get("/ready")).status_code==503
            finally:
                await new.execute("REVOKE SELECT ON public.users FROM unexpected_reader229")
            assert (await client.get("/ready")).status_code==200
            legacy=old_bearer(UIDS[0],OWNER)
            assert (await client.get("/hut/snapshot",headers={"Authorization":"Bearer "+legacy})).status_code==401
            assert (await client.post("/night/duty",headers={"Authorization":"Bearer "+legacy},json={"duty":"WATCH_GUARD"})).status_code==401
            pending=asyncio.gather(*[auth(OWNER) for _ in range(12)])
            writer_peak=0
            while not pending.done():
                observed=await new.fetchval(
                    "SELECT count(*) FROM pg_stat_activity WHERE usename='writer228' AND datname=current_database() AND backend_type='client backend'")
                writer_peak=max(writer_peak,observed)
                await asyncio.sleep(.01)
            many=await pending
            assert 1 <= writer_peak <= 10, ("writer pool exceeded bound",writer_peak)
            assert len({x["snapshot"]["me"]["id"] for x in many})==1
            assert len({x["generation228"] for x in many})==1
            me=many[0];peer=await auth(OWNER+1);late=await auth(OWNER+2);newcomer=await auth(OWNER+3)
            assert all(x["campaign228"]==str(WORLD) and x["campaignEpoch228"]==EPOCH for x in [me,peer,late,newcomer])
            new_char=uuid.UUID(me["snapshot"]["me"]["id"]);new_hut=uuid.UUID(me["snapshot"]["hut"]["id"])
            assert new_char not in CHARS and new_hut!=HUT
            for x in (me,peer,late,newcomer):
                assert x["snapshot"]["me"]["onboarding_step"]==0 and x["snapshot"]["me"]["inventory"]==[]
            assert await new.fetchval("SELECT count(*) FROM users")==4
            assert await new.fetchval("SELECT count(*) FROM characters")==4
            assert await new.fetchval("SELECT count(*) FROM huts")==1
            assert await new.fetchval("SELECT count(*) FROM huts WHERE season_chapter=1 AND shared_storage->>'dry_branch' IS NULL OR season_chapter=1 AND shared_storage->>'dry_branch'='0'")==1
            assert await new.fetchval("SELECT count(*) FROM items")==0
            assert await new.fetchval("SELECT count(*) FROM shron_owner_reset211a")==0
            assert await new.fetchval("SELECT count(*) FROM shron_owner_reset211b")==0
            assert (await client.get("/owner-reset/status",headers=header(me))).status_code==404
            assert (await client.post("/owner-reset/prepare",headers=header(me))).status_code==404
            st=await state(me);assert st["firstEvening224"] and not st["intro224Seen"]
            intro=await step(me,st,"intro224_seen")
            assert intro["intro224Seen"]
            assert (await step(many[1],st,"intro224_seen"))["revision"]==intro["revision"]
            st=await step(me,intro,"preset_f_herbalist_0",name="Испытательница",origin="herbalist")
            assert (await auth(OWNER))["snapshot"]["me"]["id"]==str(new_char)
            # Role-specific native tutorial to real craft, because RLS grants
            # and statement trigger guards must work under ordinary game writes.
            for action in ("approach_stove142","where_am_i","go_stove","confirm_stove","stove_inspected",
                           "tinder_collected","firewood_collected","stove_lit","search_key","depart",
                           "boundary_stone","clear_moss_around_base","fallen_birch","pry_bark_with_tool_or_hand","home",
                           "cellar_key_found","hatch_unlocked","descended_to_cellar_1","workbench_inspected"):
                st=await step(me,st,action)
            assert st["craft224"]["ready"]
            before_craft=st
            craft1,craft2=await asyncio.gather(step(me,st,"first_weapon_crafted"),step(many[1],st,"first_weapon_crafted"))
            st=await state(me);assert st["revision"]==before_craft["revision"]+1
            crafted=uuid.UUID(st["craft224"]["craftedItem"]["id"])
            assert await new.fetchval("SELECT count(*) FROM items WHERE owner_char_id=$1 AND template_code='knotted_cudgel'",new_char)==1
            st=await step(me,st,"first_weapon_equipped")
            assert await new.fetchval("SELECT equipped_slot FROM items WHERE id=$1",crafted)=="MAIN_HAND"
            # Check new-world DB guard protects unknown legacy/co-op references.
            assert await new.fetchval("SELECT count(*) FROM shron_coop156")==0
            assert await new.fetchval("SELECT count(*) FROM shron_coop_battle157")==0
            assert not await new.fetchval("SELECT EXISTS(SELECT 1 FROM shron_memory196 WHERE story_id='qa')")
            # WebSocket old bearer rejected both old and current hut UUID; native new socket PING/PONG.
            for ident in (HUT,new_hut):
                try:
                    async with websockets.connect(f"ws://127.0.0.1:{a.http_port}/ws/hut/{ident}",subprotocols=["shron",legacy],open_timeout=3,proxy=None):
                        raise AssertionError("stale websocket opened")
                except websockets.exceptions.InvalidStatus:pass
            async with websockets.connect(f"ws://127.0.0.1:{a.http_port}/ws/hut/{new_hut}",subprotocols=["shron",me["access_token"]],proxy=None) as ws:
                await ws.send(json.dumps({"type":"PING"}))
                for _ in range(20):
                    result=json.loads(await asyncio.wait_for(ws.recv(),5))
                    if result["type"]=="PONG":break
                else:raise AssertionError("no PONG")
            # Successful native new progress despite duplicate activation/identity preparation.
            assert not await activate(new)
            assert not await transfer(new,accounts)
            again=await auth(OWNER)
            assert again["snapshot"]["me"]["id"]==str(new_char)
            persisted=await state(again)
            assert persisted["revision"]==st["revision"] and persisted["intro224Seen"]
            REPORT["native"]={"concurrent_auth":12,"observed_writer_connection_peak":writer_peak,"default_bound_pool_cap":10,"accounts":4,"characters":4,"fresh_huts":1,"old_client_426":True,
                              "precutover_telegram_401":True,"legacy_token_shared_key_401":True,"legacy_ws_rejected":2,
                              "native_ws_pong":True,"old_reset_routes_404":True,"intro_and_creation_native":True,"native_craft_and_equip_duplicate_once":True,
                              "duplicate_command_same_revision":True,"repeat_prepare_activate_no_reset":True}
        stop_server(process);process=None
        assert await digest(old)==old_before
        # Resume on exactly the same new state, with no reset or snapshot overlay.
        before_restart=await digest(new,marker=True)
        process=await start_server(folder,runtime_env())
        async with httpx.AsyncClient(trust_env=False,base_url=f"http://127.0.0.1:{a.http_port}",timeout=10) as client:
            r=await client.post("/auth/telegram",json={"init_data":sign_init(OWNER,int(time.time())),"campaign_protocol":228})
            assert r.status_code==200 and r.json()["snapshot"]["me"]["id"]==str(new_char)
            assert (await client.get("/v030/snapshot",headers={"Authorization":"Bearer "+me["access_token"]})).json()["revision"]==st["revision"]
        stop_server(process);process=None
        # Compare core facts (snapshot's legal rest time may update between logins).
        after_restart=await digest(new,marker=True)
        assert after_restart["tables"]["public.characters"]["rows"]==4
        assert before_restart["tables"]["public.items"]==after_restart["tables"]["public.items"]
        new_sha=dump_restore(NEW,NEW_COPY,folder)
        restored=await asyncpg.connect(uri(NEW_COPY))
        try:assert await digest(restored,marker=True)==after_restart
        finally:await restored.close()
        # Existing socket and queued job both lose write authority. The
        # shared transaction marker lock drains before the archive changes.
        process=await start_server(folder,runtime_env())
        async with websockets.connect(f"ws://127.0.0.1:{a.http_port}/ws/hut/{new_hut}",subprotocols=["shron",peer["access_token"]],proxy=None) as ws:
            # Read first native snapshot, avoiding a race with registration.
            for _ in range(10):
                frame=json.loads(await asyncio.wait_for(ws.recv(),5))
                if frame["type"]=="HUT_SNAPSHOT":break
            else:raise AssertionError("no WS snapshot before archive")
            waiting=await asyncpg.connect(uri(NEW,"writer228"))
            try:
                async with waiting.transaction():
                    await waiting.execute("SELECT pg_advisory_xact_lock_shared(228202612)")
                    async def archive_world():
                        async with new.transaction():
                            await new.execute("SELECT pg_advisory_xact_lock(228202612)")
                            assert await new.execute("UPDATE shron_campaign228.world SET state='archived' WHERE singleton AND state='active'")=="UPDATE 1"
                    cutover=asyncio.create_task(archive_world())
                    await asyncio.sleep(.2)
                    assert not cutover.done(),"archive crossed a running transaction"
                await cutover
            finally:await waiting.close()
            await ws.send(json.dumps({"type":"PING"}))
            try:
                for _ in range(12):
                    frame=json.loads(await asyncio.wait_for(ws.recv(),5))
                    assert frame["type"]!="PONG","old world returned PONG"
            except websockets.exceptions.ConnectionClosed as exc:
                assert exc.rcvd is not None and exc.rcvd.code==4401
            else:raise AssertionError("old WS remained open")
            async with httpx.AsyncClient(trust_env=False,base_url=f"http://127.0.0.1:{a.http_port}",timeout=10) as client:
                assert (await client.get("/ready")).status_code==503
                assert (await client.get("/health")).status_code==503
                assert (await client.get("/hut/snapshot",headers={"Authorization":"Bearer "+peer["access_token"]})).status_code==503
        stop_server(process);process=None
        scheduler_probe("blocked")
        await deny_sql(uri(NEW,"writer228"),f"SET shron.campaign228='{WORLD}:{EPOCH}'; UPDATE users SET first_name='queued job'")
        try:await activate(new)
        except AssertionError:pass
        else:raise AssertionError("archived world reactivated")
        REPORT.update(old_archive={"public_tables":18,"historical_archive_schemas":20,"synthetic_archive_tables":183,"all_game_archive_tables":201,"all_nonempty":True,"sequences":2,"exact":True,"sha256":old_sha,"old_unchanged":True},
                      new_archive={"public_tables":22,"private_marker_tables":1,"sequences":2,"exact":True,"sha256":new_sha,
                                   "active_progress_preserved_on_restart":True},
                      fences={"old_connection_terminated":True,"old_role_connect_denied":True,"new_role_archive_connect_denied":True,
                              "prepared_dml_denied":True,"unstamped_dml_denied":True,"bad_stamp_denied":True,"marker_write_denied":True,
                              "trigger_disable_denied":True,"archived_stamped_job_denied":True,"reactivation_denied":True,"active_scheduler_pass":True,"hosted_default_api_grants_removed":True,"legacy_archive_schema_import_denied":True,"all_22_game_tables_rls":True,"ready_refuses_acl_drift":True,"ready_refuses_unclassified_role_grant":True,"wrong_epoch_and_archived_scheduler_blocked":True,"inflight_transaction_drained_before_archive":True,"already_open_ws_closed_4401":True,"archive_health_ready_503":True})
    finally:
        if process:stop_server(process)
        for c in (old_writer,old,new,control):
            if c is not None and not c.is_closed():await c.close()

with tempfile.TemporaryDirectory(prefix="shron-campaign228-") as name:
    folder=Path(name); data=folder/"pg"; password=folder/"pw"
    password.write_text(DB_PW);password.chmod(0o600)
    running=False
    try:
        run([PG/"initdb","-D",data,"-U","postgres","--auth=scram-sha-256","--pwfile="+str(password),"--encoding=UTF8","--locale=C"],stdout=subprocess.DEVNULL)
        run([PG/"pg_ctl","-D",data,"-l",folder/"pg.log","-o",f'-h 127.0.0.1 -p {a.port} -c unix_socket_directories=""',"-w","start"],stdout=subprocess.DEVNULL)
        running=True
        asyncio.run(create());migrate(OLD,False);migrate(NEW,True)
        asyncio.run(native(folder))
    finally:
        if running:run([PG/"pg_ctl","-D",data,"-m","fast","-w","stop"],stdout=subprocess.DEVNULL)
a.report.parent.mkdir(parents=True,exist_ok=True)
with a.report.open("x") as f:json.dump(REPORT,f,indent=2)
print("PASS: native isolated 228 world transition, archived 18+183+2, new 22+marker+2, exact restore, guarded writes and sessions")

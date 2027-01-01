"""Disposable bound production-like PostgreSQL test. No external DSN accepted."""
from __future__ import annotations
import argparse, asyncio, json, os, secrets, socket, subprocess, sys, tempfile, time, uuid
from pathlib import Path
import asyncpg
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--pg-bin",required=True,type=Path);p.add_argument("--port",type=int,default=55462)
p.add_argument("--out",required=True,type=Path);p.add_argument("--junit",type=Path)
a=p.parse_args()
assert 55450<=a.port<=55469
root=Path(__file__).resolve().parents[2];pg=a.pg_bin.resolve()
assert all((pg/x).is_file() for x in ("initdb","pg_ctl"))
with socket.socket() as sock:sock.bind(("127.0.0.1",a.port))
out=a.out.resolve();out.parent.mkdir(parents=True,exist_ok=True)
password,operator_pw,writer_pw,secret,fate=[secrets.token_urlsafe(30) for _ in range(5)]
bot="123456:"+secrets.token_urlsafe(25)
world=str(uuid.uuid4());epoch=2;starts=int(time.time())-5
database="shron_storage659_qa"
def uri(role,pw,db=database):return f"postgresql://{role}:{pw}@127.0.0.1:{a.port}/{db}"
admin=uri("operator659",operator_pw);writer=uri("writer228",writer_pw)
env={k:os.environ[k] for k in ("PATH","HOME","TMPDIR","LANG","LC_ALL") if k in os.environ}
env.update(PGPASSWORD=password,LD_LIBRARY_PATH=str(pg.parent/"lib"),PYTHONPATH=str(root/"backend"),
           APP_ENV="development",BOT_TOKEN=bot,SECRET_KEY=secret,FATE201_SECRET=fate,
           GAME_DATA_DIR=str(root/"game_data"),GAME_DATA_AUTO_WATCH="false",REDIS_URL="unix:///tmp/shron659-nonexistent.sock",WEBAPP_URL="")
async def create():
    con=await asyncpg.connect(uri("postgres",password,"postgres"))
    try:
        version=await con.fetchval("SHOW server_version_num")
        assert version.startswith(("160","170")),version
        await con.execute("CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role BYPASSRLS; CREATE ROLE authenticator; CREATE ROLE stray659; GRANT anon,authenticated,service_role TO authenticator")
        await con.execute(f"CREATE ROLE operator659 LOGIN PASSWORD '{operator_pw}'; CREATE ROLE writer228 LOGIN PASSWORD '{writer_pw}'")
        await con.execute(f"CREATE DATABASE {database} OWNER operator659")
        return version
    finally:await con.close()
async def install():
    con=await asyncpg.connect(admin)
    try:
        for n in ("shron155_remains.sql","shron156_coop.sql","shron157_battles.sql","shron158_chronicle.sql","shron196_decision_memory.sql","shron211a_owner_reset.sql","shron211b_owner_reset_generations.sql"):
            await con.execute((root/"ops"/n).read_text())
    finally:await con.close()
async def bind():
    con=await asyncpg.connect(admin)
    try:
        # Explicit bound invocation against this still-unbound fixture must
        # fail before creating any ledger; local Alembic path alone is allowed.
        try:
            async with con.transaction():
                await con.execute("SELECT set_config('shron.storage659_authorized','storage659-release',true)")
                await con.execute("SELECT set_config('shron.storage659_marker_digest','wrong-target',true)")
                await con.execute((root/"ops/shron612_storage.sql").read_text())
        except asyncpg.PostgresError:
            pass
        else:
            raise AssertionError("Explicit bound migration unexpectedly ran on unbound target")
        assert await con.fetchval("SELECT to_regclass('public.shron_storage612_chest')") is None
        async with con.transaction():
            for key,value in {"expected_database":database,"writer":"writer228","id":world,"epoch":str(epoch),"started_at":str(starts)}.items():
                await con.execute("SELECT set_config($1,$2,true)","shron.prepare228_"+key,value)
            await con.execute((root/"ops/shron228_world_fence.sql").read_text())
        async with con.transaction():
            await con.execute("UPDATE shron_campaign228.world SET state='active',activated_at=clock_timestamp() WHERE singleton AND state='prepared'")
        # Emulate actual hosted DEFAULT ACL *after* the original world fence.
        await con.execute("ALTER DEFAULT PRIVILEGES GRANT ALL ON TABLES TO anon,authenticated,service_role,authenticator,stray659; ALTER DEFAULT PRIVILEGES GRANT EXECUTE ON FUNCTIONS TO anon,authenticated,service_role,authenticator,stray659")
    finally:await con.close()
flags=json.loads((root/"qa/release228/release-flags.json").read_text())
production={**env,**flags["values"],**{k:"true" for k in flags["required_true"]},**{k:"false" for k in flags["required_false"]},
            "APP_ENV":"production","ENABLE_TALES275":"true","ENABLE_DEPTH284":"true","ENABLE_CONTEXT279":"true",
            "ENABLE_TIKHOVODIE268":"true","ENABLE_TIKHOVODIE273_ART":"false","ENABLE_VILLAGE588":"true","ENABLE_WISDOM266":"true","ENABLE_DEPTH288":"true",
            "ENABLE_STORAGE_ROOM648":"false","ENABLE_PERSONAL_STORAGE612":"false",
            "DATABASE_URL":writer,"CAMPAIGN228_ID":world,"CAMPAIGN228_EPOCH":str(epoch),"CAMPAIGN228_STARTED_AT":str(starts),
            "SHRON659_SYNTHETIC_ADMIN":admin,"SHRON659_SYNTHETIC_WRITER":writer}
with tempfile.TemporaryDirectory(prefix="shron659-") as temp,out.open("w") as log:
    folder=Path(temp);pw=folder/"pw";pw.write_text(password);pw.chmod(0o600);data=folder/"db"
    def run(args,process_env=env,check=True,**kwargs):
        return subprocess.run([str(x) for x in args],env=process_env,stdout=log,stderr=subprocess.STDOUT,check=check,**kwargs)
    try:
        run([pg/"initdb","-D",data,"-U","postgres","--auth=scram-sha-256","--pwfile="+str(pw),"--encoding=UTF8","--locale=C"])
        run([pg/"pg_ctl","-D",data,"-l",folder/"pg.log","-o",f'-h 127.0.0.1 -p {a.port} -c unix_socket_directories=""',"-w","start"])
        version=asyncio.run(create());log.write("Synthetic PostgreSQL "+version+"\n");log.flush()
        admin_env={**env,"DATABASE_URL":admin}
        run([sys.executable,"-m","alembic","upgrade","0004_bestiary084"],admin_env,cwd=root/"backend")
        asyncio.run(install())
        run([sys.executable,"-m","alembic","upgrade","0005_fate201"],admin_env,cwd=root/"backend")
        asyncio.run(bind())
        # Production startup gate exact writer, bridge OFF then runtime tests
        run([sys.executable,"-m","app.core.release_schema086"],production,cwd=root/"backend")
        broken={**production,"ENABLE_PERSONAL_STORAGE612":"true","ENABLE_STORAGE_ROOM648":"true"}
        assert run([sys.executable,"-m","app.core.release_schema086"],broken,check=False,cwd=root/"backend").returncode!=0
        args=[sys.executable,"-m","pytest","-q","-ra","tests/test_storage659_bound.py"]
        if a.junit:args+=["--junitxml",str(a.junit.resolve())]
        result=run(args,production,check=False,cwd=root/"backend")
        if result.returncode==0:
            run([sys.executable,"-m","app.core.release_schema086"],production,cwd=root/"backend")
            run([sys.executable,"-m","app.core.release_schema086"],broken,cwd=root/"backend")
    finally:
        if data.exists():run([pg/"pg_ctl","-D",data,"-m","immediate","-w","stop"],check=False)
        log.flush()
        for path in (out,a.junit.resolve() if a.junit else None):
            if path and path.exists():
                raw=path.read_text()
                for value in (password,operator_pw,writer_pw,secret,fate,bot):raw=raw.replace(value,"SYNTHETIC_SECRET_REDACTED")
                path.write_text(raw)
sys.exit(result.returncode)

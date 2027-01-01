"""Run the scoped card418 tests on an entirely new loopback PG16.2 instance."""
import argparse
import asyncio
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import asyncpg

p=argparse.ArgumentParser()
p.add_argument("--pg-bin",required=True,type=Path)
p.add_argument("--out",required=True,type=Path)
p.add_argument("--port",type=int,default=55467)
p.add_argument("--database",default="shron_card429_test")
p.add_argument("--chrome",type=Path)
p.add_argument("--browser-out",type=Path)
p.add_argument("tests",nargs="+")
a=p.parse_args()
assert 55450<=a.port<=55469
pg=a.pg_bin.resolve()
root=Path(__file__).resolve().parents[2]
out=a.out.resolve()
out.parent.mkdir(parents=True,exist_ok=True)
password=secrets.token_urlsafe(24)
database=a.database
assert database.startswith("shron_") and database.replace("_","").isalnum()
url=f"postgresql://postgres:{password}@127.0.0.1:{a.port}/{database}"
env={k:os.environ[k] for k in ("PATH","HOME","TMPDIR","LANG","LC_ALL") if k in os.environ}
env.update(SHRON_CARD663_QA="1",APP_ENV="development",BOT_TOKEN="",SECRET_KEY=secrets.token_urlsafe(40),
           FATE201_SECRET=secrets.token_urlsafe(50),DATABASE_URL=url,
           SHRON_TEST_DATABASE_URL=url.replace("postgresql://","postgresql+asyncpg://",1),
           PGPASSWORD=password,PYTHONPATH=str(root/"backend"),GAME_DATA_DIR=str(root/"game_data"),
           GAME_DATA_AUTO_WATCH="false",REDIS_URL="unix:///tmp/card418-nonexistent.sock",WEBAPP_URL="",
           LD_LIBRARY_PATH=str(pg.parent/"lib"))
if a.chrome:
    assert a.browser_out and a.chrome.is_file()
    env.update(SHRON246_CHROME=str(a.chrome),SHRON246_UI_OUT=str(a.browser_out.resolve()))
async def create():
    con=await asyncpg.connect(url.rsplit("/",1)[0]+"/postgres")
    try:
        assert (await con.fetchval("SHOW server_version_num")).startswith(("160","170"))
        await con.execute("CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role")
        await con.execute("CREATE DATABASE "+database)
    finally:await con.close()
async def install():
    con=await asyncpg.connect(url)
    try:
        for n in ("shron155_remains.sql","shron156_coop.sql","shron157_battles.sql",
                  "shron158_chronicle.sql","shron196_decision_memory.sql","shron211a_owner_reset.sql",
                  "shron211b_owner_reset_generations.sql"):
            await con.execute((root/"ops"/n).read_text())
    finally:await con.close()
with tempfile.TemporaryDirectory(prefix="shron-card418-") as temp,out.open("w") as log:
    folder=Path(temp);pw=folder/"pw";pw.write_text(password);pw.chmod(0o600);data=folder/"db"
    def run(cmd,check=True,**kw):
        return subprocess.run([str(x) for x in cmd],env=env,stdout=log,stderr=subprocess.STDOUT,check=check,**kw)
    try:
        run([pg/"initdb","-D",data,"-U","postgres","--auth=scram-sha-256","--pwfile="+str(pw),"--encoding=UTF8","--locale=C"])
        run([pg/"pg_ctl","-D",data,"-l",folder/"pg.log","-o",f'-h 127.0.0.1 -p {a.port} -c unix_socket_directories=""',"-w","start"])
        asyncio.run(create())
        run([sys.executable,"-m","alembic","upgrade","0004_bestiary084"],cwd=root/"backend")
        asyncio.run(install())
        run([sys.executable,"-m","alembic","upgrade","head"],cwd=root/"backend")
        result=run([sys.executable,"-m","pytest","-q","-ra",*a.tests],cwd=root/"backend",check=False)
    finally:
        if data.exists():run([pg/"pg_ctl","-D",data,"-m","immediate","-w","stop"],check=False)
        log.flush()
        content=out.read_text()
        for secret in (password,env["SECRET_KEY"],env["FATE201_SECRET"]):
            content=content.replace(secret,"<synthetic-secret-redacted>")
        out.write_text(content)
sys.exit(result.returncode)

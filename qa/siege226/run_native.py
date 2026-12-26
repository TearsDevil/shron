"""Fresh local PostgreSQL only. No configured DB, no bot, no live Redis."""
from pathlib import Path
import tempfile,subprocess,sys,os,secrets,asyncio,time,urllib.request,json
import asyncpg
root=Path(__file__).resolve().parents[2]
pg=Path(sys.argv[1]).resolve(); port=int(sys.argv[2])
assert 55450<=port<55460
pwd=secrets.token_urlsafe(24)
with tempfile.TemporaryDirectory(prefix="shron-siege226-") as name:
    path=Path(name); data=path/'pg'; pw=path/'pw'; pw.write_text(pwd); pw.chmod(0o600)
    database='shron_mire063_ridge067'
    env={**{k:os.environ[k] for k in ('PATH','HOME','TMPDIR','LANG','LC_ALL') if k in os.environ},
         "APP_ENV":"development","DATABASE_URL":f"postgresql+asyncpg://postgres:{pwd}@127.0.0.1:{port}/{database}",
         "GAME_DATA_DIR":str(root/'game_data'),"PYTHONPATH":str(root/'backend'),"BOT_TOKEN":"123456:SYNTHETIC",
         "SECRET_KEY":secrets.token_urlsafe(40),"FATE201_SECRET":secrets.token_urlsafe(48),
         "REDIS_URL":"unix://"+str(path/'none.sock'),"GAME_DATA_AUTO_WATCH":"false",
         "SHRON_TEST_DATABASE_URL":f"postgresql+asyncpg://postgres:{pwd}@127.0.0.1:{port}/{database}"}
    def run(c,**kw): return subprocess.run(c,env=env,check=True,**kw)
    async def create():
        c=await asyncpg.connect(host="127.0.0.1",port=port,user="postgres",password=pwd,database="postgres")
        try:await c.execute("CREATE DATABASE "+database)
        finally:await c.close()
    async def install():
        c=await asyncpg.connect(host="127.0.0.1",port=port,user="postgres",password=pwd,database=database)
        try:
            for n in ('shron155_remains.sql','shron156_coop.sql','shron157_battles.sql','shron158_chronicle.sql','shron196_decision_memory.sql'):
                await c.execute((root/'ops'/n).read_text())
        finally: await c.close()
    try:
        run([str(pg/'initdb'),'-D',str(data),'-U','postgres','--auth=scram-sha-256','--pwfile='+str(pw),'--encoding=UTF8','--locale=C'])
        run([str(pg/'pg_ctl'),'-D',str(data),'-l',str(path/'pg.log'),'-o',f'-h 127.0.0.1 -p {port} -c unix_socket_directories=""','-w','start'])
        asyncio.run(create());run([sys.executable,'-m','alembic','upgrade','head'],cwd=root/'backend');asyncio.run(install())
        if len(sys.argv)>3:
            clock=path/'clock.json';clock.write_text(json.dumps(["DAY",70,"12:00"]))
            env.update(CHROME226=os.environ.get("CHROME226","/usr/bin/chromium"),QA_SIEGE_CLOCK=str(clock),ENABLE_SIEGE226='true',PYTHONPATH=f"{root}/backend:{root}/qa/siege226",WEBAPP_URL="")
            out=Path(sys.argv[3]).resolve();out.mkdir(exist_ok=True,parents=True)
            server=subprocess.Popen([sys.executable,'-m','uvicorn','test_app:app','--host','127.0.0.1','--port','18752'],cwd=root/'backend',env=env,stdout=(out/'server.log').open('w'),stderr=subprocess.STDOUT)
            try:
                for _ in range(120):
                    if server.poll() is not None:raise RuntimeError('server exited')
                    try:
                        urllib.request.urlopen('http://127.0.0.1:18752/ready',timeout=.5).close();break
                    except OSError:time.sleep(.25)
                else:raise RuntimeError('server not ready')
                run([sys.executable,str(root/'qa/siege226/browser226.py'),'http://127.0.0.1:18752',str(out)])
            finally:
                server.terminate();server.wait(timeout=10)
        else:
            run([sys.executable,'-m','pytest','-q','tests/test_siege226.py','tests/test_survival_042.py::test_solo_breach_and_repair'],cwd=root/'backend')
    finally:
        if data.exists():subprocess.run([str(pg/'pg_ctl'),'-D',str(data),'-m','immediate','-w','stop'],env=env,check=False)

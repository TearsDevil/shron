"""Reproduce the room tour against a disposable PostgreSQL + actual frontend.

Example (build selected client first):
python qa/scene217/run_rooms217.py --pg-bin /path/to/postgresql/bin --chrome /path/to/chromium --out /tmp/room217 --width 320 --height 568 --cycles 1
Pass --root /path/to/216-checkout --legacy for baseline. All sockets local.
"""
import argparse,asyncio,os,secrets,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
import asyncpg
p=argparse.ArgumentParser()
p.add_argument('--root',default=str(Path(__file__).resolve().parents[2]))
p.add_argument('--pg-bin',required=True);p.add_argument('--chrome',required=True)
p.add_argument('--pg-port',type=int,default=55457);p.add_argument('--port',type=int,default=18757)
p.add_argument('--out',required=True);p.add_argument('--script',required=True);p.add_argument('--legacy',action='store_true')
p.add_argument('--width',type=int,default=390);p.add_argument('--height',type=int,default=844);p.add_argument('--cycles',type=int,default=5);p.add_argument('--start-f4',action='store_true');p.add_argument('--tg',type=int,default=2240000100);p.add_argument('--gender',choices=['male','female'],default='female');p.add_argument('--before',action='store_true');p.add_argument('--no-reload',action='store_true')
a=p.parse_args()
assert a.pg_port in range(55450,55460) and a.port in range(18750,18760)
root=Path(a.root).resolve();pg=Path(a.pg_bin).resolve();out=Path(a.out).resolve();out.mkdir(exist_ok=True,parents=True)
assert (root/'frontend/dist/index.html').is_file(), 'Build the actual private client first'
db='shron_mire063_ridge067';pwd=secrets.token_urlsafe(24)
with tempfile.TemporaryDirectory(prefix='shron217-rooms-') as name:
    folder=Path(name);data=folder/'pg';pw=folder/'pw';pw.write_text(pwd);pw.chmod(0o600)
    env={**{k:os.environ[k] for k in ('PATH','HOME','TMPDIR','LANG','LC_ALL') if k in os.environ},'APP_ENV':'development','BOT_TOKEN':'123456:LOCAL_TEST_BOT','SECRET_KEY':secrets.token_urlsafe(40),'FATE201_SECRET':secrets.token_urlsafe(48),'DATABASE_URL':f'postgresql+asyncpg://postgres:{pwd}@127.0.0.1:{a.pg_port}/{db}','GAME_DATA_DIR':str(root/'game_data'),'PYTHONPATH':str(root/'backend'),'WEBAPP_URL':'','REDIS_URL':'unix://'+str(folder/'none.sock'),'GAME_DATA_AUTO_WATCH':'false','ENABLE_ADVENTURE164':'true','ENABLE_DECISION_MEMORY196':'true','ENABLE_FATE201':'true','ENABLE_FATE201_NEW_TALES':'true','ENABLE_FATE209':'true','ENABLE_FATE212':'true','ENABLE_FATE213':'true','ENABLE_FATE213_RELIC':'false','ENABLE_FATE210_LAST_FERRY':'false','FATE203_PROGRESSION':'moderate','FIVE_SPARKS153_ENABLED':'true','ENABLE_FATE215_DISCOVERY':'true','MIRE063_MODE':'on','ENABLE_RIDGE067':'true','ENABLE_OWNER_RESET211A':'false','ENABLE_OWNER_RESET211B':'false','OWNER_RESET211A_TELEGRAM_ID':'0','ENABLE_COOP157':'false','ENABLE_COOP156':'true','ENABLE_GEAR160':'true','ENABLE_EQUIPMENT160':'true','ENABLE_RUNE193':'true','ENABLE_FLOOR194':'true','ENABLE_FLOOR194_CHARGE':'true','ENABLE_LESHY179':'true','ENABLE_LESHY179_ART_READY':'true','ENABLE_CHRONICLE158':'true','LEGACY155_ENABLED':'true','PGPASSWORD':pwd}
    env.pop('DATABASE_SESSION_POOLER_HOST',None)
    env.update(ENABLE_ELITE226='true',ENABLE_STOVE222='true',ENABLE_WOOD226='true',ENABLE_SIEGE226='true',ENABLE_WORLD_STORIES227='true',ENABLE_FIRST_EVENING224='false' if a.before else 'true',ENABLE_ORIGIN222='false' if a.before else 'true',ENABLE_WORLD_PROGRESSION222='false' if a.before else 'true',ENABLE_WEAR222='false' if a.before else 'true',QA224_GENDER=a.gender,QA224_RELOAD='0' if a.no_reload else '1')
    # Reuse the exact local PostgreSQL distribution's library path, no
    # credentials read from a deployment environment.
    lib=pg.parent/'lib'
    if lib.exists():env['LD_LIBRARY_PATH']=str(lib)
    run=lambda c,**kw:subprocess.run(c,env=env,check=True,**kw)
    server=None
    async def create():
        c=await asyncpg.connect(host='127.0.0.1',port=a.pg_port,user='postgres',password=pwd,database='postgres')
        try:await c.execute('CREATE DATABASE '+db)
        finally:await c.close()
    async def install():
        c=await asyncpg.connect(host='127.0.0.1',port=a.pg_port,user='postgres',password=pwd,database=db)
        try:
            for n in ('shron155_remains.sql','shron156_coop.sql','shron157_battles.sql','shron158_chronicle.sql','shron196_decision_memory.sql'):await c.execute((root/'ops'/n).read_text())
        finally:await c.close()
    try:
        run([str(pg/'initdb'),'-D',str(data),'-U','postgres','--auth=scram-sha-256','--pwfile='+str(pw),'--encoding=UTF8','--locale=C'])
        run([str(pg/'pg_ctl'),'-D',str(data),'-l',str(folder/'pg.log'),'-o',f'-h 127.0.0.1 -p {a.pg_port} -c unix_socket_directories=""','-w','start'])
        asyncio.run(create());run([sys.executable,'-m','alembic','upgrade','head'],cwd=root/'backend');asyncio.run(install())
        with (out/'server.log').open('w') as log:
            server=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(a.port)],cwd=root/'backend',env=env,stdout=log,stderr=log)
        url=f'http://127.0.0.1:{a.port}'
        for i in range(120):
            if server.poll() is not None:raise RuntimeError('server exited')
            try:
                if urllib.request.urlopen(url+'/ready',timeout=.5).status==200:break
            except OSError:time.sleep(.25)
        else:raise RuntimeError('not ready')
        env['CHROME217']=a.chrome
        if a.script=='first':run([sys.executable,str(root/('qa/ui221/first_ui221.py' if a.before else 'qa/release228/open_mire228.py')),url,str(out),str(a.tg),str(a.width),str(a.height)])
        elif a.script=='hydration':run([sys.executable,str(root/'qa/first224/hydration224.py'),url,str(out),str(a.tg),str(a.width),str(a.height)])
        elif a.script=='client':run([sys.executable,str(root/'qa/first224client/prologue_client224.py'),url,str(out),str(a.tg),str(a.width),str(a.height)])
        elif a.script=='models':run([sys.executable,str(root/'qa/first224/models224.py'),'--url',url,'--out',str(out),'--chrome',a.chrome,'--width',str(a.width),'--base-id',str(a.tg)]+(['--baseline'] if a.before else []))
        elif a.script=='sparks':run([sys.executable,str(root/'qa/ui220/sparks_ui220.py'),'--url',url,'--out',str(out),'--chrome',a.chrome,'--width',str(a.width),'--height',str(a.height)])
        elif a.script=='journey':run([sys.executable,str(root/'qa/ui220/journey_ui220.py'),url,str(out),str(a.width),str(a.height)])
        elif a.script=='perf':run([sys.executable,str(root/'qa/ui217/perf217.py'),'--url',url,'--out',str(out),'--chrome',a.chrome])
        else:raise ValueError('Unknown isolated script')
    finally:
        if server and server.poll() is None:server.terminate();server.wait(timeout=10)
        if data.exists():subprocess.run([str(pg/'pg_ctl'),'-D',str(data),'-m','immediate','-w','stop'],env=env,check=False)

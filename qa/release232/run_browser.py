"""Reproduce the room tour against a disposable PostgreSQL + actual frontend.

Actual closed 232 adventure browser acceptance (build selected client first):
python qa/release232/run_browser.py --pg-bin /path/to/postgresql/bin --chrome /path/to/chromium --out /tmp/roads232
All sockets local. No production secrets or data.
"""
import argparse,asyncio,json,os,secrets,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
import asyncpg
p=argparse.ArgumentParser()
p.add_argument('--root',default=str(Path(__file__).resolve().parents[2]))
p.add_argument('--pg-bin',required=True);p.add_argument('--chrome',required=True)
p.add_argument('--pg-port',type=int,default=55462);p.add_argument('--port',type=int,default=18758)
p.add_argument('--qa068');p.add_argument('--qa068-fallback',action='store_true');p.add_argument('--qa068-bare',action='store_true');p.add_argument('--qa068-heap',action='store_true');p.add_argument('--perf234t',action='store_true');p.add_argument('--perf234t-probes',action='store_true');p.add_argument('--perf234t-battle',action='store_true');p.add_argument('--assets234t',action='store_true');p.add_argument('--qa065',action='store_true');p.add_argument('--gear234s',action='store_true');p.add_argument('--gear234s-baseline-dist');p.add_argument('--gear234s-bag-only',action='store_true');p.add_argument('--new-art234r',action='store_true');p.add_argument('--fault-art234r',action='store_true');p.add_argument('--video-art234r',action='store_true');p.add_argument('--assets234r',action='store_true');p.add_argument('--new-art234',action='store_true');p.add_argument('--test233b',action='store_true');p.add_argument('--new-art233b',action='store_true');p.add_argument('--qa060',action='store_true');p.add_argument('--stress-art',action='store_true');p.add_argument('--test233',action='store_true');p.add_argument('--out',required=True);p.add_argument('--long',action='store_true');p.add_argument('--compact-start',action='store_true');p.add_argument('--only-birch',action='store_true');p.add_argument('--sizes',default='320x568,390x844,402x874,430x932');p.add_argument('--legacy',action='store_true')
p.add_argument('--width',type=int,default=390);p.add_argument('--height',type=int,default=844);p.add_argument('--cycles',type=int,default=5);p.add_argument('--start-f4',action='store_true');p.add_argument('--tg',type=int,default=2240000100);p.add_argument('--gender',choices=['male','female'],default='female');p.add_argument('--before',action='store_true');p.add_argument('--no-reload',action='store_true')
a=p.parse_args()
assert a.pg_port in range(55450,55470) and a.port in range(18750,18760)
root=Path(a.root).resolve();pg=Path(a.pg_bin).resolve();out=Path(a.out).resolve();out.mkdir(exist_ok=True,parents=True)
assert (root/'frontend/dist/index.html').is_file(), 'Build the actual private client first'
db='shron_mire063_ridge067';pwd=secrets.token_urlsafe(24)
with tempfile.TemporaryDirectory(prefix='shron232-roads-') as name:
    folder=Path(name);data=folder/'pg';pw=folder/'pw';pw.write_text(pwd);pw.chmod(0o600)
    env={**{k:os.environ[k] for k in ('PATH','HOME','TMPDIR','LANG','LC_ALL') if k in os.environ},'APP_ENV':'development','BOT_TOKEN':'123456:LOCAL_TEST_BOT','SECRET_KEY':secrets.token_urlsafe(40),'FATE201_SECRET':secrets.token_urlsafe(48),'DATABASE_URL':f'postgresql+asyncpg://postgres:{pwd}@127.0.0.1:{a.pg_port}/{db}','GAME_DATA_DIR':str(root/'game_data'),'PYTHONPATH':str(root/'backend'),'WEBAPP_URL':'','REDIS_URL':'unix://'+str(folder/'none.sock'),'GAME_DATA_AUTO_WATCH':'false','ENABLE_ADVENTURE164':'true','ENABLE_DECISION_MEMORY196':'true','ENABLE_FATE201':'true','ENABLE_FATE201_NEW_TALES':'true','ENABLE_FATE209':'true','ENABLE_FATE212':'true','ENABLE_FATE213':'true','ENABLE_FATE213_RELIC':'false','ENABLE_FATE210_LAST_FERRY':'false','FATE203_PROGRESSION':'moderate','FIVE_SPARKS153_ENABLED':'true','ENABLE_FATE215_DISCOVERY':'true','MIRE063_MODE':'on','ENABLE_RIDGE067':'true','ENABLE_OWNER_RESET211A':'false','ENABLE_OWNER_RESET211B':'false','OWNER_RESET211A_TELEGRAM_ID':'0','ENABLE_COOP157':'false','ENABLE_COOP156':'true','ENABLE_GEAR160':'true','ENABLE_EQUIPMENT160':'true','ENABLE_RUNE193':'true','ENABLE_FLOOR194':'true','ENABLE_FLOOR194_CHARGE':'true','ENABLE_LESHY179':'true','ENABLE_LESHY179_ART_READY':'true','ENABLE_CHRONICLE158':'true','LEGACY155_ENABLED':'true','PGPASSWORD':pwd}
    env.pop('DATABASE_SESSION_POOLER_HOST',None)
    env.update(ENABLE_NIGHT230='true',ENABLE_ROAD_CONTENT232='true',ENABLE_ELITE226='true',ENABLE_STOVE222='true',ENABLE_WOOD226='true',ENABLE_SIEGE226='true',ENABLE_WORLD_STORIES227='true',ENABLE_FIRST_EVENING224='true',ENABLE_ORIGIN222='true',ENABLE_WORLD_PROGRESSION222='true',ENABLE_WEAR222='true',QA224_GENDER=a.gender,QA224_RELOAD='0' if a.no_reload else '1')
    for flag in json.loads((root/"qa/release232/release-flags.json").read_text())["required_true"]:
        if flag not in {"ENABLE_MIRE063_LIVE","ENABLE_RIDGE067_LIVE","ENABLE_VOICES072_LIVE","ENABLE_COOP157"}:env[flag]="true"
    # Reuse the exact local PostgreSQL distribution's library path, no
    # credentials read from a deployment environment.
    lib=pg.parent/'lib'
    if lib.exists():env['LD_LIBRARY_PATH']=str(lib)
    run=lambda c,**kw:subprocess.run(c,env=env,check=True,**kw)
    server=None
    async def create():
        c=await asyncpg.connect(host='127.0.0.1',port=a.pg_port,user='postgres',password=pwd,database='postgres')
        try:
            await c.execute('CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role')
            await c.execute('CREATE DATABASE '+db)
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
        if a.qa068:
            run([sys.executable,str(Path(__file__).resolve().parents[1]/'perf234t/qa068.py'),url,str(out),a.chrome,a.sizes,a.qa068,str(a.cycles)]+(['--bare'] if a.qa068_bare else [])+(['--heap'] if a.qa068_heap else [])+(['--fallback'] if a.qa068_fallback else [])+(['--before'] if a.before else []))
            sys.exit(0)
        if a.perf234t_battle:
            run([sys.executable,str(Path(__file__).resolve().parents[1]/'perf234t/battle.py'),url,str(out),a.chrome])
            sys.exit(0)
        if a.perf234t:
            run([sys.executable,str(Path(__file__).resolve().parents[1]/'perf234t/browser.py'),url,str(out),a.chrome,a.sizes]+(['--probes'] if a.perf234t_probes else [])+(['--before'] if a.before else []))
            sys.exit(0)
        if a.gear234s:
            if a.gear234s_bag_only: env["SHRON_GEAR234S_BAG_ONLY"]="1"
            if a.gear234s_baseline_dist: env["SHRON_GEAR234S_BASELINE_DIST"]=str(Path(a.gear234s_baseline_dist).resolve())
            run([sys.executable,str(root/'qa/gear234s_browser.py'),url,str(out),a.chrome,a.sizes])
            sys.exit(0)
        if a.qa065:
            run([sys.executable,str(Path(__file__).resolve().parents[1]/'road234s/browser065.py'),url,str(out),a.chrome,a.sizes]+(['--before'] if a.before else []))
            sys.exit(0)
        if a.assets234r or a.assets234t:
            import hashlib
            with urllib.request.urlopen(url+'/health',timeout=5) as response:
                h=json.load(response)
            assert h['version']=='0.9.2' and h['night230'] and h['roadContent232'] and h['adventure164_stories']==33
            assert h['ownerReset211a'] is False and h['ownerReset211b'] is False
            m=json.loads((root/'qa/road233/packaging.json').read_text())
            files=m['files']
            if a.assets234t:files+=json.loads((root/'qa/night234t/manifest.json').read_text())['files']
            rows=[]
            for row in files:
                with urllib.request.urlopen(url+'/assets/'+row['file'],timeout=5) as asset:
                    blob=asset.read();assert asset.status==200 and asset.headers.get_content_type()=='image/webp'
                    assert len(blob)==row['bytes'] and hashlib.sha256(blob).hexdigest()==row['sha256']
                    rows.append({**row,'http':asset.status})
            try:
                urllib.request.urlopen(url+'/assets/road233/raw.png',timeout=5)
            except urllib.error.HTTPError as exc:
                assert exc.code==404
            else:raise AssertionError('Unapproved raw image route exists')
            if a.assets234t:
                try:urllib.request.urlopen(url+'/assets/night234t/atlas.png',timeout=5)
                except urllib.error.HTTPError as exc:assert exc.code==404
                else:raise AssertionError('Unapproved 234T raw atlas route exists')
            (out/'asset-http.json').write_text(json.dumps({'health':{k:h[k] for k in ['version','night230','roadContent232','adventure164_stories','ownerReset211a','ownerReset211b']},'verified':rows,'raw404':True},indent=2))
            print(f'All {len(rows)} exact runtime assets served over local HTTP; 0.9.2 feature flags confirmed.',flush=True)
            sys.exit(0)
        env['CHROME217']=a.chrome
        if a.test233b:
            env['SHRON_TEST_DATABASE_URL']=env['DATABASE_URL']
            # Legacy 218 opening fixture deliberately skips cinematic prologue.
            # The actual 233B mobile run below uses the release flags.
            env['ENABLE_FIRST_EVENING224']='false'
            run([sys.executable,'-m','pytest','-q','tests/test_road233_art.py::test_scene_projection_and_safe_motifs','tests/test_road233_art.py::test_233b_exact_seven_pairs_and_sun','tests/test_road233_art.py::test_234r_only_same_scene_reuses_and_rising_stream_once','tests/test_edge_receipt230.py','tests/test_progress230.py'],cwd=root/'backend')
            sys.exit(0)
        if a.new_art234r or a.fault_art234r or a.video_art234r:
            run([sys.executable,str(root/'qa/road233/browser234r.py'),url,str(out),a.chrome,a.sizes]+(['--fault'] if a.fault_art234r else [])+(['--video'] if a.video_art234r else []))
            sys.exit(0)
        if a.new_art234:
            if a.before:env['ART233B_BASELINE']='1'
            run([sys.executable,str(root/'qa/road233/browser234.py'),url,str(out),a.chrome,a.sizes])
            sys.exit(0)
        if a.new_art233b:
            if a.before:env['ART233B_BASELINE']='1'
            run([sys.executable,str(root/'qa/road233/browser233b.py'),url,str(out),a.chrome,a.sizes])
            sys.exit(0)
        if a.qa060:
            run([sys.executable,str(root/'qa/road233/qa060_browser.py'),url,str(out),a.chrome,a.sizes])
            sys.exit(0)
        if a.test233:
            env['SHRON_TEST_DATABASE_URL']=env['DATABASE_URL']
            run([sys.executable,'-m','pytest','-q','tests/test_road233_art.py','tests/test_content232.py','-k','not all_endings_native and not all_fifteen_insertions'],cwd=root/'backend')
            sys.exit(0)
        run([sys.executable,str(Path(__file__).resolve().with_name('browser.py')),url,str(out),a.chrome,'--sizes',a.sizes]+(['--baseline'] if a.before else [])+(['--compact-start'] if a.compact_start else [])+(['--only-birch'] if a.only_birch else [])+(['--long'] if a.long else [])+(['--stress-art'] if a.stress_art else []))
    finally:
        if server and server.poll() is None:server.terminate();server.wait(timeout=10)
        if data.exists():subprocess.run([str(pg/'pg_ctl'),'-D',str(data),'-m','immediate','-w','stop'],env=env,check=False)

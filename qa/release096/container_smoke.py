"""Run a locally built 0.9.6 image on a disposable loopback PG17 database.

Only Linux Docker with a host network; no registry push, no production
settings, no inherited app env, no paid service. Actual image check in CI.
"""
import argparse, asyncio, hashlib, json, os, secrets, subprocess, tempfile, time
from pathlib import Path
import asyncpg, httpx

ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser()
p.add_argument('--image',default='shron096:ci')
p.add_argument('--expected-version',default='0.9.6')
p.add_argument('--pg-bin',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--include-night234t',action='store_true',default=True)
a=p.parse_args()
pg=a.pg_bin.resolve()
port=55468
http_port=18468
password=secrets.token_hex(20)
db='shron_257_container'
dsn=f'postgresql://postgres:{password}@127.0.0.1:{port}/{db}'
env={k:os.environ[k] for k in ('PATH','HOME','LANG','LC_ALL','TMPDIR') if k in os.environ}
env.update(PGPASSWORD=password,LD_LIBRARY_PATH=str(pg.parent/'lib'))
name='shron-257-smoke-'+secrets.token_hex(5)

def run(*args,**kw):
    return subprocess.run([str(x) for x in args],env=env,check=True,timeout=90,**kw)

async def init_db():
    con=await asyncpg.connect(dsn.rsplit('/',1)[0]+'/postgres')
    try:
        assert await con.fetchval('SHOW server_version_num')=='170012'
        await con.execute('CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role')
        await con.execute('CREATE DATABASE '+db)
    finally:await con.close()

def verify_http():
    url=f'http://127.0.0.1:{http_port}'
    with httpx.Client(timeout=2,trust_env=False) as client:
        for _ in range(120):
            try:
                r=client.get(url+'/ready')
                if r.status_code==200:break
            except httpx.RequestError:pass
            time.sleep(.5)
        else:raise RuntimeError('Container did not reach /ready')
        assert r.json()['database_revision']=='0005_fate201'
        health=client.get(url+'/health').json()
        assert health['version']==a.expected_version and health['night230'] and health['roadContent232'] and health['content235236'] and health['marineris234w']
        assert health['buffy245'] and health['buffyNights246'] and health['buffyMarineris246']
        assert health['ownerReset211a'] is False and health['ownerReset211b'] is False
        assert client.get(url+'/').status_code==200
        rows=[]
        for path in ('qa/art254/manifest.json','qa/story257/manifest.json','qa/ui257/manifest.json','qa/release096/art-manifest.json'):
            manifest=json.loads((ROOT/path).read_text());assert manifest['approvedForPublic'] is (path=='qa/release096/art-manifest.json')
            rows+=manifest['files']
        assert len(rows)==len({r['file'] for r in rows})
        assert health['wisdom266'] and health['cudgel266'] and health['cudgel266NewNaming'] and health['depth284'] and health['context279'] and health['tales275']
        assert not health['regional363'] and not health['tikhovodie268']
        assert health['relic252'] and not health['raidDamage249Experimental'] and not health['lastFerry210']
        for row in rows:
            asset=client.get(url+'/assets/'+row['file'])
            assert asset.status_code==200 and asset.headers['content-type'].startswith('application/json' if row['file'].endswith('.json') else 'image/webp')
            assert len(asset.content)==row['bytes'] and hashlib.sha256(asset.content).hexdigest()==row['sha256']
        for bad in ('relic-story257-private/master.jpg','ui257-private/source.png','items250-private/original.zip','art371-private/mill_interior.webp','tikhovodie273-private/scenes/city_gate.webp'):
            assert client.get(url+'/assets/'+bad).status_code==404
        return {'version':a.expected_version,'schema':'0005_fate201','new_assets':len(rows),'night230':True,'roadContent232':True,'buffy245':True,'relic252':True,'ownerReset':False,'ready':200}

with tempfile.TemporaryDirectory(prefix='shron257-oci-') as temp:
    folder=Path(temp);data=folder/'pg';pw=folder/'pw';pw.write_text(password);pw.chmod(0o600)
    try:
        run(pg/'initdb','-D',data,'-U','postgres','--auth=scram-sha-256','--pwfile='+str(pw),'--encoding=UTF8','--locale=C',stdout=subprocess.DEVNULL)
        run(pg/'pg_ctl','-D',data,'-l',folder/'pg.log','-o',f'-h 127.0.0.1 -p {port} -c unix_socket_directories=""','-w','start',stdout=subprocess.DEVNULL)
        asyncio.run(init_db())
        pairs={'APP_ENV':'development','DATABASE_URL':dsn,'PORT':str(http_port),'BOT_TOKEN':'','WEBAPP_URL':'',
            'REDIS_URL':'unix:///tmp/shron234r-no-redis.sock','SECRET_KEY':secrets.token_hex(32),
            'GAME_DATA_AUTO_WATCH':'false','ENABLE_ADVENTURE164':'true','ENABLE_ROAD_CONTENT232':'true',
            'ENABLE_CONTENT235236':'true','ENABLE_MARINERIS234W':'true','ENABLE_BUFFY245':'true','ENABLE_BUFFY_NIGHTS246':'true','ENABLE_BUFFY_MARINERIS246':'true','ENABLE_SIEGE226':'true','ENABLE_NIGHT230':'true','FIVE_SPARKS153_ENABLED':'true',
            'ENABLE_OWNER_RESET211A':'false','ENABLE_OWNER_RESET211B':'false','ENABLE_FATE210_LAST_FERRY':'false','ENABLE_FATE213_RELIC':'false','ENABLE_RELIC252':'true','ENABLE_RAID_DAMAGE249':'false','ENABLE_WISDOM266':'true','ENABLE_CUDGEL266':'true','ENABLE_CONTEXT279':'true','ENABLE_DEPTH284':'true','ENABLE_TALES275':'true'}
        run('docker','run','--rm','--detach','--network','host','--name',name,
            *[part for k,v in pairs.items() for part in ('--env',f'{k}={v}')],a.image,stdout=subprocess.DEVNULL)
        report=verify_http()
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report))
    finally:
        subprocess.run(['docker','rm','-f',name],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        if data.exists():
            subprocess.run([str(pg/'pg_ctl'),'-D',str(data),'-m','immediate','-w','stop'],env=env,stdout=subprocess.DEVNULL)

"""Run a locally built 0.9.4 image on a disposable loopback PG17 database.

Only Linux Docker with a host network; no registry push, no production
settings, no inherited app env, no paid service. Actual image check in CI.
"""
import argparse, asyncio, hashlib, json, os, secrets, subprocess, tempfile, time
from pathlib import Path
import asyncpg, httpx
from policy import art_rows, ART_MANIFESTS, ASSET_ROOT

ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser()
p.add_argument('--image',default='shron094:ci')
p.add_argument('--pg-bin',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--include-night234t',action='store_true',default=True)
a=p.parse_args()
pg=a.pg_bin.resolve()
port=55468
http_port=18468
password=secrets.token_hex(20)
db='shron_247_container'
dsn=f'postgresql://postgres:{password}@127.0.0.1:{port}/{db}'
env={k:os.environ[k] for k in ('PATH','HOME','LANG','LC_ALL','TMPDIR') if k in os.environ}
env.update(PGPASSWORD=password,LD_LIBRARY_PATH=str(pg.parent/'lib'))
name='shron-247-smoke-'+secrets.token_hex(5)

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
        assert health['version']=='0.9.4' and health['night230'] and health['roadContent232'] and health['content235236'] and health['marineris234w']
        assert health['buffy245'] and health['buffyNights246'] and health['buffyMarineris246']
        assert health['ownerReset211a'] is False and health['ownerReset211b'] is False
        assert client.get(url+'/').status_code==200
        manifest=json.loads((ROOT/'qa/road233/packaging.json').read_text())
        rows=manifest['files']
        if a.include_night234t:rows+=json.loads((ROOT/'qa/night234t/manifest.json').read_text())['files']
        rows+=json.loads((ROOT/'qa/release234w/private_assets.json').read_text())['files']
        new=art_rows({name:(ROOT/name).read_bytes() for name in ART_MANIFESTS})
        rows += [dict(file=row['path'].removeprefix(ASSET_ROOT),bytes=row['bytes'],sha256=row['sha256']) for row in new.values()]
        for row in rows:
            asset=client.get(url+'/assets/'+row['file'])
            assert asset.status_code==200 and asset.headers['content-type'].startswith('application/json' if row['file'].endswith('.json') else 'image/webp')
            assert len(asset.content)==row['bytes'] and hashlib.sha256(asset.content).hexdigest()==row['sha256']
        assert client.get(url+'/assets/road233/raw.png').status_code==404
        if a.include_night234t:assert client.get(url+'/assets/night234t/atlas.png').status_code==404
        assert client.get(url+'/assets/road235236/original.png').status_code==404
        assert client.get(url+'/assets/art243-scenes-private/master.jpg').status_code==404
        assert client.get(url+'/assets/items243-private/master.png').status_code==404
        for bad in ('master.png','BM_walk.svg','preview.patch','unknown.webp'):
            assert client.get(url+'/assets/buffy246/'+bad).status_code==404
        return {'version':'0.9.4','schema':'0005_fate201','assets':len(rows),'new_assets':len(new),'night230':True,'roadContent232':True,'buffy245':True,'buffyNights246':True,'buffyMarineris246':True,'ownerReset':False,'ready':200}

with tempfile.TemporaryDirectory(prefix='shron247-oci-') as temp:
    folder=Path(temp);data=folder/'pg';pw=folder/'pw';pw.write_text(password);pw.chmod(0o600)
    try:
        run(pg/'initdb','-D',data,'-U','postgres','--auth=scram-sha-256','--pwfile='+str(pw),'--encoding=UTF8','--locale=C',stdout=subprocess.DEVNULL)
        run(pg/'pg_ctl','-D',data,'-l',folder/'pg.log','-o',f'-h 127.0.0.1 -p {port} -c unix_socket_directories=""','-w','start',stdout=subprocess.DEVNULL)
        asyncio.run(init_db())
        pairs={'APP_ENV':'development','DATABASE_URL':dsn,'PORT':str(http_port),'BOT_TOKEN':'','WEBAPP_URL':'',
            'REDIS_URL':'unix:///tmp/shron234r-no-redis.sock','SECRET_KEY':secrets.token_hex(32),
            'GAME_DATA_AUTO_WATCH':'false','ENABLE_ADVENTURE164':'true','ENABLE_ROAD_CONTENT232':'true',
            'ENABLE_CONTENT235236':'true','ENABLE_MARINERIS234W':'true','ENABLE_BUFFY245':'true','ENABLE_BUFFY_NIGHTS246':'true','ENABLE_BUFFY_MARINERIS246':'true','ENABLE_SIEGE226':'true','ENABLE_NIGHT230':'true','FIVE_SPARKS153_ENABLED':'true',
            'ENABLE_OWNER_RESET211A':'false','ENABLE_OWNER_RESET211B':'false','ENABLE_FATE210_LAST_FERRY':'false','ENABLE_FATE213_RELIC':'false'}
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

"""Verify local compiled HTTP assets, including immutable content aliases."""
import asyncio,hashlib,json,os
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[2]
assert os.environ.get('APP_ENV')=='development'
from app.main import app,static_dist
async def main():
    assert static_dist is not None
    refs=json.loads((static_dist/'.vite/content-assets147.json').read_text())
    rows=[]
    for name in ('qa/road233/packaging.json','qa/night234t/manifest.json','qa/release234w/private_assets.json'):
        rows+=json.loads((ROOT/name).read_text())['files']
    assert len({r['file'] for r in rows})==len(rows)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://local.invalid',trust_env=False) as client:
        assert (await client.get('/')).status_code==200
        n_alias=0
        for row in rows:
            path='assets/'+row['file']
            r=await client.get('/'+path)
            assert r.status_code==200 and r.headers['content-type'].startswith('image/webp')
            assert len(r.content)==row['bytes'] and hashlib.sha256(r.content).hexdigest()==row['sha256'],path
            # Verify indexed alias only where configured; ordinary paths still
            # revalidate and never advertise stale immutable content.
            if digest:=refs.get(path):
                r=await client.get(f'/assets/by-content/{digest}/{path}')
                assert r.status_code==200 and r.headers['cache-control']=='public, max-age=31536000, immutable'
                assert hashlib.sha256(r.content).hexdigest()==row['sha256']
                n_alias+=1
        for bad in ('/assets/road233/raw.png','/assets/night234t/atlas.png','/assets/art239-private/master.png','/assets/art243-scenes-private/master.jpg','/assets/items243-private/master.png','/assets/by-content/'+('0'*24)+'/assets/art239-private/cuckoo_02.webp'):
            assert (await client.get(bad)).status_code==404,bad
    print(json.dumps({'ordinaryExact':len(rows),'contentAddressedExact':n_alias,'bytes':sum(r['bytes'] for r in rows),'invalidOriginalsAbsent':True}))
if __name__=='__main__':asyncio.run(main())

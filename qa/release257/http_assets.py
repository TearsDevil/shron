"""Exact local 250/257 derivatives and immutable cache proof. No network or deploy."""
import asyncio,hashlib,json,os
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[2]
assert os.environ.get('APP_ENV')=='development'
from app.main import app,static_dist
async def main():
    from app.core.game_data import game_data_manager
    await game_data_manager.reload(trigger="qa254-assets")
    manifests=[json.loads((ROOT/f).read_text()) for f in ('qa/art254/manifest.json','qa/story257/manifest.json','qa/ui257/manifest.json')]; rows=[r for m in manifests for r in m['files']]; assert all(m['approvedForPublic'] is False and m['count']==len(m['files']) for m in manifests)
    refs=json.loads((static_dist/'.vite/content-assets147.json').read_text())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://local.invalid',trust_env=False) as c:
        home=await c.get('/');assert home.status_code==200
        health=await c.get('/health');assert health.status_code==200 and health.json()['version']=='0.9.5'
        for row in rows:
            path='assets/'+row['file'];assert path in refs,path
            for url in ('/'+path,'/assets/by-content/'+refs[path]+'/'+path):
                res=await c.get(url)
                assert res.status_code==200 and res.headers['content-type'].startswith('image/webp'),(url,res.status_code)
                assert len(res.content)==row['bytes'] and hashlib.sha256(res.content).hexdigest()==row['sha256']
                if 'by-content' in url:assert res.headers['cache-control']=='public, max-age=31536000, immutable'
        for bad in ('/assets/items250-private/master.webp','/assets/items250-private/source.png','/assets/items250-private/original.zip','/assets/relic-story257-private/master.jpg','/assets/ui257-private/source.png','/assets/by-content/'+'0'*24+'/assets/items250-private/250_axe.webp'):
            assert (await c.get(bad)).status_code==404,bad
    print(json.dumps({'status':'PASS','directExact':len(rows),'immutableExact':len(rows),'forbiddenPaths404':6,'version':'0.9.5'}))
if __name__=='__main__':asyncio.run(main())

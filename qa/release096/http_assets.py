"""Exact closed review image direct + immutable path checks; no external access."""
import asyncio,hashlib,json,os
from pathlib import Path
import httpx
R=Path(__file__).resolve().parents[2]
assert os.environ.get('APP_ENV')=='development'
from app.main import app,static_dist
async def main():
 from app.core.game_data import game_data_manager
 await game_data_manager.reload(trigger='qa096-assets')
 manifest=json.loads((R/'qa/release096/art-manifest.json').read_text())
 refs=json.loads((static_dist/'.vite/content-assets147.json').read_text())
 async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://local.invalid',trust_env=False) as c:
  assert (await c.get('/')).status_code==200
  assert (await c.get('/health')).json()['version']==os.environ.get('SHRON_EXPECTED_VERSION','0.9.6')
  for row in manifest['files']:
   path='assets/'+row['file'];assert path in refs
   for url in ('/'+path,'/assets/by-content/'+refs[path]+'/'+path):
    res=await c.get(url);assert res.status_code==200 and res.headers['content-type'].startswith('image/webp'),(url,res.status_code)
    assert len(res.content)==row['bytes'] and hashlib.sha256(res.content).hexdigest()==row['sha256']
    if '/by-content/' in url:assert res.headers['cache-control']=='public, max-age=31536000, immutable'
  for path in ('cudgel267-private/master.png','cudgel267-private/original.zip','art371-private/mill_interior.webp','art361-private/pot_roots.webp','tikhovodie273-private/scenes/city_gate.webp'):
   assert (await c.get('/assets/'+path)).status_code==404,path
 print(json.dumps({'version':os.environ.get('SHRON_EXPECTED_VERSION','0.9.6'),'directExact':manifest['count'],'immutableExact':manifest['count'],'excludedPaths404':5}))
if __name__=='__main__':asyncio.run(main())

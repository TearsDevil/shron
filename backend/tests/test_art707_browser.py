"""Read-only signed synthetic actual runtime art checks. Before/after on same
canonical item fixtures; no actual player data, story completion or grading.
"""
import hashlib,json,os,uuid
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,Item,ItemCategory,ItemRarity
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture
ROOT=Path(__file__).resolve().parents[2]
ROWS=json.loads((ROOT/'qa/art707/runtime-assets.json').read_text())['items']
CANON={r['id']:r for r in ROWS}
BASELINE=os.environ.get('SHR707_BEFORE')=='1'

def test_art707_exact_bytes():
    if BASELINE:pytest.skip('Before screenshot run: approved art not installed')
    p=ROOT/'frontend/public/assets/art707-approved';assert {f.name for f in p.iterdir()}=={r['id']+'.webp' for r in ROWS}
    assert sum(r['bytes'] for r in ROWS)==228760
    for r in ROWS:
        raw=(ROOT/r['path']).read_bytes();assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']

@pytest.mark.parametrize('width,height,scale',[(390,844,100),(320,430,200)])
async def test_art707_native_views(test_client,fresh_hut_per_test,monkeypatch,width,height,scale):
    if BASELINE and width!=390:pytest.skip('Only paired 390 baseline; 320 extra accessibility after')
    chrome=os.environ.get('SHRON246_CHROME');out=os.environ.get('SHRON246_UI_OUT')
    if not chrome or not out:pytest.skip('Isolated Chromium not configured')
    from playwright.async_api import async_playwright
    monkeypatch.setattr(settings,'app_env','development');monkeypatch.setattr(settings,'bot_token','123456:TEST_BOT_TOKEN')
    client,sessions=test_client;hero,headers=await make_hero(client,sessions,roads=8,hp=85);signed=await signed_fixture(sessions,hero)
    types={'cudgel_binding266':ItemCategory.QUEST,'riddle_night_ward':ItemCategory.RIDDLE}
    ids={}
    async with sessions() as db:
        ch=await db.get(Character,hero)
        for code in CANON:
            ident=uuid.uuid4();ids[code]=str(ident)
            db.add(Item(id=ident,owner_char_id=hero,hut_id=ch.hut_id,template_code=code,category=types.get(code,ItemCategory.RESOURCE),quantity=1,rarity=ItemRarity.COMMON,genetics={}))
        await db.commit()
    async def snapshot_rows():
        async with sessions() as db:
            rs=(await db.scalars(select(Item).where(Item.owner_char_id==hero).order_by(Item.id))).all()
            return [(str(i.id),i.template_code,i.quantity,i.durability,i.max_durability,i.genetics,i.equipped_slot) for i in rs]
    before=await snapshot_rows()
    res=await client.get('/hut/snapshot',headers=headers);assert res.status_code==200,res.text
    for code in CANON:assert code in res.text,code
    monkeypatch.setattr(settings,'app_env','production');port=18794;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    out=Path(out);out.mkdir(parents=True,exist_ok=True);errors=[];asset_errors=[];writes=[];rows=[];digests={}
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,width,height,signed)
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:asset_errors.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
        page.on('request',lambda r:writes.append(urlsplit(r.url).path) if r.method=='POST' and any(k in r.url for k in ('/crafting/','/inventory/','/v030/command')) else None)
        await page.goto(url,wait_until='domcontentloaded');await page.evaluate('(s)=>document.documentElement.style.setProperty("font-size",s+"%","important")',scale)
        await page.locator('footer.home button.bag').click();bag=page.locator('.ui096-inventory');await bag.wait_for()
        async def verify(loc,code,where):
            im=loc.locator('.socket>img').first;await im.wait_for();await im.evaluate('e=>e.decode()');src=await im.evaluate('e=>e.currentSrc');dims=await im.evaluate('e=>[e.naturalWidth,e.naturalHeight]')
            assert min(dims)>0;assert not await loc.locator('.atlas-cell').count();assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            if BASELINE:
                assert '/art707-approved/' not in src
                if code=='wire':assert src.endswith('iron_strip.webp') or src.endswith('iron_strip.png'),src
                elif code=='riddle_night_ward':assert src.endswith('riddle_night_ward.svg'),src
                else:assert src.startswith('data:image/svg+xml'),(code,src)
            else:
                assert src.endswith('/art707-approved/'+code+'.webp'),(code,where,src);assert dims==[512,512]
                if code not in digests:
                    r=await page.request.get(src);assert r.ok;digests[code]=hashlib.sha256(await r.body()).hexdigest();assert digests[code]==CANON[code]['sha256']
            rows.append({'id':code,'where':where,'url':src,'dimensions':dims})
        for code,ident in ids.items():
            tile=bag.locator(f'.pack-grid [data-bag-item702="{ident}"]');await tile.wait_for();await tile.scroll_into_view_if_needed();await verify(tile.locator('.goods').first,code,'bag');await tile.click()
            passport=bag.locator('[data-passport702=owner]');await passport.wait_for();await verify(passport.locator('.passport702-art .goods'),code,'passport')
            await passport.locator('.passport702-altar').scroll_into_view_if_needed();await page.screenshot(path=str(out/f'{width}-{code}.png'))
            await bag.get_by_role('button',name='Свернуть описание').click();await bag.get_by_role('button',name='Сумка',exact=True).click()
        assert not errors and not asset_errors and not writes,(errors,asset_errors,writes)
        await page.reload(wait_until='domcontentloaded');await page.locator('footer.home button.bag').click();bag=page.locator('.ui096-inventory');await bag.wait_for();tile=bag.locator(f'.pack-grid [data-bag-item702="{ids["wire"]}"]');await tile.scroll_into_view_if_needed();await verify(tile.locator('.goods').first,'wire','reload')
        assert not errors and not asset_errors and not writes,(errors,asset_errors,writes)
        await ctx.close();await browser.close()
      assert await snapshot_rows()==before
      (out/f'{width}-art707-proof.json').write_text(json.dumps({'viewport':[width,height],'scale':scale,'baseline':BASELINE,'views':rows,'servedSha256':digests,'nativeSyntheticDirected':True,'physicalTelegram':False,'errors':errors,'assetErrors':asset_errors,'writes':writes},ensure_ascii=False,indent=2))
    finally:server.should_exit=True;await run

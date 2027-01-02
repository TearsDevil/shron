"""Exact ART-710-R1 read-only artwork on actual signed bag and passport,
isolated synthetic PostgreSQL profile and Chromium, not physical Telegram."""
import hashlib,json,os,uuid
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character,Item,ItemCategory,ItemRarity
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture

ROOT=Path(__file__).resolve().parents[2]
ROW=json.loads((ROOT/'frontend/build/art710-r1-manifest.json').read_text())['items'][0]

@pytest.mark.asyncio
async def test_art710_r1_signed_item(test_client,fresh_hut_per_test,monkeypatch):
    chrome=os.environ.get('SHRON710R1_CHROME');out=os.environ.get('SHRON710R1_OUT')
    if not chrome or not out:pytest.skip('Isolated Chromium not configured')
    assert urlsplit(os.environ['SHRON_TEST_DATABASE_URL']).hostname=='127.0.0.1'
    from playwright.async_api import async_playwright
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'bot_token','123456:TEST_BOT_TOKEN')
    client,sessions=test_client;hero,headers=await make_hero(client,sessions,roads=8,hp=85);signed=await signed_fixture(sessions,hero)
    ident=uuid.uuid4()
    async with sessions() as db:
        ch=await db.get(Character,hero)
        recipe=game_data_manager.current.recipes_riddles.recipes['ember_brand']
        db.add(Item(id=ident,owner_char_id=hero,hut_id=ch.hut_id,category=ItemCategory.WEAPON,template_code='ember_brand',quantity=1,rarity=ItemRarity.COMMON,quality_score=50,durability=recipe.base_durability-1,max_durability=recipe.base_durability,genetics={'stats':dict(recipe.base_stats)}))
        await db.commit()
    async def inventory():
        async with sessions() as db:
            rows=(await db.scalars(select(Item).where(Item.owner_char_id==hero).order_by(Item.id))).all()
            return [(str(i.id),i.template_code,i.quantity,i.durability,i.max_durability,i.genetics,i.equipped_slot) for i in rows]
    before=await inventory()
    monkeypatch.setattr(settings,'app_env','production')
    port=58474;origin=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    seen=[];errors=[];bad=[];writes=[];fallback=[]
    try:
        async with async_playwright() as pw:
            for width,height,scale in [(390,844,100),(320,430,200)]:
                browser=await open_browser(pw,chrome)
                ctx,page=await page_for(browser,origin,width,height,signed)
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('response',lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
                page.on('request',lambda r:writes.append(urlsplit(r.url).path) if r.method=='POST' and any(x in r.url for x in ('/crafting/','/inventory/','/v030/command')) else None)
                await page.goto(origin,wait_until='domcontentloaded')
                await page.evaluate('(s)=>document.documentElement.style.setProperty("font-size",s+"%","important")',scale)
                bag=page.locator('.ui096-inventory')
                tile=bag.locator(f'.pack-grid [data-bag-item702="{ident}"]')
                await page.locator('footer.home button.bag').click();await bag.wait_for()
                async def check(im,where):
                    await im.wait_for();await im.evaluate('e=>e.decode()')
                    src=await im.evaluate('e=>e.currentSrc')
                    assert src.endswith('/art710-r1-approved/ember_brand.webp'),src
                    dims=await im.evaluate('e=>[e.naturalWidth,e.naturalHeight]');assert dims==[512,512]
                    r=await page.request.get(src);assert r.ok;digest=hashlib.sha256(await r.body()).hexdigest();assert digest==ROW['sha256']
                    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                    seen.append({'viewport':[width,height,scale],'where':where,'url':src,'dimensions':dims,'sha256':digest})
                await tile.wait_for();await tile.scroll_into_view_if_needed()
                await check(tile.locator('.goods .socket>img').first,'bag')
                assert not await tile.locator('.atlas-cell').count();await page.screenshot(path=str(out/f'{width}-bag.png'))
                await tile.click();passport=bag.locator('[data-passport702=owner]');await passport.wait_for()
                await check(passport.locator('.passport702-art .goods .socket>img'),'passport')
                await passport.locator('.passport702-altar').scroll_into_view_if_needed();await page.screenshot(path=str(out/f'{width}-passport.png'))
                await page.reload(wait_until='domcontentloaded')
                await page.locator('footer.home button.bag').click();await tile.wait_for();await tile.scroll_into_view_if_needed()
                await check(tile.locator('.goods .socket>img').first,'reconnect')
                if width==320:
                    # Deliberately unavailable new derivative; existing exact
                    # SVG remains response without a full atlas or held rig.
                    await page.route('**/assets/**/art710-r1-approved/ember_brand.webp',lambda r:r.abort())
                    await page.route('**/assets/art710-r1-approved/ember_brand.webp',lambda r:r.abort())
                    # Disable browser cache on route installation and remount Goods.
                    await page.reload(wait_until='domcontentloaded')
                    await page.locator('footer.home button.bag').click();await tile.wait_for();await tile.scroll_into_view_if_needed()
                    old=tile.locator('.goods .socket>img').first
                    await old.wait_for();await page.wait_for_function("(id)=>document.querySelector('[data-bag-item702=\"'+id+'\"] .goods .socket>img')?.currentSrc.includes('/0519/ember_brand.svg')",arg=str(ident))
                    await old.evaluate('e=>e.decode()')
                    fallback.append(await old.evaluate('e=>e.currentSrc'))
                    await page.screenshot(path=str(out/'320-fallback.png'))
                await ctx.close();await browser.close()
        assert not errors and not bad and not writes,(errors,bad,writes)
        assert await inventory()==before
        (out/'native-proof.json').write_text(json.dumps({'art':seen,'fallback':fallback,'sameInventory':True,'writes':writes,'errors':errors,'badAssets':bad,'syntheticDirected':True,'physicalTelegram':False},ensure_ascii=False,indent=2))
    finally:server.should_exit=True;await run

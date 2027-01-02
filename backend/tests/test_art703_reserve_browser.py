"""Signed synthetic native bag/passport views for restored exact artwork.
Art fixtures insert only test rows; relic issue uses the original owner-bound
native allocator on synthetic claims. No gameplay progression or physical iPhone.
"""
import hashlib,json,os,uuid
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,Item,ItemCategory,ItemRarity
from app.domains.world import relic284
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture

ROOT=Path(__file__).resolve().parents[2]
ROWS=json.loads((ROOT/'qa/art703-reserve/runtime-assets.json').read_text())['items']
CANON={r['id']:r for r in ROWS}

def test_exact_art703_bytes():
    root=ROOT/'frontend/public/assets/art703-approved'
    assert set(f.name for f in root.iterdir())=={r['id']+'.webp' for r in ROWS}
    for row in ROWS:
        raw=(ROOT/row['path']).read_bytes();assert len(raw)==row['bytes'];assert hashlib.sha256(raw).hexdigest()==row['sha256']
    assert sum(r['bytes'] for r in ROWS)==488102

@pytest.mark.parametrize('width,height,scale,gift',[(390,844,100,'bell'),(320,430,200,'blade')])
async def test_exact_art703_signed_bag_and_passport(test_client,fresh_hut_per_test,monkeypatch,width,height,scale,gift):
    chrome=os.environ.get('SHRON246_CHROME');out=os.environ.get('SHRON246_UI_OUT')
    if not chrome or not out:pytest.skip('Isolated Chromium not configured')
    from playwright.async_api import async_playwright
    monkeypatch.setattr(settings,'app_env','development');monkeypatch.setattr(settings,'bot_token','123456:TEST_BOT_TOKEN')
    client,sessions=test_client
    hero,headers=await make_hero(client,sessions,roads=8,hp=85)
    signed=await signed_fixture(sessions,hero)
    ids={};types={'tikh_gate_hook':ItemCategory.WEAPON,'tikh_sluice_ward':ItemCategory.ARMOR}
    async with sessions() as db:
        char=await db.get(Character,hero)
        for r in ROWS:
            code=r['id']
            if code.startswith('284_'): continue
            gear=code in types; ident=uuid.uuid4();ids[code]=str(ident)
            db.add(Item(id=ident,owner_char_id=hero,hut_id=char.hut_id,template_code=code,category=types.get(code,ItemCategory.CONSUMABLE),quantity=1,durability=23 if gear else 1,max_durability=45 if gear else 1,quality_score=40,rarity=ItemRarity.COMMON,genetics={'stats':{}}))
        await relic284.issue(db,char,{'gift':gift},'heavy',[]);ids['284_'+gift]=str(relic284.identity(hero));await db.commit()
    async def rows_snapshot():
        async with sessions() as db:
            r=(await db.scalars(select(Item).where(Item.owner_char_id==hero).order_by(Item.id))).all()
            return [(str(i.id),i.template_code,i.quantity,i.durability,i.max_durability,i.genetics,i.equipped_slot) for i in r]
    before=await rows_snapshot()
    # Public-only API projection must not publish private relic metadata; actual
    # owner view must disclose the native variant after authentic issue.
    response=await client.get("/hut/snapshot",headers=headers);assert response.status_code==200,response.text
    view=response.json()
    assert '284_'+gift in json.dumps(view,ensure_ascii=False), 'owner variant not disclosed'
    monkeypatch.setattr(settings,'app_env','production');port=18793;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    out=Path(out);out.mkdir(parents=True,exist_ok=True);errors=[];asset_errors=[];writes=[];seen=[];asset_hashes={}
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,width,height,signed)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('response',lambda r:asset_errors.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
        page.on('request',lambda r:writes.append(urlsplit(r.url).path) if r.method=='POST' and any(k in r.url for k in ('/crafting/','/inventory/','/v030/command')) else None)
        await page.goto(url,wait_until='domcontentloaded');await page.evaluate('(s)=>document.documentElement.style.setProperty("font-size",s+"%","important")',scale)
        await page.locator('footer.home button.bag').click();bag=page.locator('.ui096-inventory');await bag.wait_for()
        async def verify(loc,code,where):
            img=loc.locator('.socket>img').first;await img.wait_for();await img.evaluate('e=>e.decode()')
            src=await img.evaluate('e=>e.currentSrc');assert src.endswith('/art703-approved/'+code+'.webp'),(code,where,src)
            dims=await img.evaluate('e=>[e.naturalWidth,e.naturalHeight]');assert dims==CANON[code]['dimensions']
            assert not await loc.locator('.atlas-cell').count();assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            seen.append({'id':code,'where':where,'url':src,'dimensions':dims})
            if code not in asset_hashes:
                response=await page.request.get(src);assert response.ok
                asset_hashes[code]=hashlib.sha256(await response.body()).hexdigest();assert asset_hashes[code]==CANON[code]['sha256']
        for code,ident in ids.items():
            tile=bag.locator(f'.pack-grid [data-bag-item702="{ident}"]');await tile.wait_for();await tile.scroll_into_view_if_needed()
            await verify(tile.locator('.goods').first,code,'bag');await tile.click()
            passport=bag.locator('[data-passport702=owner]');await passport.wait_for();art=passport.locator('.passport702-art .goods');await verify(art,code,'passport')
            if code in ('rope261','tikh_sluice_ward','284_'+gift):
                await passport.locator('.passport702-altar').scroll_into_view_if_needed();await page.screenshot(path=str(out/f'{width}-{code}.png'))
            await bag.get_by_role('button',name='Свернуть описание').click();await bag.get_by_role('button',name='Сумка',exact=True).click()
        assert not errors and not asset_errors and not writes,(errors,asset_errors,writes)
        assert not any(('284_blade.webp' if gift=='bell' else '284_bell.webp') in x['url'] for x in seen)
        # Reload actual existing item at unchanged UUID; no auto-play, inventory mutation, or variant leak.
        await page.reload(wait_until='domcontentloaded');await page.locator('footer.home button.bag').click();bag=page.locator('.ui096-inventory');await bag.wait_for()
        tile=bag.locator(f'.pack-grid [data-bag-item702="{ids["284_"+gift]}"]');await tile.scroll_into_view_if_needed();await verify(tile.locator('.goods').first,'284_'+gift,'reload')
        assert not errors and not asset_errors and not writes,(errors,asset_errors,writes);await ctx.close();await browser.close()
      assert await rows_snapshot()==before,'inventory/UUID/metadata unexpectedly changed'
      (out/f'{width}-art703-proof.json').write_text(json.dumps({'viewport':[width,height],'scale':scale,'gift':gift,'views':seen,'verifiedServedSha256':asset_hashes,'nativeSyntheticDirected':True,'physicalTelegram':False,'errors':errors,'assetErrors':asset_errors,'writes':writes},ensure_ascii=False,indent=2))
    finally:server.should_exit=True;await run

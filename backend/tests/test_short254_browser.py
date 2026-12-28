"""Directed signed real mobile 042 quote: visible fee, exact affordability and receipt.
The already reached native event and its authored outcome are directed fixture
conditions; the payment and entire decision remain server-authoritative.
"""
from pathlib import Path
import os
from urllib.parse import urlsplit
import pytest
from app.core.config import settings
from app.models.game import Character
from .test_buffy246_browser import flags246,open_browser,page_for,start_server,signed_fixture
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import game_view,ok
from .test_short254 import signed_resident,seed_old_event,fixed_outcome,state,fee

@pytest.mark.asyncio
async def test_visible_exact_short_fee_254(test_client,fresh_hut_per_test,flags246,monkeypatch):
    from playwright.async_api import async_playwright
    chrome=os.environ.get('SHRON254_CHROME')
    if not chrome:pytest.skip('Isolated Chromium unavailable')
    out=Path(os.environ['SHRON254_UI_OUT']);out.mkdir(parents=True,exist_ok=True)
    client,dbs=test_client
    monkeypatch.setattr(settings,'enable_relic252',True)
    cid,h=await signed_resident(client,dbs,monkeypatch)
    await ok(client,h,await game_view(client,h),'depart:overgrown_edge')
    signed=await signed_fixture(dbs,cid)
    event='PROP_042_EVT_OE_05';action='c1'
    await seed_old_event(dbs,cid,event,7,('160_quiet_step','160_reed_coat'))
    fixed_outcome(monkeypatch,event,action,1)
    v=await game_view(client,h);assert fee(v,action)==8 and v['edge']['energy']==7
    port=18798;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    errors=[];bad=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,390,844,signed)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('response',lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
            await page.goto(url,wait_until='domcontentloaded')
            btn=page.locator('button[data-travel094-action="c1"]:visible')
            await btn.wait_for();assert await btn.is_disabled()
            assert await btn.get_by_label('8 сил').count()==1
            await page.screenshot(path=str(out/'390-short-denied.png'))
            async with dbs() as db:
                char=await db.get(Character,cid);assert char.stamina==7;char.stamina=8;await db.commit()
            await page.reload(wait_until='domcontentloaded');await btn.wait_for();assert await btn.is_enabled()
            assert await btn.get_by_label('8 сил').count()==1
            async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command') as pending:
                await btn.click()
            r=await pending.value;assert r.ok,await r.text()
            edge=(await r.json())['edge'];assert edge['energy']==0
            assert next(x['delta'] for x in edge['decisionResult163']['changes'] if x['kind']=='stamina')==-8
            await page.screenshot(path=str(out/'390-short-result.png'))
            assert not errors and not bad,(errors,bad)
            await ctx.close();await browser.close()
    finally:server.should_exit=True;await run

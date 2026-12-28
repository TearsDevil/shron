"""Real mobile UI order -> confirmation -> reserve -> cancel, isolated PostgreSQL."""
import os
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from app.core.config import settings
from .test_buffy246_browser import flags246,open_browser,page_for,start_server,signed_fixture
from .test_orders252 import seed,get
from .test_mire060 import items_by_code
from .test_package5_integration import test_client,fresh_hut_per_test

@pytest.mark.asyncio
async def test_order252_mobile(test_client,fresh_hut_per_test,flags246,monkeypatch):
    chrome=os.environ.get("SHRON252_CHROME")
    if not chrome:pytest.skip("isolated Chromium not configured")
    from playwright.async_api import async_playwright
    out=Path(os.environ["SHRON252_ORDERS_OUT"]);out.mkdir(parents=True,exist_ok=True)
    c,dbs=test_client;hero,headers=await seed(c,dbs,arm=True)
    signed=await signed_fixture(dbs,hero,known=False)
    initial=await items_by_code(dbs,hero)
    monkeypatch.setattr(settings,'app_env','production')
    port=18797;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    errors=[];bad=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,390,844,signed)
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.on("response",lambda r: bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
            await page.goto(url,wait_until="domcontentloaded")
            await page.locator("footer.home button.hut").click()
            panel=page.locator(".orders252");await panel.wait_for()
            await panel.get_by_role("button",name="Заказы общины",exact=False).click()
            dry=panel.locator('[data-order252="dry_bed"]');await dry.wait_for()
            assert "Есть 4 / нужно 1" in await dry.inner_text()
            await dry.scroll_into_view_if_needed();await page.screenshot(path=str(out/'390-offers.png'))
            await dry.get_by_role("button",name="Подготовить").click()
            assert await items_by_code(dbs,hero)==initial
            async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/hut/orders252") as pending:
                await dry.get_by_role("button",name="Подтвердить").click()
            response=await pending.value;assert response.ok,await response.text()
            await panel.get_by_text("Подготовлено.",exact=False).wait_for()
            assert (await items_by_code(dbs,hero))["rags"]==initial["rags"]-1
            await page.screenshot(path=str(out/'390-reserved.png'))
            async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/hut/orders252") as pending:
                await panel.get_by_role("button",name="Отказаться · вернуть материалы").click()
            response=await pending.value;assert response.ok,await response.text()
            await dry.wait_for()
            assert await items_by_code(dbs,hero)==initial
            assert not errors,errors
            assert not bad,bad
            assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            await ctx.close();await browser.close()
    finally:
        server.should_exit=True
        await run

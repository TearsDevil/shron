"""Directed signed mobile rendering of witnessed 250B inventory projections.
No new art asserted: only approved existing silhouettes until 250 art accepted.
"""
import asyncio, os
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character
from .test_buffy246_browser import flags246, open_browser, page_for, start_server, signed_fixture
from .test_mire060 import make_hero
from .test_package5_integration import test_client, fresh_hut_per_test

@pytest.mark.asyncio
@pytest.mark.parametrize("w,h",[(320,568),(390,844),(402,874),(430,932)])
async def test_relic_card_252_native(test_client,fresh_hut_per_test,flags246,monkeypatch,w,h):
    chrome=os.environ.get("SHRON252_CHROME")
    if not chrome: pytest.skip("isolated Chromium not configured")
    from playwright.async_api import async_playwright
    from app.domains.world import relic252
    monkeypatch.setattr(settings,"enable_relic252",True)
    p=Path(os.environ["SHRON252_RELIC_OUT"]);p.mkdir(parents=True,exist_ok=True)
    c,dbs=test_client
    hero,headers=await make_hero(c,dbs,roads=8,hp=85)
    signed=await signed_fixture(dbs,hero,known=False)
    names=[]
    # Directional synthetic prior items; actual DTO, HTTP, asset and React item card.
    async with dbs() as db:
        char=await db.get(Character,hero)
        raw=deepcopy(char.narrative)
        for code in ("250_axe","250_ward"):
            d=relic252.DATA[code];names.append(d["name"])
            item=relic252.new_item(char,code,game_data_manager.current.recipes_riddles.recipes[d["base"]])
            if code=="250_ward":
                item.equipped_slot=d["slot"]
                for _ in range(3): relic252.trigger(char,item)
            db.add(item);relic252.mutable(raw)["claims"][code]=str(item.id)
        char.narrative=raw;await db.commit()
    native=await c.get('/hut/snapshot',headers=headers)
    assert native.status_code==200,native.text
    by_name={i['name']:i for i in native.json()['me']['inventory']}
    assert "price" not in by_name[names[0]]["equipment160"]["relic252"]
    assert by_name[names[1]]["equipment160"]["relic252"]["price"]
    monkeypatch.setattr(settings,'app_env','production')
    port=18796;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    errors=[];bad=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,w,h,signed)
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.on("response",lambda r: bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
            await page.goto(url,wait_until="domcontentloaded")
            await page.locator("footer.home button.bag").click()
            bag=page.locator('[data-inventory101="bag"]');await bag.wait_for()
            for n,stage in zip(names,("quiet","awake")):
                tile=page.locator("[data-inventory101]").get_by_role("button",name=n+" ×1",exact=True)
                await tile.scroll_into_view_if_needed();await tile.click()
                details=page.locator("[data-relic252-detail]");await details.wait_for()
                text=await details.inner_text()
                if stage=="quiet":
                    assert "Тихая реликвия" in text and "Вернись" not in text and "жажда" not in text,text
                else:
                    assert "Пробудилась" in text and "Вернись" in text,text
                assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                await details.scroll_into_view_if_needed()
                await page.screenshot(path=str(p/f"{w}-{stage}.png"))
            assert not errors,errors
            assert not bad,bad
            await ctx.close();await browser.close()
    finally:
        server.should_exit=True
        await run

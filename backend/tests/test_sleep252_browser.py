"""Actual signed Chromium/PG mobile scene and sleep admission, not physical iPhone."""
import os,time
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from app.core.config import settings
from app.models.game import Character,CharacterGender,Item,ItemCategory
from app.domains.world import fate201
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view

@pytest.mark.asyncio
@pytest.mark.parametrize("width,height,gender,preset,model",[
    (320,568,CharacterGender.MALE,"preset_m_wanderer_0","male"),
    (390,844,CharacterGender.FEMALE,"preset_f_scout_0","female"),
    (402,874,CharacterGender.MALE,"preset_m_hunter_0","hunter"),
    (430,932,CharacterGender.FEMALE,"preset_f_herbalist_0","herbalist")])
async def test_sleep252_mobile_scene(test_client,fresh_hut_per_test,monkeypatch,width,height,gender,preset,model):
    chrome=os.environ.get("SHRON252_CHROME")
    if not chrome:pytest.skip("isolated Chromium not configured")
    from playwright.async_api import async_playwright
    out=Path(os.environ.get("SHRON252_SLEEP_OUT","/tmp/sleep252-proof"));out.mkdir(parents=True,exist_ok=True)
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"bot_token","123456:TEST_BOT_TOKEN")
    monkeypatch.setattr(settings,"enable_fate201",True)
    monkeypatch.setattr(settings,"enable_chronicle158",True)
    monkeypatch.setattr(settings,"fate201_secret","sleep-private-test-secret-signed-252")
    hero,headers=await make_hero(client,sessions,roads=8,hp=34)
    signed=await signed_fixture(sessions,hero)
    async with sessions() as db:
        c=await db.get(Character,hero);c.gender=gender;c.appearance={"preset":preset,"customized":True};c.stamina=23
        pr=fate201.profile(c);pr["xp"]=100;fate201.set_profile(c,pr)
        db.add(Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.WEAPON,template_code="knotted_cudgel",
                    quantity=1,durability=18,max_durability=35,quality_score=47,genetics={"custom_name":"Испытательная дубина","stats":{"dmg_max":8}}))
        await db.commit()
    monkeypatch.setattr(settings,"app_env","production")
    port=18797;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    errors=[];posts=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,width,height,signed)
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:posts.append((urlsplit(r.url).path,r.post_data)) if r.method=="POST" else None)
            await page.goto(url,wait_until="domcontentloaded")
            await page.locator(".hearth-scene.izba").wait_for()
            await page.locator(".hearth-scene .fixture.bed").click()
            dialog=page.get_by_role("dialog",name="Лежанка")
            await dialog.wait_for()
            async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/v030/command") as pending:
                await dialog.get_by_role("button",name="Спать до полного выздоровления").click()
            assert (await pending.value).ok
            await dialog.get_by_text("До пробуждения",exact=False).wait_for()
            await dialog.get_by_role("button",name="Закрыть",exact=True).click()
            sleeper=page.locator(f'.sleeper251[data-sleeper-model="{model}"]')
            await sleeper.wait_for()
            assert await page.locator(".hearth-scene > .traveller:not(.neighbor) .room182-facing").count()==0
            assert await page.locator(".hearth-scene .fixture.stove").is_disabled()
            assert await page.locator(".hearth-scene .fixture.bed").is_enabled()
            assert await page.get_by_role("button",name="Вылазка",exact=True).count()==0
            assert await page.locator(".hearth-scene .sleep-head251").evaluate("e => getComputedStyle(e).backgroundImage.includes('hero179d')")
            await page.wait_for_timeout(300)
            assert await page.locator(".progress230-notice").count()==0
            await page.screenshot(path=str(out/f"{width}-asleep.png"))
            # Floor tap must not send any command or move the avatar.
            count=len(posts)
            await page.locator(".hearth-scene").click(position={"x":width//2,"y":int(height*.65)},force=True)
            await page.wait_for_timeout(150)
            assert len(posts)==count
            # Keep bed state during a reload, display exact visual identity.
            await page.reload(wait_until="domcontentloaded");await sleeper.wait_for()
            await page.locator("footer.bed-home251").get_by_role("button",name="Снаряжение").click()
            await page.get_by_role("dialog",name="Сумка и снаряжение").wait_for()
            await page.get_by_role("button",name="Закрыть",exact=True).last.click()
            await page.get_by_role("button",name="Персонаж",exact=True).click()
            await page.get_by_role("dialog",name="Персонаж").wait_for()
            await page.get_by_role("button",name="Закрыть",exact=True).last.click()
            await page.locator("footer.bed-home251").get_by_role("button",name="Лежанка").click()
            await dialog.wait_for()
            await page.screenshot(path=str(out/f"{width}-timer.png"))
            # The sole synthetic clock alteration is equivalent to time elapsed.
            async with sessions() as db:
                c=await db.get(Character,hero)
                c.narrative={**c.narrative,"bed_sleep_until":int(time.time())-1}
                await db.commit()
            await page.reload(wait_until="domcontentloaded");await sleeper.wait_for()
            await page.locator("footer.bed-home251").get_by_role("button",name="Лежанка").click()
            async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/v030/command") as wake:
                await dialog.get_by_role("button",name="Проснуться").click()
            assert (await wake.value).ok
            await sleeper.wait_for(state="detached")
            await dialog.get_by_role("button",name="Закрыть",exact=True).click()
            await page.get_by_role("button",name="Вылазка",exact=True).wait_for()
            assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            await page.screenshot(path=str(out/f"{width}-awake.png"))
            assert not errors,errors
            await ctx.close();await browser.close()
        monkeypatch.setattr(settings,"app_env","development")
        assert not (await game_view(client,headers))["bedRest"]["sleepUntil"]
    finally:
        server.should_exit=True
        await run

@pytest.mark.asyncio
async def test_receipt252_authored_long_text_and_reward_reader(test_client,fresh_hut_per_test,monkeypatch):
    chrome=os.environ.get("SHRON252_CHROME")
    if not chrome:pytest.skip("isolated Chromium not configured")
    from playwright.async_api import async_playwright
    from copy import deepcopy
    from app.domains.world import expedition,survival
    out=Path(os.environ.get("SHRON252_SLEEP_OUT","/tmp/sleep252-proof"));out.mkdir(parents=True,exist_ok=True)
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"bot_token","123456:TEST_BOT_TOKEN")
    monkeypatch.setattr(settings,"enable_world_progression222",False)
    hero,headers=await make_hero(client,sessions,roads=8,hp=85,arm=True)
    signed=await signed_fixture(sessions,hero)
    async with sessions() as db:
        c=await db.get(Character,hero);raw=deepcopy(c.narrative)
        items=await survival.inventory(db,c)
        edge=dict(area="overgrown_edge",phase="day",visited=[],bag={},event=None,
                  journey094=dict(hpLost=0,staminaSpent=0,spent={}),stock=survival.stock(items),sick=False)
        expedition.start(raw,edge,"road:2:0",items)
        assert expedition.regions[edge["region"]]["id"]=="REG_045_ABANDONED_GRAVEYARD"
        edge.update(encounter="EVT_045_AG_01",visited=["EVT_045_AG_01"],notice="")
        c.narrative={**raw,"edge":edge}
        await db.commit()
    expected=expedition.events["EVT_045_AG_01"]["choices"][0]["outcomes"][0]["narrative"]
    monkeypatch.setattr(settings,"app_env","production")
    port=18797;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    errors=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,320,568,signed)
            page.on("pageerror",lambda e:errors.append(str(e)))
            await page.goto(url,wait_until="domcontentloaded")
            async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/v030/command") as p:
                await page.locator('[data-travel094-action="c1"]').click()
            response=await p.value;assert response.ok,await response.text()
            actual=(await response.json())["edge"]["decisionResult163"]
            assert actual["text"]==expected
            receipt=page.locator("[data-decision-result163]");await receipt.wait_for()
            scroller=receipt.get_by_role("region",name="Текст итога")
            assert await scroller.locator(".story220-prose > p").text_content()==expected
            assert await receipt.get_by_role("button",name="Прочитать итог полностью").count()==0
            track=receipt.locator(".story220-scroll-track")
            assert await track.is_visible()
            assert await scroller.evaluate("e=>e.scrollHeight>e.clientHeight")
            await page.screenshot(path=str(out/"320-receipt-start.png"))
            await scroller.evaluate("e=>e.scrollTop=e.scrollHeight")
            assert await scroller.evaluate("e=>Math.abs(e.scrollHeight-e.clientHeight-e.scrollTop)<=2")
            await page.screenshot(path=str(out/"320-receipt-end.png"))
            delta=receipt.locator(".decision163-effects button").first
            assert await delta.count()
            await delta.click()
            changes=page.get_by_role("dialog",name="Изменения после решения")
            await changes.wait_for()
            assert await changes.locator(".decision163-deltas li").count()>0
            assert expected not in (await changes.inner_text())
            await page.screenshot(path=str(out/"320-receipt-changes.png"))
            await changes.get_by_role("button",name="Закрыть итог решения").click()
            await page.reload(wait_until="domcontentloaded");await receipt.wait_for()
            assert await receipt.get_attribute("data-decision-result163")==actual["id"]
            back=page.locator('[data-travel094-action="home"]')
            await back.scroll_into_view_if_needed()
            async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/v030/command") as home_pending:
                await back.click()
            r=await home_pending.value
            assert r.ok and not (await r.json()).get("edge")
            assert not errors,errors
            await ctx.close();await browser.close()
    finally:
        server.should_exit=True
        await run

"""Directed stale-client UX on signed synthetic Chromium and real PG.
Only /health version mismatch/failure is deliberately intercepted. No real
player, forwarding request, auto-reload, or physical Telegram claim.
"""
import asyncio, os
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from app.core.config import settings
from .test_package5_integration import test_client, fresh_hut_per_test
from .test_mire060 import make_hero, game_view, ok
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture

pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")


async def fixtures(test_client,monkeypatch,*,battle=False):
    client,dbs=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"bot_token","123456:TEST_VERSION702")
    monkeypatch.setattr(settings,"enable_wisdom266",False)
    # Keep the production readiness contract coherent even when the larger
    # browser matrix sets both storage flags globally. This test does not use
    # storage; disabling its required Wisdom independently makes /health
    # correctly return 503 and invalidates the same-build comparison.
    monkeypatch.setattr(settings,"enable_storage_room648",False)
    monkeypatch.setattr(settings,"enable_personal_storage612",False)
    monkeypatch.setattr(settings,"fate201_secret","test-only-version702-isolated-fate-secret")
    cid,h=await make_hero(client,dbs,hp=100)
    signed=await signed_fixture(dbs,cid)
    if battle:
        from app.domains.combat import release560
        from app.domains.world import expedition
        # Actual normal native route and encounter. Only deterministic event
        # choice/binding scope are fixture conditions, as in native gate tests.
        for key in ("enable_card560_ambient","enable_card663_release","enable_card702_retained","enable_wisdom266"):
            monkeypatch.setattr(settings,key,True)
        monkeypatch.setattr(release560,"scope",lambda db:True)
        view=await game_view(client,h)
        view=await ok(client,h,view,"depart:road:0:0")
        original=expedition.random.choice
        def pick(rows):
            if rows and isinstance(rows[0],dict) and "id" in rows[0]:
                return next((row for row in rows if row["id"].startswith(("EVT_045_BW_","EVT_045_R1A_BW_"))),original(rows))
            return original(rows)
        monkeypatch.setattr(expedition.random,"choice",pick);monkeypatch.setattr(expedition.random,"random",lambda:0.0)
        view=await ok(client,h,view,"path:0")
        assert len(view["edge"]["card431"]["hand"])==5
        monkeypatch.setattr(settings,"enable_wisdom266",False)
        # Real admitted 5x3 session drains after admission is off; the
        # production-mode test must not leave an isolated new-admission gate
        # open (health correctly rejects that configuration).
        for key in ("enable_card560_ambient","enable_card663_release","enable_card702_retained"):
            monkeypatch.setattr(settings,key,False)
    # Same actual served version in the very profile used by Chromium, not
    # a development health result substituted for production-mode readiness.
    monkeypatch.setattr(settings,"app_env","production")
    hres=await client.get("/health")
    assert hres.status_code==200 and hres.headers["cache-control"].find("no-store")>=0,hres.text
    version=hres.json()["version"]
    return cid,h,signed,version


def chrome_path():
    chrome=os.environ.get("SHRON246_CHROME")
    if not chrome:pytest.skip("Isolated Chromium not configured")
    return chrome


async def native_health_mock(ctx,actual):
    mode={"state":None};reads=[];writes=[];nav=[]
    async def health(route):
        req=route.request
        reads.append({"method":req.method,"authorization":req.headers.get("authorization")})
        if mode["state"] is None:
            await route.continue_()
        elif mode["state"]=="unavailable":
            await route.fulfill(status=503,json={"detail":"offline synthetic"})
        elif mode["state"]=="invalid":
            await route.fulfill(status=200,json={"status":"warming","version":"0.9.99"})
        else:
            await route.fulfill(status=200,json={"status":"ok","version":mode["state"]})
    await ctx.route("**/health",health)
    return mode,reads,writes,nav


async def signal(page,kind):
    await page.evaluate("(kind)=>{for(const cb of window.__events[kind]||[])cb();}",kind)


async def await_count(reads,minimum):
    for _ in range(100):
        if len(reads)>=minimum:return
        await asyncio.sleep(.05)
    assert len(reads)>=minimum,reads


@pytest.mark.asyncio
async def test_version_notice_foreground_settings_modal_offline_and_failure(test_client,monkeypatch):
    chrome=chrome_path();from playwright.async_api import async_playwright
    cid,h,signed,version=await fixtures(test_client,monkeypatch)
    port=int(os.environ.get("SHRON_VERSION702_PORT","18797"));url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,390,844,signed)
        mode,reads,writes,nav=await native_health_mock(ctx,version)
        page.on("request",lambda r:writes.append(urlsplit(r.url).path) if r.method=="POST" else None)
        page.on("framenavigated",lambda frame:nav.append(frame.url) if frame==page.main_frame else None)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        await page.goto(url,wait_until="domcontentloaded")
        bag=page.locator("footer.home button.bag");await bag.wait_for()
        await await_count(reads,1)
        music=page.get_by_role("button",name="Настроить звук")
        await music.click()
        versions=page.locator("[data-versions702]")
        await versions.get_by_text(f"Клиент {version} · Сервер {version}").wait_for()
        assert await versions.get_by_role("button",name="Перезагрузить игру").count()==0
        await page.get_by_role("slider",name="Музыка").fill("37")
        assert await page.get_by_role("slider",name="Музыка").input_value()=="37"
        baseline_writes=list(writes)
        await page.get_by_role("button",name="Готово",exact=True).click()
        assert await page.locator(".version702-toast").count()==0
        # An active modal must suppress a confirmed mismatch.
        await bag.click();await page.locator("[data-inventory101]").wait_for()
        base=len(reads)
        await signal(page,"deactivated");await page.evaluate("window.dispatchEvent(new Event('focus'))")
        await page.wait_for_timeout(250)
        assert len(reads)==base
        mode["state"]="0.9.99.1";await signal(page,"activated");await await_count(reads,base+1)
        await page.wait_for_timeout(250)
        assert await page.locator(".version702-toast").count()==0
        await page.locator("[data-inventory101]").get_by_role("button",name="Закрыть",exact=True).click()
        await page.locator(".version702-toast").wait_for(state="visible")
        await music.click()
        await versions.get_by_text(f"Клиент {version} · Сервер 0.9.99.1").wait_for()
        reload=versions.get_by_role("button",name="Перезагрузить игру")
        assert await reload.is_enabled()
        # Never trigger real reload; it is explicit and the browser stays.
        out=Path(os.environ["SHRON246_UI_OUT"]);out.mkdir(parents=True,exist_ok=True)
        await versions.scroll_into_view_if_needed();await page.screenshot(path=str(out/"version702-settings-mismatch.png"))
        await page.get_by_role("button",name="Готово",exact=True).click()
        assert await page.locator(".version702-toast").count()==0
        base=len(reads);await signal(page,"deactivated");await signal(page,"activated");await await_count(reads,base+1)
        await page.wait_for_timeout(250);assert await page.locator(".version702-toast").count()==0
        # An unavailable or not-ready health is not evidence of mismatch.
        mode["state"]="unavailable";base=len(reads)
        await signal(page,"deactivated");await signal(page,"activated");await await_count(reads,base+1)
        await music.click();await versions.get_by_text("Нет связи",exact=False).wait_for()
        assert await versions.get_by_role("button",name="Перезагрузить игру").count()==0
        mode["state"]="invalid";base=len(reads)
        await signal(page,"deactivated");await signal(page,"activated");await await_count(reads,base+1)
        await versions.get_by_text("Нет связи",exact=False).wait_for()
        assert await versions.get_by_role("button",name="Перезагрузить игру").count()==0
        # Actual browser offline: no health requests on activation or focus.
        await ctx.set_offline(True);await page.wait_for_timeout(150)
        base=len(reads);await signal(page,"deactivated");await signal(page,"activated")
        await page.evaluate("window.dispatchEvent(new Event('focus'))")
        await page.wait_for_timeout(250);assert len(reads)==base
        assert await versions.get_by_role("button",name="Перезагрузить игру").count()==0
        mode["state"]=version;await ctx.set_offline(False);await await_count(reads,base+1)
        await versions.get_by_text(f"Клиент {version} · Сервер {version}").wait_for()
        assert writes==baseline_writes,writes
        # Begin a real native home command and delay only its HTTP delivery
        # in the isolated browser. A third genuine stale-version sample must
        # stay silent while the action is pending.
        await page.get_by_role("button",name="Готово",exact=True).click()
        await page.locator(".music-key[data-safe-reload702]").wait_for()
        pending=asyncio.Event();release=asyncio.Event()
        async def slow_native(route):
            if route.request.method=="POST":
                pending.set();await release.wait()
            await route.continue_()
        await ctx.route("**/v030/command",slow_native)
        await page.locator("[data-goal-fixture141='stove']").click()
        await asyncio.wait_for(pending.wait(),5)
        mode["state"]="0.9.98";base=len(reads)
        await signal(page,"deactivated");await signal(page,"activated");await await_count(reads,base+1)
        await page.wait_for_timeout(400);assert await page.locator(".version702-toast").count()==0
        release.set()
        await page.wait_for_timeout(350)
        assert len(nav)==1,nav
        assert all(r["method"]=="GET" and r["authorization"] is None for r in reads)
        assert not any(p=="/health" for p in writes)
        assert not errors,errors
        await ctx.close();await browser.close()
    finally:server.should_exit=True;await run


@pytest.mark.asyncio
async def test_version_mismatch_suppressed_in_actual_pinned_battle(test_client,monkeypatch):
    chrome=chrome_path();from playwright.async_api import async_playwright
    cid,h,signed,version=await fixtures(test_client,monkeypatch,battle=True)
    port=int(os.environ.get("SHRON_VERSION702_PORT","18797"));url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    client,_=test_client
    before=await game_view(client,h)
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,320,430,signed)
        mode,reads,writes,nav=await native_health_mock(ctx,version)
        mode["state"]="0.9.99"
        page.on("request",lambda r:writes.append(urlsplit(r.url).path) if r.method=="POST" else None)
        page.on("framenavigated",lambda frame:nav.append(frame.url) if frame==page.main_frame else None)
        await page.goto(url,wait_until="domcontentloaded")
        # The real persisted native card battle is the visible screen.
        await page.get_by_role("button",name="Конец хода").wait_for()
        await await_count(reads,1);await page.wait_for_timeout(200)
        assert await page.locator(".version702-toast").count()==0
        assert await page.get_by_role("button",name="Настроить звук").count()==0
        base=len(reads);await signal(page,"deactivated");await signal(page,"activated");await await_count(reads,base+1)
        assert await page.locator(".version702-toast").count()==0
        assert len(nav)==1 and "/v030/command" not in writes
        assert all(r["method"]=="GET" and r["authorization"] is None for r in reads)
        after=await game_view(client,h);assert after["revision"]==before["revision"] and after["edge"]["card431"]==before["edge"]["card431"]
        await ctx.close();await browser.close()
    finally:server.should_exit=True;await run


@pytest.mark.asyncio
async def test_version_status_short_large_text(test_client,monkeypatch):
    chrome=chrome_path();from playwright.async_api import async_playwright
    cid,h,signed,version=await fixtures(test_client,monkeypatch)
    port=int(os.environ.get("SHRON_VERSION702_PORT","18797"));url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,320,430,signed)
        mode,reads,writes,nav=await native_health_mock(ctx,version)
        mode["state"]="0.9.99.1"
        page.on("framenavigated",lambda frame:nav.append(frame.url) if frame==page.main_frame else None)
        await page.goto(url,wait_until="domcontentloaded")
        await page.locator("footer.home button.bag").wait_for()
        await page.evaluate("document.documentElement.style.fontSize='200%'")
        await page.get_by_role("button",name="Настроить звук").click()
        versions=page.locator("[data-versions702]")
        reload=versions.get_by_role("button",name="Перезагрузить игру")
        await versions.get_by_text(f"Клиент {version} · Сервер 0.9.99.1").wait_for()
        await reload.scroll_into_view_if_needed();assert await reload.is_enabled()
        box=await reload.bounding_box();assert box and box["height"]>=44 and box["x"]>=0 and box["x"]+box["width"]<=320 and box["y"]>=0 and box["y"]+box["height"]<=430,box
        assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        out=Path(os.environ["SHRON246_UI_OUT"]);out.mkdir(parents=True,exist_ok=True)
        await page.screenshot(path=str(out/"version702-short200-mismatch.png"))
        assert len(nav)==1
        await ctx.close();await browser.close()
    finally:server.should_exit=True;await run

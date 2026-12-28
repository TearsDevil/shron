"""Actual signed mobile relic decisions: directed prerequisites, not random loot."""
import json, os, time
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character
from app.domains.world import relic252 as r, expedition
from .test_buffy246_browser import flags246, open_browser, page_for, start_server, signed_fixture
from .test_mire060 import make_hero, game_view, ok, command
from .test_package5_integration import test_client, fresh_hut_per_test

@pytest.mark.asyncio
@pytest.mark.parametrize("w,h,code,branch,final,initial,intermediate,terminal",[
    (320,568,"250_axe","a","free","253_dead_queue","253_dead_queue","253_last_supper"),
    (390,844,"250_boots","b","free","253_sleeping_postman",None,"253_letter_road"),
    (402,874,"250_ward","a","free","255_empty_hearth","253_domovoi_family",None),
    (430,932,"250_shield","leave",None,"253_cemetery_gate",None,None),
])
async def test_relic_art257_signed_native(test_client,fresh_hut_per_test,flags246,monkeypatch,w,h,code,branch,final,initial,intermediate,terminal):
    chrome=os.environ.get("SHRON257_CHROME")
    if not chrome:pytest.skip("Local isolated compiled Chromium candidate required")
    from playwright.async_api import async_playwright
    out=Path(os.environ["SHRON257_STORY_OUT"]);out.mkdir(parents=True,exist_ok=True)
    for k in ("enable_relic252","enable_fate201","enable_equipment160"):
        monkeypatch.setattr(settings,k,True)
    monkeypatch.setattr(expedition.saga,"offer",lambda *a,**k: [])
    monkeypatch.setattr(expedition.progression222,"trace_event",lambda *a,**k:None)
    client,dbs=test_client
    hero,headers=await make_hero(client,dbs,roads=10,arm=True,hp=100)
    signed=await signed_fixture(dbs,hero)
    reg=r.REGIONS[code];idx=next(i for i,row in enumerate(expedition.regions) if row["id"]==reg)
    async with dbs() as db:
        ch=await db.get(Character,hero);raw=deepcopy(ch.narrative);ledger=r.mutable(raw)
        ledger["counts"][reg]=2;ledger["pending"][reg]=code
        if final:
            item=r.new_item(ch,code,game_data_manager.current.recipes_riddles.recipes[r.DATA[code]["base"]])
            for _ in range(3):r.trigger(ch,item)
            ledger["claims"][code]=str(item.id)
            db.add(item)
        ch.narrative=raw;await db.commit()
    state=await ok(client,headers,await game_view(client,headers),f"depart:road:{idx}:0")
    state=await ok(client,headers,state,f"path:{idx}")
    assert state["edge"]["event"]["id"]==code
    root="/assets/relic-story257-private/"
    assert state["edge"]["event"]["art165"]["src"]==root+initial+".webp"
    monkeypatch.setattr(settings,"app_env","production")
    port=18794;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    errors=[];bad=[];requests=[];metrics=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,w,h,signed)
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.on("response",lambda rr:bad.append([rr.status,urlsplit(rr.url).path]) if "/assets/" in rr.url and rr.status>=400 else None)
            page.on("request",lambda rr:requests.append(urlsplit(rr.url).path) if root in rr.url else None)
            async def scene(label,expected,t):
                if expected:
                    src=root+expected+".webp"
                    node=page.locator('.art165[data-art165-src='+json.dumps(src)+'][data-art165-ready]').first
                    await node.wait_for()
                    info=await node.locator("img").first.evaluate('e=>({w:e.naturalWidth,h:e.naturalHeight,fit:getComputedStyle(e).objectFit})')
                    assert info=={"w":639,"h":800,"fit":"contain"},info
                    metrics.append(dict(label=label,src=src,ms=round((time.perf_counter()-t)*1000),**info))
                else:
                    await page.locator('.travel094').wait_for()
                    await page.locator('.art165[data-relic-story257-art]').first.wait_for(state="detached")
                    if label in ("choice","resumed") and final:
                        neutral=page.locator(".travel094 .event095 figure img").first
                        await neutral.wait_for()
                        await neutral.evaluate("i=>i.decode()")
                        assert await neutral.evaluate("i=>i.naturalWidth>0")
                    metrics.append({"label":label,"src":None})
                assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                await page.screenshot(path=str(out/f"{w}-{label}.png"))
            t=time.perf_counter();await page.goto(url,wait_until="domcontentloaded");await scene("start",initial,t)
            await page.get_by_role("button",name="Увеличить иллюстрацию").first.click()
            await page.locator("dialog.art165-reader[open]").wait_for()
            await page.locator("dialog.art165-reader img").evaluate("i=>i.decode()")
            await page.screenshot(path=str(out/f"{w}-expanded.png"))
            await page.get_by_role("button",name="Закрыть иллюстрацию").click()
            assert len(set(requests))==1,requests
            if w==390:
                async def memory_sample(cycle):
                    m=await page.evaluate("""()=>({dom:document.querySelectorAll("*").length,images:document.images.length,decoded:[...document.images].filter(i=>i.complete&&i.naturalWidth>0).length,canvases:document.querySelectorAll("canvas").length,heap:performance.memory?.usedJSHeapSize??null,readers:document.querySelectorAll("dialog.art165-reader[open]").length})""")
                    return {"cycle":cycle,**m,"requests":len(requests)}
                samples=[await memory_sample(0)]
                for cycle in range(1,6):
                    await page.get_by_role("button",name="Увеличить иллюстрацию").first.click()
                    await page.locator("dialog.art165-reader[open] img").evaluate("i=>i.decode()")
                    await page.get_by_role("button",name="Закрыть иллюстрацию").click()
                    await page.locator("dialog.art165-reader").wait_for(state="detached")
                    samples.append(await memory_sample(cycle))
                assert max(s["dom"] for s in samples)-min(s["dom"] for s in samples)<=10,samples
                assert len({s["images"] for s in samples})==1 and all(s["readers"]==0 for s in samples),samples
                assert len(set(requests))==1,requests
                (out/"viewer-cycles.json").write_text(json.dumps(samples,indent=2)+"\n")
            async def choose(id,label):
                btn=page.locator("button[data-travel094-action="+json.dumps(r.PREFIX+id)+"]:visible").first
                time0=time.perf_counter()
                async with page.expect_response(lambda rr:rr.request.method=="POST" and urlsplit(rr.url).path=="/v030/command") as pending:
                    await btn.scroll_into_view_if_needed();await btn.click()
                rr=await pending.value;assert rr.ok,await rr.text()
                result=await rr.json()
                await scene(label,intermediate if label=="choice" else terminal,time0)
                return result
            before=state
            state=await choose(branch,"choice")
            if final:
                assert r.DATA[code]["paths"][branch][1] in state["edge"]["event"]["description"]
                if state["edge"]["event"]["description"]==state["edge"]["decisionResult163"]["text"]:
                    assert await page.locator('.travel207-story').count()==0
                    assert await page.locator('[data-decision-result163]').count()==1
                t=time.perf_counter();await page.reload(wait_until="domcontentloaded");await scene("resumed",intermediate,t)
                before=state;state=await choose(final,"final")
                assert state["edge"]["decisionResult163"]["text"].startswith(r.DATA[code]["paths"][branch][2])
                assert bool(state["edge"]["decisionResult163"].get("art165"))==bool(terminal)
                t=time.perf_counter();await page.reload(wait_until="domcontentloaded");await scene("reloaded",terminal,t)
                assert (await game_view(client,headers))["edge"]["decisionResult163"]==state["edge"]["decisionResult163"]
                stale=await command(client,headers,before["revision"],r.PREFIX+final)
                assert stale.status_code==200 and stale.json()["edge"]["decisionResult163"]==state["edge"]["decisionResult163"]
            else:
                assert "оставляешь" in state["edge"]["decisionResult163"]["text"]
                assert not state["edge"]["decisionResult163"].get("art165")
            allowed={m["src"] for m in metrics if m.get("src")}
            assert all(any(p.endswith(a) for a in allowed) for p in requests),(requests,allowed)
            assert not errors,errors;assert not bad,bad
            await ctx.close();await browser.close()
        (out/f"{w}.json").write_text(json.dumps(dict(width=w,code=code,requests=requests,metrics=metrics,errors=errors,failedAssets=bad),ensure_ascii=False,indent=2)+"\n")
    finally:server.should_exit=True;await run

@pytest.mark.asyncio
async def test_relic_art257_no_startup_preload_and_failed_asset_fallback(test_client,fresh_hut_per_test,flags246,monkeypatch):
    chrome=os.environ.get("SHRON257_CHROME")
    if not chrome:pytest.skip("Local isolated compiled Chromium candidate required")
    from playwright.async_api import async_playwright
    out=Path(os.environ["SHRON257_STORY_OUT"]);out.mkdir(parents=True,exist_ok=True)
    monkeypatch.setattr(settings,"enable_relic252",True)
    monkeypatch.setattr(expedition.saga,"offer",lambda *a,**k: [])
    monkeypatch.setattr(expedition.progression222,"trace_event",lambda *a,**k:None)
    client,dbs=test_client;hero,headers=await make_hero(client,dbs,roads=10,arm=True,hp=100)
    signed=await signed_fixture(dbs,hero);code="250_axe";reg=r.REGIONS[code]
    idx=next(i for i,row in enumerate(expedition.regions) if row["id"]==reg)
    async with dbs() as db:
        ch=await db.get(Character,hero);raw=deepcopy(ch.narrative);ledger=r.mutable(raw)
        ledger["counts"][reg]=2;ledger["pending"][reg]=code;ch.narrative=raw
        await db.commit()
    monkeypatch.setattr(settings,"app_env","production")
    port=18794;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    requests=[];errors=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,390,844,signed)
            page.on("pageerror",lambda e: errors.append(str(e)))
            dirpath="/assets/relic-story257-private/"
            page.on("request",lambda rr:requests.append(urlsplit(rr.url).path) if dirpath in rr.url else None)
            await page.goto(url,wait_until="domcontentloaded")
            await page.locator("footer.home button.bag").wait_for()
            await page.wait_for_timeout(500)
            assert requests==[]
            # The next encounter is authoritatively admitted by the existing road API.
            state=await ok(client,headers,await game_view(client,headers),f"depart:road:{idx}:0")
            state=await ok(client,headers,state,f"path:{idx}")
            src=dirpath+"253_widow_yard.webp"
            assert state["edge"]["event"]["art165"]["src"]==src
            await page.route("**"+src,lambda rt:rt.abort("failed"))
            await page.reload(wait_until="domcontentloaded")
            node=page.locator('.art165[data-art165-src='+json.dumps(src)+'][data-art165-fallback][data-art165-ready]').first
            await node.wait_for()
            fallback=await node.locator("img").first.evaluate('i=>({src:i.currentSrc,w:i.naturalWidth,h:i.naturalHeight})')
            assert fallback["w"]>0 and fallback["h"]>0 and not fallback["src"].endswith(src)
            assert requests and all(p.endswith(src) for p in requests)
            await page.get_by_role("button",name="Увеличить иллюстрацию").first.click()
            assert await page.locator("dialog.art165-reader[open] img").evaluate("i=>i.naturalWidth>0")
            await page.get_by_role("button",name="Закрыть иллюстрацию").click()
            await page.screenshot(path=str(out/"390-fallback.png"))
            assert not errors,errors
            await ctx.close();await browser.close()
        (out/"fallback.json").write_text(json.dumps(dict(width=390,startupRequests=0,admittedRequests=requests,fallback=fallback,errors=errors),indent=2)+"\n")
    finally:server.should_exit=True;await run

"""Targeted change-only P4 signed real PostgreSQL and Chromium proof.
Prior native P3 mobile matrix remains separate; no natural-route or device claim.
"""
from pathlib import Path
import os
import pytest
from app.core.config import settings
from app.domains.combat import mire_card714 as combat
from app.domains.world import fate200
from app.models.game import Character,User
from .test_mire063 import isolated,get,post,run
from .test_mire_card714 import public_tactics
from .test_mire_card714_p3 import start
from .test_mire_card714_p4 import fixture
from .test_package5_integration import test_client,fresh_hut_per_test,_build_signed_init_data
from .test_buffy246_browser import open_browser,page_for,start_server

@pytest.mark.asyncio
@pytest.mark.parametrize("magic,width,height,scale,seed",[
 ("ash_edge",390,844,100,1),
 ("knot_guard",320,320,200,2),
])
async def test_p4_explicit_incantation_mobile(isolated,fresh_hut_per_test,monkeypatch,magic,width,height,scale,seed):
    if not os.getenv("SHRON_P4_UI_CHROME") or not os.getenv("SHRON_P4_UI_OUT"):pytest.skip("Explicit signed Chromium required")
    from playwright.async_api import async_playwright
    c,ss=isolated
    cid,h,wid=await fixture(c,ss,monkeypatch,spell=magic)
    monkeypatch.setattr(settings,"enable_wisdom266",True)
    spec=fate200.INCANTATIONS[magic]
    async with ss() as db:
        hero=await db.get(Character,cid)
        tg=(await db.get(User,hero.user_id)).tg_id
    signed=_build_signed_init_data(tg,"P4",settings.bot_token)
    v=await start(c,h,monkeypatch,seed=seed)
    assert v[combat.KEY]["version"]==combat.VERSION4
    if magic=="knot_guard":v=await run(c,h,v,"card_mire_end")
    wisdom=(await c.get("/v030/wisdom266",headers=h)).json()
    assert not any(x["id"]=="card_mire_magic714" for x in wisdom["rules"])
    # Only disclosed public hand/intent. No inserted card or forced result.
    for _ in range(36):
        cap=v[combat.KEY]
        ready=next((r for r in cap["hand"] if r["enabled"] and r.get("magicCode")==magic and r.get("castAction")),None)
        if ready:break
        # Tactical churn to reveal a ready native spell; approach fixture only.
        action=public_tactics(v)
        if action=="card_mire_retreat":pytest.fail("Directed test seed exhausted without a safe ready spell")
        v=await run(c,h,v,action)
    assert ready, "No ready spell in public retained hand"
    assert ready["sourceUUID"]==str(wid) and ready["sourceRole"]=="magic"
    assert ready["castAction"]=="card_mire_cast_"+combat.ALPHABET[int(ready["id"])]
    out=Path(os.environ["SHRON_P4_UI_OUT"]);out.mkdir(parents=True,exist_ok=True)
    tag=f"{magic}-{width}x{height}-{scale}"
    monkeypatch.setattr("app.api.ws_hut.AsyncSessionLocal",ss)
    server,task=await start_server(18897)
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,os.environ["SHRON_P4_UI_CHROME"])
        ctx,page=await page_for(browser,"http://127.0.0.1:18897",width,height,signed)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        writes=[];page.on("request",lambda r:writes.append(r.post_data_json) if r.method=="POST" and r.url.endswith("/v063/mire/command") else None)
        await page.goto("http://127.0.0.1:18897",wait_until="domcontentloaded")
        await page.evaluate("(n)=>document.documentElement.style.setProperty('font-size',n+'%','important')",scale)
        shell=page.get_by_role("dialog",name="Схватка в пути");await shell.wait_for()
        assert await shell.get_attribute("data-mire-p4")=="true"
        hand=shell.locator(".card405-hand button")
        assert await hand.count()==len(cap["hand"])<=5
        await shell.locator('[data-canonical523="bog_wraith"]').wait_for()
        await shell.locator('[data-actual-hero681]:not([data-actual-hero681="neutral"])').wait_for()
        async def snap(name):
            await page.wait_for_timeout(300)
            assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            await page.screenshot(path=str(out/f"{tag}-{name}.png"))
        # Check face labels and every actual numeric row; material name is
        # the exact server-provided detail, not the generic 'one supply'.
        for i,row in enumerate(cap["hand"]):
            face=hand.nth(i)
            assert (await face.locator(".card497-title").inner_text()).replace("\xad","")==row["name"]
            vals=[r for r in row["preview"] if r["label"] not in ("Усилие (расход)","Силы (расход)","Розыгрыш (расход)")]
            shown=face.locator(".card497-effect")
            expected=[r for n,r in enumerate(vals) if n<2 or isinstance(r.get("value"),(str,int)) or (row.get("magicCode") and r["label"]=="Наговор")]
            assert await shown.count()==len(expected)
            for n,r in enumerate(expected):
                label=await shown.nth(n).inner_text()
                if isinstance(r.get("value"),(str,int)):assert str(r["value"]) in label
                if row.get("magicCode") and r["label"]=="Припас (расход)" and r.get("detail"):assert r["detail"] in label
        await snap("hand")
        if height>=701 and scale==100:
            geometry=await shell.locator(".card405-hand").evaluate("""el=>{const a=el.getBoundingClientRect(),pane=el.closest("main").getBoundingClientRect();return {bottom:a.bottom,paneBottom:pane.bottom,top:a.top,paneTop:pane.top}}""")
            assert geometry["bottom"]<=geometry["paneBottom"]+1 and geometry["top"]>=geometry["paneTop"]-1,geometry
        slot=next(i for i,r in enumerate(cap["hand"]) if r["id"]==ready["id"])
        face=hand.nth(slot)
        assert await face.get_attribute("data-mire-magic")==magic
        assert await face.get_attribute("data-mire-card-art")=="source"
        assert "knotted_cudgel.webp" in (await face.locator(".card497-picture>img").first.get_attribute("src"))
        await face.click()
        detail=shell.locator(".card497-road-detail")
        await detail.wait_for()
        assert ready["sourceName"] in await detail.inner_text()
        await snap("detail")
        # Opening a card or checking synchronization cannot debit a reagent.
        assert (await get(c,h))["revision"]==v["revision"]
        assert not writes
        await shell.get_by_role("button",name="Сверить бой").click()
        await page.wait_for_timeout(200)
        assert (await get(c,h))["revision"]==v["revision"]
        await face.click()
        button=shell.get_by_role("button",name="Разыграть наговор")
        # Sync may retain selected state; ensure actual card chosen.
        if not await button.count():await face.click()
        async with page.expect_response(lambda r:r.request.method=="POST" and r.request.post_data_json.get("action")==ready["castAction"]) as pending:
          await button.click()
        reply=await pending.value;assert reply.ok,await reply.text()
        after=await reply.json();receipt=after[combat.RECEIPT]["magicReceipt714"]
        assert receipt["code"]==magic and receipt["weaponUUID"]==str(wid)
        assert sum(x["quantity"] for x in receipt["materials"])==sum(spec["price"].values())
        assert after["revision"]==v["revision"]+1
        assert [x["action"] for x in writes]==[ready["castAction"]]
        await page.get_by_role("button",name="Разыграть наговор").wait_for(state="hidden")
        await snap("cast")
        await page.reload(wait_until="domcontentloaded");await shell.wait_for()
        assert (await get(c,h))["revision"]==after["revision"]
        await snap("reload")
        lesson=(await c.get("/v030/wisdom266",headers=h)).json()
        assert any(x["id"]=="card_mire_magic714" and x["status"]=="new" for x in lesson["rules"])
        skip=await c.post("/v030/wisdom266",headers=h,json={"id":"card_mire_magic714","disposition":"skipped"})
        assert skip.is_success and any(x["id"]=="card_mire_magic714" and x["status"]=="skipped" for x in skip.json()["history"])
        reread=await c.post("/v030/wisdom266",headers=h,json={"id":"card_mire_magic714","disposition":"read"})
        assert reread.is_success and any(x["id"]=="card_mire_magic714" and x["status"]=="read" for x in reread.json()["history"])
        assert (await get(c,h))["revision"]==after["revision"]
        assert not errors,errors
        await ctx.close();await browser.close()
    finally:
        server.should_exit=True;await task

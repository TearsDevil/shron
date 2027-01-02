"""Actual signed native 5x3 road combat. Synthetic prior gear/seed, not natural
campaign or physical device. All damage, receipts, inventory and turns use API."""
import asyncio,json,os
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from app.core.config import settings
from app.models.game import Character,Item,ItemCategory
from app.domains.combat import release560,road431
from app.domains.world import expedition
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view,ok,command
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture

@pytest.mark.asyncio
@pytest.mark.parametrize("width,height,scale",[(430,932,100),(320,420,200)])
async def test_card708_authoritative_motion(test_client,fresh_hut_per_test,monkeypatch,width,height,scale):
    if not (os.environ.get("SHRON708_CHROME") and os.environ.get("SHRON708_OUT")):pytest.skip("isolated browser required")
    url=os.environ["SHRON_TEST_DATABASE_URL"];assert urlsplit(url).hostname=="127.0.0.1"
    baseline=os.getenv("SHRON708_BASELINE")=="1"
    if baseline and width!=430:pytest.skip("one baseline only")
    from playwright.async_api import async_playwright
    out=Path(os.environ["SHRON708_OUT"]);out.mkdir(parents=True,exist_ok=True)
    client,sessions=test_client
    for key,val in (("app_env","development"),("bot_token","123456:TEST_BOT_TOKEN"),("enable_card560_ambient",True),("enable_card663_release",True),("enable_card702_retained",True),("five_sparks153_enabled",True)):
        monkeypatch.setattr(settings,key,val)
    monkeypatch.setattr(release560,"scope",lambda db:True)
    monkeypatch.setattr(road431.secrets,"randbits",lambda n:10)
    hero,headers=await make_hero(client,sessions,hp=65)
    signed=await signed_fixture(sessions,hero)
    async with sessions() as db:
        c=await db.get(Character,hero)
        wrap=Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.CONSUMABLE,template_code="field_wrap",quantity=1,genetics={"stats":{"heal":9}})
        db.add(wrap);await db.flush();wrap_id=wrap.id;await db.commit()
    v=await ok(client,headers,await game_view(client,headers),"depart:road:0:0")
    base=expedition.random.choice
    monkeypatch.setattr(expedition.random,"choice",lambda rows:next((r for r in rows if isinstance(r,dict) and str(r.get("id","")).startswith(("EVT_045_BW_","EVT_045_R1A_BW_"))),base(rows)))
    monkeypatch.setattr(expedition.random,"random",lambda:0.0)
    v=await ok(client,headers,v,"path:0")
    c=v["edge"]["card431"];assert c["handLimit"]==5 and c["slotsRemaining"]==3
    mark=f"{width}x{height}-{scale}";proof={"initial":c,"steps":[]}
    monkeypatch.setattr(settings,"app_env","production");port=int(os.getenv("SHRON708_TEST_PORT","18813"));origin=f"http://127.0.0.1:{port}"
    server,run=await start_server(port)
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,os.environ["SHRON708_CHROME"]);ctx,page=await page_for(browser,origin,width,height,signed)
        errors=[];writes=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:writes.append(r.post_data_json) if r.method=="POST" and urlsplit(r.url).path=="/v030/command" else None)
        await page.add_init_script("""window.__fx708=[];let seen=new WeakMap();addEventListener('DOMContentLoaded',()=>new MutationObserver(()=>{for(let e of document.querySelectorAll('[data-card-feedback708],[data-card-play708],[data-card-turn708],[data-card-defeat708],[data-card-guard708],[data-heal687],[data-drawn702=true],[data-exchange667]')){let signature=[...e.attributes].filter(a=>a.name.includes('708')||a.name==='data-heal687'||a.name==='data-drawn702'||a.name==='data-exchange667').map(a=>a.name+'='+a.value).join('|');if(seen.get(e)!==signature){seen.set(e,signature);__fx708.push(signature)}}}).observe(document.documentElement,{subtree:true,childList:true,attributes:true}));""")
        await page.goto(origin,wait_until="domcontentloaded")
        await page.evaluate("(n)=>document.documentElement.style.setProperty('font-size',n+'%','important')",scale)
        shell=page.get_by_role("dialog",name="Схватка в пути")
        await shell.wait_for()
        for _ in range(20):
            if await shell.locator(".card405-hand button").count()==5:break
            await page.wait_for_timeout(100)
        assert await shell.locator(".card405-hand button").count()==5
        async def geometry():
            assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            for button in (shell.get_by_role("button",name="Конец хода"),shell.get_by_role("button",name="Отступить"),shell.get_by_role("button",name="Сверить бой")):
                r=await button.bounding_box();assert r and r["x"]>=-1 and r["x"]+r["width"]<=width+1 and r["y"]>=0 and r["y"]+r["height"]<=height+1,r
        await geometry();await page.screenshot(path=str(out/f"{mark}-initial.png"))
        if not baseline:
            badges=shell.locator(".card405-hand [data-category711] img")
            assert await badges.count()==5
            for badge in await badges.all():
                assert await badge.evaluate("async e=>{await e.decode();return e.naturalWidth===96&&e.naturalHeight===96}")
                r=await badge.bounding_box();assert r and 0<r["width"]<=26 and r["x"]>=0 and r["x"]+r["width"]<=width+1,r
        if os.getenv("SHRON712_ONLY")=="1":
            # Use a naturally admitted native fight but stop before playing a
            # card. Curse is verified as a file, not opened as a new ability.
            dodge=shell.locator('[data-category711="dodge"]').first
            await dodge.wait_for()
            actual_bg=await dodge.evaluate("e=>getComputedStyle(e).backgroundImage")
            assert "rgb(73, 57, 42)" in actual_bg and "rgb(32, 25, 17)" in actual_bg,actual_bg
            warm=shell.locator('[data-category711="tactical"]').first
            assert "rgb(215, 185, 136)" in await warm.evaluate("e=>getComputedStyle(e).backgroundImage")
            assets=await page.evaluate("""async()=>{const result={};for(const id of ['dodge','curse']){const href='/assets/category711/'+id+'.webp';const img=new Image();img.src=href;await img.decode();const r=await fetch(href);if(!r.ok)throw Error('missing '+href);const b=await r.arrayBuffer();const h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');result[id]={bytes:b.byteLength,sha:h,width:img.naturalWidth,height:img.naturalHeight};}return result;}""")
            assert assets=={"dodge":{"bytes":6220,"sha":"48f3aa59ed91127219bea82f583253a83d9e09d6fb6834b2b162549ed4603093","width":96,"height":96},"curse":{"bytes":6656,"sha":"dff45e3d8142a906533975d34b71ca525309a0fd1a55c24fd1f72a35f074c91a","width":96,"height":96}},assets
            await page.screenshot(path=str(out/f"{mark}-712-dodge-native.png"))
            # Fresh signed browser context: deny one image to exercise actual
            # fallback, without playing a turn or touching real accounts.
            ctx2,p2=await page_for(browser,origin,width,height,signed)
            await p2.route("**/assets/category711/dodge.webp",lambda route:route.abort())
            await p2.goto(origin,wait_until="domcontentloaded")
            await p2.locator('[data-category711="dodge"] .card712-fallback[aria-label="Манёвр"]').first.wait_for()
            assert await p2.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            await p2.screenshot(path=str(out/f"{mark}-712-dodge-fallback.png"))
            assert (await game_view(client,headers))["revision"]==v["revision"]
            assert not writes and not errors
            (out/f"{mark}-712.json").write_text(json.dumps({"assets":assets,"actualDodgeBackground":actual_bg,"fallback":"actual signed image failure","curse":"asset only; no native curse ability enabled","noGameplayWrites":True,"physicalTelegram":False},ensure_ascii=False,indent=2))
            await browser.close();return
        async def sprite(kind,side="hero"):
            cue=page.locator(f'[data-art711-cue="{kind}"][data-side711="{side}"][data-loaded711=true]')
            await cue.wait_for(state="attached")
            assert await cue.locator("img").evaluate("e=>e.naturalWidth===1024&&e.naturalHeight===256")
            assert await cue.evaluate("e=>getComputedStyle(e).pointerEvents")=="none"
            if width==430:
                r=await cue.bounding_box();assert r and r["x"]>=0 and r["x"]+r["width"]<=width+1,r
            await page.wait_for_timeout(145)

        assert not await page.locator("[data-card-feedback708],[data-card-defeat708]").count()
        def rows(key):return c["hand"]
        def effect(row,label):return next((r.get("value",0) for r in row.get("preview",[]) if r["label"]==label),0)
        async def play(row=None):
            nonlocal v,c
            before=v;old=c
            if row:
                button=shell.locator(".card405-hand button").nth(next(i for i,r in enumerate(c["hand"]) if r["id"]==row["id"]))
                await button.scroll_into_view_if_needed();await button.click()
                chosen=shell.get_by_role("button",name="Сыграть карту")
                await chosen.wait_for();assert await chosen.is_enabled()
                action="card431:play:"+row["id"]
            else:
                action="card431:end";chosen=shell.get_by_role("button",name="Конец хода")
            async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/v030/command" and r.request.post_data_json["action"]==action) as pending:
                await chosen.click()
            response=await pending.value;assert response.ok,await response.text()
            v=await response.json();assert v["revision"]==before["revision"]+1
            c=(v.get("edge")or{}).get("card431")
            if c:
                await shell.locator(".card405-hand button").first.wait_for()
                if row:assert len(c["hand"])==len(old["hand"])-1 and c["slotsRemaining"]==old["slotsRemaining"]-1
                else:
                    assert c["turn"]==old["turn"]+1 and [r["id"] for r in c["hand"]][:len(old["hand"])]==[r["id"] for r in old["hand"]]
                    assert c["slotsRemaining"]==3
            if not baseline:
                if c:
                    await page.locator(f'[data-card-feedback708="{v["revision"]}"]').wait_for()
                    if row:await page.locator("[data-card-play708]").wait_for()
                    else:await page.locator("[data-card-turn708]").wait_for(state="attached")
                elif (v.get("edge")or{}).get("battleOutcome153",{}).get("kind")=="victory":
                    await page.locator("[data-card-defeat708=committed]").wait_for()
            if not baseline:
                proof["steps"].append({"action":action,"revision":v["revision"],"enemyBefore":old["enemyHealth"],"enemyAfter":c["enemyHealth"] if c else 0,"healthBefore":old["health"],"healthAfter":c["health"] if c else None,"block":c["block"] if c else None})
            return old
        supply=next((x for x in c["hand"] if x["sourceRole"]=="supply" and x["enabled"]),None)
        if supply:
            old=await play(supply);assert c["health"]==old["health"]+9
            if not baseline:await sprite("heal")
            await page.screenshot(path=str(out/f"{mark}-heal.png"))
            async with sessions() as db:assert await db.get(Item,wrap_id) is None
        if baseline:
            await ctx.close();await browser.close();return
        await page.wait_for_timeout(770)
        # Actual second-client POST followed by GET sync: silent, not a local acknowledged action.
        await page.evaluate("window.__fx708=[]")
        old=v; v=await ok(client,headers,v,"card431:end");c=v["edge"]["card431"]
        await shell.get_by_role("button",name="Сверить бой").click()
        await page.wait_for_timeout(500)
        assert not await page.locator("[data-card-feedback708],[data-card-play708],[data-card-turn708],[data-card-defeat708],[data-heal687],[data-exchange667],[data-art711-cue]").count()
        assert await page.evaluate("window.__fx708")==[]
        assert (await game_view(client,headers))["revision"]==v["revision"]
        # Keep regular local acknowledged turn and a actual guard/hit and victory.
        if width==320:
            await geometry()
            # Deliberately lose a successful POST response: recovery GET remains silent.
            await page.route("**/v030/command",lambda route: _lost(route))
            await shell.get_by_role("button",name="Конец хода").click()
            await page.wait_for_timeout(850)
            new=await game_view(client,headers);assert new["revision"]==v["revision"]+1
            assert not await page.locator("[data-card-feedback708],[data-card-turn708],[data-art711-cue]").count()
            await page.unroute("**/v030/command")
            await page.reload(wait_until="domcontentloaded");await shell.wait_for();await geometry()
            await page.wait_for_timeout(250)
            assert not await page.locator("[data-card-feedback708],[data-card-turn708],[data-art711-cue]").count()
            await page.screenshot(path=str(out/f"{mark}-reconnected.png"))
            v=new;c=v["edge"]["card431"]
            await page.emulate_media(reduced_motion="reduce")
            await play()
            assert await page.locator("[data-card-turn708]").evaluate("e=>getComputedStyle(e).display")== "none"
            await geometry()
        else:
            gotguard=gothit=gotturn=False
            for _ in range(30):
                if not c:break
                defense=next((x for x in c["hand"] if x["enabled"] and effect(x,"Защита")>0),None)
                attack=max((x for x in c["hand"] if x["enabled"] and effect(x,"Урон")>0),key=lambda x:effect(x,"Урон"),default=None)
                if defense and not gotguard:row=defense
                elif attack:row=attack
                elif defense:row=defense
                else:row=next((x for x in c["hand"] if x["enabled"]),None)
                old=await play(row)
                if c and c["block"]>old["block"] and not gotguard:
                    await page.locator("[data-card-guard708]").wait_for();gotguard=True
                    await sprite("guard")
                    await page.screenshot(path=str(out/f"{mark}-guard.png"))
                if c and c["enemyHealth"]<old["enemyHealth"] and not gothit:
                    await page.locator('[data-exchange667="hit"]').wait_for();gothit=True
                    await sprite("hit","enemy")
                    await page.screenshot(path=str(out/f"{mark}-hit.png"))
                if c and not row and not gotturn:
                    gotturn=True;await page.screenshot(path=str(out/f"{mark}-turn.png"))
                if not c:
                    if (v.get("edge")or{}).get("battleOutcome153",{}).get("kind")=="victory":
                        await page.screenshot(path=str(out/f"{mark}-victory.png"))
                        await page.wait_for_timeout(770);assert not await page.locator("[data-card-defeat708]").count()
                    break
            proof.update(guard=gotguard,hit=gothit,turn=gotturn,outcome=(v.get("edge")or{}).get("battleOutcome153"))
            assert gotguard and gothit and gotturn and proof["outcome"]["kind"]=="victory",proof
        proof.update(errors=errors,writes=len(writes),physicalTelegram=False)
        assert not errors,errors
        (out/f"{mark}.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2))
        await ctx.close();await browser.close()
    finally:
      server.should_exit=True;await run
      from app.core.database import engine
      await engine.dispose()

async def _lost(route):
    await route.fetch()
    await route.abort()

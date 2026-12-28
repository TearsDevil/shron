"""Final directed 247 visuals; synthetic inventory/current scene, native API and Chromium."""
import asyncio,json,os,time
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from app.models.game import Character,Hut,Item,ItemCategory
from app.core.config import settings
from app.domains.world import adventure164 as adv,buffy245,buffy245_hut,buffy245_stories as stories,buffy_nights246 as nights,content232,expedition,felix212
from .test_buffy246_browser import flags246,paths,open_browser,page_for,start_server,signed_fixture
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view,items_by_code
from .test_buffy245_stories import prior

CODES=("coal","double_mitten","fur","knot","letter","mat","mitten","needle","net","safe_net","seal","service","swallow")
CASES=[(320,568,stories.COURT,"N0","COURT_SUMMONS"),(390,844,stories.COURT,"N4","COURT_BRIDGE_DRY"),(402,874,stories.HOUSE,"N7","ROOT_BEAM"),(430,932,stories.TRADE,"N23","FELIX_MARKET_NEUTRAL")]

@pytest.mark.asyncio
@pytest.mark.parametrize('w,h,sid,stage,art',CASES)
async def test_release247_mobile_art_atlas(test_client,fresh_hut_per_test,flags246,monkeypatch,w,h,sid,stage,art):
    chrome,out=paths()
    from playwright.async_api import async_playwright
    client,sessions=test_client;stamp=int(time.time())
    monkeypatch.setattr(nights,'initial_roll',lambda *args:False)
    monkeypatch.setattr(buffy245,'now',lambda:stamp)
    hero,headers=await make_hero(client,sessions,roads=8,hp=85)
    signed=await signed_fixture(sessions,hero,known=True,pose=(stamp,'floor','wander'))
    async with sessions() as db:
        c=await db.get(Character,hero)
        for k in CODES:
            code='story_buffy_'+k
            kwargs=dict(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.RESOURCE,template_code=code,quantity=1)
            if k=='swallow':kwargs.update(category=ItemCategory.ARMOR,durability=20,max_durability=20)
            db.add(Item(**kwargs))
        await db.commit()
    before=await items_by_code(sessions,hero)
    monkeypatch.setattr(settings,'app_env','production')
    port=18794;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    errors=[];bad=[];assets=[];metrics=[];console=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,w,h,signed)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('console',lambda m:console.append([m.type,m.text[:600]]) if m.type in ('error','warning') else None)
            page.on('response',lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
            page.on('request',lambda r:assets.append(urlsplit(r.url).path) if '/buffy246/' in r.url else None)
            await page.goto(url,wait_until='domcontentloaded')
            actor=page.locator('[data-buffy246-actor][data-buffy246-ready][data-buffy246-renderer="atlas"]');await actor.wait_for()
            await page.locator('.progress230-notice').wait_for(state='hidden',timeout=8000)
            assert not any('BUFFY_245_' in x or 'story_buffy_' in x for x in assets),assets
            await page.screenshot(path=str(out/f'{w}-atlas.png'))
            async def cycle():
                await page.evaluate('()=>{window.Telegram.WebApp.isActive=false;for(const f of window.__events.deactivated??[])f()}')
                await page.wait_for_timeout(120);assert not await actor.count()
                await page.evaluate('()=>{window.Telegram.WebApp.isActive=true;for(const f of window.__events.activated??[])f()}')
                try:
                    await actor.wait_for()
                except Exception:
                    debug=await page.evaluate("""()=>({hidden:document.hidden,
                      background:document.documentElement.hasAttribute('data-shron-background'),
                      telegramActive:window.Telegram.WebApp.isActive,
                      activationListeners:(window.__events.activated??[]).length,
                      deactivationListeners:(window.__events.deactivated??[]).length,
                      reducedMotion:matchMedia('(prefers-reduced-motion: reduce)').matches,
                      effectiveType:navigator.connection?.effectiveType??null,
                      saveData:navigator.connection?.saveData??null,
                      hardwareConcurrency:navigator.hardwareConcurrency,
                      deviceMemory:navigator.deviceMemory??null,
                      actors:[...document.querySelectorAll('[data-buffy246-actor]')].map(e=>({
                        renderer:e.getAttribute('data-buffy246-renderer'),ready:e.getAttribute('data-buffy246-ready'),
                        visibility:getComputedStyle(e).visibility,canvas:e.querySelectorAll('canvas').length,
                        place:e.getAttribute('data-buffy246-place')})),
                      fallback:!!document.querySelector('.buffy245-presence'),hit:!!document.querySelector('.buffy246-hit'),
                      scene:!!document.querySelector('.hearth-scene'),canvas:document.querySelectorAll('canvas').length})""")
                    print('ATLAS_REACTIVATION_DIAGNOSTIC',json.dumps({'width':w,'cycle':len(metrics)+1,
                         'page':debug,'console':console[-12:],'pageErrors':errors,'badAssets':bad,'assets':assets},ensure_ascii=False),flush=True)
                    raise
                await page.wait_for_timeout(150)
                return await page.evaluate('()=>({nodes:document.querySelectorAll("*").length,canvas:document.querySelectorAll("canvas").length,cat:document.querySelectorAll("[data-buffy246-actor] canvas").length,heap:performance.memory?.usedJSHeapSize??null})')
            for _ in range(5):metrics.append(await cycle())
            assert all(x['cat']==1 for x in metrics),metrics
            await page.locator('footer.home button.bag').click()
            bag=page.locator('[data-inventory101="bag"]');await bag.wait_for()
            for k in CODES:
                good=bag.locator(f'[data-goods-code="story_buffy_{k}"]').first
                await good.scroll_into_view_if_needed()
                img=good.locator('img').first
                await img.evaluate('e=>e.decode()')
                assert (await img.get_attribute('src')).endswith(f'/story_buffy_{k}.webp'),k
                assert await img.evaluate('e=>e.naturalWidth===256&&e.naturalHeight===256'),k
            await page.screenshot(path=str(out/f'{w}-bag.png'))
            await bag.get_by_role('button',name='Закрыть',exact=True).click();await actor.wait_for()
            assert await items_by_code(sessions,hero)==before
            # Directed synthetic saved stage, not simulated natural traversal.
            # Native snapshot and rendering select only this stage.
            async with sessions() as db:
                c=await db.get(Character,hero);raw=deepcopy(c.narrative)
                if sid==stories.TRADE:
                    prior(raw,sid,{'courtEnd':'E19','court':{'служу':1},'trust':1})
                else:prior(raw,sid,{})
                raw['journeys']=13;raw['road_turn']=13
                saved=dict(stage=stage,flags=[],decisions=[],endings=[],firstSeenAt=1,content232=True,facts232=[],air232={'weather':'clear','part':'day','slot':1})
                raw.setdefault(adv.STATE,{})[sid]=saved
                edge=dict(area='overgrown_edge',phase='day',visited=[],bag={},event=None,journey094=dict(hpLost=0,staminaSpent=0,spent={}),stock={},sick=False,notice='',wounds=0,resolved232=1,stories164=True,adventureAir164={'weather':'clear','part':'day','slot':1})
                edge.update({adv.SCENE:{'id':sid,'stage':stage},adv.MARK:True,content232.MARK:True})
                if sid==stories.TRADE:
                    idx=next(i for i,r in enumerate(expedition.regions) if r['id']==adv.catalogue(raw)[sid]['region'])
                    raw['road_flags']=list(expedition.regions[idx]['any']);edge.update(region=idx,mode=0,limit=5,solved=1,camps=0,bleed=False,curse=0)
                    from app.domains.world import life153,survival
                    life153.start_marker(edge)
                    expedition.refresh(await survival.inventory(db,c),edge,c)
                else:edge[buffy245_hut.KEY]=True
                raw['edge']=edge;c.narrative=raw;await db.commit()
            state=await game_view(client,headers)
            expected='/assets/buffy246/BUFFY_245_'+art+'.webp'
            assert state['edge']['adventure164']['art165']['src']==expected,state['edge']['adventure164']
            await page.reload(wait_until='domcontentloaded')
            await page.locator(f'[data-adventure164-stage="{stage}"]').wait_for()
            frame=page.locator(f'[data-art165-src="{expected}"][data-art165-ready]').first
            await frame.wait_for();pic=frame.locator('img').first;await pic.evaluate('e=>e.decode()')
            assert await pic.evaluate('e=>e.naturalWidth===756&&e.naturalHeight===504')
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            await page.screenshot(path=str(out/f'{w}-scene.png'))
            await frame.get_by_role('button',name='Увеличить иллюстрацию').click()
            await page.locator('dialog[open]').wait_for()
            await page.screenshot(path=str(out/f'{w}-expanded.png'))
            # No other new scene sent/preloaded; previous atlas not active in story.
            assert not await actor.count()
            assert {a.rsplit('/',1)[-1] for a in assets if 'BUFFY_245_' in a}=={expected.rsplit('/',1)[-1]},assets
            assert not errors and not bad,(errors,bad)
            await ctx.close();await browser.close()
        (out/f'247-{w}.json').write_text(json.dumps({'width':w,'height':h,'atlas':True,'metrics':metrics,'newIcons':13,'storyStage':stage,'scene':expected,'assets':assets,'errors':errors,'badAssets':bad,'physicalIphone':False},ensure_ascii=False,indent=2)+'\n')
    finally:
        server.should_exit=True;await run

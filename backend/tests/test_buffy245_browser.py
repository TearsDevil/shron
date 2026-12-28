"""Signed Chromium UI on disposable PostgreSQL; physical iPhone not covered."""
import asyncio,json,os
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,User,Item,ItemCategory
from app.domains.world import buffy245_hut,buffy245
from .test_package5_integration import test_client,fresh_hut_per_test,_build_signed_init_data
from .test_mire060 import make_hero,game_view,items_by_code

@pytest.mark.asyncio
@pytest.mark.parametrize('w,h',[(320,568),(390,844),(402,874),(430,932)])
async def test_buffy245_signed_hut_browser(test_client,fresh_hut_per_test,monkeypatch,w,h):
    chrome=os.environ.get('SHRON245_CHROME')
    if not chrome:pytest.skip('Isolated Chromium executable not configured')
    from playwright.async_api import async_playwright
    import uvicorn
    from app.main import app,static_dist
    assert static_dist and (static_dist/'assets/buffy245/buffy-0.webp').is_file()
    for flag in ('enable_buffy245','enable_adventure164','enable_road_content232','five_sparks153_enabled','enable_fate201','enable_decision_memory196','enable_first_evening224'):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,'bot_token','123456:TEST_BOT_TOKEN')
    monkeypatch.setattr(settings,'app_env','development')
    client,sessions=test_client
    hero,headers=await make_hero(client,sessions)
    async with sessions() as db:
        c=await db.get(Character,hero)
        c.customization_completed=True;c.appearance={'preset':'preset_m_wanderer_0','customized':True}
        raw=dict(c.narrative);raw['firstEvening224']={'introSeen':True,'outingReturned':True};c.narrative=raw
        db.add(Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.RESOURCE,template_code='fresh_fish',quantity=2))
        tg=await db.scalar(select(User.tg_id).join(Character).where(Character.id==hero));await db.commit()
    assert (await game_view(client,headers))['buffy245Offer']['id']==buffy245_hut.OPEN
    monkeypatch.setattr(settings,'app_env','production')
    signed=_build_signed_init_data(tg,'Испытатель',settings.bot_token)
    output=Path(os.environ['SHRON245_UI_OUT']);output.mkdir(parents=True,exist_ok=True)
    port=18787;url=f'http://127.0.0.1:{port}';server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',loop='asyncio',log_level='warning'));run=asyncio.create_task(server.serve())
    errors=[];bad=[];assets=[];posted=[];proof={}
    try:
        for _ in range(100):
            if server.started:break
            await asyncio.sleep(.05)
        assert server.started
        async with async_playwright() as pw:
            browser=await pw.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--no-zygote','--single-process','--disable-site-isolation-trials'])
            ctx=await browser.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1)
            async def block(route):
                if route.request.url.startswith(url+'/'):await route.continue_()
                else:await route.abort()
            await ctx.route('**/*',block)
            await ctx.add_init_script('window.__events={};window.Telegram={WebApp:{initData:'+json.dumps(signed)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(k,f){(window.__events[k]??=[]).push(f)},offEvent(k,f){window.__events[k]=(window.__events[k]??[]).filter(x=>x!==f)}}};')
            page=await ctx.new_page();page.set_default_timeout(22000)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('response', lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
            page.on('request',lambda r:assets.append(urlsplit(r.url).path) if ('/buffy245/' in r.url or '/buffy246/' in r.url) and '/assets/' in r.url else None)
            async def action(button,path='/v030/command'):
                async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path==path) as pending:
                    await button.scroll_into_view_if_needed();await button.click()
                result=await pending.value;assert result.ok,await result.text();posted.append(path);return await result.json()
            async def picture(name):
                assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                await page.screenshot(path=str(output/f'{w}-{name}.png'))
            await page.goto(url,wait_until='domcontentloaded')
            offer=page.locator('[data-buffy245-offer]:visible')
            await offer.wait_for();assert not assets and not await page.locator('[data-buffy246-actor], .buffy245-actor').count()
            await page.locator('.hearth-scene>img.layer').first.evaluate('e=>e.decode()');await page.wait_for_timeout(300)
            await picture('offer');state=await action(offer)
            assert state['edge']['buffyHut245'];assert state['edge']['adventure164']['stage']=='N0'
            journey=page.locator('[data-buffy245-hut-story]');await journey.wait_for()
            assert not await journey.locator('[aria-label="Карта текущего пути"]').count()
            assert not await page.locator('.progress230-notice').count()
            assert not await journey.locator('.travel094-progress').count();assert not await journey.locator('[aria-label="Снаряжение и припасы"]').count()
            await page.locator('.art165[data-art165-ready]').first.wait_for();img=page.locator('.art165-frame img').first;await img.evaluate('e=>e.decode()');await page.wait_for_timeout(280);assert await img.evaluate('e=>e.naturalWidth>0&&e.getBoundingClientRect().width>0');await picture('intro')
            state=await action(page.locator('[data-travel094-action]:visible').filter(has_text=state['edge']['event']['choices'][0]['label']).first)
            assert state['edge']['decisionResult163']['text']
            await picture('receipt')
            # Pause active story, then reload and continue native persisted stage.
            state=await action(page.get_by_role('button',name='Отложить',exact=True));assert not state.get('edge')
            await page.reload(wait_until='domcontentloaded');await offer.wait_for();state=await action(offer)
            assert state['edge']['adventure164']['stage']=='N1'
            choice=state['edge']['event']['choices'][0]['id'];state=await action(page.locator('button[data-travel094-action='+json.dumps(choice)+']:visible'))
            assert not state['edge'].get('adventure164')
            state=await action(page.get_by_role('button',name='К очагу',exact=True));assert not state.get('edge')
            # Native bed action opens the second encounter at the next rest.
            bed=page.locator('[data-goal-fixture141="bed"]');await bed.wait_for();await action(bed)
            # Fixture intentionally starts near the bed, but animation and real movement deadline still apply.
            await page.wait_for_timeout(2600)
            dialog=page.locator('[role="dialog"]').filter(has_text='Лежанка').first
            if await dialog.count():
                candidates=dialog.get_by_role('button',name='Закрыть',exact=True)
                if await candidates.count():await candidates.first.click()
            # Reopen through real projection after resting; reload avoids any stale modal.
            await page.reload(wait_until='domcontentloaded');await offer.wait_for();state=await action(offer)
            assert state['edge']['adventure164']['stage']=='N2'
            for _ in range(2):
                choice=state['edge']['event']['choices'][0]['id'];state=await action(page.locator('button[data-travel094-action='+json.dumps(choice)+']:visible'))
            assert state['edge']['decisionResult163']['endingId']=='E4'
            await picture('ending');await action(page.get_by_role('button',name='К очагу',exact=True))
            # 246 splits the visual static actor and the actual accessible tap
            # target (.buffy246-hit); the decorative actor is aria-hidden and
            # can be covered by the transparent interaction button.
            actor=page.locator('[data-buffy246-actor][data-buffy246-ready]:visible')
            cue=page.locator('.buffy246-hit:visible')
            await actor.wait_for();await cue.wait_for();await cue.click()
            cat=page.locator('[data-buffy245-window]');await cat.wait_for();assert not await page.locator('.progress230-notice').count();await cat.locator('img.buffy245-portrait').evaluate('e=>e.decode()');await picture('cat')
            before_feed=(await items_by_code(sessions,hero))['fresh_fish'];assert before_feed>0
            answer=await action(cat.locator('[data-buffy245-action=feed]'),'/hut/buffy/action')
            assert answer['result']['changes'][0]['delta']==-1 and answer['result']['changes'][0]['code']=='fresh_fish'
            await cat.locator('[data-delta="-1"]').first.wait_for();await picture('food-receipt')
            assert (await items_by_code(sessions,hero))['fresh_fish']==before_feed-1
            await page.reload(wait_until='domcontentloaded');await cue.wait_for();await cue.click();await cat.wait_for()
            await cat.locator('[data-delta="-1"]').first.wait_for()
            assert not await cat.locator('[data-buffy245-action=feed]').count()
            assert (await items_by_code(sessions,hero))['fresh_fish']==before_feed-1
            await cat.get_by_role('button',name='Закрыть',exact=True).click();await cue.wait_for()
            # Repeated actual modal cycles, each card closes before foreground deactivation.
            metrics=[];before_assets=len(assets)
            for i in range(5):
                start=await page.evaluate('performance.now()');await cue.click();await cat.wait_for();open_ms=await page.evaluate('performance.now()')-start;await cat.get_by_role('button',name='Закрыть',exact=True).click();await cue.wait_for()
                await page.evaluate('()=>{window.Telegram.WebApp.isActive=false;for(const f of window.__events.deactivated??[])f()}');await page.wait_for_timeout(100)
                assert not await page.locator('[data-buffy246-actor], .buffy245-actor, .buffy246-hit').count() and not await cat.count()
                await page.evaluate('()=>{window.Telegram.WebApp.isActive=true;for(const f of window.__events.activated??[])f()}');await cue.wait_for();await actor.wait_for();await page.wait_for_timeout(150)
                sample=await page.evaluate('()=>({nodes:document.querySelectorAll("*").length,canvas:document.querySelectorAll("canvas").length,buffyCanvases:document.querySelectorAll("[data-buffy246-actor] canvas").length,buffyActors:document.querySelectorAll("[data-buffy246-actor]").length,heap:performance.memory?.usedJSHeapSize??null,images:document.images.length})')
                metrics.append(dict(cycle=i+1,openMs=round(open_ms,1),**sample))
            assert all(x['buffyActors']==1 and x['buffyCanvases']<=1 for x in metrics)
            assert not any('/sprite.webp' in a for a in assets)
            assert not errors and not bad,(errors,bad)
            proof={'width':w,'height':h,'nativePosts':posted,'assets':assets,'error':errors,'badAssets':bad,'actualFeedDebit':1,'restartReceipt':True,'fiveForegroundCycles':True,'performance':metrics,'newBuffyRequestsFiveCycles':len(assets)-before_assets,'physicalIphone':False}
            await ctx.close();await browser.close()
        (output/f'result-{w}.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    finally:server.should_exit=True;await run

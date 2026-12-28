"""Closed signed UI regression on directed synthetic premises only."""
import asyncio, json, os
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import adventure164 as adv
from app.models.game import Character,User
from .test_content232 import test_client,fresh_hut_per_test,direct_fixture,PROFILES,game_view
from .test_package5_integration import _build_signed_init_data

@pytest.mark.asyncio
async def test_234w_signed_mobile_new_art_and_receipt(test_client,fresh_hut_per_test,monkeypatch):
    chrome=os.environ.get('SHRON_NIGHT234_CHROME')
    if not chrome:pytest.skip('Requires local Chromium and compiled private frontend')
    from app.main import app,static_dist
    from playwright.async_api import async_playwright
    import uvicorn
    assert static_dist
    client,sessions=test_client
    for key in ('enable_adventure164','enable_road_content232','enable_content235236','enable_marineris234w','five_sparks153_enabled','enable_fate201','enable_decision_memory196'):
        monkeypatch.setattr(settings,key,True)
    cases=[(320,568,'ADV_232_VILLAGE235'),(390,844,'ADV_232_DEVILS236'),(402,874,'ADV_232_MARINERIS_meet'),(430,932,'ADV_232_VILLAGE235')]
    rows=adv.catalogue({})
    from app.domains.world import marineris234w
    cases=[(w,h,marineris234w.key('meet') if 'MARINERIS' in sid else sid) for w,h,sid in cases]
    output=Path(os.environ['SHRON_NIGHT234_OUT']);output.mkdir(parents=True,exist_ok=True)
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=18755,lifespan='off',loop='asyncio',log_level='warning'))
    runner=asyncio.create_task(server.serve())
    data=[]
    try:
        for _ in range(100):
            if server.started:break
            await asyncio.sleep(.05)
        assert server.started
        async with async_playwright() as pw:
            browser=await pw.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--no-zygote','--disable-site-isolation-trials'],env={**os.environ,'LD_LIBRARY_PATH':'/tmp:'+os.environ.get('LD_LIBRARY_PATH',''),'FONTCONFIG_PATH':'/tmp/fonts'} if chrome=='/tmp/chromium' else os.environ)
            for w,h,sid in cases:
                hero,headers,state=await direct_fixture(client,sessions,rows[sid],PROFILES[0])
                async with sessions() as db:
                    ch=await db.get(Character,hero)
                    ch.customization_completed=True
                    ch.appearance={'preset':'preset_m_wanderer_0','customized':True}
                    ch.narrative={**ch.narrative,'firstEvening224':{'introSeen':True,'outingReturned':True}}
                    tg=await db.scalar(select(User.tg_id).join(Character).where(Character.id==hero))
                    await db.commit()
                state=await game_view(client,headers)
                signed=_build_signed_init_data(tg,'Ива',settings.bot_token)
                ctx=await browser.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1)
                async def block(route):
                    if route.request.url.startswith('http://127.0.0.1:18755/'):await route.continue_()
                    else:await route.abort()
                await ctx.route('**/*',block)
                await ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(signed)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
                page=await ctx.new_page();page.set_default_timeout(24000)
                errors=[];failed=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:failed.append(urlsplit(r.url).path) if '/assets/' in r.url and r.status>=400 else None)
                cdp=await ctx.new_cdp_session(page);await cdp.send('Performance.enable')
                url='http://127.0.0.1:18755'
                def art_path(snapshot):return snapshot['edge']['adventure164']['art165']['src']
                async def show(suffix,snapshot):
                    expected=art_path(snapshot)
                    art=page.locator('.art165[data-art165-src='+json.dumps(expected)+'][data-art165-ready]').first
                    await art.wait_for()
                    assert await art.locator('img').first.evaluate('e=>e.naturalWidth>0')
                    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    await page.screenshot(path=str(output/f'{w}x{h}-{suffix}.png'))
                await page.goto(url,wait_until='domcontentloaded')
                await show('before',state)
                first=state['edge']['event']['choices'][0];choice=page.locator('button[data-travel094-action='+json.dumps(first['id'])+']:visible').first
                async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command') as response:
                    await choice.scroll_into_view_if_needed();await choice.click()
                r=await response.value;assert r.ok,(r.status,await r.text())
                state=await r.json();assert state['edge']['decisionResult163']['text']
                if state['edge'].get('adventure164'):
                    await show('after',state)
                    await page.reload(wait_until='domcontentloaded')
                    await show('reload',state)
                    persisted=await game_view(client,headers)
                    assert persisted['edge']['adventure164']['stage']==state['edge']['adventure164']['stage']
                cycles=[];gc_samples=[]
                if w==390 and state['edge'].get('adventure164'):
                    await cdp.send('HeapProfiler.collectGarbage')
                    gc_samples.append({'cycle':0,**{m['name']:m['value'] for m in (await cdp.send('Performance.getMetrics'))['metrics'] if m['name'] in ('Nodes','JSHeapUsedSize','JSEventListeners')}})
                    for cycle in range(1,31):
                        await page.get_by_role('button',name='Увеличить иллюстрацию').first.click()
                        await page.locator('dialog.art165-reader[open]').wait_for()
                        await page.get_by_role('button',name='Закрыть иллюстрацию').click()
                        assert not await page.locator('dialog.art165-reader[open]').count()
                        assert await page.locator('.art165[data-art165-ready]').count()==1
                        cycles.append({'cycle':cycle,**{m['name']:m['value'] for m in (await cdp.send('Performance.getMetrics'))['metrics'] if m['name'] in ('Nodes','JSHeapUsedSize','JSEventListeners')}})
                        if cycle in (5,10,20,30):
                            await cdp.send('HeapProfiler.collectGarbage')
                            gc_samples.append({'cycle':cycle,**{m['name']:m['value'] for m in (await cdp.send('Performance.getMetrics'))['metrics'] if m['name'] in ('Nodes','JSHeapUsedSize','JSEventListeners')}})
                perf={m['name']:m['value'] for m in (await cdp.send('Performance.getMetrics'))['metrics'] if m['name'] in ('Nodes','JSHeapUsedSize','JSEventListeners')}
                assert not errors and not failed,(errors,failed)
                data.append({'width':w,'height':h,'story':sid,'post':r.status,'performance':perf,'readerCycles':cycles,'diagnosticGC':gc_samples,'errors':errors,'failedAssets':failed})
                await ctx.close()
            await browser.close()
        (output/'result234w.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
    finally:
        server.should_exit=True
        await runner

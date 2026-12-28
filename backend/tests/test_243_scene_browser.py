"""Actual signed mobile rendering for new/conditional R2 scenes only."""
import asyncio, json, os, time
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import adventure164 as adv
from app.models.game import Character,User
from .test_content232 import test_client,fresh_hut_per_test,direct_fixture,PROFILES,game_view
from .test_package5_integration import _build_signed_init_data
from .test_mire060 import command,ok

@pytest.mark.asyncio
async def test_243_signed_new_r2_scenes(test_client,fresh_hut_per_test,monkeypatch):
    chrome=os.environ.get('SHRON_NIGHT234_CHROME')
    if not chrome:pytest.skip('Requires local Chromium and compiled private frontend')
    from app.main import app,static_dist
    from playwright.async_api import async_playwright
    import uvicorn
    assert static_dist
    client,sessions=test_client
    for key in ('enable_adventure164','enable_road_content232','enable_content235236','enable_marineris234w','five_sparks153_enabled','enable_fate201','enable_decision_memory196'):
        monkeypatch.setattr(settings,key,True)
    sid='ADV_232_DEVILS236';story=adv.catalogue({})[sid];new='/assets/art243-scenes-private/'
    # Four current-stage images, two branch-positive, two branch-negative,
    # and one committed final. Synthetic stage admission only; server resolves
    # all actual displayed choices and receipts, not seeded outcomes.
    cases=[
        (320,568,'S07',None,'devils_05_yerofey_contract_r2',None),
        (390,844,'S61','C61_A','devils_07_kuzma_inspection_r2',False),
        (402,874,'S81',None,'devils_11_speaking_shard_r2',None),
        (430,932,'S39',None,'devils_13_felix_treasure_r2',None),
        (320,568,'S70','C70_B',None,'devils_02_buran_door_r2'),
        (390,844,'S70','C70_A',None,False),
        (402,874,'S35','C35_B',None,'devils_09_broken_seal_r2'),
        (430,932,'S68','C68_A',None,'devils_16_puppy_boot_r2'),
    ]
    output=Path(os.environ['SHRON_NIGHT234_OUT']);output.mkdir(parents=True,exist_ok=True)
    port=18755;server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',loop='asyncio',log_level='warning'));runner=asyncio.create_task(server.serve())
    data=[]
    try:
        for _ in range(100):
            if server.started:break
            await asyncio.sleep(.05)
        assert server.started
        async with async_playwright() as pw:
            browser=await pw.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--no-zygote','--disable-site-isolation-trials'],env={**os.environ,'LD_LIBRARY_PATH':'/tmp:'+os.environ.get('LD_LIBRARY_PATH',''),'FONTCONFIG_PATH':'/tmp/fonts'} if chrome=='/tmp/chromium' else os.environ)
            for w,h,stage,choice,before_art,after_art in cases:
                hero,headers,state=await direct_fixture(client,sessions,story,PROFILES[0])
                async with sessions() as db:
                    ch=await db.get(Character,hero);ch.customization_completed=True
                    ch.appearance={'preset':'preset_m_wanderer_0','customized':True}
                    raw=deepcopy(ch.narrative);raw.update(firstEvening224={'introSeen':True,'outingReturned':True})
                    raw[adv.STATE][sid]['stage']=stage;raw['edge'][adv.SCENE]['stage']=stage;ch.narrative=raw
                    tg=await db.scalar(select(User.tg_id).join(Character).where(Character.id==hero));await db.commit()
                state=await game_view(client,headers);signed=_build_signed_init_data(tg,'Ива',settings.bot_token)
                ctx=await browser.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1)
                url=f'http://127.0.0.1:{port}'
                async def block(route):
                    if route.request.url.startswith(url+'/'):await route.continue_()
                    else:await route.abort()
                await ctx.route('**/*',block)
                await ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(signed)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
                page=await ctx.new_page();page.set_default_timeout(24000);errors=[];bad=[];requests=[];loads=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('response',lambda r:bad.append(urlsplit(r.url).path) if '/assets/' in r.url and r.status>=400 else None)
                page.on('request',lambda r:requests.append(urlsplit(r.url).path) if new in r.url else None)
                def descriptor(snapshot):
                    e=snapshot['edge'];return (e.get('adventure164') or e['decisionResult163'])['art165']['src']
                async def show(label,snapshot,expected,started):
                    src=descriptor(snapshot)
                    if expected:assert src==new+expected+'.webp',(stage,label,src)
                    else:assert not src.startswith(new),(stage,label,src)
                    node=page.locator('.art165[data-art165-src='+json.dumps(src)+'][data-art165-ready]').first
                    await node.wait_for()
                    info=await node.locator('img').first.evaluate('e=>({w:e.naturalWidth,h:e.naturalHeight,src:e.currentSrc})')
                    assert info['w']>0 and info['h']>0
                    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    loads.append({'state':label,'path':src,'ready_ms':round((time.perf_counter()-started)*1000),**info})
                    await page.screenshot(path=str(output/f'{w}-{stage}-{choice or "read"}-{label}.png'))
                t=time.perf_counter();await page.goto(url,wait_until='domcontentloaded');await show('before',state,before_art,t)
                if not before_art:assert not requests,(stage,requests)
                if choice:
                    prev=state;act=next(x['id'] for x in state['edge']['event']['choices'] if x['id'].endswith(':'+choice))
                    button=page.locator('button[data-travel094-action='+json.dumps(act)+']:visible').first
                    t=time.perf_counter()
                    async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command') as response:
                        await button.scroll_into_view_if_needed();await button.click()
                    rr=await response.value;assert rr.ok;state=await rr.json();assert state['edge']['decisionResult163']['text']
                    if choice=='C68_A':assert state['edge']['decisionResult163']['endingId']=='F26'
                    await show('after',state,after_art,t)
                    t=time.perf_counter();await page.reload(wait_until='domcontentloaded');await show('reload',state,after_art,t)
                    persisted=await game_view(client,headers)
                    assert persisted['edge']['decisionResult163']==state['edge']['decisionResult163']
                    stale=await command(client,headers,prev['revision'],act);assert stale.status_code==200 and stale.json()['edge']['decisionResult163']==state['edge']['decisionResult163']
                else:
                    # New image reader still opens, fully fits and closes; no
                    # temporary global frame loader or overlay on story text.
                    await page.get_by_role('button',name='Увеличить иллюстрацию').first.click()
                    await page.locator('dialog.art165-reader[open]').wait_for()
                    assert await page.locator('dialog.art165-reader img').evaluate('e=>e.naturalWidth>0')
                    await page.get_by_role('button',name='Закрыть иллюстрацию').click()
                allowed={x['path'] for x in loads}
                assert all(any(p==a or p.endswith(a) for a in allowed) for p in requests),(stage,requests,allowed)
                # Actual earned props appear in existing chronicle only after
                # the witnessed choice. They are not stored as inventory.
                if choice=='C35_B':
                    item_requests=[]
                    page.on('request',lambda r:item_requests.append(urlsplit(r.url).path) if '/items243-private/' in r.url else None)
                    await ok(client,headers,state,'home')
                    await page.reload(wait_until='domcontentloaded')
                    await page.locator('button.book.nav217-entry').click()
                    await page.get_by_role('button',name='Записи',exact=True).click()
                    row=page.locator('[data-adventure164-record='+json.dumps(sid)+']')
                    await row.wait_for()
                    assert not item_requests
                    await row.locator('summary').first.click()
                    gallery=row.locator('.chron233-motifs')
                    await gallery.wait_for()
                    await gallery.scroll_into_view_if_needed()
                    img=gallery.locator('img')
                    paths=await img.evaluate_all('async imgs=>{await Promise.all(imgs.map(i=>i.decode()));return imgs.map(i=>i.currentSrc)}')
                    assert {p.rsplit('/',1)[-1] for p in paths}=={'motif_devil_copper_seal.webp','motif_devil_broken_seal_r2.webp'},paths
                    await page.screenshot(path=str(output/f'{w}-{stage}-chronicle-earned-only.png'))
                    assert len(item_requests)==2,item_requests
                assert not errors and not bad,(stage,errors,bad)
                data.append({'viewport':[w,h],'stage':stage,'choice':choice,'loads':loads,'new_requests':requests,'errors':errors,'failedAssets':bad})
                await ctx.close()
            await browser.close()
        (output/'result243-scenes.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    finally:server.should_exit=True;await runner

"""Signed native gift receipt and actual inventory rendering for six known materials."""
import asyncio,json,os
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import adventure164 as adv,marineris234w as mar
from app.models.game import Character,User,Item
from .test_content232 import test_client,fresh_hut_per_test,direct_fixture,PROFILES,game_view
from .test_package5_integration import _build_signed_init_data
from .test_mire060 import ok,command

@pytest.mark.asyncio
async def test_243_six_real_gift_icons(test_client,fresh_hut_per_test,monkeypatch):
    chrome=os.environ.get('SHRON_NIGHT234_CHROME')
    if not chrome:pytest.skip('Requires local Chromium and compiled private frontend')
    import uvicorn
    from app.main import app,static_dist
    from playwright.async_api import async_playwright
    assert static_dist
    for key in ('enable_adventure164','enable_road_content232','enable_content235236','enable_marineris234w','five_sparks153_enabled','enable_fate201','enable_decision_memory196'):
        monkeypatch.setattr(settings,key,True)
    client,sessions=test_client;rows=adv.catalogue({})
    cases=[(320,568,'cat','sole',1,[],'thread'),(390,844,'sleep','hare',2,[],'fur'),(402,874,'sea','restday',1,['alone'],'brooch'),(430,932,'sea','restday',2,['pair'],'flower'),(390,844,'sea','restday',3,[],'saltgift'),(402,874,'fair','dawn2',3,['flowing'],'spool')]
    output=Path(os.environ['SHRON_NIGHT234_OUT']);output.mkdir(parents=True,exist_ok=True)
    port=18755;url=f'http://127.0.0.1:{port}';server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',loop='asyncio',log_level='warning'));runner=asyncio.create_task(server.serve())
    data=[]
    try:
        for _ in range(100):
            if server.started:break
            await asyncio.sleep(.05)
        assert server.started
        async with async_playwright() as pw:
            browser=await pw.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--no-zygote','--disable-site-isolation-trials'],env={**os.environ,'LD_LIBRARY_PATH':'/tmp:'+os.environ.get('LD_LIBRARY_PATH',''),'FONTCONFIG_PATH':'/tmp/fonts'} if chrome=='/tmp/chromium' else os.environ)
            for w,h,root,stage,num,flags,gift in cases:
                code='story_marineris_'+gift;sid=mar.key(root);hero,headers,state=await direct_fixture(client,sessions,rows[sid],PROFILES[0])
                async with sessions() as db:
                    ch=await db.get(Character,hero);ch.customization_completed=True;ch.appearance={'preset':'preset_m_wanderer_0','customized':True}
                    raw=deepcopy(ch.narrative);raw.update(firstEvening224={'introSeen':True,'outingReturned':True})
                    raw[adv.STATE][sid]['stage']=stage;raw[adv.STATE][sid]['flags']=flags;raw['edge'][adv.SCENE]['stage']=stage;raw[mar.STATE]={'flags':flags};ch.narrative=raw
                    tg=await db.scalar(select(User.tg_id).join(Character).where(Character.id==hero));await db.commit()
                state=await game_view(client,headers);signed=_build_signed_init_data(tg,'Ива',settings.bot_token)
                ctx=await browser.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1)
                async def block(route):
                    if route.request.url.startswith(url+'/'):await route.continue_()
                    else:await route.abort()
                await ctx.route('**/*',block)
                await ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(signed)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
                page=await ctx.new_page();page.set_default_timeout(24000);errors=[];bad=[];requests=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('response',lambda r:bad.append(urlsplit(r.url).path) if '/assets/' in r.url and r.status>=400 else None)
                page.on('request',lambda r:requests.append(urlsplit(r.url).path) if '/items243-private/' in r.url else None)
                await page.goto(url,wait_until='domcontentloaded')
                action=f'side164:{sid}:{stage}:{stage}_{num}'
                button=page.locator('button[data-travel094-action='+json.dumps(action)+']:visible').first
                await button.wait_for()
                assert not requests,(stage,requests)
                prev=state
                async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command') as response:
                    await button.scroll_into_view_if_needed();await button.click()
                r=await response.value;assert r.ok;state=await r.json()
                receipt=state['edge']['decisionResult163'];assert any(x.get('code')==code and x['delta']==1 for x in receipt['changes'])
                node=page.locator('.decision163 [data-goods-code='+json.dumps(code)+'] .socket>img').first
                await node.wait_for();src=await node.evaluate('async e=>{await e.decode();return e.currentSrc}')
                assert '/items243-private/' in src and src.endswith('/'+code+'.webp'),(code,src)
                await page.screenshot(path=str(output/f'gift-{code}-{w}-receipt.png'))
                stale=await command(client,headers,prev['revision'],action);assert stale.status_code==200 and stale.json()['edge']['decisionResult163']==receipt
                await ok(client,headers,state,'home')
                async with sessions() as db:
                    items=(await db.scalars(select(Item).where(Item.owner_char_id==hero,Item.template_code==code))).all()
                    assert sum(i.quantity for i in items)==1
                await page.reload(wait_until='domcontentloaded')
                await page.locator('button.bag.nav217-entry').click()
                bag=page.get_by_role('dialog',name='Сумка и снаряжение')
                icon=bag.locator('.pack-grid button:has([data-goods-code='+json.dumps(code)+']) .socket>img').first
                await icon.scroll_into_view_if_needed();src2=await icon.evaluate('async e=>{await e.decode();return e.currentSrc}')
                assert src2.endswith('/'+code+'.webp') and '/items243-private/' in src2
                assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                await page.screenshot(path=str(output/f'gift-{code}-{w}-inventory.png'))
                assert not errors and not bad,(code,errors,bad)
                assert all(path.endswith('/'+code+'.webp') for path in requests),(code,requests)
                data.append({'code':code,'viewport':[w,h],'result':receipt['endingId'],'quantity':1,'receipt_src':src,'inventory_src':src2,'requests':requests,'errors':errors,'failedAssets':bad})
                await ctx.close()
            await browser.close()
        (output/'result243-gifts.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    finally:server.should_exit=True;await runner

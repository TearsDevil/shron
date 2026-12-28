"""Optional native Chromium acceptance. Only disposable PG and signed synthetic accounts."""
import asyncio
import base64
import json
import os
from pathlib import Path
import time
import uuid
import pytest

from app.core.config import settings
from app.models.game import Character, CharacterGender
from app.main import app, static_dist
from .test_package5_integration import test_client, fresh_hut_per_test, _build_signed_init_data


@pytest.mark.asyncio
async def test_chat_mobile_reply_cancel_swipe_reload(test_client, fresh_hut_per_test, monkeypatch):
    chrome=os.environ.get("SHRON_NIGHT234_CHROME")
    if not chrome:
        pytest.skip("Optional signed Chromium: use native_suite --night-chrome/--night-out")
    from playwright.async_api import async_playwright
    import uvicorn
    client,sessions=test_client
    monkeypatch.setattr(settings,'bot_token','123456:LOCAL_CHAT_234S')
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr("app.api.ws_hut.AsyncSessionLocal",sessions)
    assert static_dist is not None
    folder=Path(os.environ["SHRON_NIGHT234_OUT"]);folder.mkdir(parents=True,exist_ok=True)
    users=[]
    for name in ('Ива','Лев'):
        signed=_build_signed_init_data(uuid.uuid4().int % (2**51-1)+1,name,settings.bot_token)
        res=await client.post('/auth/telegram',json={'init_data':signed,'campaign_protocol':228})
        assert res.status_code==200,res.text
        users.append((name,signed,res.json()))
    ids=[uuid.UUID(row[2]['snapshot']['me']['id']) for row in users]
    async with sessions() as db:
        for cid,(name,signed,payload) in zip(ids,users):
            hero=await db.get(Character,cid)
            hero.onboarding_step=5;hero.customization_completed=True;hero.gender=CharacterGender.FEMALE
            hero.name=name;hero.appearance={'preset':'preset_f_herbalist_0'}
            hero.narrative={'version':'0.3.0','resident':True,'room':'izba','road_count':1,
                'position':[185,765],'revision':0,'rest':int(time.time()),
                'narrative':{'chapter_completed':True,'active_stage':8,
                'completed_stages':list(range(1,9)),'server_flags':['first_night_survived']}}
        await db.commit()
    hut=users[0][2]['snapshot']['hut']['id'];assert hut==users[1][2]['snapshot']['hut']['id']
    headers={'Authorization':'Bearer '+users[0][2]['access_token']}
    original=(await client.post(f'/hut/{hut}/talk',headers=headers,json={'id':str(uuid.uuid4()),'text':'Огонь горит. Дрова оставила у двери.'})).json()
    assert original['sender']==str(ids[0])
    port=18452
    url=f'http://127.0.0.1:{port}'
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',loop='asyncio',log_level='warning'))
    task=asyncio.create_task(server.serve())
    try:
        for _ in range(100):
            if server.started:break
            await asyncio.sleep(.05)
        else:raise RuntimeError('Loopback server not ready')
        async with async_playwright() as pw:
            b=await pw.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--single-process','--no-zygote','--disable-site-isolation-trials'])
            ctx=await b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
            await ctx.route('**/*',lambda route:route.continue_() if route.request.url.startswith(url+'/') else route.abort())
            await ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(users[1][1])+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
            # Optional exact accepted frontend for a same-fixture before shot.
            # The caller may place a baseline dist directory beside --night-out,
            # as <out>.baseline. Only the static mount changes; API/WS stay native.
            baseline=Path(str(folder)+".baseline")
            if (baseline/"index.html").is_file():
                import app.main as main
                from app.core.static_assets import BuildAssets
                mount=next(r for r in app.routes if getattr(r,"path",None)=="/assets")
                old_mount,old_dist=mount.app,main.static_dist
                try:
                    mount.app=BuildAssets(baseline);main.static_dist=baseline
                    before_page=await ctx.new_page()
                    await before_page.goto(url,wait_until="domcontentloaded")
                    await before_page.locator(".talk-key").click()
                    await before_page.locator(".talk-log article").filter(has_text=original["text"]).wait_for()
                    assert not await before_page.get_by_role("button",name="Ответить").count()
                    await before_page.screenshot(path=str(folder/"chat-before-390.png"))
                    await before_page.close()
                finally:
                    mount.app=old_mount;main.static_dist=old_dist
            page=await ctx.new_page();page.set_default_timeout(20000)
            errors=[];assets=[];posts=[];frames=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('response',lambda r:assets.append([r.status,r.url]) if '/assets/' in r.url and r.status>=400 else None)
            async def response(r):
                if r.request.method=='POST' and r.url.endswith('/talk'):
                    posts.append((r.status,await r.json()))
            page.on('response',response)
            async def open_chat():
                await page.goto(url,wait_until='domcontentloaded')
                await page.locator('.talk-key').click()
                await page.locator('[data-letter-id="'+original['id']+'"]').wait_for()
            cdp=await ctx.new_cdp_session(page)
            async def frame(q):
                frames.append(q['metadata'].get('timestamp',0))
                path=folder/'frames';path.mkdir(exist_ok=True)
                (path/f'{len(frames):06}.jpg').write_bytes(base64.b64decode(q['data']))
                await cdp.send('Page.screencastFrameAck',{'sessionId':q['sessionId']})
            try:
                await open_chat()
                row=page.locator('[data-letter-id="'+original['id']+'"]')
                await page.screenshot(path=str(folder/'chat-open-390.png'))
                await row.get_by_role('button',name='Ответить').click()
                composer=page.locator('.talk-composer-reply234s')
                await composer.wait_for();assert "Ива" in await composer.inner_text()
                assert "Дрова" in await composer.inner_text()
                await page.wait_for_timeout(500)
                for size in ('320x568','390x844','402x874','430x932'):
                    w,h=map(int,size.split('x'));await page.set_viewport_size({'width':w,'height':h})
                    await page.wait_for_timeout(100)
                    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    assert await composer.get_by_role('button',name='Отменить ответ').is_visible()
                    await page.screenshot(path=str(folder/f'chat-reply-{size}.png'))
                await page.set_viewport_size({'width':390,'height':844})
                await composer.get_by_role('button',name='Отменить ответ').click()
                await composer.wait_for(state='detached')
                cdp.on('Page.screencastFrame',frame)
                await cdp.send('Page.startScreencast',{'format':'jpeg','quality':80,'maxWidth':390,'maxHeight':844,'everyNthFrame':3})
                await page.wait_for_timeout(400)
                await row.get_by_role('button',name='Ответить').click()
                await composer.wait_for()
                await page.wait_for_timeout(450)
                await page.get_by_role('textbox',name='Сообщение').fill('Заберу дрова.')
                await page.get_by_role('button',name='Послать').click()
                reply=page.locator('.talk-log article').filter(has_text='Заберу дрова.')
                await reply.locator('.talk-quote234s').wait_for()
                assert reply and 'Ива' in await reply.locator('.talk-quote234s').inner_text()
                await page.screenshot(path=str(folder/'chat-sent-390.png'))
                await reply.locator('.talk-quote234s').click()
                assert await row.get_attribute('data-highlight')=='true'
                # Select with a genuine touch horizontal swipe, with the image
                # viewport unchanged. CDP touch events go through hit testing.
                rect=await row.locator('p').bounding_box();assert rect
                x=rect['x']+min(40,rect['width']/4);y=rect['y']+rect['height']/2
                await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
                for dx in (15,35,65,90):
                    await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+dx,'y':y}]})
                    await page.wait_for_timeout(30)
                await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
                await composer.wait_for()
                await composer.get_by_role('button',name='Отменить ответ').click()
                await composer.wait_for(state='detached')
                await page.get_by_role('textbox',name='Сообщение').fill('Скоро вернусь.')
                await page.wait_for_timeout(1300)
                await page.get_by_role('button',name='Послать').click()
                plain=page.locator('.talk-log article').filter(has_text='Скоро вернусь.')
                await plain.wait_for();assert await plain.locator('.talk-quote234s').count()==0
                await page.wait_for_timeout(300)
                await cdp.send('Page.stopScreencast')
                await page.reload(wait_until='domcontentloaded')
                await page.locator('.talk-key').click()
                await reply.locator('.talk-quote234s').wait_for();assert 'Дрова' in await reply.locator('.talk-quote234s').inner_text()
                # Hidden author content must disappear both in history and quotes;
                # persisted mute is reapplied after full document reload.
                await row.locator('summary').click()
                await row.get_by_role('button',name='Скрыть автора').click()
                await row.wait_for(state='detached')
                assert 'Исходная запись недоступна' in await reply.inner_text()
                assert 'Дрова оставила' not in await page.locator('.talk-log').inner_text()
                await page.reload(wait_until='domcontentloaded');await page.locator('.talk-key').click()
                await reply.wait_for();assert 'Исходная запись недоступна' in await reply.inner_text()
                await page.screenshot(path=str(folder/'chat-hidden-reload-390.png'))
                await page.get_by_role('button',name='Вернуть скрытых').click();await row.wait_for()
                assert 'Дрова' in await reply.locator('.talk-quote234s').inner_text()
                assert len(posts)==2 and posts[0][0]==posts[1][0]==200 and posts[0][1]['replyTo']==original['id'] and 'replyTo' not in posts[1][1],posts
                assert not errors and not assets,(errors,assets)
                (folder/'chat-browser.json').write_text(json.dumps({'widths':[320,390,402,430],'signed':True,'reply':True,'swipe':True,'cancel':True,'jump':True,'reload':2,'hide':True,'postStatuses':[r[0] for r in posts],'frames':frames,'jsErrors':errors,'assetErrors':assets},ensure_ascii=False,indent=2))
            except BaseException:
                (folder/'chat-browser-error.txt').write_text((await page.locator('body').inner_text())[:6000])
                await page.screenshot(path=str(folder/'chat-browser-error.png'))
                raise
            finally:await b.close()
    finally:
        server.should_exit=True;await task

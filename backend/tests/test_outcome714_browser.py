"""Directed native real UI and PostgreSQL contract; never physical Telegram."""
import json,os
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import text
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import expedition,survival,life153
from app.domains.combat import road431,release560
from app.models.game import Character,User,Item,ItemCategory,ItemRarity
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view,ok,command
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture

async def prepare(client,sessions,monkeypatch,mode):
    for name,val in [('app_env','development'),('bot_token','123456:TEST_BOT_TOKEN'),('secret_key','synthetic-714-browser-signed-only-secret'),('enable_card560_ambient',True),('enable_card663_release',True),('enable_card702_retained',True),('enable_card711_spiked_club',True),('five_sparks153_enabled',True),('enable_fate201',True)]:
        monkeypatch.setattr(settings,name,val)
    cid,headers=await make_hero(client,sessions,roads=8,hp=1 if mode in ('defeat','final') else 20 if mode=='hard' else 100)
    signed=await signed_fixture(sessions,cid)
    async with sessions() as db:
        ch=await db.get(Character,cid)
        cfg=game_data_manager.current
        recipe=cfg.recipes_riddles.recipes['spiked_club']
        perk=cfg.get_perk('splinter_bite')
        # Directed exact recipe gear; do not inject any terminal result.
        club=Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.WEAPON,template_code='spiked_club',equipped_slot='MAIN_HAND',rarity=ItemRarity.COMMON,quality_score=50,durability=recipe.base_durability,max_durability=recipe.base_durability,quantity=1,genetics={'materials':['dry_branch','rawhide_strap','forged_spike'],'stats':dict(recipe.base_stats),'perks':[{'code':'splinter_bite','modifiers':dict(perk.modifiers)}]})
        db.add(club);await db.flush();uid=club.id;await db.commit()
    monkeypatch.setattr(expedition.saga,'offer',lambda *a,**kw:[])
    monkeypatch.setattr(expedition.progression222,'trace_event',lambda *a,**kw:None)
    monkeypatch.setattr(settings,'app_env','production')
    login=await client.post('/auth/telegram',json={'init_data':signed})
    assert login.status_code==200,login.text
    headers={'Authorization':'Bearer '+login.json()['access_token']}
    v=await ok(client,headers,await game_view(client,headers),'depart:road:0:0')
    async with sessions() as db:
        ch=await db.get(Character,cid)
        raw=deepcopy(ch.narrative);survival.add_material(raw['edge'],'dry_branch',10)
        if mode=='final':raw['sparks153']={'sparks':1}
        ch.narrative=raw
        await db.commit()
    if mode in ('defeat','final'):monkeypatch.setattr(life153,'randbelow',lambda n:0)
    monkeypatch.setattr(expedition.random,'random',lambda:0)
    monkeypatch.setattr(road431.secrets,'randbits',lambda n:39)
    v=await ok(client,headers,await game_view(client,headers),'path:0')
    assert v['edge']['card431']['handLimit']==5 and v['edge']['card431']['playLimit']==3
    return cid,uid,headers,signed,v

def effect(row,label):
    return next((r.get('value',0) or 0 for r in row.get('preview',[]) if r['label']==label),0)

@pytest.mark.asyncio
@pytest.mark.parametrize('width,height,scale,mode',[(320,420,200,'hard'),(360,780,100,'retreat'),(375,667,150,'defeat'),(390,844,100,'victory'),(412,915,100,'hard'),(430,932,100,'retreat'),(320,220,100,'defeat')])
async def test_real_native_outcome714(test_client,fresh_hut_per_test,monkeypatch,width,height,scale,mode):
    if not os.getenv('SHRON714_CHROME') or not os.getenv('SHRON714_OUT'):pytest.skip('independent signed Chromium required')
    assert urlsplit(os.environ['SHRON_TEST_DATABASE_URL']).hostname=='127.0.0.1'
    from playwright.async_api import async_playwright
    client,sessions=test_client
    cid,uid,headers,signed,v=await prepare(client,sessions,monkeypatch,mode)
    out=Path(os.environ['SHRON714_OUT']);out.mkdir(parents=True,exist_ok=True)
    tag=f'{width}x{height}-{scale}-{mode}'
    port=18874
    server,run=await start_server(port)
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,os.environ['SHRON714_CHROME'])
            ctx,page=await page_for(browser,f'http://127.0.0.1:{port}',width,height,signed)
            errors=[];writes=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda r:writes.append(r.post_data_json) if r.method=='POST' and urlsplit(r.url).path=='/v030/command' else None)
            await page.goto(f'http://127.0.0.1:{port}',wait_until='domcontentloaded')
            await page.evaluate("(n)=>document.documentElement.style.setProperty('font-size',n+'%','important')",scale)
            shell=page.get_by_role('dialog',name='Схватка в пути');await shell.wait_for()
            for _ in range(30):
                c=(v.get('edge') or {}).get('card431')
                if not c:break
                row=None
                if mode=='retreat':
                    button=shell.get_by_role('button',name='Отступить');action='card431:retreat'
                elif mode=='defeat':
                    button=shell.get_by_role('button',name='Конец хода');action='card431:end'
                else:
                    legal=[r for r in c['hand'] if r['enabled']]
                    row=max(legal,key=lambda x:effect(x,'Урон'),default=None)
                    if row:
                        await shell.locator('.card405-hand button').nth(c['hand'].index(row)).click()
                        button=shell.get_by_role('button',name='Сыграть карту');action='card431:play:'+row['id']
                    else:button=shell.get_by_role('button',name='Конец хода');action='card431:end'
                old=v
                async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and r.request.post_data_json['action']==action) as pending:
                    await button.click()
                response=await pending.value;assert response.ok,await response.text()
                v=await response.json();assert v['revision']==old['revision']+1
                await page.wait_for_timeout(300)
            edge=v.get('edge') or {};summary=v.get('returnSummary') if not edge else None
            receipt=edge.get('battleOutcome153') if edge else summary['battleOutcome153']
            p=receipt['presentation714'];assert p['revision']==v['revision']
            assert not ({'hand','draw','cards','sources','seed'} & set(p))
            expected='victory' if mode in ('victory','hard') else mode
            assert receipt['kind']==expected,receipt
            assert p['hp']==0 if mode=='defeat' else p['hp']>0
            if mode=='hard':assert p['hp']<=p['maxHp']*.25
            assert p['gear'][0]['code']=='spiked_club'
            if mode=='retreat':
                assert p['bag'][0]['quantity']+p['lostLoot'][0]['quantity']==10
                assert p['lostLoot'][0]['quantity']>0
            if mode=='defeat':
                assert summary['lifeOutcome153']['lost_spark'] and p['sparks']==4
                assert p['bag']==summary['loot']
            if expected=='victory':assert receipt['experience']>0 and receipt['loot']==[]
            dialog=page.locator('dialog[data-outcome714="'+mode+'"]');await dialog.wait_for()
            await dialog.locator('[data-result-scene714]').wait_for()
            for _ in range(30):
                if await dialog.locator('canvas[data-hero-pose]').count():break
                await page.wait_for_timeout(100)
            expected_pose='defeat' if mode=='defeat' else 'victory' if mode=='victory' else None
            if expected_pose:await dialog.locator(f'canvas[data-hero-pose="{expected_pose}"]').wait_for(state='attached',timeout=10000)
            assert await dialog.locator('canvas[data-hero-pose]').count(), 'Expected actual dynamic hero rig'
            pose=await dialog.locator('canvas[data-hero-pose]').first.get_attribute('data-hero-pose')
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            for name in ('Здоровье','Силы'):
                meter=dialog.locator('.out714-vitals').get_by_role('meter',name=name)
                assert await meter.count()==1
                rect=await meter.bounding_box();assert rect and rect['x']>=-1 and rect['x']+rect['width']<=width+1
                if height>=420:assert rect['y']>=0 and rect['y']+rect['height']<=height+1,rect
            captions=dialog.locator('.out714-vitals .kit681-meter-caption')
            assert await captions.count()==2
            header=await dialog.locator('.out714-header').bounding_box();assert header
            for caption in await captions.all():
                box=await caption.bounding_box();assert box and box['y']>=header['y']+header['height']-1,(header,box)
                if height>=420:assert await caption.evaluate("e=>{const r=e.getBoundingClientRect(),at=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return !!at&&(at===e||e.contains(at));}"), 'Vitals caption obscured'
            title=await dialog.locator('header h2').inner_text();assert title
            # At short height the scroll surface must remain usable; controls
            # reachable with scroll, never clipped horizontally.
            for button in await dialog.locator('footer button').all():
                await button.scroll_into_view_if_needed()
                rect=await button.bounding_box();assert rect and rect['x']>=-1 and rect['x']+rect['width']<=width+1 and rect['y']>=-1 and rect['y']+rect['height']<=height+1,rect
                assert await button.is_enabled()
            await dialog.locator('main').evaluate('e=>e.scrollTop=0')
            await page.screenshot(path=str(out/f'{tag}-scene.png'))
            if (width,mode) in ((375,'defeat'),(390,'victory'),(412,'hard')):
                await page.wait_for_timeout(1750)
                if expected_pose:assert await dialog.locator(f'canvas[data-hero-pose="{expected_pose}"]').count()
                await page.screenshot(path=str(out/f'{tag}-settled.png'))
            await dialog.locator('main').evaluate('e=>e.scrollTop=e.scrollHeight')
            await page.screenshot(path=str(out/f'{tag}-facts.png'))
            actual=await game_view(client,headers);assert actual['revision']==v['revision']
            posts=len(writes)
            # Reconnect restores the exact receipt without duplicating reward/debit.
            await page.reload(wait_until='domcontentloaded')
            await dialog.wait_for();await page.wait_for_timeout(350)
            assert len(writes)==posts
            assert (await game_view(client,headers))['revision']==v['revision']
            replay=await command(client,headers,old['revision'],action)
            assert replay.status_code in (200,409)
            assert (await game_view(client,headers))['revision']==v['revision']
            async with sessions() as db:
                ch=await db.get(Character,cid);club=await db.get(Item,uid)
                saved=ch.narrative['edge']['battleOutcome153'] if edge else ch.narrative['return_summary']['battleOutcome153']
                assert saved['presentation714']==p
                if expected=='victory':
                    grants=(await db.execute(text("SELECT amount FROM public.shron_fate201_grant WHERE character_id=:c AND (grant_key='203:enemy:road:REG_045_BLACKWOODS' OR grant_key LIKE '203:repeat:enemy:%')"),{'c':cid})).all()
                    assert len(grants)==2 and sum(x[0] for x in grants)==receipt['experience']
                if mode=='retreat':assert club and club.durability==club.max_durability
            # Local dismissal is not a game action; reload must not obstruct the next action.
            await dialog.locator('footer button').first.click()
            await dialog.wait_for(state='detached')
            assert len(writes)==posts
            await page.reload(wait_until='domcontentloaded');await page.wait_for_timeout(450)
            assert not await page.locator('dialog[data-outcome714]').count()
            assert len(writes)==posts
            assert not errors,errors
            (out/f'{tag}.json').write_text(json.dumps({'receipt':receipt,'summary':summary,'posts':writes,'physicalTelegram':False,'errors':errors,'heroPose':pose},ensure_ascii=False,indent=2))
            await ctx.close();await browser.close()
    finally:
        server.should_exit=True;await run
        from app.core.database import engine
        await engine.dispose()

@pytest.mark.asyncio
async def test_714_native_active_home_preserves_settlement(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    cid,uid,headers,_,v=await prepare(client,sessions,monkeypatch,'retreat')
    v=await ok(client,headers,v,'home')
    summary=v['returnSummary'];receipt=summary['battleOutcome153']
    assert receipt['kind']=='retreat'
    p=receipt['presentation714'];assert p['revision']==v['revision']
    assert p['bag']==summary['loot'] and p['lostLoot'][0]['quantity']==summary['lostOnReturn']
    async with sessions() as db:
        ch=await db.get(Character,cid);assert ch.narrative['edge'] is None
        assert ch.narrative['return_summary']['battleOutcome153']==receipt

@pytest.mark.asyncio
async def test_714_native_draw_at_existing_turn_limit(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    cid,uid,headers,_,v=await prepare(client,sessions,monkeypatch,'retreat')
    # Boundary saved-state fixture, not 29 natural rounds. No terminal
    # state is manufactured: the real 30th end turn decides the result.
    async with sessions() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        pin=raw['edge'][road431.KEY];pin['battle']['turn']=30
        assert release560.valid(pin) and not pin['battle']['result']
        ch.narrative=raw;await db.commit()
    v=await ok(client,headers,await game_view(client,headers),'card431:end')
    assert not v['edge'].get('card431')
    receipt=v['edge']['battleOutcome153'];assert receipt['kind']=='retreat'
    p=receipt['presentation714'];assert p['revision']==v['revision'] and p['hp']>0
    assert p['bag'][0]['quantity']+p['lostLoot'][0]['quantity']==10
    async with sessions() as db:
        ch=await db.get(Character,cid)
        assert ch.narrative['card456Receipt']['outcome']=='draw'
    # The next real read/action must not carry a stale battle result.
    home=await ok(client,headers,v,'home')
    assert not home['returnSummary'].get('battleOutcome153')

@pytest.mark.asyncio
async def test_714_last_spark_uses_existing_canonical_spirit(test_client,fresh_hut_per_test,monkeypatch):
    if not os.getenv('SHRON714_CHROME') or not os.getenv('SHRON714_OUT'):pytest.skip('independent signed Chromium required')
    assert urlsplit(os.environ['SHRON_TEST_DATABASE_URL']).hostname=='127.0.0.1'
    from playwright.async_api import async_playwright
    client,sessions=test_client
    cid,uid,headers,signed,v=await prepare(client,sessions,monkeypatch,'final')
    assert v['edge']['card431']['sparks']==1
    # Actual end-turn damage and native last-spark settlement, not a forged
    # result or forced final state. One-spark starting character is a fixture.
    v=await ok(client,headers,v,'card431:end')
    summary=v['returnSummary'];p=summary['battleOutcome153']['presentation714']
    assert p['sparks']==0 and p['hp']==0 and summary['lifeOutcome153']['lost_spark']
    async with sessions() as db:
        ch=await db.get(Character,cid)
        assert ch.narrative['sparks153']['sparks']==0 and ch.narrative['edge'] is None
    out=Path(os.environ['SHRON714_OUT']);out.mkdir(parents=True,exist_ok=True)
    port=18874;server,run=await start_server(port)
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,os.environ['SHRON714_CHROME'])
            ctx,page=await page_for(browser,f'http://127.0.0.1:{port}',390,844,signed)
            writes=[]
            page.on('request',lambda r:writes.append(r.post_data_json) if r.method=='POST' and urlsplit(r.url).path=='/v030/command' else None)
            await page.goto(f'http://127.0.0.1:{port}',wait_until='domcontentloaded')
            await page.locator('[data-sparks153-spirit=true]').first.wait_for(state='attached')
            await page.wait_for_timeout(500)
            assert not await page.locator('dialog[data-outcome714]').count()
            assert not await page.get_by_role('button',name='Очнуться в Схроне').count()
            assert not writes
            assert (await game_view(client,headers))['revision']==v['revision']
            await page.screenshot(path=str(out/'390x844-final-spirit.png'))
            (out/'390x844-final-spirit.json').write_text(json.dumps({'summary':summary,'posts':writes,'physicalTelegram':False},ensure_ascii=False,indent=2))
            await ctx.close();await browser.close()
    finally:
        server.should_exit=True;await run
        from app.core.database import engine
        await engine.dispose()

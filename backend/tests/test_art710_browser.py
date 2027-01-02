"""Exact ART-710 source and read-only art checks with directed synthetic native
gear and seed in isolated PostgreSQL. Signed mobile Chromium, no real players,
physical Telegram, or claim of natural campaign progression."""
import hashlib,json,os
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character,Item,ItemCategory,ItemRarity
from app.domains.combat import cards439,cards483,gear631,release560,road431
from app.domains.world import expedition
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view,ok
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture

ROOT=Path(__file__).resolve().parents[2]
ROWS={x['id']:x for x in json.loads((ROOT/'frontend/build/art710-manifest.json').read_text())['items']}
CARDS={'c454_021','c454_026','parry'}

@pytest.mark.asyncio
async def test_art710_signed_native_sources(test_client,fresh_hut_per_test,monkeypatch):
    chrome=os.environ.get('SHRON710_CHROME');out=os.environ.get('SHRON710_OUT')
    if not chrome or not out:pytest.skip('Isolated Chromium not configured')
    assert urlsplit(os.environ['SHRON_TEST_DATABASE_URL']).hostname=='127.0.0.1'
    from playwright.async_api import async_playwright
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    for k,v in (('app_env','development'),('bot_token','123456:TEST_BOT_TOKEN'),('enable_card560_ambient',True),('enable_card663_release',True),('enable_card702_retained',True)):
        monkeypatch.setattr(settings,k,v)
    monkeypatch.setattr(release560,'scope',lambda db:True)
    client,sessions=test_client;hero,headers=await make_hero(client,sessions,roads=8,hp=85);signed=await signed_fixture(sessions,hero)
    async with sessions() as db:
        ch=await db.get(Character,hero)
        worn=[]
        for code,cat,slot in [('iron_cleaver',ItemCategory.WEAPON,'MAIN_HAND'),('hide_coat',ItemCategory.ARMOR,'BODY')]:
            recipe=game_data_manager.current.recipes_riddles.recipes[code]
            i=Item(owner_char_id=hero,hut_id=ch.hut_id,category=cat,equipped_slot=slot,template_code=code,rarity=ItemRarity.COMMON,quality_score=50,durability=recipe.base_durability,max_durability=recipe.base_durability,quantity=1,genetics={'stats':dict(recipe.base_stats)})
            db.add(i);worn.append(i)
        boot=Item(owner_char_id=hero,hut_id=ch.hut_id,category=ItemCategory.ARMOR,template_code='tikh_dry_boots',rarity=ItemRarity.COMMON,quantity=1,durability=20,max_durability=20,genetics={})
        db.add(boot);await db.flush();bid=boot.id
        assert all(gear631.quote(i) for i in worn)
        # Purpose-specific test seed only; choose a legal initial hand whose
        # exact art sources cover the three corrections without editing the hand.
        rules=release560.SPECS['REG_045_BLACKWOODS'][-1]
        for seed in range(500):
            b=cards483.start(ch,worn,seed,size=24,retain=False,enemy='ordinary',enemy_hp=10,enemy_rules=rules,road=True,magic=False,hand_rules=cards439.HAND702)
            if CARDS<={b['cards'][k] for k in b['hand']}:break
        else:raise AssertionError('No diagnostic seed')
        await db.commit()
    monkeypatch.setattr(road431.secrets,'randbits',lambda n:seed)
    monkeypatch.setattr(settings,'app_env','production')
    port=58472;origin=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    seen={};errors=[];bad=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,origin,390,844,signed)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('response',lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
            await page.goto(origin,wait_until='domcontentloaded')
            async def check(im,code):
                await im.wait_for();await im.evaluate('e=>e.decode()')
                src=await im.evaluate('e=>e.currentSrc')
                assert src.endswith('/art710-approved/'+code+'.webp'),(code,src)
                assert await im.evaluate('e=>[e.naturalWidth,e.naturalHeight]')==[512,512]
                r=await page.request.get(src);assert r.ok;raw=await r.body()
                assert hashlib.sha256(raw).hexdigest()==ROWS[code]['sha256']
                seen[code]=src
            await page.locator('footer.home button.bag').click();bag=page.locator('.ui096-inventory');await bag.wait_for()
            tile=bag.locator(f'.pack-grid [data-bag-item702="{bid}"]');await tile.wait_for();await tile.scroll_into_view_if_needed()
            await check(tile.locator('.goods .socket>img').first,'tikh_dry_boots');assert not await tile.locator('.atlas-cell').count();await page.screenshot(path=str(out/'390-boots-bag.png'))
            await tile.click();passport=bag.locator('[data-passport702=owner]');await passport.wait_for();await check(passport.locator('.passport702-art .goods .socket>img'),'tikh_dry_boots')
            await passport.locator('.passport702-altar').scroll_into_view_if_needed();await page.screenshot(path=str(out/'390-boots-passport.png'))
            # Native separate API from actual server, only synthetic account.
            v=await ok(client,headers,await game_view(client,headers),'depart:road:0:0')
            base=expedition.random.choice
            monkeypatch.setattr(expedition.random,'choice',lambda rows:next((r for r in rows if isinstance(r,dict) and str(r.get('id','')).startswith(('EVT_045_BW_','EVT_045_R1A_BW_'))),base(rows)))
            monkeypatch.setattr(expedition.random,'random',lambda:0.0)
            v=await ok(client,headers,v,'path:0')
            c=v['edge']['card431'];assert c['handLimit']==5 and c['slotsRemaining']==3
            assert CARDS<={r['code'] for r in c['hand']}
            assert c['sources']['weapon']['template']=='iron_cleaver' and c['sources']['armor']['template']=='hide_coat' and c['armorCondition']>0
            await page.reload(wait_until='domcontentloaded')
            shell=page.get_by_role('dialog',name='Схватка в пути');await shell.wait_for()
            for index,r in enumerate(c['hand']):
                if r['code'] not in CARDS:continue
                role='armor' if r['code']=='parry' else 'weapon';assert r['sourceRole']==role and r['sourceTemplate']==c['sources'][role]['template']
                await check(shell.locator('.card405-hand button').nth(index).locator('.card497-picture>img'),r['code'])
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');await page.screenshot(path=str(out/'390-card-hand.png'))
            await page.set_viewport_size({'width':320,'height':430})
            await page.evaluate('document.documentElement.style.setProperty("font-size","200%","important")')
            for button in (shell.get_by_role('button',name='Конец хода'),shell.get_by_role('button',name='Отступить'),shell.get_by_role('button',name='Сверить бой')):
                box=await button.bounding_box();assert box and box['x']>=-1 and box['x']+box['width']<=321 and box['y']>=0 and box['y']+box['height']<=431,box
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            await page.screenshot(path=str(out/'320-card-hand.png'))
            at=next(i for i,r in enumerate(c['hand']) if r['code']=='c454_021')
            face=shell.locator('.card405-hand button').nth(at)
            await face.scroll_into_view_if_needed()
            # At 200% font and short screen, require a real card interaction,
            # not a screenshot of footer alone; the hand scrolls independently.
            await face.click()
            await shell.get_by_role('button',name='Сыграть карту').wait_for()
            await page.screenshot(path=str(out/'320-card-detail.png'))
            play=shell.get_by_role('button',name='Сыграть карту');await play.scroll_into_view_if_needed();assert await play.is_enabled()
            b=await play.bounding_box();assert b and b['x']>=-1 and b['x']+b['width']<=321 and b['y']>=0 and b['y']+b['height']<=431,b
            await page.screenshot(path=str(out/'320-card-play.png'))
            for button in (shell.get_by_role('button',name='Конец хода'),shell.get_by_role('button',name='Отступить'),shell.get_by_role('button',name='Сверить бой')):
                box=await button.bounding_box();assert box and box['x']>=-1 and box['x']+box['width']<=321 and box['y']>=0 and box['y']+box['height']<=431,box
            # Read-only reconnect: no change of the active turn or retained hand.
            await page.reload(wait_until='domcontentloaded');await shell.wait_for()
            assert (await game_view(client,headers))['revision']==v['revision']
            assert (await game_view(client,headers))['edge']['card431']==c
            assert not errors and not bad,(errors,bad)
            await ctx.close();await browser.close()
        async with sessions() as db:
            i=await db.get(Item,bid);assert i.owner_char_id==hero and i.template_code=='tikh_dry_boots' and i.quantity==1 and i.durability==20
        (out/'native-proof.json').write_text(json.dumps({'art':seen,'seed':seed,'nativeSources':{r['code']:r['sourceRole'] for r in c['hand']},'retained5x3':True,'sameRevisionAfterReconnect':True,'shortScreenCardSelectionAndReachablePlay':True,'mobileChromium':[[390,844,100],[320,430,200]],'physicalTelegram':False,'syntheticDirected':True,'errors':errors,'badAssets':bad},ensure_ascii=False,indent=2))
    finally:server.should_exit=True;await run

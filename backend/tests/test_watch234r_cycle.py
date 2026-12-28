"""Closed end-to-end watch acceptance, native signed accounts and real scheduler.

Prepared resident fixture/ordinary materials; simulated local MSK clock only.
No mock RNG, award, wave resolver, crafting, equipment or snapshot.
Optional actual Chromium screenshots: SHRON_NIGHT234_CHROME/SHRON_NIGHT234_OUT.
"""
import asyncio
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import time
import uuid
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select, text

from app.core.config import settings
from app.domains.hut import service, siege226, night230
from app.domains.combat import service as combat_service
from app.domains.world import fate201
from app.domains.crafting import mastery, workshop125, equipment160
from app.core.game_data import game_data_manager
from app.models.game import Character, CharacterGender, Hut, HutPhase, HutRoom, Item, ItemCategory
from app.scheduler import msk_cycle

from .test_mire060 import items_by_code
from .test_package5_integration import test_client, fresh_hut_per_test, _build_signed_init_data

ROLES = ('DOOR_TRAPS','WATCH_GUARD','HEARTH_MEDIC','SLEEP')
BOT = '123456:LOCAL_WATCH_234R'


async def browser_morning(signed, day, expected_xp, expected_rewards, reward_codes=None):
    """Same FastAPI app and test DB, no request mocks or alternate UI."""
    chrome = os.environ.get('SHRON_NIGHT234_CHROME')
    if not chrome:
        return
    import uvicorn
    from playwright.async_api import async_playwright
    from app.main import app,static_dist
    assert static_dist is not None, "Build closed frontend before starting pytest"
    folder=Path(os.environ['SHRON_NIGHT234_OUT']);folder.mkdir(parents=True,exist_ok=True)
    port=int(os.environ.get('SHRON_NIGHT234_HTTP_PORT','18755'))
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',loop='asyncio',log_level='warning'))
    task=asyncio.create_task(server.serve())
    try:
        for i in range(100):
            if server.started:break
            await asyncio.sleep(.05)
        else:raise RuntimeError('Local QA server not ready')
        url=f'http://127.0.0.1:{port}'
        async with async_playwright() as pw:
            b=await pw.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--single-process','--no-zygote','--disable-site-isolation-trials'])
            ctx=await b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
            async def block_external(route):
                if route.request.url.startswith(url+'/'):await route.continue_()
                else:await route.abort()
            await ctx.route('**/*',block_external)
            await ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(signed)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
            page=await ctx.new_page()
            page.set_default_timeout(20000)
            errors=[];assets=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('response',lambda r:assets.append(r.url) if '/assets/' in r.url and r.status>=400 else None)
            async def open_morning():
                await page.goto(url,wait_until='domcontentloaded')
                await page.locator('button.hut.nav217-entry').click()
                await page.locator('.council').get_by_role('button',name='Дозор',exact=True).click()
                try:
                    await page.locator('.night226-morning').wait_for()
                except Exception:
                    print('WATCH BROWSER DIAGNOSTIC', (await page.locator('body').inner_text())[:4000], 'errors', errors)
                    raise
            try:
                await open_morning()
                morning=page.locator('.night226-morning')
                text=await morning.inner_text()
                assert f'На рассвете · ночь {day}' in text
                assert all(s in text for s in ('03:00','13:00','21:00','Твоя часть ночи','Засовы и ловушки',f'Опыт +{expected_xp}')),text
                for name,n in expected_rewards.items():
                    assert f'{name} ×{n}' in ' '.join(text.split()),text
                for size in ('320x568','390x844','402x874','430x932'):
                    w,h=map(int,size.split('x'))
                    await page.set_viewport_size({'width':w,'height':h})
                    await page.locator('.night226-morning h3').scroll_into_view_if_needed()
                    await page.wait_for_timeout(150)
                    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    await page.screenshot(path=str(folder/f'night234r-morning-{size}.png'))
                    await page.locator('.night230-personal').scroll_into_view_if_needed()
                    await page.wait_for_timeout(100)
                    await page.screenshot(path=str(folder/f'night234r-personal-{size}.png'))
                await page.reload(wait_until='domcontentloaded')
                await open_morning()
                assert (await page.locator('.night226-morning').inner_text())==text
                # QA067: actual server-awarded materials use the same Goods
                # art in the summary and signed bag after a page reopen. A
                # separately crafted extra pin guarantees the reported item
                # can be verified independently of the natural reward roll.
                icon_results=[];reward_sources={}
                for code,qty in (reward_codes or {}).items():
                    row=page.locator('.night230-personal [data-goods-code='+json.dumps(code)+']').first
                    assert await row.count(),code
                    await row.scroll_into_view_if_needed()
                    await row.locator('.socket img').first.evaluate("i=>i.decode()")
                    assert await row.locator('.socket img').first.evaluate("i=>i.naturalWidth>0")
                    reward_sources[code]=await row.locator('.socket img').first.evaluate("i=>i.currentSrc")
                    assert await row.locator('..').locator('b').inner_text()==f'×{qty}'
                # Native day shop: actual offers and their exchange detail.
                await page.locator('summary').filter(has_text='Коробейник').click()
                offers=page.locator('[data-peddler168-offer]')
                await offers.first.wait_for()
                offer=offers.first
                await offer.scroll_into_view_if_needed()
                await offer.locator('.goods .socket img').first.evaluate("i=>i.decode()")
                await offer.click()
                price=page.locator('.peddler168-detail .peddler168-material .goods .socket img').first
                await price.scroll_into_view_if_needed(); await price.evaluate("i=>i.decode()")
                assert await price.evaluate("i=>i.naturalWidth>0")
                await page.screenshot(path=str(folder/'icons234s-trade.png'))
                await page.locator('.oak-modal .wax-close').first.click()
                await page.locator('button.bag.nav217-entry').click()
                bag=page.get_by_role('dialog',name='Сумка и снаряжение')
                pin=bag.locator('.pack-grid button:has([data-goods-code="watch_black_pin"])').first

                old_pin='/assets/041/forged_spike.webp'
                exact_pin='/assets/night234t/watch_black_pin.webp'
                await pin.scroll_into_view_if_needed()
                starting_src=await pin.locator('.goods .socket>img').first.evaluate("async i=>{await i.decode();return i.currentSrc}")
                private_art=starting_src.endswith(exact_pin)
                desired_pin=exact_pin if private_art else old_pin
                assert starting_src.endswith(desired_pin)
                if private_art:assert all(src.endswith('/assets/night234t/'+code+'.webp') for code,src in reward_sources.items())
                for size in ('320x568','390x844','402x874','430x932'):
                    w,h=map(int,size.split('x'))
                    await page.set_viewport_size({'width':w,'height':h})
                    await pin.scroll_into_view_if_needed()
                    img=pin.locator('.goods .socket > img').first
                    await img.evaluate("i=>i.decode()")
                    assert await img.evaluate("(i,path)=>i.naturalWidth>0 && i.getBoundingClientRect().width>12 && i.currentSrc.endsWith(path)",desired_pin)
                    assert not await pin.locator('.goods-label').is_visible()
                    assert await pin.locator('.ui096-count').is_visible()
                    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    await page.screenshot(path=str(folder/f'icons234s-bag-{size}.png'))
                    icon_results.append(size)
                await pin.click()
                card=bag.get_by_role('region',name='Карточка предмета')
                assert 'Чёрная закалённая шпилька' in await card.inner_text()
                await page.screenshot(path=str(folder/'icons234s-inspection.png'))
                await bag.get_by_role('button',name='Закрыть',exact=True).click()
                await page.locator('.fixture.chest').click()
                chest=page.get_by_role('dialog',name='Общий ларь')
                await chest.get_by_role('button',name='Рюкзак',exact=True).click()
                chest_pin=chest.locator('.pack-grid button:has([data-goods-code="watch_black_pin"])').first
                await chest_pin.scroll_into_view_if_needed()
                await chest_pin.locator('.goods .socket>img').first.evaluate("i=>i.decode()")
                assert await chest_pin.locator('.goods .socket>img').first.evaluate("(i,path)=>i.naturalWidth>0 && i.currentSrc.endsWith(path)",desired_pin)
                await chest_pin.click()
                assert 'Чёрная закалённая шпилька' in await chest.get_by_label('Выбранный материал').inner_text()
                await page.screenshot(path=str(folder/'icons234s-chest.png'))
                # Force the real art request to fail; the tile must keep an icon
                # and complete name on tap, rather than text spilling into ×N.
                await chest.get_by_role('button',name='Закрыть',exact=True).click()
                if private_art:
                    # First only the exact new icon fails: previous 234S proxy
                    # is still available. Then both fail: category contour.
                    await page.route('**/assets/night234t/watch_black_pin.webp',lambda r:r.abort())
                    await page.reload(wait_until='domcontentloaded')
                    await page.locator('button.bag.nav217-entry').click()
                    pin=page.get_by_role('dialog',name='Сумка и снаряжение').locator('.pack-grid button:has([data-goods-code="watch_black_pin"])').first
                    await pin.scroll_into_view_if_needed()
                    proxy=pin.locator('.goods .socket>img[src$="/assets/041/forged_spike.webp"]')
                    await proxy.wait_for();assert await proxy.evaluate("async i=>{await i.decode();return i.naturalWidth>0}")
                    await page.screenshot(path=str(folder/'icons234t-proxy-fallback.png'))
                await page.route('**/assets/041/forged_spike.webp',lambda r:r.abort())
                await page.reload(wait_until='domcontentloaded')
                await page.locator('button.bag.nav217-entry').click()
                pin=page.get_by_role('dialog',name='Сумка и снаряжение').locator('.pack-grid button:has([data-goods-code="watch_black_pin"])').first
                await pin.scroll_into_view_if_needed()
                fallback=pin.locator('[data-goods-art="category"] img.goods-category234s')
                await fallback.wait_for()
                await fallback.evaluate("i=>i.decode()")
                assert await fallback.evaluate("i=>i.naturalWidth>0") and await pin.locator('.ui096-count').is_visible()
                assert not await pin.locator('.goods-label').is_visible()
                await page.screenshot(path=str(folder/'icons234s-forced-fallback.png'))
                await page.unroute('**/assets/041/forged_spike.webp')
                if private_art:await page.unroute('**/assets/night234t/watch_black_pin.webp')
                await page.reload(wait_until='domcontentloaded')
                await page.locator('button.bag.nav217-entry').click()
                pin=page.get_by_role('dialog',name='Сумка и снаряжение').locator('.pack-grid button:has([data-goods-code="watch_black_pin"])').first
                await pin.scroll_into_view_if_needed()
                assert await pin.locator('.goods .socket>img').first.evaluate("async (i,path)=>{await i.decode();return i.currentSrc.endsWith(path)}",desired_pin)
                # Existing actual recipe catalogue uses output IDs (not label
                # strings); all nine alternative material outputs must load.
                await page.get_by_role('dialog',name='Сумка и снаряжение').get_by_role('button',name='Закрыть',exact=True).click()
                await page.locator('.fixture.hatch_stand').click()
                await page.locator('.workshop button.workbench').click()
                bench=page.get_by_role('dialog',name='Верстак')
                await bench.locator('[data-station="materials"]').scroll_into_view_if_needed()
                await bench.locator('[data-station="materials"]').click()
                night_cards=bench.locator('[data-recipe220^="watch_prepare_"]')
                await night_cards.first.wait_for()
                assert await night_cards.count()==9
                for card in await night_cards.all():
                    await card.scroll_into_view_if_needed()
                    im=card.locator('.goods .socket img').first
                    assert await im.evaluate("async i=>{await i.decode();return i.naturalWidth>0}")
                    assert await card.locator('.goods').get_attribute('data-goods-art')=='image'
                    if private_art:
                        code=await card.locator('.goods').get_attribute('data-goods-code')
                        assert await im.evaluate("(i,path)=>i.currentSrc.endsWith(path)",'/assets/night234t/'+code+'.webp')
                recipe=bench.locator('[data-recipe220="watch_prepare_black_pin"]')
                await recipe.scroll_into_view_if_needed()
                await page.screenshot(path=str(folder/'icons234s-workbench.png'))
                await recipe.click()
                detail=bench.get_by_label('Выбранный рецепт припасов')
                art=detail.locator('.bench-product [data-goods-code="watch_black_pin"] .socket>img')
                assert await art.evaluate("async (i,path)=>{await i.decode();return i.currentSrc.endsWith(path)}",desired_pin)
                assert 'Чёрная закалённая шпилька' in await detail.inner_text()
                await page.screenshot(path=str(folder/'icons234s-recipe-detail.png'))
                assert not errors and not assets,(errors,assets)
                (folder/'night234r-browser.json').write_text(json.dumps({'widths':[320,390,402,430],'signed':True,'morning':text,'jsErrors':errors,'assetErrors':assets,'iconWidths':icon_results,'actualRewardCodes':reward_codes or [],'fallbackAndReload':True,'nightRecipeImages':9,'nativeTrade':True,'privateArt234t':private_art,'primaryPinSource':desired_pin,'actualRewardSources':reward_sources},ensure_ascii=False,indent=2))
            except BaseException:
                (folder/'night234r-browser-error.txt').write_text((await page.locator('body').inner_text())[:6000])
                await page.screenshot(path=str(folder/'night234r-browser-error.png'))
                raise
            finally:await b.close()
    finally:
        server.should_exit=True
        await task


@pytest.mark.asyncio
async def test_signed_scheduler_day_full_night_morning(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    for flag in ('enable_fate201','enable_siege226','enable_night230','enable_equipment160','enable_gear160','enable_road_content232','enable_adventure164','five_sparks153_enabled'):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,'bot_token',BOT)
    monkeypatch.setattr(settings,'fate201_secret','watch234r-only-synthetic-proof-0123456789')
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'fate203_progression','moderate')
    monkeypatch.setattr(msk_cycle,'AsyncSessionLocal',sessions)
    # Advance the real cycle formula through an isolated calendar (no real wait).
    zone=ZoneInfo('Europe/Moscow')
    clock=[datetime(2026,12,26,18,tzinfo=zone)]
    class Clock(datetime):
        @classmethod
        def now(cls,tz=None):
            value=clock[0]
            return value.astimezone(tz) if tz is not None else value.replace(tzinfo=None)
    original_cycle=service.compute_msk_cycle
    def cycle(now=None):return original_cycle(clock[0] if now is None else now)
    monkeypatch.setattr(service,'compute_msk_cycle',cycle)
    monkeypatch.setattr(msk_cycle,'compute_msk_cycle',cycle)
    monkeypatch.setattr(msk_cycle,'datetime',Clock)
    monkeypatch.setattr(siege226,'datetime',Clock)
    monkeypatch.setattr(combat_service,'datetime',Clock)
    phase,day,_=cycle()
    assert phase is HutPhase.DAY
    users={}
    for role in ROLES:
        signed=_build_signed_init_data(uuid.uuid4().int % (2**51-1)+1,role,BOT)
        login=await client.post('/auth/telegram',json={'init_data':signed,'campaign_protocol':228})
        assert login.status_code==200,login.text
        data=login.json()
        cid=uuid.UUID(data['snapshot']['me']['id'])
        users[role]={'id':cid,'signed':signed,'headers':{'Authorization':'Bearer '+data['access_token']}}
    door=users['DOOR_TRAPS'];guard=users['WATCH_GUARD'];medic=users['HEARTH_MEDIC'];sleep=users['SLEEP']
    async with sessions() as db:
        for role,u in users.items():
            hero=await db.get(Character,u['id'])
            hero.onboarding_step=5;hero.customization_completed=True
            hero.gender=CharacterGender.FEMALE
            hero.name={'DOOR_TRAPS':'Ива','WATCH_GUARD':'Лев','HEARTH_MEDIC':'Лада','SLEEP':'Яр'}[role]
            hero.appearance={'preset':'preset_f_herbalist_0'}
            hero.hp=85;hero.stamina=hero.max_stamina
            hero.narrative={'version':'0.3.0','resident':True,'room':'izba','road_count':1,'position':[185,765],'revision':0,'rest':int(time.time()),
                'narrative':{'chapter_completed':True,'active_stage':8,'completed_stages':list(range(1,9)),'server_flags':['first_night_survived']}}
            hero.skills={**hero.skills,fate201.KEY:{'schema':2,'rules_version':fate201.VERSION,'xp':3000,
              'allocated':{s:0 for s in fate201.STATS},'milestones':[]}}
            for job in ('smith','carpenter','hunter','herbalist'):
                mastery.train(hero,job,36)
            u['hut']=hero.hut_id
        assert len({u['hut'] for u in users.values()})==1
        hid=door['hut'];hut=await db.get(Hut,hid)
        hut.phase=phase;hut.day_number=day;hut.world_flags={};hut.door_hp=200
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==hid,HutRoom.room_code=='cellar_1'))
        room.is_unlocked=True;room.stations={'workbench':2}
        # Initial ordinary materials only; ensure gear formed from actual recipes,
        # not fabricated rare inventory. No reward key is inserted manually.
        need=Counter()
        for rid,num in [('watch_prepare_black_pin',3),('watch_prepare_spring',1)]:
            need.update({k:n*num for k,n in workshop125.NIGHT230_RECIPES[rid]['cost'].items()})
        need.update({'rusty_nails':2,'rags':1})
        for code,n in need.items():
            db.add(Item(owner_char_id=door['id'],hut_id=hid,template_code=code,quantity=n,category=ItemCategory.RESOURCE))
        db.add(Item(owner_char_id=guard['id'],hut_id=hid,template_code='spiked_club',category=ItemCategory.WEAPON,
                 quantity=1,equipped_slot='MAIN_HAND',quality_score=70,durability=50,max_durability=50,genetics={'stats':{'dmg_min':14}}))
        db.add(Item(owner_char_id=medic['id'],hut_id=hid,template_code='field_wrap',category=ItemCategory.CONSUMABLE,quantity=3))
        await db.commit()

    async def get(u,path='/hut/snapshot'):
        res=await client.get(path,headers=u['headers']);assert res.status_code==200,res.text
        return res.json()
    async def post(u,path,payload):
        res=await client.post(path,headers=u['headers'],json=payload);assert res.status_code==200,(path,res.text)
        return res.json()
    for role,u in users.items():
        snap=await get(u)
        selected=await post(u,'/night/duty',{'duty':role,'day':day,'revision':snap['hut']['world_flags'].get('community_rev',0)})
        assert selected['snapshot']['hut']['night226']['role']==role
        u['xp0']=(await get(u,'/v201/character'))['xp']
        u['items0']=await items_by_code(sessions,u['id'])
        u['hp0']=selected['snapshot']['me']['hp']
        assert selected['snapshot']['me']['sparks153']['sparks']==5

    # Before midnight no eligible wave. At 04:00 only 03:00 elapsed.
    await msk_cycle.restore_msk_cycle()
    assert (await get(door))['hut']['night226']['waves']==[]
    clock[0]+=timedelta(hours=10)
    await msk_cycle.restore_msk_cycle()
    first=(await get(door))['hut']['night226']['waves']
    assert [w['hour'] for w in first]==[3]
    baseline=first[0]['personal'][str(door['id'])]['power']
    first_items={role:await items_by_code(sessions,u['id']) for role,u in users.items()}
    await msk_cycle.reconcile_current_night()
    assert (await get(door))['hut']['night226']['waves']==first
    assert {role:await items_by_code(sessions,u['id']) for role,u in users.items()}==first_items

    # Native alternative recipes using ordinary materials and existing
    # inventory version, then create + equip a genuine rare variant.
    for recipe in ('watch_prepare_black_pin','watch_prepare_black_pin','watch_prepare_black_pin','watch_prepare_spring'):
        book=await get(door,'/crafting/book')
        entry=next(r for r in book['workshop125']['recipes'] if r['id']==recipe)
        assert entry['ready'] and entry['materialOutput']
        row=workshop125.NIGHT230_RECIPES[recipe]
        b=await items_by_code(sessions,door['id'])
        await post(door,'/crafting/provisions',{'recipe_id':recipe,'version':book['inventory_version']})
        a=await items_by_code(sessions,door['id'])
        assert a[row['out']]==b[row['out']]+1 and all(a[k]==b[k]-n for k,n in row['cost'].items())
    book=await get(door,'/crafting/book')
    result=await post(door,'/crafting/gear160',{'recipe_id':'160_night_pin_shield','version':book['inventory_version']})
    shield=result['result']['items'][0]
    assert shield['display_rarity']=='RARE' and shield['equipment160']['id']=='160_night_pin_shield'
    xp_crafted=await get(door,'/v201/character')
    door['craft_xp']=xp_crafted['xp']-door['xp0']-first[0]['personal'][str(door['id'])]['xp']
    assert door['craft_xp']>0
    delta={'intellect':3,'dexterity':3}
    quote=await post(door,'/v201/character/preview',{'revision':xp_crafted['revision'],'delta':delta})
    await post(door,'/v201/character/allocate',{'revision':xp_crafted['revision'],'delta':delta,'quote':quote['quote'],'operation':str(uuid.uuid4())})
    await post(door,'/crafting/equip',{'item_id':shield['id'],'equip':True})
    crafted_items=await items_by_code(sessions,door['id'])

    # Restart at 14:00 reconciles 03:00 idempotently, then 13:00.
    clock[0]+=timedelta(hours=10)
    await msk_cycle.restore_msk_cycle()
    second=(await get(door))['hut']['night226']['waves']
    assert [w['hour'] for w in second]==[3,13]
    enhanced=second[1]['personal'][str(door['id'])]['power']
    assert enhanced>=baseline+10, (baseline,enhanced)
    # Native unequip removes the four point variant bonus before final wave.
    await post(door,'/crafting/equip',{'item_id':shield['id'],'equip':False})
    clock[0]+=timedelta(hours=8)
    await msk_cycle.reconcile_current_night()
    third=(await get(door))['hut']['night226']['waves']
    assert [w['hour'] for w in third]==[3,13,21]
    unequipped=third[2]['personal'][str(door['id'])]['power']
    assert enhanced-unequipped==4,(enhanced,unequipped)
    # Morning rolls the shared ledger, not a fabricated frontend report.
    clock[0]+=timedelta(hours=10)
    await msk_cycle.restore_msk_cycle()
    evidence=[]
    for role,u in users.items():
        snap=await get(u)
        watch=snap['hut']['night226'];morning=watch['morning']
        assert watch['role']=='SLEEP' and morning['day']==day and morning['missingHours']==[]
        assert snap['me']['sparks153']['sparks']==5 and snap['me']['hp']>=u['hp0']
        assert [w['hour'] for w in morning['waves']]==[3,13,21]
        mine=next((row for row in morning['participants'] if row['id']==str(u['id'])),None)
        xp=(await get(u,'/v201/character'))['xp']-u['xp0']
        after=await items_by_code(sessions,u['id'])
        if role=='SLEEP':
            assert mine is None and xp==0 and after==u['items0']
            continue
        assert mine['roleWaves']=={role:3} and mine['practice']>0
        assert mine['xp']>0 and xp==mine['xp']+u.get('craft_xp',0)
        material_delta=Counter()
        for wave in morning['waves']:
            actual=wave['personal'][str(u['id'])]
            assert actual['role']==role and actual['power']>0
            rolls=night230.role_roll(role,actual['power'],wave['held'],night230.rng_for(hid,u['id'],day,wave['hour']))
            assert actual['rewards']==rolls[0] and actual['xp']==rolls[1]
            material_delta.update(actual['rewards'])
        assert dict(material_delta)==mine['rewards']
        if role != 'DOOR_TRAPS':
            assert {k:after[k]-u['items0'][k] for k in after.keys()|u['items0'].keys() if after[k]!=u['items0'][k] and k in night230.MATERIALS}==dict(material_delta)
        else:
            for code in night230.MATERIALS:
                assert after[code]-crafted_items[code] == sum(w['personal'][str(u['id'])]['rewards'].get(code,0) for w in morning['waves'][1:])
        # Other characters' rewards never appear in this player's morning.
        assert all('rewards' not in p and 'xp' not in p for p in morning['participants'] if p['id']!=str(u['id']))
        evidence.append({'role':role,'powers':[w['personal'][str(u['id'])]['power'] for w in morning['waves']], 'xp':mine['xp'],'rewards':mine['rewards'],'practice':mine['practice']})
        async with sessions() as db:
            count=await db.scalar(text("SELECT count(*) FROM public.shron_fate201_grant WHERE character_id=:c AND grant_key LIKE '230:watch:%'"),dict(c=u['id']))
            assert count==3
            if role=='WATCH_GUARD':
                club=await db.scalar(select(Item).where(Item.owner_char_id==u['id'],Item.template_code=='spiked_club',Item.equipped_slot=='MAIN_HAND'))
                assert club.durability==50
            if role=='HEARTH_MEDIC':
                assert after['field_wrap']==u['items0']['field_wrap']
        # Reload through fresh signed login.
        relogin=await client.post('/auth/telegram',json={'init_data':u['signed'],'campaign_protocol':228})
        assert relogin.status_code==200,relogin.text
        u['headers']={'Authorization':'Bearer '+relogin.json()['access_token']}
        assert (await get(u))['hut']['night226']['morning']==morning
    snap=(await get(door))['hut']['night226']
    mine=next(r for r in snap['morning']['participants'] if r['id']==str(door['id']))
    # A second startup and stale direct wave cannot repay anything.
    before={r:await items_by_code(sessions,u['id']) for r,u in users.items()}
    await msk_cycle.restore_msk_cycle()
    await msk_cycle.process_siege_wave(21,notify=False,expected_day=day)
    assert {r:await items_by_code(sessions,u['id']) for r,u in users.items()}==before
    print('NATIVE WATCH 234R',json.dumps({'cycle':day,'roles':evidence,'powerChange':[baseline,enhanced,unequipped],'rareShield':shield['equipment160']['id'],'craftXP':door['craft_xp'],'waves':[3,13,21],'sleepXP':0,'missingHours':[]},ensure_ascii=False))
    await browser_morning(door['signed'],day,mine['xp'],{snap['rewardNames'][c]:n for c,n in mine['rewards'].items()},mine['rewards'])

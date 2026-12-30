"""Private signed Chromium proof, directed fixture, real native donor and upgrade UI.
No physical iPhone claim and no production data. Actual paid actions use HTTP.
"""
import json,os,uuid
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,HutRoom,Item,ItemCategory,ItemRarity
from .test_buffy246_browser import flags246,open_browser,page_for,start_server,signed_fixture
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,items_by_code

@pytest.mark.asyncio
@pytest.mark.parametrize('w,h',[(320,568),(360,800),(390,844),(430,932)])
async def test_cudgel266_signed_mobile(test_client,fresh_hut_per_test,flags246,monkeypatch,w,h):
    chrome=os.environ.get('SHRON246_CHROME')
    if not chrome:pytest.skip('Isolated Chromium executable not configured')
    from playwright.async_api import async_playwright
    out=Path(os.environ['SHRON246_UI_OUT']);out.mkdir(parents=True,exist_ok=True)
    monkeypatch.setattr(settings,'enable_cudgel266',True)
    client,dbs=test_client
    cid,headers=await make_hero(client,dbs,roads=8,hp=85)
    signed=await signed_fixture(dbs,cid)
    ids={}
    async with dbs() as db:
        char=await db.get(Character,cid)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=='cellar_1'))
        room.is_unlocked=True;room.stations={'workbench':3}
        char.unlocked_recipes=['knotted_cudgel']
        for name in ('Первая дубина','Дубина-донор'):
            row=Item(id=uuid.uuid4(),owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.WEAPON,template_code='knotted_cudgel',quantity=1,durability=12,max_durability=35,quality_score=44,rarity=ItemRarity.COMMON,genetics={'custom_name':name,'stats':{'dmg_min':5,'dmg_max':9},'cudgel266':{'schema':1,'origin':'Сделана у верстака','author':'Испытатель','uses':[{'kind':'Бой на тропе','context':f'directed-mobile:{i}'} for i in range(3)],'repairs':1,'breaks':1,'opponents':{'Лесной зверь':3},'experienceUnits':80,'counts':{'ordinary':3},'visited':{'Чернолесье':3},'history':[{'kind':'Ремонт','at':1760000000}]}})
            ids[name]=str(row.id);db.add(row)
        db.add(Item(owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code='bog_amber',quantity=3))
        await db.commit()
    initial=(await client.get('/crafting/legacy266',headers=headers)).json();assert initial['enabled'] and initial['canOperate']
    before=await items_by_code(dbs,cid)
    monkeypatch.setattr(settings,'app_env','production')
    port=18794;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    errors=[];bad=[];metrics=[]
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,w,h,signed)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('response',lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
        async def pic(name,node=None):
            if node:assert await node.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            await page.wait_for_timeout(120);await page.screenshot(path=str(out/f'{w}-{name}.png'))
            metrics.append({'name':name,'dom':await page.evaluate('document.querySelectorAll("*").length'),'image':await page.evaluate('document.images.length')})
        async def click_post(btn):
            async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/crafting/legacy266') as pending:await btn.click()
            response=await pending.value;assert response.ok,await response.text();return await response.json()
        await page.goto(url,wait_until='domcontentloaded')
        await page.locator('footer.home button.bag').click()
        bag=page.locator('[data-inventory101]');await bag.wait_for()
        await bag.get_by_role('button',name='Первая дубина ×1',exact=True).click()
        await bag.get_by_role('button',name='История этой дубины').click()
        await bag.locator('[data-cudgel266-item]').wait_for();await bag.locator('[data-cudgel266-item]').scroll_into_view_if_needed();await pic('biography',bag.locator('[data-cudgel266-panel]'))
        await bag.get_by_role('button',name='Закрыть',exact=True).click()
        await page.locator('.fixture.hatch_stand').click();await page.locator('.workshop button.workbench').click()
        bench=page.get_by_role('dialog',name='Верстак',exact=False);await bench.wait_for()
        panel=bench.locator('[data-cudgel266-panel]').first;await panel.get_by_role('button',name='Наследие дубины').click()
        await panel.locator('[data-cudgel266-item]').wait_for()
        await panel.locator('.cudgel266-picker button').filter(has_text='Дубина-донор').click()
        await panel.get_by_role('button',name='Разобрать на обойму').click();await panel.locator('.cudgel266-confirm').scroll_into_view_if_needed();await pic('donor-quote',panel)
        donation=await click_post(panel.get_by_role('button',name='Подтвердить',exact=True));assert donation['result']['action']=='donate'
        assert (await items_by_code(dbs,cid))['knotted_cudgel']==before['knotted_cudgel']-1
        await panel.locator('.cudgel266-picker button').filter(has_text='Первая дубина').click()
        await panel.get_by_role('button',name='Улучшить этот экземпляр').click()
        await panel.locator('.cudgel266-parts input').check();await panel.locator('.cudgel266-properties input').first.wait_for()
        assert await panel.locator('.cudgel266-properties input').count()==3
        await panel.locator('.cudgel266-properties').scroll_into_view_if_needed();await pic('property-choice',panel)
        if w==390:await panel.get_by_text('Верный замах',exact=True).click()
        await panel.locator('.cudgel266-confirm').scroll_into_view_if_needed();await pic('donor-provenance',panel)
        upgraded=await click_post(panel.get_by_role('button',name='Подтвердить',exact=True));assert upgraded['result']['itemId']==ids['Первая дубина'];assert next(i for i in upgraded['items'] if i['id']==ids['Первая дубина'])['traitId']==('true_swing' if w==390 else 'voids')
        await panel.locator('.cudgel266-trait').wait_for();await panel.locator('.cudgel266-trait').scroll_into_view_if_needed();await pic('named',panel)
        tile=panel.locator('.cudgel266-picker button').first
        box=await tile.bounding_box();assert box and box['width']>=180,box
        assert not errors,errors;assert not bad,bad
        await ctx.close();await browser.close()
    finally:server.should_exit=True;await run
    (out/f'{w}-metrics.json').write_text(json.dumps({'width':w,'metrics':metrics,'errors':errors,'failedAssets':bad},indent=2))

@pytest.mark.asyncio
async def test_wisdom266_signed_mobile(test_client,fresh_hut_per_test,flags246,monkeypatch):
    chrome=os.environ.get('SHRON246_CHROME')
    if not chrome:pytest.skip('Isolated Chromium executable not configured')
    from playwright.async_api import async_playwright
    out=Path(os.environ['SHRON246_UI_OUT']);out.mkdir(parents=True,exist_ok=True)
    monkeypatch.setattr(settings,'enable_cudgel266',True)
    monkeypatch.setattr(settings,'enable_wisdom266',True)
    client,dbs=test_client
    cid,headers=await make_hero(client,dbs,roads=8,hp=85)
    signed=await signed_fixture(dbs,cid)
    monkeypatch.setattr(settings,'app_env','production')
    port=18794;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
    errors=[];bad=[]
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,390,844,signed)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('response',lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
        await page.goto(url,wait_until='domcontentloaded')
        notice=page.get_by_role('dialog',name='Что изменилось');await notice.wait_for()
        assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        await page.screenshot(path=str(out/'390-wisdom-update.png'))
        await notice.get_by_role('button',name='Пропустить').click();await notice.wait_for(state='hidden')
        await page.locator('footer.home button.book').click()
        await page.locator('[data-wisdom266-open]').click()
        rules=page.get_by_role('dialog',name='Правила мира');await rules.wait_for()
        topic=rules.locator('[data-wisdom266-topic="item_history"]');await topic.locator('summary').click()
        await topic.scroll_into_view_if_needed();await page.screenshot(path=str(out/'390-wisdom-rule.png'))
        await topic.get_by_role('button',name='Запомнить').click();await topic.get_by_text('Прочитано').wait_for()
        await rules.get_by_role('button',name='Прочитанное').click();await rules.locator('[data-wisdom266-topic="item_history"]').wait_for()
        await page.screenshot(path=str(out/'390-wisdom-history.png'))
        await rules.get_by_role('button',name='Закрыть правила').click()
        await page.reload(wait_until='domcontentloaded');await page.locator('footer.home button.book').wait_for()
        assert await notice.count()==0
        await page.locator('footer.home button.book').click();await page.locator('[data-wisdom266-open]').click()
        await rules.get_by_role('button',name='Прочитанное').click()
        await rules.locator('[data-wisdom266-topic="item_history"]').get_by_text('Прочитано').wait_for()
        assert not errors,errors;assert not bad,bad
        await ctx.close();await browser.close()
    finally:server.should_exit=True;await run

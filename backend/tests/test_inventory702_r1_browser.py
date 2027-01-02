"""Actual first-open established resident, distinct item view and native fit."""
import json,os
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,Item,ItemCategory,ItemRarity
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero

@pytest.mark.asyncio
async def test_established_inventory_first_open(test_client,fresh_hut_per_test,monkeypatch):
 if not os.environ.get('SHRON249_CHROME') or not os.environ.get('SHRON249_WORKSHOP_OUT'):pytest.skip('Isolated Chromium not configured')
 from playwright.async_api import async_playwright
 client,sessions=test_client;fixed=os.environ.get('INVENTORY_R1_FIXED','1')=='1'
 monkeypatch.setattr(settings,'app_env','development');monkeypatch.setattr(settings,'bot_token','123456:TEST_BOT_TOKEN')
 # Production-approved per-instance cudgel art comes from the real DTO, not a UI override.
 if fixed:monkeypatch.setattr(settings,'enable_cudgel266',True)
 hero,headers=await make_hero(client,sessions,roads=8,hp=85);signed=await signed_fixture(sessions,hero)
 async with sessions() as db:
  c=await db.get(Character,hero);c.unlocked_recipes=['knotted_cudgel']
  items=[Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.WEAPON,template_code='knotted_cudgel',quantity=1,durability=24,max_durability=35,quality_score=44,rarity=ItemRarity.COMMON,genetics={'stats':{'dmg_min':5,'dmg_max':9},'materials':['dry_branch','bast']}),Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.RESOURCE,template_code='rags',quantity=2),Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.ARMOR,template_code='hide_coat',quantity=1,durability=28,max_durability=28,quality_score=40,rarity=ItemRarity.COMMON,equipped_slot='BODY',genetics={'stats':{'armor':3}}),Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.CONSUMABLE,template_code='field_wrap',quantity=2,genetics={'stats':{'heal':9}})]
  db.add_all(items);await db.flush();iid=items[0].id;await db.commit()
 async def snapshot():
  async with sessions() as db:
   rows=(await db.scalars(select(Item).where(Item.owner_char_id==hero))).all()
   return sorted([(str(x.id),x.template_code,x.quantity,x.durability,x.equipped_slot) for x in rows])
 before=await snapshot();monkeypatch.setattr(settings,'app_env','production');port=18821;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
 out=Path(os.environ['SHRON249_WORKSHOP_OUT']);out.mkdir(exist_ok=True,parents=True);errors=[];bad=[];writes=[];metrics=[]
 try:
  async with async_playwright() as pw:
   browser=await open_browser(pw,os.environ['SHRON249_CHROME']);ctx,page=await page_for(browser,url,390,844,signed)
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
   page.on('request',lambda r:writes.append([urlsplit(r.url).path,r.post_data_json]) if r.method=='POST' and '/crafting/' in r.url else None)
   await page.goto(url,wait_until='domcontentloaded');bag=page.locator('[data-inventory101]')
   async def pic(name):
    await page.wait_for_timeout(160)
    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    m=await bag.evaluate('e=>({scroll:e.scrollTop,height:e.clientHeight,contents:e.scrollHeight,overflow:e.scrollWidth-e.clientWidth,grid:!!e.querySelector(".pack-grid"),passport:!!e.querySelector(".passport702"),hero:!!e.querySelector(".kit"),art:e.querySelector(".passport702-art")?.getBoundingClientRect().height??0,rect:e.querySelector(".passport702-altar")?.getBoundingClientRect().toJSON()??null})');metrics.append(dict(name=name,**m));await page.screenshot(path=str(out/(name+'.png')))
   async def openbag():await page.locator('footer.home button.bag').click();await bag.wait_for()
   async def closebag():await bag.get_by_role('button',name='Закрыть',exact=True).click();await bag.wait_for(state='hidden')
   async def choose(code):
    tile=bag.locator('.pack-grid button').filter(has=page.locator(f'[data-goods-code="{code}"]')).first;await tile.click()
    p=bag.get_by_role('region',name='Паспорт вещи');await p.wait_for();return p
   for w,h,scale in [(390,844,100),(320,420,150)]:
    await page.set_viewport_size({'width':w,'height':h});await page.evaluate('(s)=>document.documentElement.style.setProperty("font-size",s+"%","important")',scale);name=f'{w}x{h}-{scale}'
    await openbag();await pic(name+'-default-bag');p=await choose('rags');await pic(name+'-rags-first-passport')
    if fixed:assert not await bag.locator('.pack-grid').count();assert await bag.get_attribute('data-inventory-detail702')=='true'
    await bag.get_by_role('button',name='Свернуть описание').click();await bag.locator('.pack-grid').wait_for()
    p=await choose('knotted_cudgel');await pic(name+'-cudgel-first-passport')
    if fixed:
     assert not await bag.locator('.pack-grid,.kit').count();assert await bag.get_attribute('data-inventory-detail702')=='true';assert await p.get_by_text('Прочность',exact=True).count()
     art=p.locator('.passport702-art .goods .socket>img');await art.evaluate('e=>e.decode()');assert 'cudgel267-private/base.webp' in await art.get_attribute('src')
     assert await art.evaluate('e=>e.naturalWidth')==256
     for label in ('Надеть','Примерить'):
      rect=await bag.get_by_role('button',name=label,exact=True).bounding_box();assert rect and rect['y']>=0 and rect['y']+rect['height']<=h,rect
    await p.get_by_role('button',name='История',exact=True).click();await pic(name+'-history-first')
    if fixed:
     await p.get_by_role('button',name='Свойства',exact=True).click()
     await bag.get_by_role('button',name='Примерить').click();await bag.locator('[data-wardrobe-preview]').wait_for();await pic(name+'-fitting')
     assert await snapshot()==before and not writes
     await bag.locator('[data-wardrobe-cancel]').click();await bag.locator('[data-wardrobe-preview]').wait_for(state='hidden')
     assert await snapshot()==before and not writes
     # One actual native equip, only after the short read-only matrix is done.
     if w==320:
      await bag.get_by_role('button',name='Примерить').click();await bag.locator('[data-wardrobe-preview]').wait_for()
      async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/crafting/equip') as req:await bag.locator('[data-wardrobe-equip]').click()
      rep=await req.value;assert rep.ok,await rep.text();assert rep.request.post_data_json=={'item_id':str(iid),'equip':True};await bag.locator('[data-wardrobe-preview]').wait_for(state='hidden');await pic(name+'-equipped')
    else:
     if await bag.locator('[data-wardrobe-preview]').count():await bag.locator('[data-wardrobe-cancel]').click()
    await closebag();await openbag();await bag.get_by_role('button',name='Снаряжение',exact=True).click();await bag.locator('.kit').wait_for();await pic(name+'-default-gear');
    if fixed:assert await bag.evaluate('e=>e.scrollTop')<=1
    await closebag()
   after=await snapshot()
   if fixed:
    assert len(writes)==1,writes
    assert len(before)==len(after)
    assert [row[:4] for row in before]==[row[:4] for row in after]
    assert next(row[-1] for row in after if row[0]==str(iid))=='MAIN_HAND'
   else:assert not writes and after==before
   assert not errors,errors;assert not bad,bad
   (out/'metrics.json').write_text(json.dumps({'metrics':metrics,'writes':writes,'before':before,'after':after},ensure_ascii=False,indent=2))
   await ctx.close();await browser.close()
 finally:server.should_exit=True;await run

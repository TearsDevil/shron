"""Directed real mobile client: quoted cursed strike, refusal and actual receipt."""
import os,time
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from app.core.config import settings
from app.domains.world import fate201
from app.models.game import Character, Item, ItemCategory
from .test_buffy246_browser import flags246,open_browser,page_for,start_server,signed_fixture
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view,ok

@pytest.mark.asyncio
async def test_strike249_mobile_real_cost_and_receipt(test_client,fresh_hut_per_test,flags246,monkeypatch):
    from playwright.async_api import async_playwright
    chrome=os.environ.get('SHRON249_CHROME')
    if not chrome:pytest.skip('Isolated Chromium unavailable')
    out=Path(os.environ.get('SHRON249_STRIKE_OUT','/tmp/strike249-proof'));out.mkdir(parents=True,exist_ok=True)
    client,sessions=test_client;cid,h=await make_hero(client,sessions,roads=8,hp=70)
    await ok(client,h,await game_view(client,h),'depart:road:0:0')
    signed=await signed_fixture(sessions,cid)
    async with sessions() as db:
        c=await db.get(Character,cid);raw=deepcopy(c.narrative)
        raw[fate201.CONDITIONS]={'step':0,'curses':{k:{'until_step':100,'until_at':int(time.time())+6000} for k in ('ash_thirst','cold_blood')},'cooldowns':{}}
        raw['edge']['foe']=100;c.narrative=raw;c.hp=70;c.stamina=2
        item=Item(owner_char_id=cid,hut_id=c.hut_id,template_code='knotted_cudgel',category=ItemCategory.WEAPON,equipped_slot='MAIN_HAND',quantity=1,durability=35,max_durability=35,quality_score=50,genetics={'stats':{'dmg_max':9}})
        db.add(item);await db.flush();iid=item.id;await db.commit()
    state=await game_view(client,h);assert state['edge']['strikeCost']==3 and state['edge']['energy']==2
    monkeypatch.setattr(settings,'app_env','production')
    url='http://127.0.0.1:18796';server,run=await start_server(18796)
    errs=[];bad=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,390,844,signed)
            page.on('pageerror',lambda e:errs.append(str(e)))
            page.on('response',lambda r:bad.append([r.status,r.url]) if '/assets/' in r.url and r.status>=400 else None)
            await page.goto(url,wait_until='domcontentloaded')
            btn=page.locator('button[data-travel094-action="strike"]:visible')
            await btn.wait_for();assert await btn.is_disabled()
            assert await btn.get_by_label('3 сил').count()==1
            await page.screenshot(path=str(out/'390-strike-insufficient.png'))
            async with sessions() as db:
                c=await db.get(Character,cid);i=await db.get(Item,iid);assert c.stamina==2 and i.durability==35;c.stamina=6;await db.commit()
            await page.reload(wait_until='domcontentloaded');await btn.wait_for();assert await btn.is_enabled()
            async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command') as request:
                await btn.click()
            r=await request.value;assert r.ok;state=await r.json();edge=state['edge'];assert edge['energy']==3 and edge['notice'].endswith('−'+str(70-edge['hp']))
            assert {x['kind']:x['delta'] for x in edge['decisionResult163']['changes'] if x['kind'] in ('hp','stamina')}=={'hp':edge['hp']-70,'stamina':-3}
            await page.screenshot(path=str(out/'390-strike-result.png'))
            assert not errs and not bad,(errs,bad)
            await ctx.close();await browser.close()
    finally:server.should_exit=True;await run

"""Directed signed mobile UI on isolated PostgreSQL, not physical iPhone.
Controlled server clock and prior acquaintance are test prerequisites, not
claims of a seven-day natural playthrough. Actual native decisions/receipts."""
import asyncio,json,os,time
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,Hut,HutPhase,User,Item,ItemCategory
from app.domains.world import buffy245,buffy_nights246 as nights,adventure164 as adv,buffy246_stories as joint
from app.domains.hut.service import compute_msk_cycle
from .test_package5_integration import test_client,fresh_hut_per_test,_build_signed_init_data
from .test_mire060 import make_hero,items_by_code,game_view
from .test_content232 import direct_fixture,PROFILES

@pytest.fixture
def flags246(monkeypatch):
 for name in ('enable_buffy245','enable_buffy_nights246','enable_buffy_marineris246','enable_adventure164','enable_road_content232','five_sparks153_enabled','enable_fate201','enable_decision_memory196','enable_first_evening224','enable_marineris234w'):
  monkeypatch.setattr(settings,name,True)
 monkeypatch.setattr(settings,'bot_token','123456:TEST_BOT_TOKEN');monkeypatch.setattr(settings,'app_env','development')
 monkeypatch.setattr(settings,'fate201_secret','test-private-secret-for-isolated-visual246-only')

def paths():
 chrome=os.environ.get('SHRON246_CHROME')
 if not chrome:pytest.skip('Isolated Chromium executable not configured')
 out=Path(os.environ['SHRON246_UI_OUT']);out.mkdir(parents=True,exist_ok=True);return chrome,out

async def page_for(browser,url,w,h,signed):
 ctx=await browser.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1)
 async def block(route):
  if route.request.url.startswith(url+'/'):await route.continue_()
  else:await route.abort()
 await ctx.route('**/*',block)
 await ctx.add_init_script('window.__events={};window.Telegram={WebApp:{initData:'+json.dumps(signed)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(k,f){(window.__events[k]??=[]).push(f)},offEvent(k,f){window.__events[k]=(window.__events[k]??[]).filter(x=>x!==f)}}};')
 page=await ctx.new_page();page.set_default_timeout(22000);return ctx,page

async def open_browser(pw,chrome):
 return await pw.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--no-zygote','--single-process','--disable-site-isolation-trials'])

async def start_server(port):
 import uvicorn
 from app.main import app,static_dist
 assert static_dist and (static_dist/'assets/buffy246/cat-standing.webp').is_file()
 server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,lifespan='off',loop='asyncio',log_level='warning'));run=asyncio.create_task(server.serve())
 for _ in range(100):
  if server.started:break
  await asyncio.sleep(.05)
 assert server.started
 return server,run

async def signed_fixture(sessions,hero,known=False,pose=None):
 async with sessions() as db:
  c=await db.get(Character,hero);c.customization_completed=True;c.appearance={'preset':'preset_m_wanderer_0','customized':True}
  raw=deepcopy(c.narrative);raw['firstEvening224']={'introSeen':True,'outingReturned':True}
  if known:raw['roadStories164']={buffy245.MEET:{'endings':['E4'],'lastEnding':'E4'}}
  c.narrative=raw
  if pose:
   stamp,place,activity=pose;house=await db.get(Hut,c.hut_id);house.world_flags={**(house.world_flags or {}),buffy245.HUT_KEY:{'lastAt':stamp,'place':place,'activity':activity,'poseUntil':stamp+120}}
   db.add(Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.RESOURCE,template_code='fresh_fish',quantity=2))
  tg=await db.scalar(select(User.tg_id).join(Character).where(Character.id==hero));await db.commit()
 return _build_signed_init_data(tg,'Испытатель',settings.bot_token)

@pytest.mark.asyncio
@pytest.mark.parametrize('w,h,activity,place,filename',[(320,568,'sleep','bed','pose-2.webp'),(390,844,'wander','floor','cat-standing.webp'),(402,874,'groom','stove','cat-grooming.webp'),(430,932,'attention','floor','cat-begging.webp')])
async def test_native_static_actor_and_night246(test_client,fresh_hut_per_test,flags246,monkeypatch,w,h,activity,place,filename):
 chrome,out=paths()
 from playwright.async_api import async_playwright
 client,sessions=test_client;current=[HutPhase.NIGHT,compute_msk_cycle()[1]+10]
 monkeypatch.setattr(nights,'clock',lambda:tuple(current));monkeypatch.setattr(nights,'initial_roll',lambda *args:True)
 stamp=int(time.time());monkeypatch.setattr(buffy245,'now',lambda:stamp)
 hero,headers=await make_hero(client,sessions,roads=8,hp=85)
 signed=await signed_fixture(sessions,hero,known=True,pose=(stamp,place,activity))
 snap=(await client.get('/hut/snapshot',headers=headers)).json();npc=snap['hut']['buffy245'];assert npc['activity']==activity and npc['night246']['offer'] and not npc['night246']['opened']
 assert not npc['night246'].get('title') and not npc['night246'].get('art')
 monkeypatch.setattr(settings,'app_env','production');port=18788;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
 errors=[];bad=[];assets=[];posts=[];metrics=[]
 try:
  async with async_playwright() as pw:
   browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,w,h,signed)
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('response', lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None);page.on('request',lambda r:assets.append(urlsplit(r.url).path) if '/buffy246/' in r.url and '/assets/' in r.url else None)
   async def act(button,path):
    async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path==path) as pending:
     await button.scroll_into_view_if_needed();await button.click()
    r=await pending.value;assert r.ok,await r.text();posts.append(path);return await r.json()
   async def pic(name):
    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth');await page.wait_for_timeout(240);await page.screenshot(path=str(out/f'{w}-{name}.png'))
   await page.goto(url,wait_until='domcontentloaded');actor=page.locator('[data-buffy246-actor][data-buffy246-ready]:visible');await actor.wait_for()
   renderer=await actor.get_attribute('data-buffy246-renderer');assert renderer in ('pixi','image');assert await actor.locator('canvas').count()==int(renderer=='pixi')
   assert not any('/night-' in a or '/npc-' in a or '/marineris-' in a for a in assets),assets
   assert any(a.endswith('/'+filename) for a in assets),(filename,assets)
   await page.locator('.hearth-scene>img.layer').first.evaluate('e=>e.decode()');await page.locator('.progress230-notice').wait_for(state='hidden',timeout=8000);await pic('static-pose')
   await page.locator(".buffy246-hit").click();cat=page.locator('[data-buffy245-window]');await cat.wait_for();assert not await page.locator('[data-buffy246-actor]').count();assert not await page.locator('.progress230-notice').count()
   result=await act(cat.locator('[data-buffy246-night-entry]'),'/hut/buffy/night246/open');p=result['snapshot']['hut']['buffy245']['night246'];assert p['night']==0 and p['opened']
   img=cat.locator('[data-buffy246-night-art]');await img.evaluate('e=>e.decode()');assert (await img.get_attribute('src')).endswith('/night-0.webp')
   portrait=cat.locator('[data-buffy246-npc] img');await portrait.evaluate('e=>e.decode()');assert (await portrait.get_attribute('src')).endswith('/npc-ulyana.webp');await pic('night-first')
   # Pending scene survives reload. Continuing it is not another opening POST.
   await cat.get_by_role('button',name='Закрыть',exact=True).click();await actor.wait_for();await page.reload(wait_until='domcontentloaded');await actor.wait_for();await page.locator(".buffy246-hit").click();await cat.wait_for();await cat.locator('[data-buffy246-night-entry]').click()
   assert await cat.locator('[data-buffy246-night="0"]').count();before=(await items_by_code(sessions,hero))['fresh_fish']
   result=await act(cat.locator('[data-buffy246-night-choice="N0_0"]'),'/hut/buffy/night246/choice');assert result['result']['choiceId']=='N0_0';assert any(d.get('code')=='fresh_fish' and d['delta']==-1 for d in result['result']['changes']);assert (await items_by_code(sessions,hero))['fresh_fish']==before-1
   await cat.locator('[data-delta="-1"]').first.wait_for();assert not await cat.locator('[data-buffy246-night-open]').count();await pic('night-receipt');await cat.get_by_role('button',name='Закрыть',exact=True).click();await actor.wait_for()
   if w==390:
    current[1]+=1;await page.reload(wait_until='domcontentloaded');await actor.wait_for();await page.locator(".buffy246-hit").click();await cat.wait_for()
    second=await act(cat.locator('[data-buffy246-night-entry]'),'/hut/buffy/night246/open');p2=second['snapshot']['hut']['buffy245']['night246'];assert p2['night']==1 and p2['opened'];await cat.locator('[data-buffy246-npc] img').evaluate('e=>e.decode()');assert (await cat.locator('[data-buffy246-npc] img').get_attribute('src')).endswith('/npc-tikhon.webp');await pic('night-second');await act(cat.locator('[data-buffy246-night-choice="N1_1"]'),'/hut/buffy/night246/choice');await cat.get_by_role('button',name='Закрыть',exact=True).click();await actor.wait_for()
   starts=len(assets)
   for cycle in range(5):
    start=await page.evaluate('performance.now()');await page.locator(".buffy246-hit").click();await cat.wait_for();ms=await page.evaluate('performance.now()')-start;assert not await page.locator('[data-buffy246-actor]').count();await cat.get_by_role('button',name='Закрыть',exact=True).click();await actor.wait_for()
    await page.evaluate('()=>{window.Telegram.WebApp.isActive=false;for(const f of window.__events.deactivated??[])f()}');await page.wait_for_timeout(100);assert not await page.locator('[data-buffy246-actor]').count()
    await page.evaluate('()=>{window.Telegram.WebApp.isActive=true;for(const f of window.__events.activated??[])f()}');await actor.wait_for();await page.wait_for_timeout(150)
    sample=await page.evaluate('()=>({nodes:document.querySelectorAll("*").length,canvas:document.querySelectorAll("canvas").length,buffyCanvases:document.querySelectorAll("[data-buffy246-actor] canvas").length,heap:performance.memory?.usedJSHeapSize??null,images:document.images.length})');assert sample['buffyCanvases']<=1;metrics.append(dict(cycle=cycle+1,openMs=round(ms,1),**sample))
   assert not errors and not bad,(errors,bad);assert not any('/sprite.webp' in a or '/walk.svg' in a for a in assets);assert all(a.endswith(('/'+filename,'/night-0.webp','/npc-ulyana.webp','/night-1.webp','/npc-tikhon.webp')) for a in assets),assets
   await ctx.close();await browser.close()
  (out/f'result-{w}.json').write_text(json.dumps({'width':w,'height':h,'pose':activity,'place':place,'renderer':renderer,'posts':posts,'actualFishDebit':1,'reopenedSavedNight':True,'metrics':metrics,'assets':assets,'newRequestsFiveCycles':len(assets)-starts,'errors':errors,'badAssets':bad,'physicalIphone':False},ensure_ascii=False,indent=2)+'\n')
 finally:server.should_exit=True;await run

@pytest.mark.asyncio
async def test_native_joint_portrait_reveal246(test_client,fresh_hut_per_test,flags246,monkeypatch):
 chrome,out=paths()
 from playwright.async_api import async_playwright
 client,sessions=test_client;sid=joint.SEA
 hero,headers,_=await direct_fixture(client,sessions,adv.catalogue({})[sid],PROFILES[0]);signed=await signed_fixture(sessions,hero)
 view=await game_view(client,headers);assert view['edge']['adventure164']['stage']=='N4' and 'portrait245' not in view['edge']['adventure164']
 monkeypatch.setattr(settings,'app_env','production');port=18789;url=f'http://127.0.0.1:{port}';server,run=await start_server(port)
 errors=[];assets=[];bad=[]
 try:
  async with async_playwright() as pw:
   browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,390,844,signed)
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None);page.on('request',lambda r:assets.append(urlsplit(r.url).path) if '/buffy246/' in r.url and '/assets/' in r.url else None)
   await page.goto(url,wait_until='domcontentloaded');await page.locator('[data-adventure164-stage="N4"]').wait_for();assert not await page.locator('[data-buffy246-npc]').count();assert not any('npc-luka' in a for a in assets)
   btn=page.locator('button[data-travel094-action='+json.dumps(f'side164:{sid}:N4:N4_1')+']:visible');await btn.wait_for()
   async with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command') as pending:await btn.scroll_into_view_if_needed();await btn.click()
   r=await pending.value;assert r.ok,await r.text();state=await r.json();assert state['edge']['adventure164']['stage']=='N5'
   portrait=page.locator('[data-buffy246-npc] img');await portrait.evaluate('e=>e.decode()');assert (await portrait.get_attribute('src')).endswith('/npc-luka.webp');assert 'Лука' in await portrait.get_attribute('alt');await page.wait_for_timeout(280);assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth');await page.screenshot(path=str(out/'390-joint-luka.png'))
   assert not errors and not bad,(errors,bad);await ctx.close();await browser.close()
  (out/'result-joint.json').write_text(json.dumps({'viewport':[390,844],'directedNativeStoryStage':'N4→N5','noPortraitPrior':True,'actualRevealedPortrait':'npc-luka.webp','assets':assets,'errors':errors,'badAssets':bad},ensure_ascii=False,indent=2)+'\n')
 finally:server.should_exit=True;await run

@pytest.mark.asyncio
async def test_native_atlas_motion245d(test_client,fresh_hut_per_test,flags246,monkeypatch):
 if not os.environ.get('SHRON245D_UI'):pytest.skip('Closed atlas preview requires explicit build flag')
 chrome,out=paths()
 from playwright.async_api import async_playwright
 client,sessions=test_client;stamp=int(time.time())
 monkeypatch.setattr(nights,'initial_roll',lambda *args:False);monkeypatch.setattr(buffy245,'now',lambda:stamp)
 hero,headers=await make_hero(client,sessions,roads=8,hp=85)
 signed=await signed_fixture(sessions,hero,known=True,pose=(stamp,'floor','wander'))
 monkeypatch.setattr(settings,'app_env','production');url='http://127.0.0.1:18791';server,run=await start_server(18791)
 errors=[];bad=[];assets=[];sample=[]
 try:
  async with async_playwright() as pw:
   browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,390,844,signed)
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('response', lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None);page.on('request',lambda r:assets.append(urlsplit(r.url).path) if '/buffy246/' in r.url else None)
   actor=page.locator('[data-buffy246-actor][data-buffy246-ready][data-buffy246-renderer="atlas"]');await page.goto(url,wait_until='domcontentloaded');await actor.wait_for();await actor.locator('canvas').evaluate('e=>{if(getComputedStyle(e).filter==="none")throw Error("Room ambient lighting not applied")}')
   await page.locator('.progress230-notice').wait_for(state='hidden',timeout=8000);await page.screenshot(path=str(out/'390-atlas-initial.png'))
   async def pose(place,activity):
    async with sessions() as db:
     c=await db.get(Character,hero);house=await db.get(Hut,c.hut_id);house.world_flags={**house.world_flags,buffy245.HUT_KEY:{**house.world_flags.get(buffy245.HUT_KEY,{}),'lastAt':stamp,'place':place,'activity':activity,'poseUntil':stamp+120}};await db.commit()
    async with page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/hut/snapshot'):
     await page.evaluate("window.dispatchEvent(new Event('online'))")
    await page.wait_for_function('(place)=>document.querySelector("[data-buffy246-actor]")?.dataset.buffy246Place===place',arg=place)
   await pose('chest','watch')
   # Actual DOM positions, texture frame indices and rendered direction; no
   # simulated motion. Capture actual native canvas and room for silent clip.
   await page.wait_for_function('document.querySelector("[data-buffy246-actor]")?.dataset.buffyMoving==="true"')
   for i in range(180):
    val=await actor.evaluate('e=>({left:e.style.left,top:e.style.top,frame:+e.dataset.buffyFrame,dir:e.dataset.buffyDirection,moving:e.dataset.buffyMoving})')
    sample.append(val)
    start=time.monotonic();await page.screenshot(path=str(out/f'walk-lit-{i:03d}.png'));val['capturedMonotonicMs']=round((start+time.monotonic())*500,2)
    if val['moving']=='false':break
    await page.wait_for_timeout(25)
   assert any(s['moving']=='false' for s in sample),sample[-1]
   moving=[s for s in sample if s['moving']=='true'];assert len(moving)>5 and len(set(s['frame'] for s in moving))>=4
   assert all(0<=s['frame']<64 for s in moving) and sample[-1]['frame'] in (76,77)
   assert len(set((s['left'],s['top']) for s in moving))>5
   await page.screenshot(path=str(out/'390-atlas-watch.png'))
   for activity in ('sleep','groom','purr','attention','wander'):
    await pose('chest',activity);await page.wait_for_timeout(270)
    await page.screenshot(path=str(out/f'390-atlas-{activity}.png'))
   await page.evaluate('()=>{window.Telegram.WebApp.isActive=false;for(const f of window.__events.deactivated??[])f()}');await page.wait_for_timeout(150);assert not await actor.count()
   await page.evaluate('()=>{window.Telegram.WebApp.isActive=true;for(const f of window.__events.activated??[])f()}');await actor.wait_for();assert await actor.locator('canvas').count()==1
   assert not errors and not bad,(errors,bad)
   await ctx.close();await browser.close()
  (out/'result-atlas.json').write_text(json.dumps({'actualSignedBrowser':True,'width':390,'height':844,'actualRenderer':'atlas','samples':sample,'assets':assets,'errors':errors,'badAssets':bad,'allSixPosesDirected':True,'noCanvasWhileHidden':True,'physicalIphone':False},ensure_ascii=False,indent=2)+'\n')
 finally:server.should_exit=True;await run

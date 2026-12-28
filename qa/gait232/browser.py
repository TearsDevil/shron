"""Real browser against local synthetic PG. All walks, map departures, exploration
are native UI commands; fixtures only preselect appearance/kit and reached tutorial."""
from concurrent.futures import ThreadPoolExecutor
import asyncio,base64,hashlib,hmac,json,os,subprocess,sys,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from playwright.sync_api import sync_playwright
import httpx
from sqlalchemy import select,update
from app.models.game import Character,Item,User
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.core.database import AsyncSessionLocal,engine

url,folder,tg,width,height,mode=sys.argv[1:]
assert urlsplit(url).hostname=='127.0.0.1' and os.environ['BOT_TOKEN']=='123456:LOCAL_TEST_BOT'
assert engine.url.host=='127.0.0.1' and engine.url.database=='shron_mire063_ridge067'
root=Path(__file__).resolve().parents[2];out=Path(folder).resolve();out.mkdir(exist_ok=True,parents=True)
presets=['preset_m_wanderer_0','preset_f_scout_0','preset_m_hunter_0','preset_f_fisher_0','preset_f_herbalist_0','preset_m_guardsman_0','preset_m_fisherman_0','preset_f_craftsman_0','preset_f_leatherworker_0']
sizes=[(320,568),(390,844),(402,874),(430,932)]
results=[]
bot=os.environ['BOT_TOKEN']
def signed(tg):
 q={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'QA232'},separators=(',',':'))}
 secret=hmac.new(b'WebAppData',bot.encode(),hashlib.sha256).digest()
 q['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest()
 return urlencode(q)
async def bare(tg):
 async with AsyncSessionLocal() as db:
  c=await db.scalar(select(Character).join(User).where(User.tg_id==tg))
  assert c
  await db.execute(update(Item).where(Item.owner_char_id==c.id).values(equipped_slot=None))
  await db.commit()
 await engine.dispose()
def seed(tg,preset,equipped):
 init=signed(tg)
 r=httpx.post(url+'/auth/telegram',json={'init_data':init},trust_env=False);assert r.is_success,r.text
 char=r.json()['snapshot']['me']['id']
 subprocess.run([sys.executable,str(root/'qa/hero185_world_seed.py'),'travel',json.dumps([{'id':char,'tg':tg,'preset':preset}])],env=os.environ,check=True,cwd=root,stdout=subprocess.DEVNULL)
 if not equipped:
  with ThreadPoolExecutor(max_workers=1) as executor:executor.submit(lambda:asyncio.run(bare(tg))).result()
 return init
with sync_playwright() as p:
 for i,preset in enumerate(presets):
  for equipped in (False,True):
   k=2*i+equipped
   if mode=='single' and k!=8:continue
   if mode=='pair' and k not in (0,9):continue
   if mode.startswith('one:') and k!=int(mode.split(':')[1]):continue
   w,h=sizes[k%4]
   name=preset+('-kit' if equipped else '-bare')
   d=out/name;d.mkdir(exist_ok=True)
   init=seed(1825300100+k,preset,equipped)
   # Avoid stale init_data during a long series.
   browser=p.chromium.launch(executable_path=os.environ['CHROME217'],args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--single-process','--no-zygote'])
   ctx=browser.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1,service_workers='block')
   ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(init)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
   ctx.add_init_script('''(() => {const seen=new Set,draws=[];window.__gait232Seen=seen;window.__gait232Draws=draws;const clear=CanvasRenderingContext2D.prototype.clearRect;CanvasRenderingContext2D.prototype.clearRect=function(...a){if(this.canvas.matches?.('.hero179d-canvas'))draws.push([this.canvas.dataset.heroPose,performance.now(),!!this.canvas.closest('.hearth-scene')]);return Reflect.apply(clear,this,a)};new MutationObserver(()=>{for(const c of document.querySelectorAll('.hero179d-canvas'))seen.add(c.dataset.heroPose)}).observe(document,{attributes:true,subtree:true,childList:true,attributeFilter:['data-hero-pose']});})()''')
   page=ctx.new_page();page.set_default_timeout(20000);cdp=ctx.new_cdp_session(page)
   cdp.send('Network.enable');cdp.send('Network.setBlockedURLs',{'urls':['https://*']})
   errors=[];badassets=[];posts=[];frames=[];record=k in (8,9) or mode.startswith('one:') or mode=='pair'
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:badassets.append((r.status,urlsplit(r.url).path)) if '/assets/' in r.url and r.status>=400 else None)
   page.on('response',lambda r:posts.append((r.status,(r.request.post_data_json or {}).get('action'))) if r.request.method=='POST' and r.url.startswith(url) else None)
   def canvas(where):
    loc=page.locator(where+' [data-hero-render="skeletal179d"]').first
    loc.wait_for(state='visible')
    assert loc.get_attribute('data-hero-preset')==preset
    if equipped:
     page.wait_for_function('''([sel,preset])=>{const e=document.querySelector(sel+' [data-hero-render="skeletal179d"]');return e?.dataset.heroPreset===preset&&e.dataset.heroCoat==='hide_coat'&&e.dataset.heroShoes==='marsh_boots'&&e.dataset.heroEquipment?.includes('ember_brand')&&e.dataset.heroEquipment?.includes('bark_buckler')}''',arg=[where,preset],timeout=12000)
    else:
     assert not loc.get_attribute('data-hero-coat') and not loc.get_attribute('data-hero-shoes')
     assert 'ember_brand' not in (loc.get_attribute('data-hero-equipment') or '')
    return loc
   def shot(n):page.screenshot(path=str(d/(n+'.png')))
   def click(control,action):
    with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and (r.request.post_data_json or {}).get('action')==action,timeout=20000) as e:control.click()
    assert e.value.ok,(action,e.value.status,e.value.text())
    return e.value.json()
   try:
    page.goto(url,wait_until='domcontentloaded')
    scene=page.locator('.hearth-scene');scene.wait_for()
    # actual canonical rendered scene, not an imitation.
    loc=canvas('.traveller:not(.neighbor)')
    page.get_by_text('Герой стал опытнее',exact=True).wait_for(state='detached',timeout=10000)
    shot('room-idle')
    if record:
     (d/'frames').mkdir(exist_ok=True)
     def frame(f):
      (d/'frames'/f'{len(frames):06d}.jpg').write_bytes(base64.b64decode(f['data']));frames.append(f['metadata']['timestamp']);cdp.send('Page.screencastFrameAck',{'sessionId':f['sessionId']})
     cdp.on('Page.screencastFrame',frame);cdp.send('Page.startScreencast',{'format':'jpeg','quality':82,'maxWidth':w,'maxHeight':h,'everyNthFrame':2})
    routes=[]
    # Find currently clickable pixels on the real scene, also inside
    # the authoritative navmesh. Prefer one short, one long, a diagonal
    # and a turn back. No pointer coercion or invalid walk commands.
    prior=[241,712]
    for kind in ("long","short","diagonal","turn","short"):
     pts=[(x,y) for y in range(665,846,10) for x in range(170,471,10)]
     possible=page.evaluate("""pts=>{const e=document.querySelector('.hearth-scene'),b=e.getBoundingClientRect();return pts.flatMap(([x,y])=>{const Y=e.dataset.roomComposition219r1==='izba'?560+(y-615)*1.04:y;const px=b.left+x*b.width/540,py=b.top+Y*b.height/960,t=document.elementFromPoint(px,py);return t?.closest('.hearth-scene')&&!t?.closest('button')?[[x,y,px,py]]:[]})}""",pts)
     candidates=[]
     for x,y,px,py in possible:
      route=LIVING_IZBA_NAVMESH.find_path(tuple(prior),(x,y))
      if not route:continue
      dx=x-prior[0];dy=y-prior[1];length=sum(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5 for a,b in zip(route,route[1:]))
      if length<7:continue
      if kind=="short":score=-abs(length-18)
      elif kind=="diagonal":score=min(abs(dx),abs(dy))-.13*length
      elif kind=="turn":score=(prior[0]-x if prior[0]>270 else x-prior[0])+.3*len(route)
      else:score=abs(dx)-.25*abs(dy)
      candidates.append((score,x,y,px,py))
     assert candidates,kind
     _,x,y,px,py=max(candidates)
     with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and (r.request.post_data_json or {}).get('action')=='walk') as e:page.mouse.click(px,py)
     assert e.value.ok,e.value.text();v=e.value.json();route=v.get('route',[]);assert len(route)>=2
     try:
      page.wait_for_function("document.querySelector('.traveller:not(.neighbor) canvas')?.dataset.heroPose==='world-walk'",timeout=400)
      if len(routes)==0:shot('room-walk')
     except Exception:
      if len(route)>2 or (abs(route[0][0]-route[-1][0])+abs(route[0][1]-route[-1][1]))>40:
       assert loc.get_attribute('data-hero-quality')=='light',dict(route=route,pose=loc.locator('canvas').get_attribute('data-hero-pose'))
     page.locator('main[aria-busy=true]').wait_for(state='detached')
     page.wait_for_timeout(120)
     page.wait_for_function("!document.querySelector('.traveller:not(.neighbor) canvas[data-hero-pose=world-walk]')")
     routes.append(route);prior=route[-1]
    assert len(routes)==5,(preset,routes)
    shot('room-stop')
    page.locator('footer.home .map').click()
    point=page.locator('[data-area="overgrown_edge"].world093__point');point.wait_for()
    if not page.locator('[data-map-action="depart-side"]').count():point.click()
    depart=page.locator('[data-map-action="depart-side"]').first
    click(depart,'depart:overgrown_edge')
    page.locator('.travel094').wait_for()
    canvas('.travel182-origin')
    shot('road-idle')
    click(page.locator('[data-travel094-action="explore"]').first,'explore')
    event=page.locator('[data-event-id="PROP_042_EVT_OE_01"]')
    event.wait_for()
    click(page.locator('[data-travel094-action="c3"]').first,'c3')
    page.locator('[data-travel094-mode="road"]').wait_for()
    canvas('.travel182-origin');shot('road-after-choice')
    page.wait_for_timeout(250);shot('road-stop')
    seen=page.evaluate('[...window.__gait232Seen]')
    assert 'world-walk' in seen or loc.count() and loc.get_attribute('data-hero-quality')=='light',seen
    assert not errors and not badassets,(errors,badassets)
    assert all(s==200 for s,_ in posts),posts
    draws=page.evaluate('window.__gait232Draws');
    walk_gaps=[b[1]-a[1] for a,b in zip(draws,draws[1:]) if a[0]==b[0]=='world-walk' and a[2] and b[2] and b[1]-a[1]<250];
    report={'preset':preset,'equipped':equipped,'viewport':[w,h],'walkDrawGapsMs':walk_gaps,'routes':routes,'poses':seen,'posts':posts,'errors':errors,'assetErrors':badassets}
    results.append(report);(d/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(name,json.dumps(report,ensure_ascii=False),flush=True)
   except Exception:
    shot('failure');raise
   finally:
    if record:
     try:cdp.send('Page.stopScreencast')
     except Exception:pass
     (d/'frames'/'times.json').write_text(json.dumps(frames))
    ctx.close();browser.close()
   (out/'result.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))

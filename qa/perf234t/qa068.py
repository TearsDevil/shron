"""QA068 isolated modes and thirty-cycle signed Chromium acceptance.
Only the initial pretraining and equipment are fixtures on disposable loopback
PostgreSQL. All observed departures, interactions and returns are native.
The full route does not reload or force GC each cycle. Post-GC milestone samples
are explicitly separate from the ordinary pre-GC readings.
"""
import ast, asyncio, base64, hashlib, hmac, json, os, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from httpx import AsyncClient
from playwright.sync_api import sync_playwright
from sqlalchemy import select
from app.core.database import AsyncSessionLocal, engine
from app.core.game_data import game_data_manager
from app.models.game import Character, User, CharacterStatus, Item, ItemCategory
from app.domains.world import progression222
from tests.test_mire060 import make_hero

url,out,chrome,sizes=sys.argv[1:5]
out=Path(out);out.mkdir(parents=True,exist_ok=True)
mode=sys.argv[5]
assert mode in ('travel','full','map-only','pause-map','pause-home')
ncycles=int(sys.argv[6])
probe_enabled='--bare' not in sys.argv[7:]
heap_enabled='--heap' in sys.argv[7:]
force_fallback='--fallback' in sys.argv[7:]
assert not force_fallback or probe_enabled
observe_before='--before' in sys.argv[5:]
assert urlsplit(url).hostname=='127.0.0.1' and engine.url.host=='127.0.0.1'
assert os.environ['APP_ENV']=='development' and os.environ['BOT_TOKEN']=='123456:LOCAL_TEST_BOT'
# Keep the existing measurements and definitions comparable, without running
# the other full scenario or loading its module-level fixtures.
tree=ast.parse((Path(__file__).resolve().parents[1]/'release228/perf228.py').read_text())
PROBE=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PROBE' for t in n.targets))
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--ignore-gpu-blocklist','--disable-gpu-sandbox','--in-process-gpu','--disable-site-isolation-trials']
def sign(tg):
 q={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'Ива'},ensure_ascii=False,separators=(',',':'))}
 key=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest()
 q['hash']=hmac.new(key,'\n'.join(f'{k}={v}' for k,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest()
 return urlencode(q)
async def fixture():
 await game_data_manager.reload(trigger='qa234t-perf')
 async with AsyncClient(base_url=url,trust_env=False) as api:
  hero,_=await make_hero(api,AsyncSessionLocal,roads=1,arm=True,hp=100)
  async with AsyncSessionLocal() as db:
   char=await db.get(Character,hero);char.customization_completed=True;char.status=CharacterStatus.IDLE;char.name='Ива'
   char.appearance={'preset':'preset_m_wanderer_0','customized':True}
   char.narrative={**char.narrative,**progression222.new_narrative(),'firstEvening224':{'introSeen':True,'outingReturned':True}}
   for code,slot in [('hide_coat','BODY'),('bast_lapti','BOOTS'),('rawhide_satchel','BACK'),('ridge_wind_cloak','CLOAK')]:
    db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=code,category=ItemCategory.ARMOR,quantity=1,equipped_slot=slot,durability=60,max_durability=60,genetics={}))
   tg=await db.scalar(select(User.tg_id).join(Character).where(Character.id==hero));await db.commit()
 await engine.dispose();return sign(tg)
def bridge(ctx,init):
 ctx.add_init_script('''(() => {const handlers=new Map();const bridge={initData:'''+json.dumps(init)+''',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(name,fn){if(!handlers.has(name))handlers.set(name,new Set());handlers.get(name).add(fn)},offEvent(name,fn){handlers.get(name)?.delete(fn)}};
 Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:bridge}),set(){}});
 window.__qa234tTelegram=active=>{bridge.isActive=active;for(const fn of handlers.get(active?"activated":"deactivated")??[])fn()};
 window.__qa234tBridgeCounts=()=>Object.fromEntries([...handlers].map(([k,v])=>[k,v.size]));
 })()''')
 if probe_enabled:
  ctx.add_init_script(PROBE)
  if force_fallback:ctx.add_init_script('window.createImageBitmap=()=>Promise.reject(Error("QA068 forced HTMLImage fallback"))')
  ctx.add_init_script("""(()=>{const seen=new WeakSet,canvases=[];const track=n=>{if(n.nodeType!==1)return;for(const c of [n,...n.querySelectorAll('canvas')])if(c instanceof HTMLCanvasElement&&c.closest('.world079__canvas')&&!seen.has(c)){seen.add(c);canvases.push(new WeakRef(c));}};new MutationObserver(rs=>{for(const r of rs)for(const n of r.addedNodes)track(n)}).observe(document,{subtree:true,childList:true});window.__qa234tMapCanvas=()=>{const live=canvases.map(r=>r.deref()).filter(Boolean);return {live:live.length,attached:live.filter(c=>c.isConnected).length,backingBytes:live.reduce((n,c)=>n+c.width*c.height*4,0),sizes:live.map(c=>[c.width,c.height])}}})()""")
  # Reuse perf228's weak detached-node diagnostic, not CDP RemoteObject handles.
  ctx.add_init_script('''(()=>{const seen=new WeakSet,removed=[];const track=node=>{if(node.nodeType!==1||seen.has(node))return;seen.add(node);removed.push(new WeakRef(node));for(const child of node.children)track(child)};new MutationObserver(records=>{for(const r of records)for(const n of r.removedNodes)track(n)}).observe(document,{subtree:true,childList:true});window.__detached234t=()=>{const out={};let live=0;for(const ref of removed){const n=ref.deref();if(n&&!n.isConnected){live++;const tag=n.tagName;out[tag]=(out[tag]||0)+1}}return {removedObserved:removed.length,liveDetached:live,tags:out}}})()''')
  ctx.add_init_script(r'''(()=>{const Img=window.Image,refs=[];window.Image=function(...args){const i=new Img(...args);refs.push(new WeakRef(i));return i};window.Image.prototype=Img.prototype;
  window.__qa068Blob=()=>{const imgs=refs.map(r=>r.deref()).filter(i=>i&&i.naturalWidth>1&&i.src.startsWith('blob:'));return {count:imgs.length,rgbaBytes:imgs.reduce((s,i)=>s+i.naturalWidth*i.naturalHeight*4,0)}};
  window.__qa234tMapImages=()=>{const imgs=refs.map(r=>r.deref()).filter(i=>i&&i.naturalWidth&&/world_map_(?:fog_low|fog_dense|smoke)\.webp$/.test(i.currentSrc||i.src));return {count:imgs.length,rgbaBytes:imgs.reduce((n,i)=>n+i.naturalWidth*i.naturalHeight*4,0),sources:imgs.map(i=>new URL(i.currentSrc||i.src).pathname)}}})()''')
 ctx.add_init_script('''window.addEventListener("DOMContentLoaded",()=>{document.documentElement.style.setProperty("--tg-safe-area-inset-top","30px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","14px");document.documentElement.style.setProperty("--tg-safe-area-inset-bottom","20px")})''')
def metrics(page,cdp,settle=200,gc=False):
 page.wait_for_timeout(settle)
 if gc:cdp.send('HeapProfiler.collectGarbage')
 m=page.evaluate('window.__perf215?.() ?? ({})')
 perf={x['name']:x['value'] for x in cdp.send('Performance.getMetrics')['metrics']}
 m['cdp']={k:perf.get(k) for k in ('JSHeapUsedSize','JSHeapTotalSize','Nodes','Documents','JSEventListeners','LayoutCount','TaskDuration')}
 m['dom']=cdp.send('Memory.getDOMCounters');m['weakDetached']=page.evaluate('window.__detached234t?.() ?? null');m['mapCanvasMemory']=page.evaluate('window.__qa234tMapCanvas?.() ?? null');m['mapOwnedImages']=page.evaluate('window.__qa234tMapImages?.() ?? null')
 m['blobImages']=page.evaluate('window.__qa068Blob?.() ?? null');m['visible']=page.evaluate('''()=>({background:document.documentElement.hasAttribute('data-shron-background'),mapCanvases:document.querySelectorAll('.world079 canvas').length,activeAnimations:document.getAnimations().filter(x=>x.playState==='running').length,bridge:window.__qa234tBridgeCounts(),width:innerWidth,scroll:document.documentElement.scrollWidth})''')
 return m
def cadence(page):
 return page.evaluate('''()=>new Promise(resolve=>{const ts=[],start=performance.now();function f(t){ts.push(t);if(t-start>=700){const d=ts.slice(1).map((x,i)=>x-ts[i]);resolve({frames:ts.length,elapsed:t-start,meanFPS:1000*ts.length/(t-start),medianMs:d.sort((a,b)=>a-b)[Math.floor(d.length/2)]??null});return}requestAnimationFrame(f)}requestAnimationFrame(f)})''')
def pause(page,cdp,kind='telegram'):
 before=metrics(page,cdp)
 if kind=='telegram':page.evaluate('window.__qa234tTelegram(false)')
 else:page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide'))")
 page.wait_for_function("document.documentElement.hasAttribute('data-shron-background')")
 p1=metrics(page,cdp,250);p2=metrics(page,cdp,300)
 checks={} if not probe_enabled else {'drawStopped':p2['draws']==p1['draws'],'audioStopped':p2['audioLive']==0,'rafStopped':p2['rafPending']==0,'bitmapReleased':p2['bitmapBytes']==0,'animationsStopped':p2['visible']['activeAnimations']==0,'webglLiveDelta':(p2['texCreates']-p2['texDeletes'])-(p1['texCreates']-p1['texDeletes']),'mapImagesReleased':p2['mapOwnedImages']['count']==0,'mapCanvasReleased':p2['visible']['mapCanvases']==0 and p2['mapCanvasMemory']['live']<=1 and p2['mapCanvasMemory']['backingBytes']<=16}
 if kind=='telegram':page.evaluate('window.__qa234tTelegram(true)')
 else:page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow'))")
 page.wait_for_function("!document.documentElement.hasAttribute('data-shron-background')")
 after=metrics(page,cdp,700)
 if force_fallback:
  checks['fallbackLargeBlobReleased']=p2['blobImages']['count']==0
 result={'kind':kind,'before':before,'paused':p1,'later':p2,'after':after,'checks':checks}
 if not observe_before and mode=='full' and probe_enabled:assert checks['webglLiveDelta']==0 and all(v for k,v in checks.items() if k!='webglLiveDelta'),result
 return result
def install(pw,w,h,init,report):
 b=pw.chromium.launch(executable_path=chrome,args=ARGS)
 ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1)
 bridge(ctx,init)
 page=ctx.new_page();page.set_default_timeout(22000);cdp=ctx.new_cdp_session(page)
 cdp.send('Performance.enable');cdp.send('Network.enable');cdp.send('Network.setBlockedURLs',{'urls':['https://*']})
 report.update(errors=[],assets=[],posts=[],requests=Counter(),encodedBytes=0)
 cdp.on('Network.loadingFinished',lambda e:report.__setitem__('encodedBytes',report['encodedBytes']+e.get('encodedDataLength',0)))
 page.on('pageerror',lambda e:report['errors'].append(str(e)))
 page.on('request',lambda r:report['requests'].update((urlsplit(r.url).path,)) if r.url.startswith(url+'/') else None)
 def response(r):
  if '/assets/' in r.url and r.status>=400:report['assets'].append([r.status,urlsplit(r.url).path])
  if r.request.method=='POST' and urlsplit(r.url).path=='/v030/command':
   report['posts'].append({'action':r.request.post_data_json.get('action'),'status':r.status})
 page.on('response',response)
 login=ctx.request.post(url+'/auth/telegram',data={'init_data':init,'campaign_protocol':228});assert login.ok,login.text()
 headers={'Authorization':'Bearer '+login.json()['access_token']}
 return b,ctx,page,cdp,headers

report={'mode':mode,'cycles':ncycles,'probe':probe_enabled,'forceFallback':force_fallback,'observeBefore':observe_before,'physicalIPhone':False,'resident':[]}
def save(): (out/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 for size in sizes.split(','):
  w,h=map(int,size.split('x'));r={'size':size,'cycles':[],'pauses':[]};report['resident'].append(r)
  with ThreadPoolExecutor(max_workers=1) as ex:init=ex.submit(lambda:asyncio.run(fixture())).result()
  b,ctx,page,cdp,_headers=install(pw,w,h,init,r);folder=out/size;folder.mkdir(exist_ok=True)
  def ready_home():
   dlg=page.locator('.return-dialog:visible')
   if dlg.count():dlg.get_by_role('button',name='Закрыть',exact=True).click()
   page.locator('.home .map:visible').wait_for()
   page.locator('.hearth-scene [data-hero-render="skeletal179d"]:visible').first.wait_for()
  def native(loc,action):
   loc.scroll_into_view_if_needed()
   with page.expect_response(lambda rr:rr.request.method=='POST' and rr.url.endswith('/v030/command') and rr.request.post_data_json.get('action')==action) as ev:loc.click()
   rr=ev.value;assert rr.ok,(action,rr.status,rr.text());return rr.json()
  try:
   t=time.monotonic();page.goto(url,wait_until='domcontentloaded');ready_home();r['coldHomeMs']=round((time.monotonic()-t)*1000)
   r['homeInitial']=metrics(page,cdp,600,gc=True)
   n=ncycles
   chunks=[]
   cdp.on('HeapProfiler.addHeapSnapshotChunk',lambda e:chunks.append(e['chunk']))
   def take_heap(name):
    cdp.send('HeapProfiler.takeHeapSnapshot',{'reportProgress':False,'captureNumericValue':False,'exposeInternals':True})
    (folder/(name+'.heapsnapshot')).write_text(''.join(chunks))
    chunks.clear()
   if heap_enabled:take_heap('initial')
   for i in range(n):
    cycle={};r['cycles'].append(cycle)
    if mode=='pause-home':
     row=pause(page,cdp,kind='pagehide' if i%2 else 'telegram');r['pauses'].append({'scene':'home',**row})
     cycle['home']=metrics(page,cdp,350,gc=True)
     save();continue
    # A real fitting-party opening transfers, rather than duplicates, model leases.
    if mode=='full' and i in (0,n-1):
     t=time.monotonic();page.locator('.home .bag').click()
     bag=page.get_by_role('dialog',name='Сумка и снаряжение');bag.get_by_role('button',name='Снаряжение',exact=True).click()
     rig=bag.locator('[data-hero-render="skeletal179d"]:visible').first;rig.wait_for()
     page.wait_for_function("document.querySelector('[data-wardrobe179e] [data-hero-accessories]')?.dataset.heroAccessories?.includes('rawhide_satchel')")
     cycle['wardrobeMs']=round((time.monotonic()-t)*1000);cycle['wardrobe']=metrics(page,cdp)
     if i==0 and w==390:
      page.screenshot(path=str(folder/'wardrobe.png'))
      row=pause(page,cdp);r['pauses'].append({'scene':'wardrobe',**row})
      rig.wait_for();page.wait_for_function("document.querySelector('[data-wardrobe179e] [data-hero-accessories]')?.dataset.heroAccessories?.includes('rawhide_satchel')")
     bag.get_by_role('button',name='Закрыть',exact=True).click();ready_home()
    t=time.monotonic();page.locator('.home .map').click();m=page.locator('.world079:not([hidden])');m.wait_for()
    m.locator('[data-world-location="REG_045_BLACKWOODS"]').click();card=m.locator('[data-area-sheet="REG_045_BLACKWOODS"]');card.wait_for()
    cycle['mapMs']=round((time.monotonic()-t)*1000);cycle['map']=metrics(page,cdp,250)
    if mode=='full' and w==390 and i==0:
     page.wait_for_function("performance.getEntriesByName('shron-map:effects').length>0")
     cycle['decoratedMap']=metrics(page,cdp,200,gc=True)
     page.screenshot(path=str(folder/'map.png'));row=pause(page,cdp);r['pauses'].append({'scene':'map',**row})
     assert card.is_visible();page.screenshot(path=str(folder/'map-resumed.png'));page.wait_for_function("document.querySelectorAll('.world079 canvas').length===1")
    if mode in ('map-only','pause-map'):
     page.wait_for_timeout(400)
     if mode=='pause-map':r['pauses'].append({'scene':'map',**pause(page,cdp)})
     page.get_by_role('button',name='Закрыть карту',exact=True).click();ready_home()
     cycle['home']=metrics(page,cdp,350,gc=True)
     if heap_enabled and i==n-1:take_heap('final')
     save();continue
    d=card.locator('[data-map-action="depart-road"]:visible');d.wait_for()
    t=time.monotonic();v=native(d,'depart:road:0:0')
    control=page.locator('[data-travel094-action="path:0"]:visible');control.wait_for()
    cycle['travelControlsMs']=round((time.monotonic()-t)*1000)
    cycle['travelMarks']=page.evaluate("""()=>performance.getEntriesByType('mark').filter(r=>r.name.startsWith('shron-travel:')||r.name.startsWith('shron-map:')).map(r=>({name:r.name,t:r.startTime}))""")
    page.locator('.travel081-stage [data-hero-render="skeletal179d"]:visible,.journey-scene [data-hero-render="skeletal179d"]:visible').first.wait_for()
    cycle['travelRigMs']=round((time.monotonic()-t)*1000);cycle['travel']=metrics(page,cdp,250)
    if i==0:page.screenshot(path=str(folder/'travel.png'))
    if i==0 and w==390:cycle['travelFPS']=cadence(page)
    if mode=='full':
     row=pause(page,cdp,kind='pagehide' if i%2 else 'telegram');r['pauses'].append({'scene':'travel',**row})
    # Exercise actual route with native path selection before returning.
    con=page.locator('[data-travel094-action="path:0"]:visible:not([disabled])');con.wait_for()
    v=native(con,'path:0')
    home=page.locator('[data-travel094-action="home"]:visible:not([disabled])')
    if not home.count():
     retreat=page.locator('[data-travel094-action="retreat"]:visible:not([disabled])');retreat.wait_for();v=native(retreat,'retreat')
    if v.get('edge'):v=native(home,'home')
    assert not v.get('edge')
    ready_home();cycle['home']=metrics(page,cdp,350)
    if (i+1) in (1,5,10,20,30) or i==n-1:
     cycle['sample']=metrics(page,cdp,350)
     cycle['fps']=cadence(page)
     cycle['postDiagnosticGC']=metrics(page,cdp,350,gc=True)
     if heap_enabled and i==n-1:take_heap('final')
    save()
   r['homeFinal']=metrics(page,cdp,400,gc=True)
   assert not r['errors'] and not r['assets'],(r['errors'],r['assets'])
   assert all(p['status']==200 for p in r['posts']),r['posts']
   if mode=='full':
    assert len(r['posts'])>=3*n, r['posts']
    if not observe_before and n>=5:
     samples=[c['postDiagnosticGC']['dom'] for c in r['cycles'] if 'postDiagnosticGC' in c]
     assert len(samples)>=2,samples
     nodes=[v['nodes'] for v in samples]
     listeners=[v['jsEventListeners'] for v in samples]
     assert max(nodes)-min(nodes)<=12,('QA068 retained DOM growth',nodes)
     assert max(listeners)-min(listeners)<=8,('QA068 retained listener growth',listeners)
  except BaseException as exc:r['failure']=str(exc);page.screenshot(path=str(folder/'failure.png'));raise
  finally:b.close();save()
  print('PASS',size,'cycles',len(r['cycles']),'pauses',len(r['pauses']),flush=True)

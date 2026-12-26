"""Signed, isolated native server and mobile UI acceptance for 218 room refinements.
One synthetic resident with previously earned access to all five floors; no
claims about playing earlier campaign. All new travel is via real UI commands.
"""
import argparse,asyncio,base64,hashlib,hmac,json,os,time,subprocess
from pathlib import Path
from urllib.parse import urlsplit,urlencode
from sqlalchemy import select
from playwright.sync_api import sync_playwright
from app.core.database import AsyncSessionLocal,engine
from app.core.game_data import game_data_manager
from app.domains.hut.service import HutService
from app.models.game import Character,HutRoom,CharacterGender,CharacterStatus,Item,ItemCategory,ItemRarity
from app.domains.world import mire063,ridge067,floor172,floor174,floor176,floor194,grave173,memory175,rune193,leshy179

from app.domains.world import fate199,fate201,fate200,tale_discovery215
p=argparse.ArgumentParser()
p.add_argument('--url',required=True);p.add_argument('--out',required=True);p.add_argument('--chrome',required=True)
p.add_argument('--gc-check',action='store_true');p.add_argument('--detached-check',action='store_true');p.add_argument('--battle',action='store_true');p.add_argument('--video',action='store_true');p.add_argument('--legacy',action='store_true');p.add_argument('--width',type=int,default=390);p.add_argument('--height',type=int,default=844);p.add_argument('--cycles',type=int,default=5);p.add_argument('--seconds',type=int,default=0);p.add_argument('--start-f4',action='store_true');p.add_argument('--work-effects',action='store_true');p.add_argument('--safe',action='store_true')
a=p.parse_args();assert urlsplit(a.url).hostname=='127.0.0.1' and engine.url.host=='127.0.0.1' and engine.url.database=='shron_mire063_ridge067'
assert os.environ['APP_ENV']=='development' and os.environ['BOT_TOKEN']=='123456:LOCAL_TEST_BOT'
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
TG=2215000000+a.width
now=int(time.time())
def sign(tg):
    q={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'Проверка'},ensure_ascii=False,separators=(',',':'))}
    k=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest()
    q['hash']=hmac.new(k,'\n'.join(f'{k}={v}' for k,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest()
    return urlencode(q)
async def prepare():
    await game_data_manager.reload(trigger='qa218-rooms')
    async with AsyncSessionLocal() as db:
        _,c=await HutService.get_or_create_player_session(db,TG,None,'Проверка')
        c=await db.get(Character,c.id,with_for_update=True,populate_existing=True)
        assert c.onboarding_step==0
        c.onboarding_step=5;c.status=CharacterStatus.IDLE;c.room_location='izba';c.customization_completed=True;c.has_chill=False;c.gender=CharacterGender.MALE
        c.appearance={'customized':True,'preset':'preset_m_wanderer_0','hairstyle':'cropped','clothing':'peasant_linen','headgear':'none'}
        c.pos_x=185/540;c.pos_y=765/960;c.hp=c.max_hp;c.stamina=c.max_stamina
        c.narrative={'resident':True,'onboarding_completed':True,'room':'izba','position':[185,765],'rest':now,'revision':0,'road_count':20,'sparks153':{'version':1,'sparks':5,'updated_at':now},
          'narrative':{'chapter_completed':True,'active_stage':8,'completed_stages':list(range(1,9)),'server_flags':['first_night_survived']},
          mire063.KEY:dict(status='complete',rewardStatus='granted',decision=next(iter(mire063.DECISIONS)),defeated=[mire063.BOSS],atHut=True,readyForNext=True),
          floor172.KEY:dict(briefed=True,marked=True,visited=True,ledger=True,reported=True,decision=next(iter(floor172.DECISIONS))),
          ridge067.KEY:dict(step='complete',rewardGranted=True,bossDefeated=True,choice=next(iter(ridge067.DECISIONS)),away=False),
          grave173.KEY:dict(step='complete',rewarded=True,smelteryRight=True,ending=next(iter(floor174.BRANCH_LINES))),
          floor174.KEY:dict(briefed=True,inspected=True,marked=True,reported=True,clue=True,decision=next(iter(floor174.DECISIONS)),surveyed=True,fired=True),
          memory175.KEY:dict(step='complete',rewarded=True,herbalistRight=True,ending=next(iter(memory175.endings()))),
          floor176.KEY:dict(briefed=True,inspected=True,marked=True,reported=True,surveyed=True,fired=True),
          leshy179.KEY:dict(step='complete',rewarded=True,runeInquiryRight=True,ending='protect'),
          rune193.KEY:dict(step='complete',rewarded=True,sanctumInquiryRight=True,ending=next(iter(rune193.endings())),futureKeyCredit={'kind':'personal_verification','quantity':1,'used':True})}
        assert floor194.entitlement(c.narrative)
        for story in ('ADV_212_MAP','ADV_209_FERRY','ADV_212_FUNERAL'):tale_discovery215.remember(c.narrative,story)
        c.skills={'profession_herbalist':{'level':2,'exp':12},'fate090':{'schema':2,'rules_version':fate201.VERSION,'xp':fate199.THRESHOLDS[32],'allocated':{s:8 for s in fate199.STATS},'milestones':[]}}
        recipes,_=fate200.equipment()
        for code,slot,cat in [('iron_cleaver','MAIN_HAND','WEAPON'),('hide_coat','BODY','ARMOR'),('bast_lapti','BOOTS','ARMOR'),('bark_buckler','OFF_HAND','ARMOR'),('bark_sign','NECK','ARMOR'),('ridge_wind_cloak','CLOAK','ARMOR')]:
            rec=recipes.get(code,{'name':'Ветровая накидка','base_durability':100,'base_stats':{}});d=rec['base_durability'];genes={'stats':rec.get('base_stats',{})}
            if code=='ridge_wind_cloak':genes.update(ridgeCraft=True,custom_name=rec['name'])
            db.add(Item(owner_char_id=c.id,hut_id=c.hut_id,template_code=code,category=ItemCategory(cat),quantity=1,equipped_slot=slot,durability=d,max_durability=d,rarity=ItemRarity.COMMON,genetics=genes))
        if a.start_f4:
            c.room_location='herbalist_4';c.pos_x=337/540;c.pos_y=654/960;c.narrative={**c.narrative,'room':'herbalist_4','position':[337,654]}
        for room in (await db.scalars(select(HutRoom).where(HutRoom.hut_id==c.hut_id))).all():
            room.is_unlocked=True
            if room.room_code=='cellar_1':room.stations={**room.stations,'workbench':2}
            if room.room_code=='smeltery_3':room.stations={**room.stations,'forge174_restored':True}
            if room.room_code=='herbalist_4':room.stations={**room.stations,'cauldron176_restored':True}
        if a.work_effects:
            # Only ordinary supplies for the two actual native recipes.
            for code,qty in (('marsh_ore',4),('dry_branch',2),('wood_chips',4),('ash_dust',2),('bog_amber',2)):
                db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=code,category=ItemCategory.RESOURCE,
                           quantity=qty,quality_score=50,durability=0,max_durability=0,rarity=ItemRarity.COMMON,genetics={}))
        await db.commit()
    await engine.dispose()
asyncio.run(prepare())
PROBE=r'''(()=>{let draws=0,bytes=0,texCreates=0,texDeletes=0,created=0,closed=0,timerAdds=0,rafAdds=0,glCreated=0;
const timers=new Map(),raf=new Set(),bm=new Map(),audios=[],contexts=[],gl=new WeakSet();
const draw=CanvasRenderingContext2D.prototype.drawImage;CanvasRenderingContext2D.prototype.drawImage=function(...args){draws++;return draw.apply(this,args)};
if(window.createImageBitmap){const c=window.createImageBitmap;window.createImageBitmap=async function(...args){const b=await c.apply(this,args),n=b.width*b.height*4;bm.set(b,n);created++;bytes+=n;return b};const close=ImageBitmap.prototype.close;ImageBitmap.prototype.close=function(){if(bm.has(this)){bytes-=bm.get(this);bm.delete(this);closed++}return close.call(this)}}
const gc=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(name,...args){const ctx=gc.call(this,name,...args);if(ctx&&('webgl'===name||'webgl2'===name)&&!gl.has(ctx)){gl.add(ctx);glCreated++}return ctx};
const st=window.setTimeout,si=window.setInterval,ct=window.clearTimeout,ci=window.clearInterval,ra=window.requestAnimationFrame,cr=window.cancelAnimationFrame;
window.setTimeout=function(fn,...args){if(typeof fn!=='function')return st.call(this,fn,...args);let id;id=st.call(this,function(...a){timers.delete(id);return fn.apply(this,a)},...args);timers.set(id,'timeout');timerAdds++;return id};
window.setInterval=function(fn,...args){const id=si.call(this,fn,...args);timers.set(id,'interval');timerAdds++;return id};
window.clearTimeout=function(id){timers.delete(id);return ct.call(this,id)};window.clearInterval=function(id){timers.delete(id);return ci.call(this,id)};
window.requestAnimationFrame=function(fn){let id;id=ra.call(this,ts=>{raf.delete(id);fn(ts)});raf.add(id);rafAdds++;return id};window.cancelAnimationFrame=function(id){raf.delete(id);return cr.call(this,id)};
const Audio0=window.Audio;if(Audio0){window.Audio=function(...args){const v=new Audio0(...args);audios.push(new WeakRef(v));return v};window.Audio.prototype=Audio0.prototype}
for(const name of ['AudioContext','webkitAudioContext']){const C=window[name];if(C){window[name]=function(...args){const c=new C(...args);contexts.push(new WeakRef(c));return c};window[name].prototype=C.prototype}}
for(const T of [window.WebGLRenderingContext,window.WebGL2RenderingContext]){if(T){const c=T.prototype.createTexture,d=T.prototype.deleteTexture;T.prototype.createTexture=function(){const t=c.call(this);if(t)texCreates++;return t};T.prototype.deleteTexture=function(t){if(t)texDeletes++;return d.call(this,t)}}}
window.__perf215=()=>{const as=audios.map(x=>x.deref()).filter(Boolean),cs=contexts.map(x=>x.deref()).filter(Boolean),canvas=[...document.querySelectorAll('canvas')];return {texCreates,texDeletes,draws,created,closed,bitmapBytes:bytes,bitmapPages:bm.size,canvasCount:canvas.length,canvasBytes:canvas.reduce((n,c)=>n+c.width*c.height*4,0),glCreated,rafPending:raf.size,rafAdds,timerAdds,timeouts:[...timers.values()].filter(x=>x==='timeout').length,intervals:[...timers.values()].filter(x=>x==='interval').length,audioObjectsAlive:as.length,audioDetachedNoSrc:as.filter(x=>!x.isConnected&&!x.hasAttribute('src')).length,audioLive:as.filter(x=>!x.paused).length,audioAssigned:as.filter(x=>x.hasAttribute('src')).length,audioContexts:cs.map(x=>x.state),heap:performance.memory?.usedJSHeapSize??null,rigs:[...document.querySelectorAll('[data-hero-render="skeletal179d"]')].map(e=>({preset:e.dataset.heroPreset,equipment:e.dataset.heroEquipment,coat:e.dataset.heroCoat,shoes:e.dataset.heroShoes,accessories:e.dataset.heroAccessories})),scribe:[...document.querySelectorAll('[data-scribe-frames],[data-scribe-texture-bytes]')].map(e=>({...e.dataset})),keeper:[...document.querySelectorAll('[data-keeper-frames],[data-keeper-texture-bytes]')].map(e=>({...e.dataset})),felix:[...document.querySelectorAll('[data-felix214-rig]')].map(e=>({...e.dataset})),visibleModels:document.querySelectorAll('[data-felix214-portrait]').length}}})();
'''
def listeners(cdp):
 out={}
 for target in ('window','document'):
  r=cdp.send('Runtime.evaluate',{'expression':target,'objectGroup':'perf215'})
  ls=cdp.send('DOMDebugger.getEventListeners',{'objectId':r['result']['objectId']})['listeners'];counts={}
  for l in ls:
   counts[l['type']]=counts.get(l['type'],0)+1
   # Diagnostic runs explicitly release handler RemoteObjects as well as the
   # target object group; avoid attributing debugger-held nodes to the client.
   if a.gc_check:
    for key in ('handler','originalHandler'):
     obj=l.get(key,{}).get('objectId')
     if obj:
      try:cdp.send('Runtime.releaseObject',{'objectId':obj})
      except Exception:pass
  out[target]=counts
 cdp.send('Runtime.releaseObjectGroup',{'objectGroup':'perf215'});return out
def metric(page,cdp,settle=500):
 page.wait_for_timeout(settle);m=page.evaluate('window.__perf215()');m['listeners']=None if a.detached_check else listeners(cdp);m['listenerTotal']=None if a.detached_check else sum(sum(x.values()) for x in m['listeners'].values())
 try:
  pm={x['name']:x['value'] for x in cdp.send('Performance.getMetrics')['metrics']};m['cdp']={k:pm.get(k) for k in ('JSHeapUsedSize','JSHeapTotalSize','Nodes','Documents','JSEventListeners','LayoutCount','TaskDuration')}
  m['dom']=cdp.send('Memory.getDOMCounters')
 except Exception as e:m['cdpError']=str(e)
 m['imageOwnership']=page.evaluate('''()=>{const imgs=[...document.images].filter(x=>x.complete&&x.naturalWidth&&x.getBoundingClientRect().width),u=new Map();for(const i of imgs)u.set(i.currentSrc||i.src,i.naturalWidth*i.naturalHeight*4);return {visibleImages:imgs.length,uniqueSources:u.size,decodedRGBAEstimate:[...u.values()].reduce((a,b)=>a+b,0),animations:document.getAnimations().filter(x=>x.playState==='running').length}}''')
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'mobile overflow'
 return m
def cadence(page):
 return page.evaluate('''()=>new Promise(resolve=>{let ts=[],start=performance.now();function f(t){ts.push(t);if(t-start>=700){let d=ts.slice(1).map((x,i)=>x-ts[i]);resolve({rafCallbacks:ts.length,elapsed:t-start,medianMs:d.sort((a,b)=>a-b)[Math.floor(d.length/2)]??null});return}requestAnimationFrame(f)}requestAnimationFrame(f)})''')
def shot(page,name):page.screenshot(path=str(out/(name+'.png')))
def ready_home(page):
 modal=page.locator('.return-dialog')
 if modal.is_visible():modal.get_by_role('button',name='Закрыть',exact=True).click()
 page.locator('.home .bag').wait_for();page.locator('.hearth-scene [data-hero-render="skeletal179d"]').first.wait_for()
def equipment(page,preset):
 then=time.monotonic();page.locator('.home .bag').click();bag=page.get_by_role('dialog',name='Сумка и снаряжение');bag.get_by_role('button',name='Снаряжение',exact=True).click()
 rig=bag.locator('[data-hero-render="skeletal179d"][data-hero-preset="'+preset+'"]').first;rig.wait_for()
 page.wait_for_function("(p)=>[...document.querySelectorAll('dialog [data-hero-render=\\\"skeletal179d\\\"], [role=dialog] [data-hero-render=\\\"skeletal179d\\\"]')].some(e=>e.dataset.heroPreset===p&&e.dataset.heroCoat==='hide_coat'&&e.dataset.heroShoes==='bast_lapti')",arg=preset)
 return bag,rig,round((time.monotonic()-then)*1000)
def close_equipment(bag):bag.get_by_role('button',name='Закрыть',exact=True).click();bag.wait_for(state='detached')
def native(page,loc,path,action=None):
 with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith(path) and (action is None or (r.request.post_data_json or {}).get('action')==action)) as ans:loc.click()
 r=ans.value;assert r.ok,(path,action,r.status,r.text());return r.json()
def open_map(page,point):
 page.locator('.home .map').click();m=page.locator('.world079:not([hidden])');m.wait_for();m.locator('[data-world-location="'+point+'"]').click();return m
def travel(page):
 m=open_map(page,'REG_045_BLACKWOODS');v=native(page,m.locator('[data-map-action="depart-road"]'),'/v030/command','depart:road:0:0');assert v.get('edge')
 j=page.locator('.journey-scene');j.wait_for()
 # One actual path selection. Do not spend or fake an encounter. Returning
 # is always an explicit native exit and retains legitimate observation.
 paths=j.locator('[data-journey-action=path]:not([disabled])')
 if paths.count():
  act=paths.first.get_attribute('data-travel094-action');v=native(page,paths.first,'/v030/command',act)
 return j,v
def home_from_road(page,j):
 v=native(page,j.locator('[data-travel094-action="home"]'),'/v030/command','home');assert not v.get('edge');page.wait_for_timeout(350);ready_home(page);return v
def halt_resume(page,cdp):
 active=metric(page,cdp);page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide'))");p1=metric(page,cdp,500);p2=metric(page,cdp,450)
 page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow'))");res=metric(page,cdp,800)
 return {'active':active,'paused':p1,'pausedLater':p2,'resume':res,'drawStopped':p2['draws']==p1['draws'],'audioStopped':p2['audioLive']==0,'rafWhileHidden':p2['rafPending']}
def hunt(page,cdp,n):
 attempts=[]
 for _ in range(10):
  m=open_map(page,'belltower');m.locator('[data-hunt-region="ridge"]').click()
  panel=page.locator('[data-hunt087]');panel.wait_for()
  enemy=panel.locator('[data-hunt-enemy="slope_wolf"]');enemy.wait_for();enemy.click()
  start=panel.locator('[data-hunt-action="start"]');v=native(page,start,'/v087/hunt/command','start');assert v['status']=='tracks'
  v=native(page,panel.locator('[data-hunt-action="cautious"]'),'/v087/hunt/command','cautious');attempts.append(v['status'])
  if v['status']=='active':
   panel.locator('[data-hero-render="skeletal179d"]').first.wait_for()
   active=metric(page,cdp)
   if n==0:shot(page,'cycle1-hunt')
   action='attack' if panel.locator('[data-hunt-action="attack"]:not([disabled])').count() else 'guard'
   v=native(page,panel.locator('[data-hunt-action="'+action+'"]'),'/v087/hunt/command',action)
   assert v['status']=='active',v['status']
   pause=halt_resume(page,cdp) if n==0 else None
   v=native(page,panel.locator('[data-hunt-action="retreat"]'),'/v087/hunt/command','retreat');assert v['status']=='retreated';actual=True
  else:actual=False;active=None;pause=None
  v=native(page,panel.locator('[data-hunt-action="dismiss"]'),'/v087/hunt/command','dismiss');assert v['status']=='idle';ready_home(page)
  if actual:return {'attempts':attempts,'active':active,'lifecycle':pause,'turn':action}
 raise AssertionError('No real battle in ten legitimate attempts')
PRESETS=['preset_m_wanderer_0']
report={'physicalIPhone':False,'fixture':'Previously entitled synthetic resident, actual signed loopback commands. No outcome/RNG injection.','viewport':[a.width,{320:568,390:844,402:874,430:932}[a.width]],'mode':'light' if a.width==320 else 'full','cycles':[],'posts':[],'errors':[],'assets':[],'requestCounts':{},'started':time.time()}
def save():
 report['elapsedSeconds']=round(time.time()-report['started'],2)
 (out/'perf228.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=a.chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--single-process','--no-zygote','--disable-site-isolation-trials'])
 c=b.new_context(viewport={'width':a.width,'height':report['viewport'][1]},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce' if a.width==320 else 'no-preference')
 c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(a.url+'/') else r.fulfill(status=200,body=''))
 c.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(sign(TG))+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
 c.add_init_script(PROBE)
 if a.detached_check:
  c.add_init_script('''(()=>{const seen=new WeakSet,removed=[];const track=node=>{if(node.nodeType!==1||seen.has(node))return;seen.add(node);removed.push(new WeakRef(node));for(const child of node.children)track(child)};new MutationObserver(records=>{for(const r of records)for(const n of r.removedNodes)track(n)}).observe(document,{subtree:true,childList:true});window.__detached221=()=>{const out={};let live=0;for(const ref of removed){const n=ref.deref();if(n&&!n.isConnected){live++;const tag=n.tagName;out[tag]=(out[tag]||0)+1}}return {removedObserved:removed.length,liveDetached:live,tags:out}}})()''')
 c.add_init_script("window.addEventListener('DOMContentLoaded',()=>{document.documentElement.style.setProperty('--tg-safe-area-inset-top','30px');document.documentElement.style.setProperty('--tg-content-safe-area-inset-top','14px');document.documentElement.style.setProperty('--tg-safe-area-inset-bottom','20px')})")
 page=c.new_page();page.set_default_timeout(12000);cdp=c.new_cdp_session(page);cdp.send('Performance.enable');cdp.send('Network.enable');report['encodedResponseBytes']=0;cdp.on('Network.loadingFinished',lambda e:report.__setitem__('encodedResponseBytes',report['encodedResponseBytes']+e.get('encodedDataLength',0)))
 page.on('pageerror',lambda e:report['errors'].append(str(e)))
 def onresponse(r):
  if r.status>=400 and '/assets/' in r.url:report['assets'].append([r.status,urlsplit(r.url).path])
  if r.request.method=='POST' and r.url.startswith(a.url+'/') and not r.url.endswith('/auth/telegram'):report['posts'].append({'path':urlsplit(r.url).path,'status':r.status,'action':(r.request.post_data_json or {}).get('action')})
 page.on('response',onresponse)
 def req(r):
  if not r.url.startswith(a.url+'/'):return
  key=urlsplit(r.url).path
  report['requestCounts'][key]=report['requestCounts'].get(key,0)+1
 page.on('request',req)
 frames=[]
 def rec(e):
  n=len(frames);f=out/'frames'/f'{n:06}.jpg';f.write_bytes(base64.b64decode(e['data']));frames.append({'file':f.name,'ts':e['metadata'].get('timestamp',time.time())})
  cdp.send('Page.screencastFrameAck',{'sessionId':e['sessionId']})
 def room(code):
  page.locator(f'[data-room174="{code}"]').wait_for()
  page.locator('main[aria-busy=false]').wait_for()
 def cmd(sel,action,roomcode=None):
  result=native(page,page.locator(sel).first,'/v030/command',action)
  page.locator('main[aria-busy=false]').wait_for()
  if roomcode:room(roomcode)
  return result
 def modalclose(m):m.get_by_role('button',name='Закрыть',exact=True).click();m.wait_for(state='detached')
 try:
  t=time.monotonic();page.goto(a.url,wait_until='domcontentloaded');ready_home(page);report['coldMs']=round((time.monotonic()-t)*1000);report['initial']=metric(page,cdp,600);save()
  if os.getenv('QA229_VISUAL')=='1':
   import importlib.util
   spec=importlib.util.spec_from_file_location('ui_contract229',Path(__file__).resolve().parents[1]/'release229/ui_contract.py')
   checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
   report['ui229']={'hud':checks.check_hud(page),'stories':[]}
   shot(page,'qa027-hud')
   for q in range(12):
    j,v=travel(page); e=v.get('edge') or {};event=e.get('event')
    if event and event.get('description'):
     row=checks.check_story(page,event,lambda:len(report['posts']))
     report['ui229']['stories'].append(row);shot(page,f'qa040-story-{q+1}')
    # Legitimate exit; resolve the visible event first only if home is unavailable.
    home=j.locator('[data-travel094-action="home"]:not([disabled])')
    if not home.count() or not home.is_visible():
     choices=j.locator('[data-travel094-action]:not([disabled])')
     for _ in range(8):
      option=next((x for x in choices.all() if x.is_visible()),None)
      if option is None:break
      key=option.get_attribute('data-travel094-action')
      v=native(page,option,'/v030/command',key)
      if not v.get('edge'):ready_home(page);break
      if home.count() and home.is_visible():break
     if v.get('edge') and home.count() and home.is_visible():home_from_road(page,j)
    else:home_from_road(page,j)
    save()
    if any(x['scrollable'] for x in report['ui229']['stories']):break
   assert report['ui229']['stories'],'No naturally encountered current story in bounded attempts'
   assert any(x['scrollable'] for x in report['ui229']['stories']),'No naturally encountered long scrollable story'
   report['ui229']['passed']=True
  n=0
  workloadStart=time.monotonic()
  while n<a.cycles or time.monotonic()-workloadStart<a.seconds:
   row={'cycle':n+1,'started':time.time(),'start':metric(page,cdp,150),'steps':{}}
   report['cycles'].append(row);step=row['steps']
   if a.video and n in (0,):
    (out/'frames').mkdir(exist_ok=True);cdp.on('Page.screencastFrame',rec);cdp.send('Page.startScreencast',{'format':'jpeg','quality':80,'maxWidth':a.width,'maxHeight':report['viewport'][1],'everyNthFrame':3})
   bag,rig,ms=equipment(page,PRESETS[0]);step['equipment']={'ms':ms,'metric':metric(page,cdp,200)}
   if n==0:shot(page,'equipment')
   close_equipment(bag);ready_home(page);save()
   if n==0 and os.getenv('QA228_EXTRA_UI')=='1':
    hero=page.get_by_role('button',name='Персонаж',exact=True);hero.wait_for();hero.click()
    ch=page.get_by_role('dialog',name='Персонаж');ch.locator('[data-character201-stat]').first.wait_for()
    assert ch.locator('[data-character201-stat]').count()==6
    ch.locator('[data-character201-stat]').first.scroll_into_view_if_needed();shot(page,'character')
    step['character']=metric(page,cdp,100)
    ch.get_by_role('button',name='Закрыть',exact=True).click();ready_home(page)
    page.locator('.talk-key').click();chat=page.get_by_role('dialog',name='Чат общины');chat.wait_for();shot(page,'chat')
    chat.get_by_role('button',name='Свернуть').click();ready_home(page)
    page.locator('[data-campaign171-open]').first.click();page.locator('.campaign171-book').first.wait_for();shot(page,'campaign')
    page.get_by_role('button',name='Закрыть',exact=True).last.click();ready_home(page)
   if n==1:cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':180,'downloadThroughput':160000,'uploadThroughput':80000})
   tmap=time.monotonic();m=open_map(page,'REG_045_BLACKWOODS');step['map']={'ms':round((time.monotonic()-tmap)*1000),'metric':metric(page,cdp,250)}
   if n==1:cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':0,'downloadThroughput':-1,'uploadThroughput':-1})
   if n==0:shot(page,'map')
   m.get_by_role('button',name='Закрыть карту').click();ready_home(page);save()
   if n<a.cycles:
    started=time.monotonic();j,v=travel(page);step['journey']={'openAndFirstActionMs':round((time.monotonic()-started)*1000),'metric':metric(page,cdp,350)}
    if n==0:shot(page,'journey')
    if n<5:
     step['journeyLifecycle']=halt_resume(page,cdp);suspended=step['journeyLifecycle']
     assert suspended['drawStopped'] and suspended['audioStopped'] and suspended['rafWhileHidden']==0 and suspended['pausedLater']['bitmapBytes']==0,suspended
    home_from_road(page,j);step['roadReturn']=metric(page,cdp,200);save()
   cmd('[data-goal-fixture141="hatch_stand"]','down','cellar_1')
   cmd('[data-goal-fixture141="workbench"]','bench');m=page.get_by_role('dialog',name='Верстак',exact=True);m.wait_for()
   lesson=m.locator('[data-first-bench-lesson220]')
   if lesson.count():lesson.get_by_role('button',name='Закрыть помощь').click()
   m.locator('[data-station="anvil"]').click();m.locator('[data-recipe-catalog220] [data-recipe220]').first.wait_for()
   m.locator('[data-recipe220]').first.click();m.locator('.recipe220-detail').wait_for()
   step['crafting']=metric(page,cdp,250)
   if n==0:shot(page,'crafting')
   modalclose(m);save()
   for floor,gate,inspect,roomcode in [(172,'[data-floor172-object="rune_door172"]','floor172:mark','butchery_2'),(174,'[data-floor174-object="lower_hatch174"]','floor174:inspect','smeltery_3'),(176,'[data-floor176-object="lower_hatch176"] .floor176-hit','floor176:inspect','herbalist_4'),(194,'[data-floor194-object="lower_hatch194"] .floor176-hit','floor194:inspect','sanctum_5')]:
    cmd(gate,inspect);action='down'+str({172:2,174:3,176:4,194:5}[floor]);cmd(f'[data-floor{floor}-action="{action}"]',action,roomcode);step[roomcode]=metric(page,cdp,150);save()
   if n==0:shot(page,'sanctum')
   if n<5:
    step['floorLifecycle']=halt_resume(page,cdp);suspended=step['floorLifecycle']
    assert suspended['drawStopped'] and suspended['audioStopped'] and suspended['rafWhileHidden']==0 and suspended['pausedLater']['bitmapBytes']==0,suspended
    save()
   cmd('[data-floor194-object="up5"]','up5','herbalist_4')
   for action,roomcode in [('up4','smeltery_3'),('up3','butchery_2'),('up2','cellar_1')]:cmd('footer.home .floor172-footer-up',action,roomcode)
   cmd('[data-goal-fixture141="stairs"]','up','izba');ready_home(page)
   if a.battle and n in (0,3):
    try:step['hunt']=hunt(page,cdp,n);save()
    except Exception as e:step['huntFailure']=str(e);save();raise
   elder=page.locator('button[data-resident124="elder"]')
   if elder.count() and elder.is_visible():
    elder.click()
    dlg=page.locator('.voices072-dialog,.mire-dialog').first
    if dlg.is_visible():
     step['dialogue']=metric(page,cdp,200)
     if n==0:shot(page,'dialogue')
     dlg.get_by_role('button',name='Закрыть',exact=True).click() if dlg.get_by_role('button',name='Закрыть',exact=True).count() else dlg.get_by_role('button',name='Вернуться в игру',exact=True).click()
     dlg.wait_for(state='detached');ready_home(page)
   if n==0 or n%3==2:
    known=page.locator('[data-fate215-open]')
    if known.count() and known.is_visible():
     known.click();tale=page.locator('[data-fate201-tale]');tale.wait_for()
     tale.locator('[data-fate215-summary], [data-fate201-start], [data-tale209]').first.wait_for()
     step['talePreview']=metric(page,cdp,200)
     if n==0:shot(page,'tale-preview')
     modalclose(tale);ready_home(page)
   save()
   page.locator('.home .book').click();page.locator('.chronicle-book').first.wait_for();step['chronicle']=metric(page,cdp,150)
   page.get_by_role('button',name='Закрыть',exact=True).last.click();ready_home(page)
   if n==2:
    before=len(report['posts']);c.set_offline(True);page.wait_for_timeout(300);c.set_offline(False);page.wait_for_timeout(800);step['reconnectPosts']=len(report['posts'])-before
   row['end']=metric(page,cdp,350);row['cadence']=cadence(page)
   if a.gc_check:
    cdp.send('HeapProfiler.collectGarbage');row['gcDirectDOM']=cdp.send('Memory.getDOMCounters');row['afterForcedGC']=metric(page,cdp,100)
    if a.detached_check:
     row['directLiveDOM']=page.locator('*').count();row['weakDetached']=page.evaluate('window.__detached221()')
     try:
      found=cdp.send('DOM.getDetachedDomNodes') if n+1==a.cycles else {}
      (out/f'detached-{n+1}.json').write_text(json.dumps(found,ensure_ascii=False,indent=2))
      row['detachedSummary']=[{'nodeName':x['treeNode'].get('nodeName'),'attributes':x['treeNode'].get('attributes'),'childCount':x['treeNode'].get('childNodeCount'),'retainedNodeIds':len(x.get('retainedNodeIds',[]))} for x in found.get('detachedNodes',[])]
     except Exception as e:row['detachedError']=str(e)
   row['seconds']=round(time.time()-row['started'],2)
   if a.video and n==0:cdp.send('Page.stopScreencast');(out/'frames.json').write_text(json.dumps(frames))
   print('CYCLE',n+1,'seconds',row['seconds'],'bitmap',row['end']['bitmapBytes'],'raf',row['end']['rafPending'],'listeners',row['end']['listenerTotal'],flush=True);n+=1;report['workloadSeconds']=round(time.monotonic()-workloadStart,2);save()
  if a.gc_check:
   t=time.monotonic();page.reload(wait_until='domcontentloaded');ready_home(page);report['reloadMs']=round((time.monotonic()-t)*1000);report['reloadMetric']=metric(page,cdp,450);shot(page,'reload')
  report['passed']=not report['errors'] and not report['assets'];assert report['passed']
 except Exception as e:
  report['failure']=str(e);shot(page,'failure');raise
 finally:
  save();b.close()

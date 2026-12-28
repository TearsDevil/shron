"""Actual signed Chromium UI on isolated PG; directed synthetic admission, native choices thereafter."""
from concurrent.futures import ThreadPoolExecutor
import asyncio,base64,hashlib,hmac,json,os,sys,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from playwright.sync_api import sync_playwright
from httpx import AsyncClient
from sqlalchemy import select
from app.core.database import AsyncSessionLocal,engine
from app.core.game_data import game_data_manager
from app.models.game import Character,User
from tests.test_content232 import direct_fixture,PROFILES,catalog,game_view
from app.domains.world import content232 as c
url,out,chrome,sizes=sys.argv[1:5];out=Path(out);out.mkdir(parents=True,exist_ok=True)
assert urlsplit(url).hostname=='127.0.0.1' and engine.url.host=='127.0.0.1' and os.environ['BOT_TOKEN']=='123456:LOCAL_TEST_BOT'

from tests.test_content232 import trace
import re
catalogue=catalog()
fault="--fault" in sys.argv[5:]
video="--video" in sys.argv[5:]
shorts=["CUCKOO"] if fault or video else [s["id"].removeprefix(c.PREFIX) for s in catalogue.values()]
new={"CUCKOO","HAY","ROOF","MILK"}
routes={
 "CUCKOO":[("1",1),("2",1),("3",2)],
 "HAY":[("1",1),("2",1),("4",1)],
 "ROOF":[("1",1),("2",3),("3",1)],
 "MILK":[("1",1),("2",2),("3",1)],
}
def signed(tg):
 q={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'Ива'},ensure_ascii=False,separators=(',',':'))}
 secret=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest()
 q['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest()
 return urlencode(q)
async def fixture(short):
 await game_data_manager.reload(trigger='test233b')
 async with AsyncClient(base_url=url,trust_env=False) as client:
  story=catalog()[c.key(short)]
  hero,h,state=await direct_fixture(client,AsyncSessionLocal,story,PROFILES[-1])
  async with AsyncSessionLocal() as db:
   char=await db.get(Character,hero);char.customization_completed=True;char.appearance={'preset':'preset_m_wanderer_0'};char.name='Ива'
   tg=await db.scalar(select(User.tg_id).join(Character).where(Character.id==hero));await db.commit()
  state=await game_view(client,h)
 await engine.dispose()
 return signed(tg),state

results=[]
with sync_playwright() as p:
 for short in shorts:
  story=catalogue[c.key(short)]
  folder=out/short;folder.mkdir(exist_ok=True)
  with ThreadPoolExecutor(max_workers=1) as executor:init,v=executor.submit(lambda:asyncio.run(fixture(short))).result()
  if short in routes:
   path=[f"side164:{story['id']}:{stage}:{short}_{stage}_{num}" for stage,num in routes[short]]
  else:
   # Only one native transition per prior story: full routes were accepted in 232.
   ends,_,_=trace(story,PROFILES[-1])
   route=max(ends.values(),key=len)
   path=[f"side164:{story['id']}:{stage}:{ident}" for stage,ident,_ in route[:1]]
  b=p.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--single-process','--no-zygote','--disable-site-isolation-trials'])
  ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
  ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(init)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
  page=ctx.new_page();page.set_default_timeout(20000);net=ctx.new_cdp_session(page);net.send('Network.enable');net.send('Network.setBlockedURLs',{'urls':['https://*']})
  errors=[];failures=[];requests=[];metrics=[];receipts=[];frames=[];transitions=[];cdp=None
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('response',lambda r:failures.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
  page.on('request',lambda r:requests.append(urlsplit(r.url).path) if '/road233/' in r.url else None)
  def verify(state, size=None, zoom=False):
   meta=state["edge"]["adventure164"];src=meta["art165"]["src"]
   assert meta["art165"]["roadScene"]
   sel=page.locator('.event095[data-road233] .art165[data-art165-src='+json.dumps(src)+'][data-art165-ready]')
   sel.wait_for()
   im=sel.locator('.art165-frame img')
   info=im.evaluate("""im=>{let r=im.getBoundingClientRect();return {width:r.width,height:r.height,fit:getComputedStyle(im).objectFit,naturalWidth:im.naturalWidth,naturalHeight:im.naturalHeight,src:im.currentSrc,token:im.__road234r??null,scroll:document.documentElement.scrollWidth,inner:innerWidth}}""")
   assert info['naturalWidth']>0 and info['width']>100 and info['height']>=90 and info['scroll']<=info['inner'],info
   assert info['fit']==('cover' if '/backgrounds/' in src else 'contain'),(src,info)
   assert info['src'].endswith(src),(src,info)
   if size:
    metrics.append(dict(stage=meta['stage'],size=size,**info))
    page.screenshot(path=str(folder/(meta["stage"]+"-"+size+".png")))
   if zoom:
    sel.get_by_role('button',name='Увеличить иллюстрацию').click()
    page.locator('dialog.art165-reader[open] img').wait_for()
    page.wait_for_function("document.querySelector('dialog.art165-reader img')?.naturalWidth>0")
    assert page.locator('dialog.art165-reader img').evaluate("im=>getComputedStyle(im).objectFit")=='contain'
    page.get_by_role('button',name='Закрыть иллюстрацию').click()
    page.locator('dialog.art165-reader').wait_for(state='detached')
   return info
  try:
   if fault:
    # Deliberately interrupt the current primary. No other scene files are
    # prefetched, and the already authorized regional fallback must survive.
    page.route("**/assets/road233/cuckoo_01.webp",lambda route:route.abort("failed"))
   login=ctx.request.post(url+'/auth/telegram',data={'init_data':init,'campaign_protocol':228});assert login.ok,login.text()
   headers={'Authorization':'Bearer '+login.json()['access_token']}
   page.goto(url,wait_until='domcontentloaded')
   page.locator('[data-adventure164-stage="1"]').wait_for()
   if fault:
    a=page.locator('.event095[data-road233] .art165[data-art165-fallback][data-art165-ready]')
    a.wait_for()
    im=a.locator('.art165-frame img')
    info=im.evaluate("i=>({src:i.currentSrc,w:i.naturalWidth,h:i.naturalHeight})")
    assert info['src'].endswith('/assets/shron221-private/backgrounds/blackwoods.webp') and info['w']>0,info
    page.screenshot(path=str(folder/'failed-primary-fallback.png'))
    page.unroute("**/assets/road233/cuckoo_01.webp")
    page.reload(wait_until='domcontentloaded')
    meta=ctx.request.get(url+'/v030/snapshot',headers=headers).json()
    assert meta['revision']==v['revision']
    verify(meta,'390x844',True)
    print('Current frame failed: regional fallback visible; reload restored correct painting and same revision',flush=True)
    continue
   verify(v,'390x844',False)
   if short=='CUCKOO':
    cdp=ctx.new_cdp_session(page);f=folder/'frames';f.mkdir(exist_ok=True)
    def frame(q):
     (f/f'{len(frames):06}.jpg').write_bytes(base64.b64decode(q['data']));frames.append(q['metadata'].get('timestamp',0))
     try:cdp.send('Page.screencastFrameAck',{'sessionId':q['sessionId']})
     except Exception:pass
    cdp.on('Page.screencastFrame',frame);cdp.send('Page.startScreencast',{'format':'jpeg','quality':82,'maxWidth':390,'maxHeight':844,'everyNthFrame':3})
    page.wait_for_timeout(1600 if video else 500)
   for idx,action in enumerate(path):
    meta=v['edge']['adventure164'];src=meta['art165']['src'];before=len(requests)
    page.locator('.event095[data-road233] .art165-frame img').evaluate("im=>im.__road234r='same-image'")
    button=page.locator('button[data-travel094-action='+json.dumps(action)+']:not([disabled])').first
    button.scroll_into_view_if_needed()
    with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and r.request.post_data_json.get('action')==action) as rr:button.click()
    r=rr.value;assert r.ok,(action,r.status,r.text());v=r.json()
    receipt=(v.get('edge') or v.get('returnSummary'))['decisionResult163'];assert receipt['text'] and receipt['text']!=receipt.get('choice')
    assert all(d['delta']==d['after']-d['before'] for d in receipt['changes']);receipts.append(receipt)
    page.locator('[data-decision-result163='+json.dumps(receipt['id'])+']:visible').first.wait_for()
    nxt=(v.get('edge') or {}).get('adventure164')
    if not nxt:
     page.locator('.event095[data-road233]').wait_for(state='detached')
     transitions.append({"from":meta['stage'],"to":"ending","source":src});break
    assert nxt['stage']!=meta['stage']
    info=verify(v)
    same=nxt['art165']['src']==src
    if same:
     assert info['token']=='same-image', (short,src,info)
     assert src not in requests[before:], (short,requests[before:])
    else:
     assert info['token'] is None
     assert page.locator('.event095 .art165[data-art165-src='+json.dumps(src)+']').count()==0
    transitions.append({"from":meta['stage'],"to":nxt['stage'],"source":src,"next":nxt['art165']['src'],"sameDom":same,"newRequests":requests[before:]})
    widths=sizes.split(',') if short in new and idx==0 and not video else ['390x844']
    for size in widths:
     w,h=map(int,size.split('x'));page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(80)
     verify(v,size,zoom=short in new and idx==0 and not video)
    page.set_viewport_size({'width':390,'height':844})
    if short in {"CUCKOO","ROOF"} and idx==0 and not video:
     state0=ctx.request.get(url+'/v030/snapshot',headers=headers).json()
     page.reload(wait_until='domcontentloaded');verify(state0)
     assert ctx.request.get(url+'/v030/snapshot',headers=headers).json()['revision']==state0['revision']
    if cdp:page.wait_for_timeout(1800 if video else 650)
   if cdp:page.wait_for_timeout(1800 if video else 1400)
   assert not errors and not failures,(errors,failures)
   print(short, "routes",len(transitions),"mobile frames",len(metrics), "receipts",len(receipts),flush=True)
  except BaseException as exc:
   (folder/'error.txt').write_text(str(exc)+'\n'+page.locator('body').inner_text()[:3000]);page.screenshot(path=str(folder/'last.png'));raise
  finally:
   if cdp:
    try:cdp.send('Page.stopScreencast')
    except Exception:pass
   row=dict(story=short,metrics=metrics,requests=requests,receipts=receipts,transitions=transitions,jsErrors=errors,assetErrors=failures,timestamps=frames)
   (folder/'trace.json').write_text(json.dumps(row,ensure_ascii=False,indent=2));results.append(row);(out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));b.close()

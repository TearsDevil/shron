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
cases={'CUCKOO':('1',[]),'HAY':('1',[]),'ROOF':('1',[]),'MILK':('1',[]),'SALT':('5',[('1',1),('2',2)])}
baseline=os.environ.get('ART233B_BASELINE')=='1'
if baseline:cases={k:v for k,v in cases.items() if k=='SALT'}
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
 for short,(node,path) in cases.items():
  folder=out/short;folder.mkdir(exist_ok=True);
  with ThreadPoolExecutor(max_workers=1) as executor:init,v=executor.submit(lambda:asyncio.run(fixture(short))).result()
  b=p.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--single-process','--no-zygote','--disable-site-isolation-trials'])
  ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
  ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(init)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
  page=ctx.new_page();page.set_default_timeout(20000);net=ctx.new_cdp_session(page);net.send('Network.enable');net.send('Network.setBlockedURLs',{'urls':['https://*']});errors=[];failed=[];requests=[];receipts=[];frames=[];cdp=None;metrics=[];resources=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('response',lambda r:failed.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
  page.on('request',lambda r:requests.append(urlsplit(r.url).path) if '/road233/' in r.url else None)
  expected=f'/assets/road233/{short.lower()}_{int(node):02}.webp'
  def current():
   return ctx.request.get(url+'/v030/snapshot',headers=headers).json()
  def act(stage,num):
   action=f'side164:ADV_232_{short}:{stage}:{short}_{stage}_{num}'
   button=page.locator('button[data-travel094-action='+json.dumps(action)+']:not([disabled])').first
   button.scroll_into_view_if_needed()
   with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and r.request.post_data_json.get('action')==action) as rr:button.click()
   r=rr.value;assert r.ok,(action,r.status,r.text());state=r.json();receipt=state['edge']['decisionResult163'];assert receipt['text'] and receipt['text']!=receipt['choice']
   assert all(d['delta']==d['after']-d['before'] for d in receipt['changes']);receipts.append(receipt)
   page.locator('[data-decision-result163='+json.dumps(receipt['id'])+']:visible').first.wait_for()
   return state
  try:
   login=ctx.request.post(url+'/auth/telegram',data={'init_data':init,'campaign_protocol':228});assert login.ok,login.text()
   headers={'Authorization':'Bearer '+login.json()['access_token']}
   page.goto(url,wait_until='domcontentloaded')
   page.locator('[data-adventure164-stage="1"]').wait_for()
   if short=='MILK' and not baseline:
    cdp=ctx.new_cdp_session(page);f=folder/'frames';f.mkdir(exist_ok=True)
    def frame(q):
     (f/f'{len(frames):06}.jpg').write_bytes(base64.b64decode(q['data']));frames.append(q['metadata'].get('timestamp',0))
     try:cdp.send('Page.screencastFrameAck',{'sessionId':q['sessionId']})
     except Exception:pass
    cdp.on('Page.screencastFrame',frame);cdp.send('Page.startScreencast',{'format':'jpeg','quality':82,'maxWidth':390,'maxHeight':844,'everyNthFrame':3})
   for stage,num in path:
    assert expected not in requests
    assert v['edge']['adventure164']['stage']==stage
    v=act(stage,num);page.wait_for_timeout(350 if not cdp else 800)
   assert v['edge']['adventure164']['stage']==node
   if baseline:
    assert not v['edge']['adventure164'].get('art165',{}).get('src','').endswith(expected)
    page.wait_for_timeout(300);page.screenshot(path=str(folder/'390x844-before.png'))
   else:
    assert v['edge']['adventure164']['art165']['src']==expected
    page.locator('.art165[data-art165-src='+json.dumps(expected)+'][data-art165-ready]').wait_for()
    if short in ('ROOF','MILK'):
     liquid=page.locator('.road234-liquid');liquid.wait_for(state='attached')
     assert liquid.evaluate("e=>getComputedStyle(e).animationIterationCount")=='1'
     page.wait_for_timeout(350);page.screenshot(path=str(folder/'liquid-motion.png'))
     page.wait_for_timeout(1100);assert float(liquid.evaluate("e=>getComputedStyle(e).opacity"))==0
     page.emulate_media(reduced_motion='reduce');assert liquid.evaluate("e=>getComputedStyle(e).display")=='none';page.emulate_media(reduced_motion='no-preference')
    for size in sizes.split(','):
     w,h=map(int,size.split('x'));page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(250)
     info=page.locator('.art165[data-road233] .art165-frame img').evaluate("""im=>{let r=im.getBoundingClientRect();return {width:r.width,height:r.height,naturalWidth:im.naturalWidth,naturalHeight:im.naturalHeight,fit:getComputedStyle(im).objectFit,scroll:document.documentElement.scrollWidth,inner:innerWidth}}""")
     assert info['fit']=='contain' and info['width']>100 and info['height']>90 and info['naturalWidth']>0 and info['scroll']<=info['inner'],info
     page.screenshot(path=str(folder/(size+'.png')))
     page.get_by_role('button',name='Увеличить иллюстрацию').first.click();page.locator('dialog.art165-reader[open]').wait_for()
     page.wait_for_function("document.querySelector('dialog.art165-reader img')?.naturalWidth>0")
     expanded=page.locator('dialog.art165-reader img').evaluate("im=>({natural:im.naturalWidth,fit:getComputedStyle(im).objectFit})")
     assert expanded['natural']>0 and expanded['fit']=='contain',expanded
     if size=='390x844':page.screenshot(path=str(folder/'390-expanded.png'))
     page.get_by_role('button',name='Закрыть иллюстрацию').click();page.locator('dialog.art165-reader').wait_for(state='detached')
     metrics.append({'size':size,**info})
    if cdp:page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(900)
    resources=page.evaluate("performance.getEntriesByType('resource').filter(r=>r.name.includes('/road233/')).map(r=>({path:new URL(r.name).pathname,transfer:r.transferSize,encoded:r.encodedBodySize,duration:r.duration}))")
    seen_before=current();page.reload(wait_until='domcontentloaded');page.locator('.art165[data-art165-src='+json.dumps(expected)+'][data-art165-ready]').wait_for()
    assert current()['revision']==seen_before['revision']
    # A real next choice must leave the exact image; no stale painting.
    choice=v['edge']['event']['choices'][0];action=choice['id']
    with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and r.request.post_data_json.get('action')==action) as rr:
     page.locator('button[data-travel094-action='+json.dumps(action)+']:not([disabled])').first.click()
    assert rr.value.ok;v2=rr.value.json();receipt=(v2.get('edge') or v2.get('returnSummary'))['decisionResult163']
    assert receipt['text'] and receipt['text']!=receipt['choice'];receipts.append(receipt)
    page.locator('.art165[data-art165-src='+json.dumps(expected)+']').wait_for(state='detached')
    page.screenshot(path=str(folder/'after-choice.png'));page.wait_for_timeout(1700 if cdp else 100)
   assert not errors and not failed,(errors,failed)
   print(short,node,'sizes',len(metrics),'receipts',len(receipts),'requests',requests,flush=True)
  except BaseException as exc:
   (folder/'error.txt').write_text(str(exc)+'\n'+page.locator('body').inner_text()[:3000]);page.screenshot(path=str(folder/'last.png'));raise
  finally:
   if cdp:
    try:cdp.send('Page.stopScreencast')
    except Exception:pass
   row=dict(story=short,node=node,baseline=baseline,metrics=metrics,requests=requests,receipts=receipts,jsErrors=errors,assetErrors=failed,timestamps=frames,resources=resources)
   (folder/'trace.json').write_text(json.dumps(row,ensure_ascii=False,indent=2));results.append(row);(out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));b.close()

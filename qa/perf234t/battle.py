"""One signed native hunt proving shared sceneTextures teardown, not a full gear rerun."""
import ast,hashlib,hmac,json,os,subprocess,sys,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from playwright.sync_api import sync_playwright

url,out,chrome=sys.argv[1:4];out=Path(out);out.mkdir(parents=True,exist_ok=True)
assert urlsplit(url).hostname=='127.0.0.1' and '127.0.0.1' in os.environ['DATABASE_URL'] and os.environ['BOT_TOKEN']=='123456:LOCAL_TEST_BOT'
root=Path(__file__).resolve().parents[2]
tree=ast.parse((root/'qa/release228/perf228.py').read_text())
probe=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PROBE' for t in n.targets))
tg=1825000000+int(time.time()*1000)%900000
q={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'Ива'},separators=(',',':'))}
secret=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest()
q['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest();init=urlencode(q)
result={'posts':[],'jsErrors':[],'assetErrors':[],'physicalIPhone':False}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--single-process','--no-zygote','--disable-site-isolation-trials'])
 ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
 ctx.add_init_script('''(()=>{const listeners=new Map(),bridge={initData:'''+json.dumps(init)+''',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(k,fn){if(!listeners.has(k))listeners.set(k,new Set());listeners.get(k).add(fn)},offEvent(k,fn){listeners.get(k)?.delete(fn)}};Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:bridge}),set(){}});window.__activeBattle234t=a=>{bridge.isActive=a;for(const f of listeners.get(a?"activated":"deactivated")??[])f()}})()''')
 ctx.add_init_script(probe)
 ctx.add_init_script('''(()=>{const Img=window.Image,refs=[],removed=[];window.Image=function(...a){const el=new Img(...a);refs.push(new WeakRef(el));const remove=el.removeAttribute.bind(el);el.removeAttribute=function(name){if(name==="src"&&el.currentSrc)removed.push(new URL(el.currentSrc).pathname);return remove(name)};return el};window.Image.prototype=Img.prototype;window.__battleImages234t=()=>({alive:refs.map(r=>r.deref()).filter(i=>i&&i.naturalWidth&&i.currentSrc).map(i=>new URL(i.currentSrc).pathname),removed:[...removed]})})()''')
 login=ctx.request.post(url+'/auth/telegram',data={'init_data':init,'campaign_protocol':228});assert login.ok,login.text()
 actor={'tg':tg,'id':login.json()['snapshot']['me']['id'],'preset':'preset_m_wanderer_0'}
 subprocess.run([sys.executable,str(root/'qa/hero185_world_seed.py'),'room',json.dumps([actor])],check=True,capture_output=True)
 page=ctx.new_page();page.set_default_timeout(22000);cdp=ctx.new_cdp_session(page);cdp.send('Network.enable');cdp.send('Network.setBlockedURLs',{'urls':['https://*']})
 page.on('pageerror',lambda e:result['jsErrors'].append(str(e)))
 page.on('response',lambda r:result['assetErrors'].append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
 def ready_home():
  page.locator('.home .map:visible').first.wait_for()
  page.locator('.hearth-scene [data-hero-render="skeletal179d"]:visible').first.wait_for()
 def act(action):
  btn=page.locator('[data-hunt-action='+json.dumps(action)+']:visible:not([disabled])');btn.wait_for()
  with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/v087/hunt/command') and r.request.post_data_json.get('action')==action) as e:btn.click()
  r=e.value;assert r.ok,r.text();v=r.json();result['posts'].append({'action':action,'status':v.get('status'),'http':r.status});return v
 try:
  page.goto(url,wait_until='domcontentloaded');ready_home()
  for n in range(5):
   page.locator('.home .map').first.click()
   m=page.locator('.world079:not([hidden])');m.wait_for();m.locator('[data-area="swamp_gate"]').click()
   m.locator('[data-hunt-region="mire"]:visible').click()
   page.locator('[data-hunt-enemy="bog_wraith"]:visible').click()
   s=act('start');assert s['status']=='tracks'
   s=act('cautious')
   if s['status']=='active':break
   assert s['status'] in ('lost','found','retreated');act('dismiss');ready_home()
  assert s['status']=='active',s
  page.locator('.combat-stage-host canvas:visible').wait_for()
  page.locator('.combat-stage[data-render="pixi"]').wait_for()
  page.locator('[data-hero-render="skeletal179d"]:visible').first.wait_for()
  page.wait_for_timeout(500);result['before']=page.evaluate('window.__battleImages234t()')
  scene_images=[path for path in result['before']['alive'] if '/hero179d/' not in path and 'world_map_' not in path]
  assert scene_images, result['before']
  page.screenshot(path=str(out/'native-battle.png'))
  # A server-acknowledged guard action leaves the same active encounter; no
  # authored data or random result is forced.
  s=act('guard');assert s['status']=='active',s
  page.wait_for_timeout(300)
  page.evaluate('window.__activeBattle234t(false)');page.wait_for_function("document.documentElement.hasAttribute('data-shron-background')")
  page.wait_for_timeout(500);p1=page.evaluate('window.__perf215()');page.wait_for_timeout(450);p2=page.evaluate('window.__perf215()')
  result['hidden']={'drawStopped':p1['draws']==p2['draws'],'raf':p2['rafPending'],'audioLive':p2['audioLive']}
  assert result['hidden']=={'drawStopped':True,'raf':0,'audioLive':0},result['hidden']
  page.evaluate('window.__activeBattle234t(true)')
  page.locator('[data-hunt-action="retreat"]:visible:not([disabled])').wait_for()
  s=act('retreat');assert s['status']=='retreated'
  act('dismiss');ready_home();page.wait_for_timeout(500);cdp.send('HeapProfiler.collectGarbage')
  result['after']=page.evaluate('window.__battleImages234t()')
  released=set(result['after']['removed'])-set(result['before']['removed'])
  result['sceneSourceReleases']=sorted(released.intersection(scene_images))
  assert result['sceneSourceReleases'],result
  assert not page.locator('.combat-stage-host canvas:visible').count()
  assert not result['jsErrors'] and not result['assetErrors'],result
  page.screenshot(path=str(out/'returned-home.png'))
  print('Native hunt guard/minimize/retreat/return; released',result['sceneSourceReleases'],flush=True)
 except BaseException as exc:
  result['failure']=str(exc);page.screenshot(path=str(out/'failure.png'));raise
 finally:
  (out/'battle.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));b.close()

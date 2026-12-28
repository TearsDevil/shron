"""Real signed client acceptance following native onboarding (no admin seed).
Captured frames are from the actual local game/browser. No external resources.
"""
import argparse,base64,hashlib,hmac,json,os,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser()
p.add_argument('url');p.add_argument('out',type=Path);p.add_argument('chrome');p.add_argument('--sizes',default='320x568,390x844,402x874,430x932')
p.add_argument('--stress-art',action='store_true');p.add_argument('--long',action='store_true');p.add_argument('--baseline',action='store_true');p.add_argument('--compact-start',action='store_true');p.add_argument('--only-birch',action='store_true')
a=p.parse_args()
assert urlsplit(a.url).hostname=='127.0.0.1' and os.environ['BOT_TOKEN']=='123456:LOCAL_TEST_BOT' and '127.0.0.1' in os.environ['DATABASE_URL']
def sign(tg):
 q={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'Ива'},ensure_ascii=False,separators=(',',':'))}
 secret=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest()
 q['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest()
 return urlencode(q)
with sync_playwright() as pw:
 for idx,size in enumerate(a.sizes.split(',')):
  w,h=map(int,size.split('x'));out=a.out/size;out.mkdir(parents=True,exist_ok=True)
  signed=sign(int(time.time()*1000)+idx);b=pw.chromium.launch(executable_path=a.chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--single-process','--no-zygote','--disable-site-isolation-trials'])
  ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1)
  ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(a.url+'/') else r.abort())
  ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(signed)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
  page=ctx.new_page();page.set_default_timeout(24000)
  events=[];prelude=[];native=[];receipts=[];errors=[];assets=[];frames=[];cdp=None;art_requests=[];art_metrics=[];stress=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  def response(r):
   if r.status>=400 and '/assets/' in r.url:assets.append([r.status,urlsplit(r.url).path])
   if r.request.method=='POST' and urlsplit(r.url).path=='/v030/command':
    events.append({'status':r.status,'action':r.request.post_data_json.get('action')})
  page.on('response',response)
  page.on("request",lambda r:art_requests.append(urlsplit(r.url).path) if "/road233/" in r.url else None)
  def screenshot(name):
   page.wait_for_timeout(260);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   page.screenshot(path=str(out/(name+'.png')))
  def start_video():
   global cdp
   if w!=390:return
   cdp=ctx.new_cdp_session(page);d=out/'frames';d.mkdir(exist_ok=True)
   def frame(f):
    (d/f'{len(frames):06}.jpg').write_bytes(base64.b64decode(f['data']));frames.append(f['metadata'].get('timestamp',0))
    try:cdp.send('Page.screencastFrameAck',{'sessionId':f['sessionId']})
    except Exception:pass
   cdp.on('Page.screencastFrame',frame);cdp.send('Page.startScreencast',{'format':'jpeg','quality':82,'maxWidth':w,'maxHeight':h,'everyNthFrame':3})
  try:
   login=ctx.request.post(a.url+'/auth/telegram',data={'init_data':signed,'campaign_protocol':228});assert login.ok,login.text()
   headers={'Authorization':'Bearer '+login.json()['access_token']}
   def snapshot():
    r=ctx.request.get(a.url+'/v030/snapshot',headers=headers);assert r.ok,r.text();return r.json()
   def cmd(v,action,**kw):
    r=ctx.request.post(a.url+'/v030/command',headers=headers,data={'revision':v['revision'],'action':action,**kw})
    assert r.ok,(action,r.status,r.text()[:500]);native.append(action);return r.json()
   def ui(id,label,v):
    # Select the authoritative command itself when the active client supplies it.
    btn=page.locator('button[data-travel094-action='+json.dumps(id)+']:not([disabled])')
    if not btn.count():btn=page.get_by_role('button',name=label,exact=False).filter(visible=True)
    btn=btn.first;btn.scroll_into_view_if_needed()
    with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and r.request.post_data_json.get('action')==id,timeout=24000) as ev:btn.click()
    r=ev.value;assert r.ok,(id,r.status,r.text()[:700]);new=r.json();assert new['revision']==v['revision']+1
    page.locator('main[aria-busy=true]').wait_for(state='detached');page.wait_for_timeout(180);return new
   v=snapshot()
   for act,kw in [('intro224_seen',{}),('preset_f_herbalist_0',{'name':'Ива','origin':'herbalist'}),*[(x,{}) for x in ('approach_stove142','where_am_i','go_stove','confirm_stove','stove_inspected','tinder_collected','firewood_collected','stove_lit','search_key','depart','boundary_stone','clear_moss_around_base','fallen_birch','pry_bark_with_tool_or_hand','home','cellar_key_found','hatch_unlocked','descended_to_cellar_1','workbench_inspected','first_weapon_crafted','first_weapon_equipped','ready_night','upstairs','door_exited','depart','fallen_birch','pry_bark_with_tool_or_hand','home','first_expedition_resolved','door_entered','loot_deposited_to_chest','brace_door_and_watch','keep_steady_breath','plan_morning_scouting','first_night_survived')]]:
    v=cmd(v,act,**kw)
   prelude=native.copy();assert v['done'],v.get('stage')
   offer=None
   if a.long:
    # Genuine forest travel. Complete any earlier mandatory local encounters
    # first using only ordinary signed commands; no hidden state or loot grants.
    for trip in range(7):
     v=cmd(v,'depart:road:0:0')
     for step in range(70):
      e=v.get('edge') or {}
      o=e.get('adventureOffer164')
      if o and o['id'].startswith('side164:open:ADV_232_'):
       offer=o;break
      if o:
       v=cmd(v,o['id']);continue
      if e.get('enemy',0)>0:
       v=cmd(v,'strike' if step%6<5 and e.get('hp',0)>15 and e.get('energy',0)>5 else 'retreat');continue
      if e.get('event'):
       available=[c for c in e['event']['choices'] if not c.get('unavailable') and c.get('stamina_cost',0)<=e.get('energy',0) and all(e.get('stock',{}).get(code,0)>=qty for code,qty in c.get('supplies',{}).items())]
       if not available:v=cmd(v,'retreat');continue
       choice=min(available,key=lambda c:c.get('stamina_cost',0));v=cmd(v,choice['id']);continue
      if not e or not e.get('paths') or e.get('complete'):break
      v=cmd(v,e['paths'][0]['id'])
     if offer:break
     if v.get('edge'):v=cmd(v,'home')
   else:
    # Natural short visits. No admin RNG, state or rewards.
    for trip in range(5):
     v=cmd(v,'depart:overgrown_edge')
     for spot in range(5):
      e=v.get('edge') or {}
      if e.get('adventureOffer164'):
       offer=e['adventureOffer164'];break
      if e.get('event'):
       options=[c for c in e['event']['choices'] if not c.get('unavailable') and all(e.get('stock',{}).get(code,0)>=qty for code,qty in c.get('supplies',{}).items())]
       if not options:v=cmd(v,'retreat');continue
       choice=min(options,key=lambda c:c.get('stamina_cost',0));v=cmd(v,choice['id']);continue
      if e.get('exhausted') or not e:break
      v=cmd(v,'explore')
     if offer:break
     if v.get('edge'):v=cmd(v,'home')
   assert offer,(v.get('edge'),native)
   page.goto(a.url,wait_until='domcontentloaded')
   page.locator('button[data-travel094-action='+json.dumps(offer['id'])+']').wait_for(timeout=24000)
   start_video();screenshot('01-natural-offer')
   v=ui(offer['id'],offer['name'],v);assert v['edge'].get('adventure164')
   if v["edge"]["adventure164"].get("art165",{}).get("src","").startswith("/assets/road233/"):
    current=v["edge"]["adventure164"]["art165"]["src"]
    page.locator('.art165[data-road233][data-art165-ready]').wait_for()
    assert set(art_requests)=={current},art_requests
    screenshot('02-first-scene')
    page.get_by_role("button",name="Увеличить иллюстрацию").first.click()
    page.locator('dialog.art165-reader[open]').wait_for()
    screenshot('02b-expanded')
    page.get_by_role("button",name="Закрыть иллюстрацию").click()
    art_metrics=page.evaluate("performance.getEntriesByType('resource').filter(r=>r.name.includes('/road233/')).map(r=>({path:new URL(r.name).pathname,ms:r.duration,bytes:r.transferSize,encoded:r.encodedBodySize}))")
    if a.stress_art:
     def measure():
      return page.evaluate("({nodes:document.querySelectorAll('*').length,dialogs:document.querySelectorAll('dialog.art165-reader').length,images:document.querySelectorAll('.art165 img').length,heap:performance.memory?.usedJSHeapSize??null})")
     stress.append(measure())
     for cycle in range(5):
      page.get_by_role("button",name="Увеличить иллюстрацию").first.click()
      page.locator('dialog.art165-reader[open]').wait_for()
      page.get_by_role("button",name="Закрыть иллюстрацию").click()
      page.locator('dialog.art165-reader').wait_for(state='detached')
      stress.append(measure())
     # Explicit network failure in an otherwise restored current scene.
     page.route("**"+current,lambda route:route.abort())
     page.reload(wait_until="domcontentloaded")
     page.locator(".art165[data-art165-fallback][data-art165-ready]").wait_for()
     assert not page.locator(".art165 img").first.get_attribute("src").endswith(current)
     screenshot("02c-network-fallback")
     page.unroute("**"+current)
     page.reload(wait_until="domcontentloaded")
     page.locator(".art165[data-road233][data-art165-ready]").wait_for()
     assert page.locator(".art165 img").first.get_attribute("src").endswith(current)
     assert snapshot()["revision"]==v["revision"]
     assert set(art_requests)=={current},art_requests
     screenshot("02d-restored-art")

   else:screenshot('02-first-scene')
   page.wait_for_timeout(1200 if a.long else 650)
   first=None
   for i in range(30):
    e=v.get('edge') or {}
    if not e.get('adventure164'):break
    ch=next((c for c in e['event']['choices'] if not c.get('unavailable') and c.get('stamina_cost',0)<=e['energy']),None)
    assert ch,e
    v=ui(ch['id'],ch['label'],v)
    receipt=(v.get('edge') or v.get('returnSummary'))['decisionResult163']
    assert receipt['text'] and receipt['text']!=ch['label']
    assert all(d['delta']==d['after']-d['before'] for d in receipt['changes'])
    assert 'END_232' not in json.dumps((v.get('edge') or {}).get('event',{}))
    receipts.append(receipt)
    ui_receipt=page.locator('[data-decision-result163='+json.dumps(receipt['id'])+']:visible').first
    ui_receipt.wait_for();assert ui_receipt.locator('.decision163-text').inner_text().strip()
    if (v.get('edge') or {}).get('adventure164'):
     assert page.evaluate("document.querySelector('.travel217-receipt').compareDocumentPosition(document.querySelector('.travel207-story')) & Node.DOCUMENT_POSITION_FOLLOWING")
    if i==0:
     screenshot('03-actual-result')
     with page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/v030/snapshot' and r.ok,timeout=24000) as ev:page.reload(wait_until='domcontentloaded')
     restored=ev.value.json();assert restored['revision']==v['revision'] and (restored.get('edge') or restored['returnSummary'])['decisionResult163']==receipt and (restored.get('edge') or {}).get('adventure164')==(v.get('edge') or {}).get('adventure164')
     v=restored;screenshot('04-reloaded')
    if w==390:page.wait_for_timeout(1150 if a.long else 800)
    if not v.get('edge'):break
   assert receipts and not (v.get('edge') or {}).get('adventure164'),('not finished',len(receipts))
   screenshot('05-ending')
   if a.stress_art:
    # Authoritative journal entry for the already completed short story.
    page.get_by_role('button',name='Найденные записи').first.click()
    page.locator('dialog.chronicle-book[open]').wait_for()
    entry=page.locator('[data-adventure164-record="ADV_232_EGG"]').first
    entry.wait_for()
    assert not page.locator('.chron233-motifs img').count()
    entry.locator('summary').first.click()
    page.locator('.chron233-motifs img').wait_for()
    page.wait_for_function("document.querySelector('.chron233-motifs img')?.naturalWidth>0")
    assert page.locator('.chron233-motifs img').get_attribute('src').endswith('motif_egg.webp')
    entry.scroll_into_view_if_needed();screenshot('06-known-chronicle')
    entry.locator('summary').first.click()
    page.locator('.chron233-motifs img').wait_for(state='detached')
    assert set(x for x in art_requests if 'motif_' in x)=={'/assets/road233/motif_egg.webp'}
   assert not errors and not assets,(errors,assets)
  except BaseException as exc:
   (out/'error.txt').write_text(str(exc)+'\n'+page.locator('body').inner_text()[:2000])
   if not page.is_closed():page.screenshot(path=str(out/'last.png'))
   raise
  finally:
   if cdp:
    try:cdp.send('Page.stopScreencast')
    except Exception:pass
   (out/'trace.json').write_text(json.dumps(dict(physicalIPhone=False,prelude=prelude,native=native,ui=events,receipts=receipts,jsErrors=errors,assetErrors=assets,timestamps=frames,artRequests=art_requests,artMetrics=art_metrics,stress=stress),ensure_ascii=False,indent=2))
   print(size,'native',len(native),'actual UI',len(events),'receipts',len(receipts),'errors',errors,'assets',assets,flush=True)
   b.close()

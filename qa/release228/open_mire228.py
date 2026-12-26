"""225 real mobile UI from fresh auth to the second territory. No database or administrative progress mutation. Loopback only."""
import os,time,hmac,hashlib,json,sys
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from playwright.sync_api import sync_playwright
url=sys.argv[1];out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
assert urlsplit(url).hostname=='127.0.0.1' and os.environ['BOT_TOKEN']=='123456:LOCAL_TEST_BOT'
chrome=Path(os.environ['CHROME217']).resolve()
tg=int(sys.argv[3]); width,height=map(int,sys.argv[4:6])
q={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'Ива'},ensure_ascii=False,separators=(',',':'))}
secret=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest();q['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest();signed=urlencode(q)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(chrome),args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--disable-gpu-sandbox','--single-process','--no-zygote','--in-process-gpu','--disable-site-isolation-trials','--disable-features=AudioServiceOutOfProcess,IsolateOrigins,site-per-process','--enable-features=NetworkServiceInProcess2,SharedArrayBuffer'])
 c=b.new_context(viewport={'width':width,'height':height},is_mobile=True,has_touch=True,device_scale_factor=1)
 c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else r.fulfill(status=200,body=''))
 c.add_init_script('window.__qaEvents224={};window.Telegram={WebApp:{initData:'+json.dumps(signed)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(n,f){(window.__qaEvents224[n]??=new Set()).add(f)},offEvent(n,f){window.__qaEvents224[n]?.delete(f)}}};window.__qaEvent224=(n)=>{window.Telegram.WebApp.isActive=n!=="deactivated";(window.__qaEvents224[n]||[]).forEach(f=>f())};')
 page=c.new_page();page.set_default_timeout(12000);errors=[];assets=[];commands=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('response', lambda r: assets.append([r.status,urlsplit(r.url).path]) if r.status>=400 and '/assets/' in r.url else None)
 page.on('response', lambda r: commands.append({'path':urlsplit(r.url).path,'status':r.status,'action':(r.request.post_data_json or {}).get('action')}) if r.request.method=='POST' and r.url.startswith(url+'/') else None)
 checks=[]; frames=out/'frames';frames.mkdir(exist_ok=True);cdp=c.new_cdp_session(page);recordings=[]
 def record(f):
  import base64
  (frames/f'{len(recordings):06}.jpg').write_bytes(base64.b64decode(f['data']));recordings.append(f['metadata'].get('timestamp',0));cdp.send('Page.screencastFrameAck',{'sessionId':f['sessionId']})
 cdp.on('Page.screencastFrame',record)
 cdp.send('Page.startScreencast',{'format':'jpeg','quality':82,'maxWidth':width,'maxHeight':height,'everyNthFrame':3})
 def shot(n):
  page.wait_for_timeout(500);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.screenshot(path=str(out/(n+'.png')));print('shot',n,flush=True)
  if n in ('00-rescue-road','00b-rescue-wake','01-creation','04-hut','19-hearth-complete','21-first-road','25-home-goal','26-map-after-first'):
   try:
    cdp.send('HeapProfiler.collectGarbage');dom=cdp.send('Memory.getDOMCounters');heap=cdp.send('Runtime.getHeapUsage');canvas=page.locator('canvas').evaluate_all('(es)=>es.map(e=>[e.width,e.height])');checks.append({'metrics':n,'jsHeapBytes':heap['usedSize'],'dom':dom,'canvasPixels':sum(w*h for w,h in canvas)})
   except Exception as error:checks.append({'metrics':n,'unavailable':str(error)})
 def button(n):return page.get_by_role('button',name=n,exact=True)
 def fixture(n):return page.locator('button[data-goal-fixture141="'+n+'"]:not([disabled])').first
 def resume(v,stage):
  if os.getenv('QA224_RELOAD','1')=='0':return
  before=len(commands)
  with page.expect_response(lambda r:r.request.method=='GET' and urlsplit(r.url).path=='/v030/snapshot' and r.ok,timeout=30000) as ev:page.reload(wait_until='domcontentloaded')
  data=ev.value.json();assert data['revision']==v['revision'],(stage,data['revision'],v['revision']);assert data['flags']==v['flags'],(stage,data['flags'],v['flags'])
  page.wait_for_timeout(300);checks.append({'resume':stage,'revision':data['revision'],'flags':data['flags'],'gameplayPosts':len([i for i in commands[before:] if i['path']=='/v030/command'])});assert checks[-1]['gameplayPosts']==0
 def click(ctl,act):
  obj=page.locator('[data-explore225]:visible').first
  if act.startswith('c') and obj.count() and obj.is_enabled():
   old=len(commands);name=obj.get_attribute('data-explore225');obj.click();page.locator('.exploration225-choices').wait_for();assert len(commands)==old;checks.append({'nativeObject':name,'action':act,'openingPosts':0});shot('object-'+name+'-'+str(len(checks)))
  with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and (r.request.post_data_json or {}).get('action')==act,timeout=20000) as ev:ctl.click()
  r=ev.value;assert r.ok,(act,r.status,r.text());page.locator('main[aria-busy=true]').wait_for(state='detached');page.wait_for_timeout(300)
  if act in ('stove_inspected','stove_lit'):
   modal=page.locator('[data-hearth-beat225]');modal.wait_for(timeout=5000);shot('hearth-'+act);modal.get_by_role('button',name='Продолжить').click()
  return r.json()
 try:
  page.goto(url,wait_until='domcontentloaded');page.locator('[data-rescue224]').wait_for();shot('00-rescue-road')
  # The separate cinematic evidence plays all eight slides. For this journey
  # use the real, sanctioned skip control (persisted by native command).
  v=click(page.locator('[data-rescue224-skip]'),'intro224_seen');resume(v,'intro-skip')
  button('Женщина').wait_for();shot('01-creation');button('Мужчина' if os.getenv('QA224_GENDER')=='male' else 'Женщина').click();shot('02-hero');button('Продолжить').click();shot('03-origin')
  if button('Продолжить').is_visible():button('Продолжить').click()
  with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and r.ok, timeout=30000) as ev:button('Очнуться у очага').click()
  created=ev.value.json();resume(created,'created');fixture('stove').wait_for();shot('04-hut')
  v=click(fixture('stove'),'approach_stove142');resume(v,'meet-borislav');shot('05-intro')
  click(button('«Где я?»'),'where_am_i');click(page.get_by_text('Хорошо. Подойду',exact=False).first,'go_stove')
  v=click(button('Приняться за растопку печи'),'confirm_stove');resume(v,'stove');click(fixture('stove'),'stove_inspected')
  v=click(fixture('chest'),'tinder_collected');resume(v,'tinder');button('Рюкзак').click();shot('06-bag');button('К делу').click()
  v=click(fixture('south_east'),'firewood_collected');resume(v,'fuel');v=click(fixture('stove'),'stove_lit');page.locator('[data-goal-dialogue141]').wait_for();assert 'жизн' in v['dialogue']['text'];assert 'Искры жизни' in page.locator('.sparks220-count').inner_text();shot('07-key-goal'); before=len(commands);page.locator('.sparks153-hud').click();page.get_by_role('dialog',name='Пять искр').wait_for();shot('07a-details');page.get_by_role('dialog',name='Пять искр').get_by_role('button',name='Закрыть').click();assert len(commands)==before;page.reload(wait_until='domcontentloaded');page.locator('[data-goal-dialogue141]').wait_for();assert 'жизн' in page.locator('[data-goal-dialogue141]').inner_text()
  click(page.locator('[data-goal-dialogue141] button').last,'search_key');page.wait_for_timeout(800);shot('07b-key-depart')
  fixture('door').click();card=page.locator('[data-area-sheet="overgrown_edge"]');card.wait_for();shot('08-map');click(card.locator('[data-map-action="depart-first142"]'),'depart')
  shot('09-edge');assert page.locator('[data-campaign171-panel] progress').count()==0
  click(page.get_by_role('button',name='Межевой камень',exact=False).first,'boundary_stone');shot('10-stone')
  v=click(page.get_by_role('button',name='Расчистить мох',exact=False),'clear_moss_around_base');assert v['edge']['key'];resume(v,'key-found');shot('11-key-found')
  click(page.get_by_role('button',name='Упавшая берёза',exact=False).first,'fallen_birch');v=click(page.get_by_role('button',name='Осторожно разворошить кору',exact=False),'pry_bark_with_tool_or_hand');shot('11a-materials')
  v=click(page.locator('button[data-journey-action=home]').first,'home');resume(v,'materials-return');click(fixture('hatch_stand'),'cellar_key_found');click(fixture('hatch_stand'),'hatch_unlocked');v=click(fixture('hatch_stand'),'descended_to_cellar_1');resume(v,'cellar');shot('12-cellar')
  click(fixture('workbench'),'workbench_inspected');shot('13-craft-inspection')
  before=len(commands);fixture('workbench').click();page.get_by_role('dialog',name='Первый верстак').wait_for();shot('14-lesson')
  page.locator('[data-lesson220-select]').click();shot('15-recipe');assert len(commands)==before
  v=click(page.locator('[data-lesson220-craft]'),'first_weapon_crafted');assert 'first_weapon_crafted' in v['flags'];shot('16-crafted')
  page.reload(wait_until='domcontentloaded');page.locator('button[data-goal-fixture141=workbench]').wait_for();assert page.locator('[data-first-bench-lesson220]').count()==0
  button('Снаряжение').click();v=click(page.get_by_role('region',name='Сборы в избе').get_by_role('button',name='Взять дубину в руку'),'first_weapon_equipped');assert 'first_weapon_equipped' in v['flags'];shot('17-equipped')
  # Finish the actual prologue: no DB seeding or HTTP shortcut, all UI.
  page.locator('[data-prologue-choice="ready_night"]').wait_for();v=click(page.locator('[data-prologue-choice="ready_night"]'),'ready_night')
  click(fixture('stairs'),'upstairs');v=click(fixture('door'),'door_exited');resume(v,'outing-ready');
  fixture('door').click();card=page.locator('[data-area-sheet="overgrown_edge"]');card.wait_for();v=click(card.locator('[data-map-action="depart-first142"]'),'depart')
  click(page.get_by_role('button',name='Упавшая берёза',exact=False).first,'fallen_birch');v=click(page.get_by_role('button',name='Осторожно разворошить кору',exact=False),'pry_bark_with_tool_or_hand');shot('17a-first-outing');v=click(page.locator('button[data-journey-action=home]').first,'home');resume(v,'outing-return')
  click(fixture('door'),'first_expedition_resolved');click(fixture('door'),'door_entered');v=click(fixture('chest'),'loot_deposited_to_chest');resume(v,'night-ready')
  for label,action in [('Подпереть засов и встать в дозор с дубиной','brace_door_and_watch'),('Сохранить спокойствие и следить за пламенем','keep_steady_breath'),('Собраться с силами и наметить утренний выход','plan_morning_scouting')]:
   shot('18-night-'+action);click(button(label),action)
  v=click(fixture('stove'),'first_night_survived');assert v['done'];assert v['campaign171']['goal']['id']=='forest';resume(v,'training-completed');shot('19-hearth-complete')
  page.reload(wait_until='domcontentloaded');page.locator('footer.home .map').wait_for()
  assert page.locator('[data-voice-scene="meet_borislav"]').count()==0
  before_replay=len([i for i in commands if i['path']=='/v030/command']);page.locator('footer.home .book').click();chron=page.get_by_role('dialog',name='Летопись');chron.get_by_role('button',name='Записи',exact=True).click();chron.locator('[data-rescue224-replay]').click();replay=page.get_by_role('dialog',name='Повтор пролога');replay.wait_for();shot('19a-prologue-replay');replay.get_by_role('button',name='Закрыть пролог').click();chron.get_by_role('button',name='Закрыть',exact=True).click();assert len([i for i in commands if i['path']=='/v030/command'])==before_replay
  checks.append({'replay':'known scenes read-only; no POST'})
  # Real legal choices throughout the existing adventure system. Only QA
  # chooses explicit known authored routes; no seeded resources, actions or
  # state; server still decides random ordinary journey outcomes.
  paths={"ADV_164_05_LAST_FIRE":[("S01","C01_A"),("S02","C02_A"),("S04","C04_A"),("S06","C06_A"),("S08","C08_B")],
         "ADV_164_11_AXE":[("S01","C01_A"),("S02","C02_A"),("S04","C04_B"),("S05","C05_A"),("S06","C06_A")]}
  endings=set();route_count=0;map_elem=page.locator('.world079:not([hidden])')
  for outing in range(1,9):
   page.locator('footer.home .map').click();map_elem.wait_for();shot(f'20-map-outing-{outing}');
   visible=page.locator('[data-world-location]').evaluate_all('(es)=>es.map(e=>e.dataset.worldLocation)')
   checks.append({'mapBeforeOuting':outing,'visible':visible})
   if 'REG_045_ROTTEN_MIRE' in visible:break
   assert set(visible)=={'shelter','REG_045_BLACKWOODS'},visible
   page.locator('[data-world-location="REG_045_BLACKWOODS"]').click()
   v=click(page.locator('[data-map-action="depart-road"]:not([disabled])').first,'depart:road:0:0');shot(f'21-outing-{outing}')
   for i in range(55):
    e=v.get('edge')
    if not e:break
    if e.get('adventure164') and e.get('event'):
     sid=e['adventure164']['storyId'];stage=e['adventure164']['stage'];acts=dict(paths.get(sid,[]));wanted=acts.get(stage)
     action=f'side164:{sid}:{stage}:{wanted}' if wanted else None
     ctl=page.locator(f'[data-travel094-action="{action}"]:not([disabled])').first if action else None
     if not ctl or not ctl.count():
      ctl=page.locator('.travel094-actions [data-travel094-action]:not([disabled])').filter(has_not_text='Отложить').first;action=ctl.get_attribute('data-travel094-action')
     assert action.startswith('side164:'),(sid,stage,action);shot(f'22-story-{outing}-{i}');v=click(ctl,action)
     if not v.get('edge',{}).get('adventure164') or not v.get('edge',{}).get('event'):endings.add(sid);shot(f'23-ending-{outing}-{i}')
     continue
    if e.get('adventureOffer164') and e['adventureOffer164']['id'].split(':')[-1] in paths and e['adventureOffer164']['id'].split(':')[-1] not in endings:
     action=e['adventureOffer164']['id'];ctl=page.locator(f'[data-travel094-action="{action}"]:not([disabled])').first
     if ctl.count():shot(f'22-offer-{outing}-{i}');v=click(ctl,action);continue
    if e.get('complete'):break
    if e.get('enemy',0)>0:
     action='strike' if e['energy']>=2 and e['hp']>24 else 'retreat';ctl=page.locator(f'[data-travel094-action="{action}"]:not([disabled])').first
    elif e.get('event'):
     # Prefer a permitted zero-supply actual option; do not make a fake roll.
     options=[x for x in e['event']['choices'] if not x.get('supplies') and not x.get('unavailable') and x.get('stamina_cost',0)<=e['energy']]
     if not options:action='retreat'
     else:action=options[0]['id']
     ctl=page.locator(f'[data-travel094-action="{action}"]:not([disabled])').first
    else:
     ctl=page.locator('[data-journey-action=path]:not([disabled])').first
     if not ctl.count():break
     action=ctl.get_attribute('data-travel094-action')
    v=click(ctl,action)
   if v.get('edge'):
    shot(f'24-return-{outing}');v=click(page.locator('[data-travel094-action=home]:not([disabled])').first,'home')
    if v.get('returnSummary',{}).get('credited'):route_count+=1
   modal=page.get_by_role('dialog',name='Возвращение в схрон');
   if modal.is_visible():modal.get_by_role('button',name='Закрыть',exact=True).click()
   page.locator('footer.home .map').wait_for();shot(f'25-home-{outing}')
   checks.append({'return':outing,'credited':route_count,'playedStoryIDs':sorted(endings),'goal':v.get('campaign171',{}).get('goal',{}),'roads':v.get('roads',{}).get('completed')})
   # Lawful resting via normal bed controls only if needed. No DB mutation;
   # the actual browser steps count in evidence. Short routes normally fit.
   vitals=v.get('selfVitals',{});
   if vitals.get('stamina',100)<24 or vitals.get('hp',100)<35:
    b=click(fixture('bed'),'bed_open');bed=page.get_by_role('dialog',name='Лежанка');bed.wait_for()
    if bed.get_by_role('button',name='Вздремнуть').is_enabled():v=click(bed.get_by_role('button',name='Вздремнуть'),'bed_nap')
    bed.get_by_role('button',name='Закрыть',exact=True).click();page.locator('footer.home .map').wait_for()
  else:raise AssertionError(('Mire not unlocked in eight outings',checks))
  assert all(s in endings for s in paths) and route_count>=1
  assert set(visible)=={'shelter','REG_045_BLACKWOODS','REG_045_ROTTEN_MIRE'},visible
  shot('26-mire-opened');page.locator('[data-world-location="REG_045_ROTTEN_MIRE"]').click();shot('27-mire-card')
  checks.append({'secondTerritoryUnlocked':True,'creditedForestTours':route_count,'stories':sorted(endings)})
  mireCard=page.locator('[data-area-sheet="REG_045_ROTTEN_MIRE"]');mireCard.wait_for();
  if mireCard.locator('[data-map-action="depart-road"]:not([disabled])').count():
   v=click(mireCard.locator('[data-map-action="depart-road"]:not([disabled])').first,'depart:road:1:0');assert v.get('edge',{}).get('regionId')=='REG_045_ROTTEN_MIRE';shot('28-real-mire-entry');v=click(page.locator('[data-travel094-action=home]:not([disabled])').first,'home');modal=page.get_by_role('dialog',name='Возвращение в схрон');
   if modal.is_visible():modal.get_by_role('button',name='Закрыть',exact=True).click()
   checks.append({'enteredMire':True,'sameHero':True})
  # Continue the same genuinely played hero through the published chapter-II
  # command API, without SQL, artificial progress, item grants, RNG controls,
  # or time overrides. Stop if current resources do not admit further action.
  api_trace=[]
  login=page.request.post(url+'/auth/telegram',data={'init_data':signed})
  assert login.ok,login.status
  hdr={'Authorization':'Bearer '+login.json()['access_token']}
  api=lambda path:page.request.get(url+path,headers=hdr)
  def native_command(path,view,act):
   res=page.request.post(url+path+'/command',headers=hdr,data={'revision':view['revision'],'action':act})
   api_trace.append({'path':path,'action':act,'status':res.status})
   if not res.ok: return None
   return res.json()
  v=api('/v030/snapshot').json()
  checks.append({'newHeroChapterII':'attempted with existing resources only','initialVitals':v.get('selfVitals')})
  if v.get('mire',{}).get('stage')=='brief':
   for act in ('mire:brief:cautious','depart:mire','mire:approach','mire:force','mire:return','mire:debrief'):
    nv=native_command('/v030',v,act)
    if nv is None:break
    v=nv
   checks.append({'oldMireStage':(v.get('mire') or {}).get('stage'),'receipt':v.get('returnSummary'),'actualNativeActions':api_trace.copy()})
  try:
   rr=api('/v063/mire')
   if rr.ok:
    st=rr.json()
    if st.get('status')=='available':
     for act in ('investigate','follow','read_tracks','inspect_patrol','approach_bolotnik','fight'):
      nv=native_command('/v063/mire',st,act)
      if nv is None:break
      st=nv
     for i in range(30):
      if st.get('status')!='combat':break
      cb=st['combat'];intent=cb['enemy']['intent']['id'];opts={x['id'] for x in cb['actions'] if x['enabled']}
      if cb['player']['hp']<=17:act='retreat'
      elif intent=='heavy' and 'dodge' in opts:act='dodge'
      elif cb['enemy'].get('opening') and 'heavy' in opts:act='heavy'
      elif intent=='brace':act='guard'
      elif 'attack' in opts:act='attack'
      else:act='guard'
      nv=native_command('/v063/mire',st,act)
      if nv is None:break
      st=nv
     if st.get('status') in ('aftermath','investigation','prepare','return') and not st.get('atHut'):
      nv=native_command('/v063/mire',st,'home')
      if nv is not None:st=nv
     checks.append({'nativeMire063Status':st.get('status'),'defeated':st.get('defeated'),'actualNativeActions':api_trace.copy()})
  except Exception as e:
   checks.append({'nativeChapterLimit':str(e)})
  page.reload(wait_until='domcontentloaded');page.locator('main').first.wait_for();shot('29-chapter-progress')

  # Simulated Telegram lifecycle and true browser offline/online, no action replay.
  before=len([i for i in commands if i['path']=='/v030/command']);page.evaluate('window.__qaEvent224("deactivated")');page.wait_for_timeout(250);page.evaluate('window.__qaEvent224("activated")');page.wait_for_timeout(400)
  c.set_offline(True);page.wait_for_timeout(400);c.set_offline(False);page.wait_for_timeout(700);assert len([i for i in commands if i['path']=='/v030/command'])==before
  checks.append({'lifecycle':'Telegram callbacks + actual offline/online, no additional game command'})
  assert not errors and not assets,(errors,assets)
 except Exception as e:
  print(type(e).__name__,str(e),flush=True);page.screenshot(path=str(out/'last.png'));(out/'error.txt').write_text(str(e)+'\n'+page.locator('body').inner_text()[:2500]);raise
 finally:

  try:cdp.send('Page.stopScreencast')
  except Exception:pass
  (out/'trace.json').write_text(json.dumps({'commands':commands,'jsErrors':errors,'assetErrors':assets,'timestamps':recordings,'checks':checks},ensure_ascii=False,indent=2));print('commands',len(commands),'errors',errors,'assets',assets,flush=True)
  try:b.close()
  except Exception:pass

"""Local-only mobile Chromium acceptance. Synthetic Telegram identities, disposable DB.
No external HTTP allowed. Run against a local built client + migrated throwaway PG.
"""
import argparse,hashlib,hmac,json,os,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from playwright.sync_api import sync_playwright

p=argparse.ArgumentParser();p.add_argument('--url',required=True);p.add_argument('--out',required=True);p.add_argument('--chrome',default='/usr/bin/chromium');p.add_argument('--owner',type=int,required=True);p.add_argument('--reset',action='store_true');p.add_argument('--width',type=int);a=p.parse_args()
assert urlsplit(a.url).hostname=='127.0.0.1' and urlsplit(a.url).scheme=='http'
assert os.environ['APP_ENV']=='development' and os.environ['BOT_TOKEN'].startswith('0000000000:')
db=urlsplit(os.environ['DATABASE_URL']);assert db.hostname=='127.0.0.1' and db.path=='/shron_mire063_owner211a'
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
report=[]
def signed(user):
 params={'auth_date':str(int(time.time())),'user':json.dumps({'id':user,'first_name':'Ива'},ensure_ascii=False,separators=(',',':'))}
 secret=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest();params['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(params.items())).encode(),hashlib.sha256).hexdigest();return urlencode(params)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=a.chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader'])
 for w,h,user in [(390,844,a.owner),(320,568,a.owner+1),(402,874,a.owner+2)]:
  if a.width and a.width!=w:continue
  ctx=browser.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1)
  ctx.route('**/*',lambda route:route.continue_() if route.request.url.startswith(a.url+'/') else route.fulfill(status=200,body=''))
  ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(signed(user))+',platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};')
  page=ctx.new_page();page.set_default_timeout(25000);errors=[];cmds=[];writes=[];auth=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  def response(r):
   if r.request.method=='POST' and r.url.endswith('/auth/telegram') and r.ok:auth.append(r.json())
   if '/owner-reset/' in r.url:writes.append((r.request.method,r.url.split('/')[-1],r.status))
  page.on('response',response)
  def btn(name):return page.get_by_role('button',name=name,exact=True)
  def fixture(id):return page.locator(f'button[data-goal-fixture141="{id}"]:not([disabled])')
  def shot(name):
   page.wait_for_timeout(450);page.screenshot(path=str(out/f'{w}-{name}.png'));assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  def click(locator,action):
   with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/v030/command') and r.request.post_data_json.get('action')==action) as response:
    locator.click()
   r=response.value;assert r.ok,r.text();cmds.append(action);page.wait_for_timeout(80);return r.json()
  page.goto(a.url,wait_until='domcontentloaded');page.locator('.hero-creation').wait_for();assert auth
  first_id=auth[-1]['snapshot']['me']['id'];shot('01-customization')
  btn('Настроить звук').click();page.wait_for_timeout(500)
  if user!=a.owner:
   assert page.locator('[data-owner-reset211a]').count()==0
  btn('Готово').click()
  btn('Женщина' if w==320 else 'Мужчина').click()
  for i in range(2):btn('Продолжить').click()
  shot('02-confirm-hero');btn('Начать историю').click();fixture('stove').wait_for();shot('03-first-task')
  click(fixture('stove'),'approach_stove142');click(btn('«Где я?»'),'where_am_i');shot('04-dialogue')
  click(page.get_by_text('Хорошо. Подойду',exact=False),'go_stove');click(btn('Приняться за растопку печи'),'confirm_stove');click(fixture('stove'),'stove_inspected');click(fixture('chest'),'tinder_collected');btn('Рюкзак').click();shot('05-resources');btn('К делу').click();click(fixture('south_east'),'firewood_collected');click(fixture('stove'),'stove_lit');click(page.locator('[data-goal-dialogue141] button').first,'search_key');fixture('door').click();shot('06-map');depart=click(page.locator('[data-map-action="depart-first142"]'),'depart');shot('06b-departed');click(page.get_by_role('button',name='Телега старосты',exact=False),'starosta_cart');shot('07-encounter')
  click(page.get_by_role('button',name='Вступить в схватку',exact=False),'fight_shishiga_for_key');shot('08-fight');
  # Native victorious tutorial battle, not a synthetic result or DB move.
  for i in range(8):
   state=click(page.locator('[data-battle-action=attack]'),'strike')
   if state['edge']['enemy']<=0:break
  assert state['edge']['enemy']<=0;shot('09-victory');click(page.locator('[data-battle-action=home]'),'home');click(fixture('hatch_stand'),'cellar_key_found');click(fixture('hatch_stand'),'hatch_unlocked');click(fixture('hatch_stand'),'descended_to_cellar_1');click(fixture('workbench'),'workbench_inspected');craft=click(fixture('workbench'),'first_weapon_crafted');assert craft['items']['Суковатая дубина']==1;shot('10-crafted');btn('Снаряжение').click();shot('11-equipment');equip=click(page.get_by_role('region',name='Сборы в избе').get_by_role('button',name='Взять дубину в руку'),'first_weapon_equipped');assert 'first_weapon_equipped' in equip['flags'];shot('12-story-continuation')
  page.reload(wait_until='domcontentloaded');page.locator('[data-goal141]:visible').first.wait_for();assert auth[-1]['snapshot']['me']['id']==first_id;shot('13-reopen')
  click(btn('К походу и ночи готов'),'ready_night')
  click(fixture('stairs'),'upstairs');shot('14-back-to-hut')
  click(fixture('door'),'door_exited');click(fixture('door'),'first_expedition_resolved');click(fixture('door'),'door_entered');click(fixture('chest'),'loot_deposited_to_chest');shot('14b-first-night')
  choices=[('Подпереть засов и встать в дозор с дубиной','brace_door_and_watch'),('Сохранить спокойствие и следить за пламенем','keep_steady_breath'),('Собраться с силами и наметить утренний выход','plan_morning_scouting')]
  for label,action in choices:
   click(btn(label),action)
  click(fixture('stove'),'first_night_survived');shot('14c-chapter-complete')
  if user==a.owner:
   page.reload(wait_until='domcontentloaded');btn('Настроить звук').click();btn('Повторить обучение').click();page.locator('[data-replay211a=true]').wait_for();shot('14d-replay');btn('Закрыть обучение').click();btn('Готово').click()
  if user==a.owner and a.reset:
   btn('Настроить звук').click();btn('Начать заново').wait_for();shot('14-owner-reset-setting');btn('Начать заново').click();shot('15-reset-first-confirm');btn('Отмена').click();assert not any(x[0]=='POST' for x in writes)
   btn('Начать заново').click();btn('Продолжить к подтверждению').click();page.get_by_role('textbox',name='Фраза подтверждения').wait_for();shot('16-reset-second-confirm');assert btn('Подтвердить новый старт').is_disabled();page.get_by_role('textbox',name='Фраза подтверждения').fill('НАЧАТЬ ЗАНОВО');assert btn('Подтвердить новый старт').is_enabled();btn('Отмена').click();assert not any(x[0]=='POST' and x[1]=='confirm' for x in writes)
   # Only this disposable synthetic learner is reset; no real user, DB or bot exists here.
   btn('Начать заново').click();btn('Продолжить к подтверждению').click();page.get_by_role('textbox',name='Фраза подтверждения').fill('НАЧАТЬ ЗАНОВО');btn('Подтвердить новый старт').click();page.locator('.hero-creation').wait_for(timeout=45000);assert auth[-1]['snapshot']['me']['id']==first_id;assert auth[-1]['snapshot']['me']['onboarding_step']==0;shot('17-fresh-start')
  assert not errors,errors
  report.append({'viewport':[w,h],'commands':cmds,'owner':user==a.owner,'reset_http':writes,'errors':errors});(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));ctx.close()
 browser.close()

"""Targeted signed real client repeat-reset proof. Disposable local DB only."""
import argparse,hashlib,hmac,json,os,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from playwright.sync_api import sync_playwright

p=argparse.ArgumentParser();p.add_argument('--url',required=True);p.add_argument('--out',required=True);p.add_argument('--chrome',required=True);p.add_argument('--owner',type=int,required=True);a=p.parse_args()
assert urlsplit(a.url).hostname=='127.0.0.1' and urlsplit(a.url).scheme=='http'
assert os.environ['APP_ENV']=='development' and os.environ['BOT_TOKEN'].startswith('0000000000:')
db=urlsplit(os.environ['DATABASE_URL']);assert db.hostname=='127.0.0.1' and db.path=='/shron_mire063_owner211a'
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
def signed(user):
 params={'auth_date':str(int(time.time())),'user':json.dumps({'id':user,'first_name':'Ива'},ensure_ascii=False,separators=(',',':'))}
 secret=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest();params['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(params.items())).encode(),hashlib.sha256).hexdigest();return urlencode(params)
def setup(ctx,user):
 ctx.route('**/*',lambda route:route.continue_() if route.request.url.startswith(a.url+'/') else route.fulfill(status=200,body=''))
 ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(signed(user))+',platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};')
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=a.chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader'])
 ctx=browser.new_context(viewport={'width':320,'height':568},is_mobile=True,has_touch=True,device_scale_factor=1);setup(ctx,a.owner)
 page=ctx.new_page();page.set_default_timeout(25000);errors=[];writes=[];auth=[];records=[];backups=set();confirm_receipts=[]
 # Reload intentionally destroys the original document response body. Capture
 # the actual upstream HTTP response and forward it unchanged to the browser.
 def capture_confirm(route):
  upstream=route.fetch();confirm_receipts.append((upstream.status,upstream.json()));route.fulfill(response=upstream)
 ctx.route("**/owner-reset/confirm",capture_confirm)
 page.on('pageerror',lambda e:errors.append(str(e)))
 def response(r):
  if r.request.method=='POST' and r.url.endswith('/auth/telegram') and r.ok:auth.append(r.json())
  if '/owner-reset/' in r.url:writes.append((r.request.method,r.url.split('/')[-1],r.status))
 page.on('response',response)
 def btn(name):return page.get_by_role('button',name=name,exact=True)
 def shot(name):
  page.wait_for_timeout(300);page.screenshot(path=str(out/name));assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.goto(a.url,wait_until='domcontentloaded');page.locator('.hero-creation').wait_for();assert auth;cid=auth[-1]['snapshot']['me']['id']
 for generation,(w,h) in enumerate([(320,568),(390,844),(402,874)],1):
  page.set_viewport_size({'width':w,'height':h});page.locator('.hero-creation').wait_for();
  # Actual distinct progress between each reset: customize plus approach stove.
  page.get_by_role('textbox',name='Имя').fill(f'Ива {generation}');btn('Женщина' if generation==2 else 'Мужчина').click()
  for i in range(2):btn('Продолжить').click()
  btn('Начать историю').click();fixture=page.locator('button[data-goal-fixture141="stove"]:not([disabled])');fixture.wait_for()
  with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/v030/command') and r.request.post_data_json.get('action')=='approach_stove142') as move:fixture.click()
  assert move.value.ok,move.value.text();move_state=move.value.json();shot(f'{generation}-{w}-progress.png')
  auth_before=auth[-1];btn('Настроить звук').click();
  panel=page.locator('[data-owner-reset211a]');panel.wait_for();assert btn('Начать заново').is_enabled()
  if generation>1:assert f'Сохранено точек нового старта: {generation-1}' in panel.inner_text()
  before_cancel=len([x for x in writes if x[0]=='POST']);btn('Начать заново').click();shot(f'{generation}-{w}-first-confirm.png');btn('Отмена').click();assert len([x for x in writes if x[0]=='POST'])==before_cancel
  btn('Начать заново').click()
  with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/owner-reset/prepare')) as prep:btn('Продолжить к подтверждению').click()
  assert prep.value.ok,prep.value.text();draft=prep.value.json();assert draft['generation']==generation
  box=page.get_by_role('textbox',name='Фраза подтверждения');box.wait_for();assert btn('Подтвердить новый старт').is_disabled();shot(f'{generation}-{w}-second-confirm.png')
  if generation==1:
   box.fill('НАЧАТЬ ЗАНОВО');btn('Отмена').click();assert not any(x[1]=='confirm' for x in writes)
   btn('Начать заново').click()
   with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/owner-reset/prepare')) as newprep:btn('Продолжить к подтверждению').click()
   draft=newprep.value.json();assert draft['generation']==generation
   # Real concurrent state change after prepare, simulating a second owner tab.
   changed=ctx.request.post(a.url+'/v030/command',headers={'Authorization':'Bearer '+auth_before['access_token']},data={'revision':move_state['revision'],'action':'where_am_i'})
   assert changed.ok,changed.text();box.fill('НАЧАТЬ ЗАНОВО')
   with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/owner-reset/confirm')) as stale:btn('Подтвердить новый старт').click()
   assert stale.value.status==409;assert confirm_receipts[-1][0]==409;page.get_by_role('alert').wait_for();shot(f'{generation}-{w}-stale-rejected.png')
   with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/owner-reset/prepare')) as fresh:btn('Продолжить к подтверждению').click()
   draft=fresh.value.json();assert draft['generation']==generation
  box.fill('НАЧАТЬ ЗАНОВО');confirm_btn=btn('Подтвердить новый старт');assert confirm_btn.is_enabled()
  with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/owner-reset/confirm')) as confirmed:
   confirm_btn.evaluate('(button)=>{button.click();button.click();}')
  assert confirmed.value.ok;assert confirm_receipts[-1][0]==200;receipt=confirm_receipts[-1][1];assert receipt['reset'] and receipt['generation']==generation and receipt['backupId'] not in backups;backups.add(receipt['backupId'])
  page.locator('.hero-creation').wait_for();assert auth[-1]['access_token']!=auth_before['access_token'];assert auth[-1]['snapshot']['me']['id']==cid;assert auth[-1]['snapshot']['me']['onboarding_step']==0
  assert len([x for x in writes if x[1]=='confirm' and x[2]==200])==generation, writes;assert len([x for x in writes if x[1]=='confirm'])==generation+1,writes;shot(f'{generation}-{w}-fresh.png')
  records.append({'generation':generation,'viewport':[w,h],'reset_status':confirmed.value.status,'fresh_customization':True,'identity_preserved':True,'unique_archive':True,'successful_confirm_posts_total':generation,'stale_prepare_rejected':generation==1})
  # Check the status in the new session, and then leave settings closed.
  btn('Настроить звук').click();panel.wait_for();assert f'Сохранено точек нового старта: {generation}' in panel.inner_text();assert btn('Начать заново').is_enabled();shot(f'{generation}-{w}-count.png');btn('Готово').click()
 assert not errors,errors;ctx.close()
 # Nonowner cannot see any reset affordance even with signed, different Telegram identity.
 other=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1);setup(other,a.owner+1);pg=other.new_page();pg.goto(a.url,wait_until='domcontentloaded');pg.locator('.hero-creation').wait_for()
 with pg.expect_response(lambda r:r.url.endswith('/owner-reset/status')) as denied:pg.get_by_role('button',name='Настроить звук',exact=True).click()
 assert denied.value.status==404 and pg.locator('[data-owner-reset211a]').count()==0
 other.close();browser.close()
 (out/'repeat-report.json').write_text(json.dumps({'synthetic':True,'cycles':records,'writes':writes,'unique_archive_count':len(backups),'nonowner_status':denied.value.status,'errors':errors},ensure_ascii=False,indent=2))

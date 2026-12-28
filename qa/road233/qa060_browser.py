"""Real release-flag tutorial/cart UI and ordinary edge receipt. Synthetic account."""
import json,os,time,sys,hashlib,hmac
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from playwright.sync_api import sync_playwright
url,out,chrome,sizes=sys.argv[1:5];out=Path(out);out.mkdir(exist_ok=True,parents=True)
assert urlsplit(url).hostname=='127.0.0.1' and '127.0.0.1' in os.environ['DATABASE_URL'] and os.environ['BOT_TOKEN']=='123456:LOCAL_TEST_BOT'
q={'auth_date':str(int(time.time())),'user':json.dumps({'id':int(time.time()*1000),'first_name':'Ива'},ensure_ascii=False,separators=(',',':'))}
secret=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest();q['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest();signed=urlencode(q)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=chrome,args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--single-process','--no-zygote'])
 ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
 ctx.add_init_script('window.Telegram={WebApp:{initData:'+json.dumps(signed)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};')
 page=ctx.new_page();page.set_default_timeout(20000);cdp=ctx.new_cdp_session(page);cdp.send('Network.enable');cdp.send('Network.setBlockedURLs',{'urls':['https://*']});errors=[];bad=[];steps=[];bed=[];cart=[];receipts=[]
 page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:bad.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
 login=ctx.request.post(url+'/auth/telegram',data={'init_data':signed,'campaign_protocol':228});assert login.ok,login.text()
 headers={'Authorization':'Bearer '+login.json()['access_token']}
 v=ctx.request.get(url+'/v030/snapshot',headers=headers).json()
 def cmd(v,act,**kw):
  r=ctx.request.post(url+'/v030/command',headers=headers,data={'revision':v['revision'],'action':act,**kw});assert r.ok,(act,r.status,r.text());steps.append(act);return r.json()
 def ui(act,label):
  button=page.get_by_role('button',name=label,exact=False).filter(visible=True).first
  button.scroll_into_view_if_needed()
  with page.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path=='/v030/command' and r.request.post_data_json.get('action')==act) as rr:button.click()
  r=rr.value;assert r.ok,(act,r.status,r.text());steps.append(act);return r.json()
 def shot_sizes(name,measure):
  rows=[]
  for size in sizes.split(','):
   w,h=map(int,size.split('x'));page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(450)
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   rows.append(dict(size=size,**page.evaluate(measure)));page.screenshot(path=str(out/(name+'-'+size+'.png')))
  return rows
 try:
  for act,kw in [('intro224_seen',{}),('preset_f_herbalist_0',{'name':'Ива','origin':'herbalist'}),*[(x,{}) for x in ('approach_stove142','where_am_i','go_stove','confirm_stove','stove_inspected','tinder_collected','firewood_collected','stove_lit','search_key')]]:
   v=cmd(v,act,**kw)
  page.goto(url,wait_until='domcontentloaded');page.locator('.hearth-scene').wait_for();page.locator('.traveller:not(.neighbor) [data-hero-render="skeletal179d"]').first.wait_for();page.wait_for_timeout(500)
  bed=shot_sizes('bed',"""()=>{const b=document.querySelector('.room217-bed')??document.querySelector('[data-goal-fixture141=bed]');const h=document.querySelector('.traveller:not(.neighbor)');const rect=e=>e?{w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height}:null;return {bed:rect(b),hero:rect(h)}}""")
  # Native departure and inspection, then the UI decision and real combat.
  v=cmd(v,'depart');v=cmd(v,'starosta_cart');page.reload(wait_until='domcontentloaded')
  ch=next(c for c in v['edge']['event']['choices'] if c['id']=='fight_shishiga_for_key')
  v=ui(ch['id'],ch['label']);assert v['edge']['enemy']>0
  page.wait_for_timeout(650)
  cart=shot_sizes('cart',"""()=>{const p=document.querySelector('[data-cart-plane230]'),s=p&&getComputedStyle(p);return {canvases:document.querySelectorAll('canvas').length,scene:!!document.querySelector('[data-first-fight143=active]'),plane:!!p,heroX:s?.getPropertyValue('--cart-hero-x'),foeX:s?.getPropertyValue('--cart-foe-x'),heroH:s?.getPropertyValue('--cart-hero-h'),foeH:s?.getPropertyValue('--cart-foe-h'),width:innerWidth}}""")
  assert all(x['scene'] and x['plane'] for x in cart)
  v=ui('strike','Ударить');assert v['edge']['enemy']>0
  page.wait_for_timeout(600);page.screenshot(path=str(out/'strike.png'))
  v=ui('retreat','Отступить')
  page.get_by_role('button',name='К тропе').click()
  v=ui('fallen_birch','Упавшая берёза')
  choice=next((c for c in v['edge']['event']['choices'] if c['id']=='pry_bark_with_tool_or_hand'),v['edge']['event']['choices'][0]);v=ui(choice['id'],choice['label'])
  receipt=v['edge']['decisionResult163'];assert receipt['text']!=receipt['choice'] and all(x['delta']==x['after']-x['before'] for x in receipt['changes'])
  receipts.append(receipt);page.locator('[data-decision-result163='+json.dumps(receipt['id'])+']:visible').first.wait_for();page.screenshot(path=str(out/'first-receipt.png'))
  # Continue the real onboarding route to the inhabited hut (where the bed exists).
  for step in ('boundary_stone','clear_moss_around_base','home','cellar_key_found','hatch_unlocked','descended_to_cellar_1','workbench_inspected','first_weapon_crafted','first_weapon_equipped','ready_night','upstairs','door_exited','depart','fallen_birch','pry_bark_with_tool_or_hand','home','first_expedition_resolved','door_entered','loot_deposited_to_chest','brace_door_and_watch','keep_steady_breath','plan_morning_scouting','first_night_survived'):
   v=cmd(v,step)
  assert v['done']
  page.reload(wait_until='domcontentloaded');page.locator('[data-goal-fixture141=bed]').wait_for();page.get_by_text('Герой стал опытнее',exact=True).wait_for(state='detached',timeout=10000);page.wait_for_timeout(400)
  bed=shot_sizes('resident-bed',"()=>{const b=document.querySelector('[data-goal-fixture141=bed]'),h=document.querySelector('.traveller:not(.neighbor)');const rect=e=>e?{w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height}:null;return {bed:rect(b),hero:rect(h)}}")
  assert all(x['bed'] and x['hero'] for x in bed)
  v=cmd(v,'depart:overgrown_edge');v=cmd(v,'explore')
  page.reload(wait_until='domcontentloaded')
  choice=next(x for x in v['edge']['event']['choices'] if not x.get('unavailable') and all(v['edge'].get('stock',{}).get(k,0)>=n for k,n in x.get('supplies',{}).items()))
  v=ui(choice['id'],choice['label']);receipt=v['edge']['decisionResult163']
  assert receipt['text'] and receipt['text']!=receipt['choice'] and all(x['delta']==x['after']-x['before'] for x in receipt['changes'])
  receipts.append(receipt);page.locator('[data-decision-result163='+json.dumps(receipt['id'])+']:visible').first.wait_for();page.screenshot(path=str(out/'actual-ordinary-receipt.png'))

  assert not errors and not bad,(errors,bad)
 except BaseException as e:
  (out/'error.txt').write_text(str(e)+'\n'+page.locator('body').inner_text()[:3000]);page.screenshot(path=str(out/'last.png'));raise
 finally:
  (out/'trace.json').write_text(json.dumps(dict(steps=steps,bed=bed,cart=cart,receipts=receipts,errors=errors,assetErrors=bad),ensure_ascii=False,indent=2));b.close()

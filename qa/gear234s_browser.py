"""Signed local mobile UI for persisted real crafted-name semantics (QA064).

Directed seed supplies materials and existing campaign access, never production
data. The bag itself is crafted and equipped through the native public API.
"""
from concurrent.futures import ThreadPoolExecutor
import asyncio, base64, hashlib, hmac, json, os, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from uuid import UUID

from playwright.sync_api import sync_playwright
from app.core.database import AsyncSessionLocal, engine
from app.models.game import Character, Item, ItemCategory, ItemRarity
from sqlalchemy import select, delete

url, out, chrome, sizes = sys.argv[1:5]
out=Path(out);out.mkdir(exist_ok=True,parents=True)
assert urlsplit(url).hostname=="127.0.0.1" and engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067"
assert os.environ["BOT_TOKEN"]=="123456:LOCAL_TEST_BOT"
root=Path(__file__).resolve().parents[1]
models=[
 ("preset_m_wanderer_0",390),("preset_f_scout_0",320),("preset_m_hunter_0",402),("preset_f_fisher_0",430),
 ("preset_f_herbalist_0",390),("preset_m_guardsman_0",320),("preset_m_fisherman_0",402),
 ("preset_f_craftsman_0",430),("preset_f_leatherworker_0",390),
]
sizes_by_width={int(s.split('x')[0]):int(s.split('x')[1]) for s in sizes.split(',')}
def signed(tg):
 q={'auth_date':str(int(time.time())),'user':json.dumps({'id':tg,'first_name':'QA064'},separators=(',',':'))}
 secret=hmac.new(b'WebAppData',os.environ['BOT_TOKEN'].encode(),hashlib.sha256).digest()
 q['hash']=hmac.new(secret,'\n'.join(f'{k}={v}' for k,v in sorted(q.items())).encode(),hashlib.sha256).hexdigest()
 return urlencode(q)
async def materialize(actor):
 # Use existing exact hero fixture (world/travel and campaign permissions).
 async with AsyncSessionLocal() as db:
  c=await db.get(Character, UUID(actor["id"]));assert c.appearance["preset"]==actor["preset"]
  await db.execute(delete(Item).where(Item.owner_char_id==c.id,Item.template_code=="rawhide_satchel"))
  for r in (await db.scalars(select(Item).where(Item.owner_char_id==c.id))).all():
   if r.template_code in ("marsh_boots","hide_coat","smith_hammer","amber_ward_talisman","forest_snare"):
    r.rarity=ItemRarity.FINE;r.genetics={**r.genetics,"custom_name":"Добротное: "+r.genetics["custom_name"]}
  for code in ("rawhide_strap","bast","wolf_sinew"):
   db.add(Item(owner_char_id=c.id,hut_id=c.hut_id,category=ItemCategory.RESOURCE,template_code=code,quantity=2))
  await db.commit()
 await engine.dispose()
def setup_bridge(ctx, init):
 ctx.add_init_script('const bridge={initData:'+json.dumps(init)+',platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}};Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:bridge}),set(){}});')
def model_loc(page,wardrobe=False):
 return page.locator(('[data-wardrobe179e] ' if wardrobe else '.hearth-scene .traveller:not(.neighbor) ')+'[data-hero-render="skeletal179d"]').first
def ready(page,loc,expected=True):
 loc.wait_for()
 if expected:
  loc.evaluate("""async e=>{let deadline=performance.now()+12000;while(performance.now()<deadline){if(e.dataset.heroAccessories?.includes('rawhide_satchel')&&e.dataset.heroAccessories?.includes('ridge_wind_cloak')&&e.dataset.heroAccessories?.includes('smith_hammer')&&e.dataset.heroCoat==='hide_coat'&&e.dataset.heroShoes==='marsh_boots'&&e.dataset.heroEquipment?.includes('ember_brand')&&e.dataset.heroEquipment?.includes('bark_buckler'))return;await new Promise(r=>setTimeout(r,50))}throw Error(JSON.stringify(e.dataset))}""")
 return loc.evaluate("e=>({...e.dataset})")
def open_wardrobe(page):
 page.locator(".home .bag").first.click()
 modal=page.get_by_role("dialog",name="Сумка и снаряжение")
 modal.get_by_role("button",name="Снаряжение",exact=True).click()
 return modal
def snapshot(ctx,h):
 r=ctx.request.get(url+"/hut/snapshot",headers=h)
 assert r.ok,r.text();return r.json()
def command(ctx,h,action):
 state=ctx.request.get(url+"/v030/snapshot",headers=h).json()
 r=ctx.request.post(url+"/v030/command",headers=h,data={"revision":state["revision"],"action":action})
 assert r.ok,(action,r.status,r.text());return r.json()
results=[]
baseline=os.getenv('SHRON_GEAR234S_BASELINE_DIST')
bag_only=os.getenv('SHRON_GEAR234S_BAG_ONLY')=='1'
with sync_playwright() as p:
 for i,(preset,width) in enumerate(models):
  folder=out/preset;folder.mkdir(exist_ok=True)
  if i and bag_only:break
  b=p.chromium.launch(executable_path=chrome,args=["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader","--use-angle=swiftshader","--disable-gpu-sandbox","--in-process-gpu","--single-process","--no-zygote","--disable-site-isolation-trials"])
  ctx=b.new_context(viewport={"width":width,"height":sizes_by_width[width]},is_mobile=True,has_touch=True,device_scale_factor=1)
  tg=1825000000+int(time.time()*1000)%900000+i; init=signed(tg);setup_bridge(ctx,init)
  login=ctx.request.post(url+"/auth/telegram",data={"init_data":init,"campaign_protocol":228})
  assert login.ok,login.text()
  auth=login.json();h={"Authorization":"Bearer "+auth["access_token"]};actor={"tg":tg,"preset":preset,"id":auth["snapshot"]["me"]["id"]}
  # Existing controlled scenario only, then genuine commands.
  subprocess.run([sys.executable,str(root/"qa/hero185_world_seed.py"),"room",json.dumps([actor])],check=True,capture_output=True)
  with ThreadPoolExecutor(max_workers=1) as executor: executor.submit(lambda:asyncio.run(materialize(actor))).result()
  inv=snapshot(ctx,h)["me"]["inventory"];by_code={r["template_code"]:r["id"] for r in inv}
  book=ctx.request.get(url+"/crafting/book",headers=h).json()
  craft=ctx.request.post(url+"/crafting/craft",headers=h,data={"version":book["inventory_version"],"base_item_id":by_code["rawhide_strap"],"binding_item_id":by_code["bast"],"working_part_item_id":by_code["wolf_sinew"]})
  assert craft.ok,craft.text()
  bag=craft.json()["result"]["item"];assert bag["template_code"]=="rawhide_satchel"
  def equip(enabled):
   reply=ctx.request.post(url+"/crafting/equip",headers=h,data={"item_id":bag["id"],"equip":enabled})
   assert reply.ok,reply.text()
   row=next(r for r in snapshot(ctx,h)["me"]["inventory"] if r["id"]==bag["id"])
   assert row["equipped_slot"]==("BACK" if enabled else None) and row["genetics"]==bag["genetics"]
  equip(True)
  if bag_only:
   # Isolate the reported bag + weapon outfit in the same native inventory.
   for item in snapshot(ctx,h)["me"]["inventory"]:
    if item["equipped_slot"] and item["equipped_slot"] not in ("BACK","MAIN_HAND"):
     reply=ctx.request.post(url+"/crafting/equip",headers=h,data={"item_id":item["id"],"equip":False})
     assert reply.ok,reply.text()
  page=ctx.new_page();page.set_default_timeout(20000);errors=[];failed=[];net=ctx.new_cdp_session(page);net.send("Network.enable");net.send("Network.setBlockedURLs",{"urls":["https://*"]})
  page.on("pageerror",lambda e:errors.append(str(e)))
  page.on("response",lambda r:failed.append([r.status,urlsplit(r.url).path]) if "/assets/" in r.url and r.status>=400 else None)
  row={"preset":preset,"width":width,"authenticCraftLabel":bag["genetics"]["custom_name"]}
  try:
   page.on("requestfailed", lambda r: print("requestfailed",urlsplit(r.url).path,r.failure,flush=True) if urlsplit(r.url).hostname=="127.0.0.1" else None)
   page.goto(url,wait_until="domcontentloaded")
   print("bridge",page.evaluate("()=>({init:window.Telegram?.WebApp?.initData?.length,online:navigator.onLine,secure:isSecureContext})"),flush=True)
   home=model_loc(page)
   if bag_only:
    home.wait_for();page.wait_for_function("document.querySelector('.hearth-scene .traveller:not(.neighbor) [data-hero-accessories]')?.dataset.heroAccessories==='rawhide_satchel'")
    row["home"]=home.evaluate("e=>({...e.dataset})")
   else:row["home"]=ready(page,home)
   page.screenshot(path=str(folder/"home.png"))
   modal=open_wardrobe(page);wardrobe=model_loc(page,True)
   if bag_only:
    wardrobe.wait_for();page.wait_for_function("document.querySelector('[data-wardrobe179e] [data-hero-accessories]')?.dataset.heroAccessories==='rawhide_satchel'")
    row["wardrobe"]=wardrobe.evaluate("e=>({...e.dataset})")
   else:row["wardrobe"]=ready(page,wardrobe)
   if i==0 and not bag_only:
    cdp=ctx.new_cdp_session(page);(folder/"frames").mkdir(exist_ok=True);timestamps=[]
    def frame(q):
     n=len(timestamps);timestamps.append(q["metadata"].get("timestamp"));(folder/"frames"/f"{n:06}.jpg").write_bytes(base64.b64decode(q["data"]))
     cdp.send("Page.screencastFrameAck",{"sessionId":q["sessionId"]})
    cdp.on("Page.screencastFrame",frame);cdp.send("Page.startScreencast",{"format":"jpeg","quality":82,"maxWidth":390,"maxHeight":844,"everyNthFrame":3})
   page.screenshot(path=str(folder/"wardrobe.png"))
   if i==0 and baseline:
    oldbrowser=p.chromium.launch(executable_path=chrome,args=["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader","--use-angle=swiftshader","--disable-gpu-sandbox","--in-process-gpu","--single-process","--no-zygote"])
    oldctx=oldbrowser.new_context(viewport={"width":width,"height":sizes_by_width[width]},is_mobile=True,has_touch=True,device_scale_factor=1)
    setup_bridge(oldctx,init);base=Path(baseline).resolve()
    def route_old(r):
     u=urlsplit(r.request.url)
     if u.hostname!="127.0.0.1":return r.abort()
     if r.request.method=="GET":
      path=u.path
      if path=="/":path="/index.html"
      target=(base/path.lstrip("/")).resolve()
      if target.is_relative_to(base) and target.is_file():return r.fulfill(path=str(target))
     return r.continue_()
    oldctx.route("**/*",route_old);oldpage=oldctx.new_page();oldpage.goto(url,wait_until="domcontentloaded");model_loc(oldpage).wait_for()
    open_wardrobe(oldpage);oldward=model_loc(oldpage,True);oldward.wait_for();oldpage.wait_for_timeout(1200)
    assert 'rawhide_satchel' not in (oldward.get_attribute("data-hero-accessories") or "")
    oldpage.screenshot(path=str(folder/"before-wardrobe.png"));oldbrowser.close()
   if bag_only:
    assert not errors and not failed,(errors,failed)
    print(preset,width,"bag-only before/after PASS",flush=True)
    continue
   modal.get_by_role("button",name="Закрыть",exact=True).click()
   equip(False);page.reload(wait_until="domcontentloaded");home=model_loc(page);home.wait_for();page.wait_for_timeout(500)
   assert "rawhide_satchel" not in (home.get_attribute("data-hero-accessories") or "")
   if i==0:page.screenshot(path=str(folder/"removed.png"))
   equip(True);page.reload(wait_until="domcontentloaded");ready(page,model_loc(page))
   state=command(ctx,h,"depart:overgrown_edge");assert any(k["code"]=="rawhide_satchel" for k in state["travelKit182"]["visualAccessories"])
   page.reload(wait_until="domcontentloaded");travel=page.locator('.travel182-origin [data-hero-render="skeletal179d"]').first
   row["travel"]=ready(page,travel)
   page.screenshot(path=str(folder/"travel.png"))
   command(ctx,h,"home");page.reload(wait_until="domcontentloaded");ready(page,model_loc(page))
   # Battle route: actual hunt starts, approach resolves with native RNG.
   def hunt_read():return ctx.request.get(url+"/v087/hunt",headers=h).json()
   # Endpoint path differs from domain name; use exact native API.
   battle_url=url+"/v087/hunt/command"
   for attempt in range(5):
    s=hunt_read()
    if s["status"] in ("lost","found","retreated","defeat","victory"):
     r=ctx.request.post(battle_url,headers=h,data={"action":"dismiss","revision":s["revision"]});assert r.ok,r.text();s=r.json()
    if s["status"]=="idle":
     r=ctx.request.post(battle_url,headers=h,data={"action":"start","revision":s["revision"],"enemyId":"bog_wraith","itemIds":[]});assert r.ok,r.text();s=r.json()
    if s["status"]=="tracks":
     r=ctx.request.post(battle_url,headers=h,data={"action":"cautious","revision":s["revision"]});assert r.ok,r.text();s=r.json()
    if s["status"]=="active":break
   assert s["status"]=="active",s
   assert any(k["code"]=="rawhide_satchel" for k in s["combat"]["heroKit186"]["visualAccessories"])
   page.reload(wait_until="domcontentloaded");combat=page.locator('[data-hero-render="skeletal179d"]').first
   row["battle"]=ready(page,combat)
   page.screenshot(path=str(folder/"battle.png"))
   if i==0:
    page.wait_for_timeout(1000);cdp.send("Page.stopScreencast");(folder/"frames"/"times.json").write_text(json.dumps(timestamps))
   assert not errors and not failed,(errors,failed)
   print(preset,width,"craft/equip/unequip/reload/travel/battle PASS",flush=True)
  except BaseException as e:
   try:page.screenshot(path=str(folder/"failure.png"));(folder/"error.txt").write_text(str(e)+"\n"+page.locator("body").inner_text()[:2500])
   except Exception:pass
   raise
  finally:
   row.update(errors=errors,assetErrors=failed);results.append(row);(out/"trace.json").write_text(json.dumps(results,ensure_ascii=False,indent=2));b.close()

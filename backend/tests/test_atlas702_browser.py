"""Read-only signed synthetic bag, passport, recipe atlas crop checks."""
import hashlib,json,os
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,HutRoom,Item,ItemCategory,ItemRarity
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,items_by_code

ITEMS041={"smith_hammer","hide_coat","iron_cleaver","field_wrap","antivenom","tonic","whetstone_strap","hunter_spear","dried_catch","bone_hook","wolf_sinew","marsh_slime"}
STATIONS041={"anvil":"ws_forge","grindstone":"ws_repair","tools":"ws_salvage","leather":"ws_leatherwork","materials":"ui_supplies","book":"ui_recipes"}
RAGS_HASH="b87b6fb18be27dfa117f941f0c22917dfa4f0a0c97a35a8dacda360781d72af0"

def test_exact_art041_public_derivatives():
  # Exactly the accepted standalone cells and previously approved rags.
  root=Path(__file__).resolve().parents[2]
  assets=root/"frontend/public/assets/art041-approved"
  manifest=json.loads((root/"qa/art041/runtime-assets.json").read_text())["cells"]
  assert len(manifest)==18
  assert {row["code"] for row in manifest}==ITEMS041|set(STATIONS041.values())
  assert {p.name for p in assets.iterdir()}=={code+".webp" for code in ITEMS041|set(STATIONS041.values())|{"rags"}}
  for row in manifest:
    raw=(root/row["path"]).read_bytes()
    assert len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"],row
  raw=(assets/"rags.webp").read_bytes()
  assert len(raw)==299260 and hashlib.sha256(raw).hexdigest()==RAGS_HASH


@pytest.mark.asyncio
async def test_actual_atlas_passport_and_recipe(test_client,fresh_hut_per_test,monkeypatch):
  if not os.environ.get("SHRON249_CHROME") or not os.environ.get("SHRON249_WORKSHOP_OUT"):pytest.skip("Isolated Chromium not configured")
  from playwright.async_api import async_playwright
  client,sessions=test_client
  monkeypatch.setattr(settings,"app_env","development");monkeypatch.setattr(settings,"bot_token","123456:TEST_BOT_TOKEN")
  hero,headers=await make_hero(client,sessions,roads=8,hp=85);signed=await signed_fixture(sessions,hero)
  codes={"rags":ItemCategory.RESOURCE,"smith_hammer":ItemCategory.TOOL,"hide_coat":ItemCategory.ARMOR,"iron_cleaver":ItemCategory.WEAPON,
    "field_wrap":ItemCategory.CONSUMABLE,"antivenom":ItemCategory.CONSUMABLE,"tonic":ItemCategory.CONSUMABLE,"whetstone_strap":ItemCategory.ARMOR,
    "hunter_spear":ItemCategory.WEAPON,"dried_catch":ItemCategory.CONSUMABLE,"bone_hook":ItemCategory.RESOURCE,"wolf_sinew":ItemCategory.RESOURCE,
    "marsh_slime":ItemCategory.RESOURCE,"wild_game":ItemCategory.RESOURCE,"ember_brand":ItemCategory.WEAPON,"marsh_crusher":ItemCategory.WEAPON}
  base_ids={};variant_ids={}
  variants={"160_road_coat":"/assets/161-items/160_road_coat.webp","160_watch_cleaver":"/assets/191-items/160_watch_cleaver_ICON.webp","160_leech_spear":"/assets/191-items/160_leech_spear_ICON.webp","160_marsh_crusher":"/assets/191-items/160_marsh_crusher_ICON.webp"}
  entries={r["id"]:r for r in json.loads((settings.game_data_dir/"equipment160.json").read_text())["items"]}
  recipes=json.loads((settings.game_data_dir/"recipes_riddles.json").read_text())["recipes"]
  async with sessions() as db:
    c=await db.get(Character,hero);room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==c.hut_id,HutRoom.room_code=="cellar_1"))
    room.is_unlocked=True;room.stations={"workbench":2}
    for code,category in codes.items():
      rec=recipes.get(code);dur=rec["base_durability"] if rec else 0
      row=Item(owner_char_id=hero,hut_id=c.hut_id,template_code=code,category=category,quantity=2 if code=="rags" else 1,durability=dur,max_durability=dur,quality_score=40,rarity=ItemRarity.COMMON,genetics={"stats":rec["base_stats"] if rec else {}})
      db.add(row);await db.flush();base_ids[code]=str(row.id)
    for key in variants:
      ent=entries[key];base=ent["base"]
      row=Item(owner_char_id=hero,hut_id=c.hut_id,template_code=base,category=codes[base],quantity=1,durability=ent["durability"],max_durability=ent["durability"],quality_score=80,rarity=ItemRarity.FINE,genetics={"stats":ent["stats"],"custom_name":ent["name"],"equipment160":key,"equipment160Meta":{"rarity":ent["rarity"],"source":"Изготовление в мастерской","history":ent["history"]}})
      db.add(row);await db.flush();variant_ids[key]=str(row.id)
    await db.commit()
  async def rows_snapshot():
    async with sessions() as db:
      rows=(await db.scalars(select(Item).where(Item.owner_char_id==hero))).all()
      return sorted((str(i.id),i.template_code,i.quantity,i.durability,i.equipped_slot) for i in rows)
  before=await items_by_code(sessions,hero);before_rows=await rows_snapshot()
  monkeypatch.setattr(settings,"app_env","production")
  port=18819;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
  out=Path(os.environ["SHRON249_WORKSHOP_OUT"]);out.mkdir(exist_ok=True,parents=True)
  errors=[];assets=[];writes=[];results=[]
  try:
   async with async_playwright() as pw:
    browser=await open_browser(pw,os.environ["SHRON249_CHROME"]);ctx,page=await page_for(browser,url,390,844,signed)
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("response",lambda r:assets.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
    page.on("request",lambda r:writes.append(urlsplit(r.url).path) if r.method=="POST" and '/crafting/' in r.url else None)
    await page.goto(url,wait_until="domcontentloaded")
    await page.locator("footer.home button.bag").click()
    bag=page.locator(".ui096-inventory");await bag.wait_for()
    async def measure(loc,where,code,w,h):
      await loc.wait_for()
      img=loc.locator('img').first;await img.evaluate("e=>e.decode()")
      info=await loc.evaluate("""e=>{const c=e.querySelector('.atlas-cell'),i=c?.querySelector('img')??e.querySelector('img'),r=i.getBoundingClientRect(),cr=c?.getBoundingClientRect(),s=getComputedStyle(i);return {src:i.currentSrc,natural:[i.naturalWidth,i.naturalHeight],atlas:!!c,img:[r.width,r.height],cell:cr?[cr.width,cr.height]:null,ratio:cr?[r.width/cr.width,r.height/cr.height]:null,position:s.position,offset:[s.left,s.top],overflow:c?getComputedStyle(c).overflow:null}}""")
      results.append(dict(code=code,where=where,size=[w,h],**info))
      return info
    for w,h in [(390,844),(320,420)]:
      await page.set_viewport_size({"width":w,"height":h});await page.evaluate("(h)=>document.documentElement.style.setProperty('font-size',h<500?'150%':'100%','important')",h)
      for code in codes:
        tile=bag.locator(f'.pack-grid [data-bag-item702="{base_ids[code]}"]')
        await tile.scroll_into_view_if_needed()
        await measure(tile.locator(f'[data-goods-code="{code}"]').first,"bag",code,w,h)
        await tile.click();passport=bag.get_by_role("region",name="Паспорт вещи")
        art=passport.locator(".passport702-art .goods")
        await measure(art,"passport",code,w,h)
        await passport.locator(".passport702-altar").scroll_into_view_if_needed()
        await page.screenshot(path=str(out/f"{w}x{h}-{code}-passport.png"))
        await bag.get_by_role("button",name="Свернуть описание").click()
        await bag.get_by_role("button",name="Сумка",exact=True).click()
      for key,path in variants.items():
        tile=bag.locator(f'.pack-grid [data-bag-item702="{variant_ids[key]}"]');await tile.scroll_into_view_if_needed()
        before_art=await measure(tile.locator('.goods').first,"variant_bag",key,w,h)
        assert path in before_art["src"],before_art
        await tile.click();passport=bag.get_by_role("region",name="Паспорт вещи")
        after_art=await measure(passport.locator('.passport702-art .goods'),"variant_passport",key,w,h)
        assert path in after_art["src"],after_art
        await bag.get_by_role("button",name="Свернуть описание").click()
    await bag.get_by_role("button",name="Закрыть",exact=True).click();await bag.wait_for(state="hidden")
    await page.set_viewport_size({"width":390,"height":844});await page.evaluate("document.documentElement.style.fontSize='100%'")
    await page.locator(".fixture.hatch_stand").click();await page.locator(".workshop button.workbench").click()
    bench=page.get_by_role("dialog",name="Верстак")
    await bench.locator("[data-recipe220]").first.wait_for()
    for code in ["smith_hammer","hide_coat","iron_cleaver"]:
      tile=bench.locator(f'[data-recipe220^="{code}:"]').first
      assert await tile.count(),code
      await tile.scroll_into_view_if_needed()
      await measure(tile.locator('.ui096-item-art .goods').first,"catalog",code,390,844)
      await tile.click()
      art=bench.locator(".recipe220-detail .bench-product .goods").first
      await measure(art,"recipe",code,390,844)
      await page.screenshot(path=str(out/f"390-{code}-recipe.png"))
      await bench.get_by_role("button",name="Назад",exact=False).click()
    # Real template code appears as a material in native recipes, not a new item.
    for w,h in [(390,844),(320,420)]:
      await page.set_viewport_size({"width":w,"height":h});await page.evaluate("(h)=>document.documentElement.style.setProperty('font-size',h<500?'150%':'100%','important')",h)
      await bench.get_by_role("button",name="Все рабочие места").click()
      await bench.locator('[data-station="materials"]').click()
      supply=bench.locator('[data-recipe220="washed_rag_wrap"]');await supply.scroll_into_view_if_needed()
      await measure(supply.locator('[data-goods-code="rags"]').first,"provision_catalog", "rags",w,h)
      await supply.click()
      mat=bench.locator('.recipe220-detail [data-goods-code="rags"]').first
      await measure(mat,"provision_detail","rags",w,h)
      await mat.scroll_into_view_if_needed();await page.screenshot(path=str(out/f"{w}x{h}-rags-provision.png"))
      await bench.get_by_role("button",name="Назад",exact=False).click()
    # All six actual station IDs must use accepted standalone artwork; fail the
    # new images deliberately and retain the distinct previously working icons.
    await bench.get_by_role("button",name="Все рабочие места").click()
    station_urls=[]
    for sid,code in STATIONS041.items():
      img=bench.locator(f'[data-station="{sid}"] img');await img.evaluate('e=>e.decode()')
      src=await img.evaluate('e=>e.currentSrc');assert f'/art041-approved/{code}.webp' in src,src
      assert await img.evaluate('e=>[e.naturalWidth,e.naturalHeight]')==[512,512]
      station_urls.append(src)
    await page.screenshot(path=str(out/'stations041-short.png'))
    await page.set_viewport_size({'width':390,'height':844});await page.evaluate("document.documentElement.style.setProperty('font-size','100%','important')")
    await page.screenshot(path=str(out/'stations041.png'))
    await bench.locator('[data-station="book"]').click()
    blocked=[]
    async def block_station(route):
      blocked.append(route.request.url);await route.abort()
    for src in station_urls:await page.route(src,block_station)
    await bench.get_by_role("button",name="Все рабочие места").click()
    await page.wait_for_function("""()=>{const a=[...document.querySelectorAll('.workshop160-hotspot img')];return a.length===6&&a.every(i=>i.naturalWidth>0&&i.dataset.fallback)}""")
    station_fallbacks=await bench.locator('.workshop160-hotspot img').evaluate_all('a=>a.map(i=>i.currentSrc)')
    assert len(blocked)==6 and len(set(station_fallbacks))==6 and not set(station_fallbacks)&set(station_urls),(blocked,station_fallbacks)
    await page.screenshot(path=str(out/'stations041-network-fallback.png'))
    (out/'stations041.json').write_text(json.dumps(dict(exact=station_urls,failed=blocked,fallback=station_fallbacks),indent=2))
    # Confirm exact served payload and image-error fallback in a fresh bag mount.
    url_asset=next(row["src"] for row in results if row["code"]=="rags")
    response=await page.request.get(url_asset);assert response.ok
    assert hashlib.sha256(await response.body()).hexdigest()==RAGS_HASH
    manifest=json.loads((Path(__file__).resolve().parents[2]/'qa/art041/runtime-assets.json').read_text())['cells']
    by_code={row['code']:row for row in manifest}
    for code in ITEMS041:
      src=next(row['src'] for row in results if row['code']==code)
      resp=await page.request.get(src);assert resp.ok
      assert hashlib.sha256(await resp.body()).hexdigest()==by_code[code]['sha256'],code
    assert not errors,errors;assert not writes,writes;assert not assets,assets
    await ctx.close();await browser.close()
    browser=await open_browser(pw,os.environ["SHRON249_CHROME"])
    ctx,page=await page_for(browser,url,320,420,signed)
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("request",lambda r:writes.append(urlsplit(r.url).path) if r.method=="POST" and "/crafting/" in r.url else None)
    await ctx.route("**/art041-approved/rags.webp",lambda route:route.abort())
    await ctx.route("**/art041-approved/smith_hammer.webp",lambda route:route.abort())
    await page.goto(url,wait_until="domcontentloaded")
    await page.locator("footer.home button.bag").click();bag=page.locator(".ui096-inventory");await bag.wait_for()
    fallback=bag.locator('.pack-grid button').filter(has=page.locator('[data-goods-code="rags"]')).first.locator('[data-goods-code="rags"] img')
    await fallback.wait_for();await fallback.evaluate("e=>e.decode().catch(()=>{})")
    await page.wait_for_function("document.querySelector('.pack-grid [data-goods-code=\"rags\"] img')?.currentSrc.includes('rags.svg')")
    await fallback.evaluate("e=>e.decode()")
    hammer=bag.locator(f'.pack-grid [data-bag-item702="{base_ids["smith_hammer"]}"] .goods')
    await hammer.locator('.atlas-cell img').wait_for();old=await measure(hammer,"legacy_fallback","smith_hammer_fallback",320,420)
    assert old['atlas'] and abs(old['ratio'][0]-4)<.15 and abs(old['ratio'][1]-5)<.15,old
    await page.screenshot(path=str(out/"rags-network-fallback.png"))
    assert not errors,errors;assert not writes,writes
    await ctx.unroute_all(behavior="ignoreErrors");await ctx.close();await browser.close()
   assert await items_by_code(sessions,hero)==before and await rows_snapshot()==before_rows
   (out/"ratios.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
   assert sum(row["atlas"] for row in results)==5 # wild_game (4) + deliberately failed hammer (1)
   assert sum(row["code"]=="rags" for row in results)==8
   for row in results:
    if row["atlas"]:
      assert abs(row["ratio"][0]-4)<.15 and abs(row["ratio"][1]-5)<.15,row
    if row["code"] in ITEMS041|{"rags"}:assert f'/art041-approved/{row["code"]}.webp' in row["src"] and row["natural"]==[512,512] and not row["atlas"],row
    if row["code"]=="ember_brand":assert "/assets/0519/ember_brand.svg" in row["src"] and not row["atlas"],row
    if row["code"]=="marsh_crusher":assert "/assets/marsh_crusher-" in row["src"] and row["natural"]==[160,160] and not row["atlas"],row
    if row["code"] in variants:assert variants[row["code"]] in row["src"],row
   assert ITEMS041.issubset({row['code'] for row in results if row['where']=='bag'})
  finally:server.should_exit=True;await run

"""Signed old established resident, actual direct physical bench, separate screens."""
import json,os
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,HutRoom,Item,ItemCategory,ItemRarity
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,items_by_code

@pytest.mark.asyncio
@pytest.mark.parametrize("width,height,scale",[(390,844,100),(320,420,150)])
async def test_workbench_ux_r1_old_save(test_client,fresh_hut_per_test,monkeypatch,width,height,scale):
  if not os.environ.get("SHRON249_CHROME") or not os.environ.get("SHRON249_WORKSHOP_OUT"):pytest.skip("Isolated Chromium not configured")
  from playwright.async_api import async_playwright
  client,sessions=test_client
  monkeypatch.setattr(settings,"app_env","development");monkeypatch.setattr(settings,"bot_token","123456:TEST_BOT_TOKEN")
  hero,headers=await make_hero(client,sessions,roads=8,hp=85)
  signed=await signed_fixture(sessions,hero)
  async with sessions() as db:
    c=await db.get(Character,hero);room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==c.hut_id,HutRoom.room_code=="cellar_1"))
    room.is_unlocked=True;room.stations={"workbench":2}
    item=Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.WEAPON,template_code="knotted_cudgel",quantity=1,durability=18,max_durability=35,quality_score=47,rarity=ItemRarity.COMMON,genetics={"custom_name":"Испытательная дубина","stats":{"dmg_max":8},"materials":["dry_branch","bast"]})
    db.add(item);await db.flush();uid=str(item.id);await db.commit()
  before=await items_by_code(sessions,hero)
  monkeypatch.setattr(settings,"app_env","production")
  port=18819;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
  out=Path(os.environ["SHRON249_WORKSHOP_OUT"]);out.mkdir(exist_ok=True,parents=True);mark=f"{width}x{height}-{scale}"
  errors=[];assets=[];writes=[];screens=[]
  try:
   async with async_playwright() as pw:
    browser=await open_browser(pw,os.environ["SHRON249_CHROME"]);ctx,page=await page_for(browser,url,width,height,signed)
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("response",lambda r:assets.append([r.status,urlsplit(r.url).path]) if '/assets/' in r.url and r.status>=400 else None)
    page.on("request",lambda r:writes.append([urlsplit(r.url).path,r.post_data_json]) if r.method=="POST" and '/crafting/' in r.url else None)
    await page.goto(url,wait_until="domcontentloaded")
    if scale>100:await page.add_style_tag(content=f":root{{font-size:{scale}%!important}}")
    if height<500:
      shortcut=page.get_by_role("button",name="Спуститься в клеть");await shortcut.wait_for();await shortcut.click()
    else:await page.locator(".fixture.hatch_stand").click()
    await page.locator(".workshop button.workbench").wait_for()
    await page.wait_for_timeout(250)
    await page.screenshot(path=str(out/f"{mark}-room-first.png"))
    if height<500 and settings.enable_wisdom266:
      tip=page.locator('[data-wisdom266-pending="repair"]')
      await tip.wait_for()
      assert await tip.get_attribute("data-wisdom702-compact")=="true"
      await tip.get_by_role("button",name="Совет: Ремонт").click()
      await tip.get_by_role("button",name="Свернуть подсказку").click()
      assert await tip.get_attribute("data-wisdom702-compact")=="true"
    await page.locator(".workshop button.workbench").click()
    bench=page.get_by_role("dialog",name="Верстак",exact=False)
    async def state(name,pic=True):
      await bench.locator(f':scope[data-workbench-r1="{name}"]').wait_for()
      await page.wait_for_timeout(100)
      assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
      bad=await bench.evaluate("""e=>[e,...e.querySelectorAll('.inv081-bench-scroll,.recipe220-detail,.recipe220-grid,.recipe220-ingredients,.inv080-repair-body,.workbench702-action-dock')].filter(x=>x.getBoundingClientRect().height>0&&x.scrollWidth>x.clientWidth+3).map(x=>[x.className,x.scrollWidth,x.clientWidth])""")
      assert not bad,bad
      if pic:await page.screenshot(path=str(out/f"{mark}-{name}-{len(screens)}.png"))
      screens.append(name)
    await state("catalog")
    assert await bench.locator('[data-first-bench-lesson220]').count()==0
    assert await bench.locator('[data-workshop702-scene="hero"]').count()==1
    assert await bench.locator('.workshop160-hotspot').count()==0
    card=bench.locator('[data-recipe220^="knotted_cudgel:dry_branch,bast"]').first
    await card.wait_for()
    # untouched entrance: prove standard screen has real recipe art and repair rail within view
    if height>=700:
      first=await card.bounding_box();assert first["y"]+first["height"]<=height,first
      p=await bench.get_by_role("button",name="Починка · 1").bounding_box();assert p["y"]+p["height"]<=height,p
    await page.screenshot(path=str(out/f"{mark}-default-no-dismiss.png"))
    await bench.locator('[data-recipe220][data-ready="false"]:has([data-missing="true"])').first.click()
    await state("recipe")
    assert not await bench.locator('[data-workshop702-scene], [data-recipe-catalog220], [data-first-bench-lesson220]').count()
    btn=bench.get_by_role("button",name="Смастерить предмет")
    assert await btn.is_disabled()
    assert await btn.evaluate("e=>{const r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.height>=44}")
    assert "Не хватает" in await bench.inner_text()
    await bench.get_by_role("button",name="Отслеживать рецепт").click()
    await bench.get_by_role("button",name="Закрыть",exact=True).click();await bench.wait_for(state="hidden")
    await page.locator(".workshop button.workbench").click()
    await state("recipe")
    assert await bench.get_by_role("button",name="Не отслеживать").count()==1
    await bench.get_by_role("button",name="Не отслеживать").click()
    await bench.get_by_role("button",name="Назад",exact=False).click();await state("catalog",False)
    await bench.get_by_role("button",name="Все рабочие места",exact=False).click();await state("stations")
    icons=await bench.locator(".workshop160-hotspot img").evaluate_all("es=>es.map(x=>x.src)")
    assert len(icons)==len(set(icons))==6
    await bench.locator('[data-station="anvil"]').click();await state("catalog",False)
    assert "Кузнец" in await bench.inner_text() or "Кузнеч" in await bench.inner_text()
    await bench.get_by_role("button",name="Все рабочие места",exact=False).click();await state("stations",False)
    await bench.get_by_role("button",name="Помощь по ремеслу").click();await state("lesson")
    assert await bench.locator('[data-first-bench-lesson220="repeat"]').count()==1 and not await bench.locator('[data-recipe-catalog220]').count()
    await bench.locator('[data-lesson220-select]').click()
    await bench.locator('[data-lesson220-craft]').click();await state("recipe")
    assert await btn.is_enabled()
    assert not writes,writes
    async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/crafting/craft") as pending:await btn.click()
    r=await pending.value;assert r.ok,await r.text();result=await r.json();assert result["result"]["outcome"]=="SUCCESS"
    await state("receipt")
    assert await bench.get_by_text("Готово · в рюкзаке",exact=False).count()>0
    await bench.get_by_role("button",name="Все рабочие места",exact=False).click();await state("stations",False)
    await bench.locator('[data-station="grindstone"]').click();await state("repair")
    assert not await bench.locator('[data-recipe-catalog220],[data-first-bench-lesson220]').count()
    repair=bench.get_by_role("region",name="Ремонт снаряжения")
    await repair.get_by_role("button",name="Испытательная дубина",exact=True).click()
    assert "нужно 1" in await repair.get_by_role("list",name="Цена полной починки").inner_text()
    await repair.locator(".repair249-known > summary").click()
    await repair.get_by_role("region",name="Паспорт вещи").wait_for()
    await repair.locator(".repair249-known > summary").click()
    fix=repair.get_by_role("button",name="Починить",exact=True)
    await fix.scroll_into_view_if_needed()
    async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/crafting/maintain") as pending:await fix.click()
    r=await pending.value;assert r.ok,await r.text()
    await repair.get_by_text("Прочность восстановлена",exact=False).wait_for()
    assert not errors,errors
    assert not assets,assets
    await ctx.unroute_all(behavior="ignoreErrors");await ctx.close();await browser.close()
   after=await items_by_code(sessions,hero)
   assert before["dry_branch"]-after["dry_branch"]==1 and before["bast"]-after["bast"]==2
   assert after["knotted_cudgel"]-before["knotted_cudgel"]==1
   async with sessions() as db:
    fixed=await db.get(Item,__import__("uuid").UUID(uid));assert fixed.durability==35 and fixed.quality_score==47
   (out/f"{mark}.json").write_text(json.dumps(dict(viewport=[width,height],font=scale,screens=screens,old_uuid=uid,real_craft=1,real_repair=1,error_count=len(errors),asset_errors=assets),ensure_ascii=False,indent=2))
  finally:
   server.should_exit=True;await run

@pytest.mark.asyncio
async def test_workbench_ux_r1_readonly_matrix(test_client,fresh_hut_per_test,monkeypatch):
  if not os.environ.get("SHRON249_CHROME") or not os.environ.get("SHRON249_WORKSHOP_OUT"):pytest.skip("Isolated Chromium not configured")
  from playwright.async_api import async_playwright
  client,sessions=test_client
  monkeypatch.setattr(settings,"app_env","development");monkeypatch.setattr(settings,"bot_token","123456:TEST_BOT_TOKEN")
  hero,headers=await make_hero(client,sessions,roads=8,hp=85);signed=await signed_fixture(sessions,hero)
  async with sessions() as db:
    c=await db.get(Character,hero);room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==c.hut_id,HutRoom.room_code=="cellar_1"))
    room.is_unlocked=True;room.stations={"workbench":2}
    item=Item(owner_char_id=hero,hut_id=c.hut_id,category=ItemCategory.WEAPON,template_code="knotted_cudgel",quantity=1,durability=18,max_durability=35,quality_score=47,rarity=ItemRarity.COMMON,genetics={"custom_name":"Испытательная дубина","stats":{"dmg_max":8},"materials":["dry_branch","bast"]})
    db.add(item);await db.commit()
  before=await items_by_code(sessions,hero)
  monkeypatch.setattr(settings,"app_env","production")
  port=18819;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
  out=Path(os.environ["SHRON249_WORKSHOP_OUT"]);out.mkdir(exist_ok=True,parents=True)
  errors=[];writes=[];proof=[]
  sizes=[(320,568,100),(360,640,100),(375,667,100),(390,844,100),(412,915,100),(430,932,100),(320,420,150),(320,420,200),(430,430,200)]
  try:
   async with async_playwright() as pw:
    browser=await open_browser(pw,os.environ["SHRON249_CHROME"]);ctx,page=await page_for(browser,url,390,844,signed)
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("request",lambda r:writes.append(urlsplit(r.url).path) if r.method=="POST" and '/crafting/' in r.url else None)
    await page.goto(url,wait_until="domcontentloaded")
    await page.locator(".fixture.hatch_stand").click();await page.locator(".workshop button.workbench").click()
    bench=page.get_by_role("dialog",name="Верстак",exact=False)
    await bench.locator('[data-recipe220]').first.wait_for()
    async def fit(size,stage,target,sticky=False):
      w,h,font=size;await page.set_viewport_size({"width":w,"height":h})
      await page.evaluate("(s)=>document.documentElement.style.setProperty('font-size',s+'%','important')",font)
      await page.wait_for_timeout(120)
      if stage in ("catalog","recipe"):
        await bench.locator(".inv081-bench-scroll").evaluate("e=>e.scrollTop=0")
      if stage=="catalog" and size in [(390,844,100),(320,420,150),(320,420,200)]:
        await page.screenshot(path=str(out/f"default-{w}x{h}-{font}.png"))
        if font<=150:
          first=await bench.locator('[data-recipe220] .ui096-item-art').first.bounding_box()
          assert first["y"]<h,(size,first)
      if stage=="recipe" and h<=500:
        reason=bench.locator(".wb-r1-dock-reason")
        rb=await reason.bounding_box()
        assert rb and rb["y"]>=0 and rb["y"]+rb["height"]<=h,(size,rb)
      assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
      bad=await bench.evaluate("""e=>[e,...e.querySelectorAll('.inv081-bench-scroll,.recipe220-detail,.recipe220-grid,.recipe220-ingredients,.inv080-repair-body,.workbench702-action-dock,.workshop702-scene')].filter(x=>x.getBoundingClientRect().height>0&&x.scrollWidth>x.clientWidth+3).map(x=>[x.className,x.scrollWidth,x.clientWidth])""")
      assert not bad,(stage,size,bad)
      if not sticky:await target.scroll_into_view_if_needed()
      hit=await target.evaluate("""e=>{const r=e.getBoundingClientRect();return {x:r.left,y:r.top,w:r.width,h:r.height,viewportW:innerWidth,viewportH:innerHeight,ok:r.left>=-1&&r.right<=innerWidth+1&&r.top>=-1&&r.bottom<=innerHeight+1&&r.width>=40&&r.height>=40}}""")
      assert hit["ok"],(stage,size,hit)
      proof.append(dict(stage=stage,size=size,action=hit))
      if size in [(320,568,100),(390,844,100),(430,932,100),(320,420,150),(320,420,200)]:
        await page.screenshot(path=str(out/f"matrix-{stage}-{w}x{h}-{font}.png"))
    for size in sizes:await fit(size,"catalog",bench.get_by_role("button",name="Починка · 1"))
    await page.set_viewport_size({"width":390,"height":844});await page.evaluate("document.documentElement.style.fontSize='100%'")
    await bench.locator('[data-recipe220][data-ready="false"]:has([data-missing="true"])').first.click()
    cta=bench.get_by_role("button",name="Смастерить предмет");await cta.wait_for()
    assert await cta.is_disabled()
    for size in sizes:await fit(size,"recipe",cta,sticky=True)
    await bench.get_by_role("button",name="Назад",exact=False).click()
    await bench.get_by_role("button",name="Починка · 1").first.click()
    repair=bench.get_by_role("region",name="Ремонт снаряжения");fix=repair.get_by_role("button",name="Починить",exact=True)
    await fix.wait_for()
    for size in sizes:await fit(size,"repair",fix)
    await bench.get_by_role("button",name="Все рабочие места",exact=False).click()
    await bench.locator(".workshop160-hotspot").first.wait_for()
    icons=await bench.locator(".workshop160-hotspot img").evaluate_all("es=>es.map(x=>x.src)")
    assert len(icons)==len(set(icons))==6
    for size in sizes:await fit(size,"stations",bench.locator('[data-station="book"]'))
    # deliberate loss of all six ORIGINAL icons on a new mounted station page
    await bench.locator('[data-station="book"]').click()
    blocked=[]
    async def fail_icon(route):
      blocked.append(route.request.url);await route.abort()
    for ico in icons:await page.route(ico,fail_icon)
    await page.set_viewport_size({"width":390,"height":844});await page.evaluate("document.documentElement.style.fontSize='100%'")
    await bench.get_by_role("button",name="Все рабочие места",exact=False).click()
    await page.wait_for_function("""()=>{const es=[...document.querySelectorAll('.workshop160-hotspot img')];return es.length===6&&es.every(x=>x.complete&&x.naturalWidth>0&&x.dataset.fallback==='1')}""")
    fallback=await bench.locator(".workshop160-hotspot img").evaluate_all("es=>es.map(x=>x.src)")
    assert len(blocked)==6 and len(fallback)==len(set(fallback))==6 and not set(fallback)&set(icons),(blocked,fallback)
    await page.screenshot(path=str(out/"matrix-stations-six-icon-failures.png"))
    assert not writes,writes;assert not errors,errors
    await ctx.unroute_all(behavior="ignoreErrors");await ctx.close();await browser.close()
   assert await items_by_code(sessions,hero)==before
   (out/"readonly-matrix.json").write_text(json.dumps(dict(states=proof,distinct_original=icons,distinct_fallback=fallback,deliberate_blocked=len(blocked),crafting_writes=writes,pageerrors=errors),ensure_ascii=False,indent=2))
  finally:server.should_exit=True;await run

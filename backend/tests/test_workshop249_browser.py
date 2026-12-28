"""Directed native-workshop mobile acceptance; disposable signed hero, no real data."""
import os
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
@pytest.mark.parametrize("width,height",[(320,568),(390,844),(402,874),(430,932)])
async def test_workshop249_actual_price_and_same_item(test_client,fresh_hut_per_test,monkeypatch,width,height):
    chrome=os.environ.get("SHRON249_CHROME")
    if not chrome: pytest.skip("isolated Chromium executable not configured")
    from playwright.async_api import async_playwright
    out=Path(os.environ.get("SHRON249_WORKSHOP_OUT","/tmp/workshop249-proof"))
    out.mkdir(parents=True,exist_ok=True)
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"bot_token","123456:TEST_BOT_TOKEN")
    hero,headers=await make_hero(client,sessions,roads=8,hp=85)
    signed=await signed_fixture(sessions,hero)
    async with sessions() as db:
        char=await db.get(Character,hero)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True
        room.stations={"workbench":1}
        item=Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.WEAPON,template_code="knotted_cudgel",
                  quantity=1,durability=18,max_durability=35,quality_score=47,rarity=ItemRarity.COMMON,
                  genetics={"custom_name":"Испытательная дубина","stats":{"dmg_max":8},"materials":["dry_branch","bast"]})
        db.add(item);await db.flush();item_id=item.id;await db.commit()
    async def current():
        result=await client.get("/hut/snapshot",headers=headers)
        assert result.status_code==200,result.text
        return next(row for row in result.json()["me"]["inventory"] if row["id"]==str(item_id))
    receipt=await current()
    assert sum(receipt["repair_cost"].values())==1
    before=await items_by_code(sessions,hero)
    monkeypatch.setattr(settings,"app_env","production")
    port=18795;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    errors=[]
    try:
        async with async_playwright() as pw:
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,width,height,signed)
            page.on("pageerror",lambda e: errors.append(str(e)))
            await page.goto(url,wait_until="domcontentloaded")
            await page.locator(".fixture.hatch_stand").click()
            await page.locator(".workshop button.workbench").click()
            bench=page.get_by_role("dialog",name="Верстак",exact=False)
            if width==390:
                scene=bench.locator(".workshop160-scene")
                await scene.locator("img").first.evaluate("e=>e.decode()")
                await page.screenshot(path=str(out/f"{width}-stations.png"))
                await bench.locator(".workshop160-hotspot[data-station=book]").click()
                recipe=bench.locator('[data-recipe220="knotted_cudgel:dry_branch,bast,"]').first
                # Actual catalog card key may have a trailing empty catalyst slot.
                if not await recipe.count():recipe=bench.locator('[data-recipe220^="knotted_cudgel:dry_branch,bast"]').first
                await recipe.wait_for()
                await recipe.scroll_into_view_if_needed()
                await page.screenshot(path=str(out/f"{width}-catalog.png"))
                await recipe.click()
                recipe_detail=bench.get_by_role("region",name="Выбранный рецепт")
                await recipe_detail.wait_for()
                assert await recipe_detail.get_by_role("list",name="Материалы").locator("li").count()==2
                assert await recipe_detail.get_by_role("button",name="Смастерить предмет").count()==1
                await page.screenshot(path=str(out/f"{width}-recipe.png"))
                await bench.get_by_role("button",name="Рабочие места",exact=False).click()
                assert await items_by_code(sessions,hero)==before
            await bench.locator(".workshop160-hotspot[data-station=grindstone]").click()
            repair=bench.get_by_role("region",name="Ремонт снаряжения")
            await repair.get_by_role("button",name="Испытательная дубина",exact=True).click()
            price=repair.get_by_role("list",name="Цена полной починки")
            await price.wait_for()
            assert await price.locator("li").count()==1
            assert "нужно 1" in await price.inner_text()
            comparison=repair.get_by_role("region",name="Сравнить с изготовлением новой вещи")
            await comparison.wait_for()
            assert "лыка" in (await comparison.inner_text()).casefold()
            assert "сук" in (await comparison.inner_text()).casefold()
            assert "Урон до 8" in await repair.inner_text()
            assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            await price.scroll_into_view_if_needed()
            await page.screenshot(path=str(out/f"{width}-repair.png"))
            await comparison.scroll_into_view_if_needed()
            await page.screenshot(path=str(out/f"{width}-comparison.png"))
            assert await items_by_code(sessions,hero)==before
            async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/crafting/maintain") as pending:
                await repair.get_by_role("button",name="Починить",exact=True).click()
            response=await pending.value;assert response.ok,await response.text()
            await repair.get_by_text("Прочность восстановлена",exact=False).wait_for()
            await page.screenshot(path=str(out/f"{width}-after.png"))
            assert not errors,errors
            await ctx.close();await browser.close()
        monkeypatch.setattr(settings,"app_env","development")
        fixed=await current()
        assert fixed["durability"]==35 and receipt["id"]==fixed["id"]
        assert fixed["genetics"]==receipt["genetics"] and fixed["rarity"]==receipt["rarity"] and fixed["quality_score"]==receipt["quality_score"]
        after=await items_by_code(sessions,hero)
        for code,qty in receipt["repair_cost"].items(): assert before[code]-after[code]==qty
    finally:
        server.should_exit=True
        await run

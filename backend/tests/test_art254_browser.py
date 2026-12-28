"""Directed native browser art acceptance, no real players or production I/O.
Ten prior items seeded on a disposable signed hero. No claim of natural loot.
Actual bag, workshop recipe/repair and one repair-result UI use native DTOs.
"""
import os
from pathlib import Path
from copy import deepcopy
from urllib.parse import urlsplit
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character,HutRoom,Item,ItemCategory,ItemRarity
from app.domains.world import relic252
from app.domains.crafting import equipment160 as e
from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,items_by_code
IDS=("160_gate_knocker","160_last_thaw","160_quiet_step","160_reed_coat","160_second_voice","160_third_rooster","250_axe","250_boots","250_shield","250_ward")

@pytest.mark.asyncio
async def test_native_250_inventory_and_repair(test_client,fresh_hut_per_test,monkeypatch):
    chrome=os.environ.get("SHRON254_CHROME")
    if not chrome: pytest.skip("isolated Chromium executable not configured")
    from playwright.async_api import async_playwright
    out=Path(os.environ.get("SHRON254_ART_OUT","/tmp/art254-native"));out.mkdir(parents=True,exist_ok=True)
    c,dbs=test_client
    for name,value in (("app_env","development"),("bot_token","123456:TEST_BOT_TOKEN"),("enable_relic252",True),("enable_equipment160",True)):
        monkeypatch.setattr(settings,name,value)
    hero,headers=await make_hero(c,dbs,roads=8,hp=85)
    signed=await signed_fixture(dbs,hero)
    cfg=game_data_manager.current
    names={}
    async with dbs() as db:
        char=await db.get(Character,hero)
        raw=deepcopy(char.narrative)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True;room.stations={"workbench":3}
        for code in IDS:
            if code.startswith("250_"):
                d=relic252.DATA[code];base=cfg.recipes_riddles.recipes[d["base"]]
                item=relic252.new_item(char,code,base)
                relic252.mutable(raw)["claims"][code]=str(item.id)
                names[code]=d["name"]
                if code=="250_ward":
                    item.equipped_slot=d["slot"]
                    for _ in range(3):relic252.trigger(char,item)
            else:
                d=e.rows(cfg)[code];base=cfg.recipes_riddles.recipes[d.base]
                item=Item(owner_char_id=hero,hut_id=char.hut_id,template_code=d.base,
                    category=ItemCategory(base.category),quantity=1,quality_score=60,rarity=ItemRarity(e.STORAGE[d.rarity]),
                    durability=d.durability,max_durability=d.durability,genetics=e._genetics(d,base))
                names[code]=d.name
            item.durability=item.max_durability-1
            db.add(item)
        char.narrative=raw
        for mat in ("iron_strip","rusty_nails","bast","dry_branch","rags","ash_dust","marsh_ore","rawhide_strap"):
            db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code=mat,quantity=40))
        await db.commit()
    async def inventory():
        r=await c.get("/hut/snapshot",headers=headers);assert r.status_code==200,r.text
        return {i["equipment160"]["id"]:i for i in r.json()["me"]["inventory"] if i.get("equipment160") and i["equipment160"]["id"] in IDS}
    initial=await inventory();assert set(initial)==set(IDS)
    assert all(r["repair_cost"] for r in initial.values())
    before=await items_by_code(dbs,hero)
    monkeypatch.setattr(settings,"app_env","production")
    port=18794;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    errors=[];bad=[]
    try:
        async with async_playwright() as pw:
            width=int(os.environ.get("SHRON254UI_WIDTH","390"));height={320:568,390:844,402:874,430:932}[width]
            browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,width,height,signed)
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.on("response",lambda r:bad.append([r.status,urlsplit(r.url).path]) if "/assets/" in r.url and r.status>=400 else None)
            await page.goto(url,wait_until="domcontentloaded")
            async def exact_icon(locator,code):
                pic=locator.locator(".goods .socket img").first
                await pic.scroll_into_view_if_needed()
                await pic.evaluate("i=>i.decode()")
                assert (await pic.get_attribute("src")).endswith("/assets/items250-private/"+code+".webp")
                assert await pic.evaluate("i=>i.naturalWidth===256&&i.naturalHeight===256")
            await page.locator("footer.home button.bag").click()
            bag=page.locator("[data-inventory101]");await bag.wait_for()
            all_art=bag.get_by_role("button",name="Все вещи",exact=True).locator("img.navigation217-art")
            sort_art=bag.get_by_role("button",name="Порядок предметов",exact=True).locator("img[data-art220=compare]")
            for image in (all_art,sort_art):
                await image.wait_for()
                await image.evaluate("i=>i.decode()")
                assert await image.evaluate("i=>i.naturalWidth>0")
            for code in IDS:
                btn=bag.get_by_role("button",name=names[code]+" ×1",exact=True)
                await exact_icon(btn,code)
            await page.screenshot(path=str(out/"all-ten-bag.png"))
            await bag.get_by_role("button",name="Закрыть",exact=True).click()
            await page.locator(".fixture.hatch_stand").click()
            await page.locator(".workshop button.workbench").click()
            bench=page.get_by_role("dialog",name="Верстак",exact=False)
            await bench.locator(".workshop160-hotspot[data-station=grindstone]").click()
            repair=bench.get_by_role("region",name="Ремонт снаряжения")
            for code in IDS:
                button=repair.get_by_role("button",name=names[code],exact=True)
                await exact_icon(button,code)
                await button.click()
                await exact_icon(repair.locator(".inv080-repair-art"),code)
                assert await button.get_attribute("aria-pressed")=="true"
                assert await button.evaluate("e=>e.classList.contains('repair254-tile')&&getComputedStyle(e).overflow==='hidden'")
                if await page.locator("html[data-ui257-art=true]").count():
                    assert await button.evaluate("e=>getComputedStyle(e,'::before').borderImageSource.includes('slot_selected.webp')")
                    assert await button.evaluate("e=>[...e.querySelectorAll('.rarity160-frame')].every(x=>getComputedStyle(x).display==='none')")
                full=repair.locator(".repair254-summary .goods-label")
                assert names[code] in await full.inner_text()
                assert await full.evaluate("e=>e.scrollWidth<=e.clientWidth+1&&e.scrollHeight<=e.clientHeight+1")
                assert await repair.locator(".repair254-summary").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
                assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                quote=repair.get_by_role("list",name="Цена полной починки")
                assert await quote.count()==1
                assert await quote.locator("li").count()==len(initial[code]["repair_cost"])
            await page.screenshot(path=str(out/"all-ten-repair.png"))
            assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            # Repair one authored 250A row through the actual API; verify the
            # result no longer regresses to the base-model icon.
            target_code="160_gate_knocker"
            await repair.get_by_role("button",name=names[target_code],exact=True).click()
            async with page.expect_response(lambda r:r.request.method=="POST" and urlsplit(r.url).path=="/crafting/maintain") as pending:
                await repair.get_by_role("button",name="Починить",exact=True).click()
            response=await pending.value;assert response.ok,await response.text()
            result=repair.locator(".inv080-repair-success");await result.wait_for()
            await exact_icon(result,target_code)
            await page.screenshot(path=str(out/"variant-repair-result.png"))
            assert not errors,errors
            assert not bad,bad
            await ctx.close();await browser.close()
        monkeypatch.setattr(settings,"app_env","development")
        final=await inventory();assert final[target_code]["id"]==initial[target_code]["id"]
        assert final[target_code]["durability"]==final[target_code]["max_durability"]
        assert all(final[i]["durability"]==initial[i]["durability"] for i in IDS if i!=target_code)
        after=await items_by_code(dbs,hero)
        for mat,quantity in initial[target_code]["repair_cost"].items():assert before[mat]-after[mat]==quantity
    finally:
        server.should_exit=True
        await run

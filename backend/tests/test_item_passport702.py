"""Actual signed synthetic PostgreSQL owner projection; no prefilled history."""
import uuid
from sqlalchemy import select
from app.models.game import Character, Item, ItemCategory
from .test_package5_integration import test_client, fresh_hut_per_test
from .test_mire060 import make_hero
import pytest

pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")

async def test_unknown_history_and_owner_guard(test_client,monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings,"app_env","development")
    cid,h=await make_hero(*test_client,arm=False)
    cid2,h2=await make_hero(*test_client,arm=False)
    client,sessions=test_client
    async with sessions() as db:
        ch=await db.get(Character,cid)
        armor=Item(owner_char_id=cid,hut_id=ch.hut_id,template_code="bast_lapti",category=ItemCategory.ARMOR,quantity=1,durability=4,max_durability=10,genetics={"materials":["bast"],"secret":"private"})
        db.add(armor);await db.flush();iid=armor.id;await db.commit()
    endpoint=f"/crafting/item-passport/{iid}"
    res=await client.get(endpoint,headers=h)
    assert res.status_code==200,res.text
    assert res.headers["cache-control"]=="private, no-store"
    assert res.json()=={"itemId":str(iid),"history":None,"propertyNotice":None}
    assert (await client.get(endpoint,headers=h2)).status_code==404
    assert (await client.get(f"/crafting/item-passport/{uuid.uuid4()}",headers=h)).status_code==404
    async with sessions() as db:
        row=await db.get(Item,iid)
        assert row.genetics=={"materials":["bast"],"secret":"private"} and row.durability==4

    # Corrupted legacy fact containers do not leak arbitrary objects or break GET.
    async with sessions() as db:
        row=await db.get(Item,iid)
        row.template_code="knotted_cudgel";row.category=ItemCategory.WEAPON
        row.genetics={"cudgel266":{"origin":{"secret":"hidden"},"history":{"secret":"hidden"},"trait":{}}}
        await db.commit()
    malformed=await client.get(endpoint,headers=h)
    assert malformed.status_code==200,malformed.text
    assert malformed.json()["history"]["history"]==[]
    assert malformed.json()["history"]["origin"]=="Происхождение не записано"
    assert "secret" not in malformed.text and malformed.json()["propertyNotice"] is None

@pytest.mark.parametrize("w,height,scale",[(320,568,100),(390,844,100),(320,430,200)])
async def test_item_passport_signed_mobile(test_client,monkeypatch,w,height,scale):
    import os
    from pathlib import Path
    chrome=os.environ.get("SHRON246_CHROME")
    if not chrome:pytest.skip("Isolated Chromium executable not configured")
    from playwright.async_api import async_playwright
    from .test_buffy246_browser import open_browser,page_for,start_server,signed_fixture
    from app.core.config import settings
    from app.domains.crafting import cudgel266 as c
    from app.models.game import HutRoom, ItemRarity
    monkeypatch.setattr(settings,"bot_token","123456:TEST_BOT_TOKEN")
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_cudgel266",True)
    monkeypatch.setattr(settings,"enable_cudgel266_new_naming",True)
    monkeypatch.setattr(settings,"fate201_secret","test-only-private-passport702-fate-secret")
    client,sessions=test_client
    cid,h=await make_hero(client,sessions,roads=8,hp=85)
    signed=await signed_fixture(sessions,cid)
    ids=[]
    async with sessions() as db:
        char=await db.get(Character,cid)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True;room.stations={"workbench":3}
        char.unlocked_recipes=["knotted_cudgel"]
        for name in ("Паспортная дубина","Донор"):
            row=Item(id=uuid.uuid4(),owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.WEAPON,template_code="knotted_cudgel",quantity=1,durability=12,max_durability=35,quality_score=44,rarity=ItemRarity.COMMON,genetics={"custom_name":name,"stats":{"dmg_min":5,"dmg_max":9},"materials":["dry_branch","bast"],"cudgel266":{"schema":1,"origin":"Сделана у верстака","author":"Испытатель","uses":[{"kind":"Бой на тропе","context":f"directed:{i}"} for i in range(3)],"repairs":1,"breaks":1,"opponents":{"Лесной зверь":3},"experienceUnits":80,"counts":{"ordinary":3},"visited":{"Чернолесье":3},"history":[{"kind":"Ремонт","at":1760000000,"before":3,"after":12}]}})
            ids.append(str(row.id));db.add(row)
        db.add(Item(owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code="bog_amber",quantity=3))
        await db.commit()
    async def get():return (await client.get("/crafting/legacy266",headers=h)).json()
    async def command(action,i,parts=()):
        return await client.post("/crafting/legacy266",headers=h,json=dict(action=action,itemId=i,partIds=list(parts),version=(await get())["version"],requestId=str(uuid.uuid4()),confirm=True))
    donated=await command("donate",ids[1]);assert donated.status_code==200,donated.text
    named=await command("upgrade",ids[0],[donated.json()["result"]["partId"]]);assert named.status_code==200,named.text
    assert (await client.get(f"/crafting/item-passport/{ids[0]}",headers=h)).json()["propertyNotice"]
    monkeypatch.setattr(settings,"app_env","production")
    port=18796;url=f"http://127.0.0.1:{port}";server,run=await start_server(port)
    out=Path(os.environ["SHRON246_UI_OUT"]);out.mkdir(parents=True,exist_ok=True)
    errors=[]
    try:
      async with async_playwright() as pw:
        browser=await open_browser(pw,chrome);ctx,page=await page_for(browser,url,w,height,signed)
        page.on("pageerror",lambda e:errors.append(str(e)))
        async def pick():
            await page.locator("footer.home button.bag").click()
            bag=page.locator("[data-inventory101]");await bag.wait_for()
            await bag.get_by_role("button",name="Суковатая дубина · Слышит пустоты ×1",exact=True).click()
            p=bag.locator("[data-passport702=owner]");await p.wait_for()
            return p
        await page.goto(url,wait_until="domcontentloaded");await page.evaluate("(scale)=>document.documentElement.style.fontSize=scale+'%'",scale);p=await pick()
        await p.locator("[data-passport-notice702]").wait_for()
        await p.locator("[data-passport-notice702]").scroll_into_view_if_needed()
        assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        await page.screenshot(path=str(out/f"{w}-{height}-{scale}-property-notice.png"))
        await p.get_by_role("button",name="Понятно").click()
        await p.get_by_role("button",name="История",exact=True).click()
        await p.get_by_text("Изготовитель: Испытатель").wait_for()
        await p.locator(".passport702-ledger").scroll_into_view_if_needed()
        await page.screenshot(path=str(out/f"{w}-{height}-{scale}-history.png"))
        assert await p.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        await page.reload(wait_until="domcontentloaded");p=await pick()
        await p.get_by_text("Доступные боевые карты",exact=False).wait_for()
        await p.get_by_role("button",name="История",exact=True).click()
        await p.get_by_text("Изготовитель: Испытатель").wait_for()
        assert await p.locator("[data-passport-notice702]").count()==0
        assert not errors,errors
        await ctx.close();await browser.close()
    finally:
      server.should_exit=True;await run

/** Signed mobile economics acceptance; uses real API and a disposable UI database only. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";

const width=Number(process.argv[2]||390), height={320:568,390:844}[width];
assert.ok(height);
const port=Number(process.env.SHRON_UI096_PORT||58677);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port, bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_ui096");
assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700960000+width,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try {
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json();
 const headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/ui096_seed.py",snapshot.me.id,String(width)],{stdio:"pipe"});
 // The existing seed provides ONLY rare unequipped gear. Add one genuinely
 // protected legacy item, two existing riddles and split nails for the trader.
 execFileSync("python",["-c",`
import asyncio,sys
from uuid import UUID
from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.models.game import Character,Item,ItemCategory,ItemRarity,User
assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT" and engine.url.host=="127.0.0.1" and engine.url.database=="shron_ui096" and not engine.url.query
async def main():
  async with AsyncSessionLocal() as db:
    char=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(Character.id==UUID(sys.argv[1]), User.tg_id==1700960000+int(sys.argv[2])))
    assert char
    db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,template_code="knotted_cudgel",category=ItemCategory.WEAPON,quantity=1,rarity=ItemRarity.COMMON,quality_score=50,durability=50,max_durability=50,genetics={"custom_name":"Реликвия рода","unique":True}))
    for code,name in [("riddle_cudgel","Береста старосты"),("riddle_bast_lapti","Береста лаптей")]:
      db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,template_code=code,category=ItemCategory.RIDDLE,quantity=1,genetics={"custom_name":name}))
    for qty in (2,6):
      db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,template_code="rusty_nails",category=ItemCategory.RESOURCE,quantity=qty,genetics={"custom_name":"Ржавые гвозди"}))
    await db.commit()
  await engine.dispose()
asyncio.run(main())
`,snapshot.me.id,String(width)],{stdio:"pipe"});
 const states=async()=>{const r=await api.get("/hut/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json();};
 const book=async()=>{const r=await api.get("/crafting/book",{headers});assert.ok(r.ok(),await r.text());return r.json();};
 const bagCount=(s,code)=>s.me.inventory.filter(x=>x.template_code===code&&x.category==="RESOURCE").reduce((n,x)=>n+x.quantity,0);
 const opening=await states();
 const oldBoot=opening.me.inventory.find(i=>i.template_code==="bast_lapti");
 assert.equal(Object.values(oldBoot.repair_cost).reduce((a,b)=>a+b,0),1);
 const protectedGear=opening.me.inventory.find(i=>i.name==="Реликвия рода");
 const rare=opening.me.inventory.find(i=>i.template_code==="hunter_spear");
 assert.equal(protectedGear.salvage_policy,"protected");assert.equal(rare.salvage_policy,"valuable");
 const denied=await api.post("/crafting/salvage",{headers,data:{item_id:protectedGear.id,confirm_valuable:true,version:(await book()).inventory_version}});
 assert.equal(denied.status(),409);
 const unconfirmed=await api.post("/crafting/salvage",{headers,data:{item_id:rare.id,version:(await book()).inventory_version}});
 assert.equal(unconfirmed.status(),409);
 const folder=process.env.SHRON_UI096_PROOF;if(folder)mkdirSync(folder,{recursive:true});
 browser=await chromium.launch({executablePath:process.env.CHROME||"/usr/bin/chromium",args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"reduce"});
 const page=await ctx.newPage(),errors=[],writes=[];
 page.setDefaultTimeout(20000);
 page.on("pageerror",e=>errors.push(e.message));
 page.on("request",r=>{if(new URL(r.url()).origin===origin&&r.method()==="POST")writes.push([new URL(r.url()).pathname,r.postDataJSON()])});
 await page.route("https://telegram.org/**",route=>route.fulfill({body:"",contentType:"application/javascript"}));
 await page.addInitScript(data=>{
  const mini={initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
  Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
  window.addEventListener("DOMContentLoaded",()=>{document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","12px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-bottom","21px")});
 },init.toString());
 const capture=async name=>{if(folder)await page.screenshot({path:folder+"/"+width+"-"+name+".png",animations:"disabled"});};
 const layout=async()=>{assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width)};
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 await page.locator(".fixture.hatch_stand").waitFor();
 await page.locator(".fixture.hatch_stand").click();
 await page.locator(".workshop button.workbench").waitFor();
 const bench=page.getByRole("dialog",{name:/^Верстак/});
 await page.locator(".workshop button.workbench").click();
 await bench.locator(".workshop160-hotspot[data-station=grindstone]").click();
 const repair=bench.getByRole("region",{name:"Ремонт снаряжения"});
 await repair.getByRole("button",{name:oldBoot.name,exact:true}).click();
 const ingredient=repair.locator(".ingredients li");
 assert.equal(await ingredient.count(),1);
 const [part,cost]=Object.entries(oldBoot.repair_cost)[0];
 const before=(await states());
 assert.match(await ingredient.innerText(),new RegExp("/ нужно "+cost+"$"));
 assert.ok(await repair.getByRole("region",{name:"Сравнить с изготовлением новой вещи"}).isVisible());
 assert.match(await repair.locator(".repair249-new-materials").innerText(),/Есть.*нужно/s);
 assert.ok((await ingredient.innerText()).includes(part==="bast"?"Лыко":"Сухой сук")||(await ingredient.innerText()).toLowerCase().includes("лыка"));
 await layout();await capture("repair");
 const repairAnswer=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/crafting/maintain"));
 await repair.getByRole("button",{name:"Починить",exact:true}).click();
 assert.equal((await repairAnswer).status(),200);
 const after=await states();
 assert.equal(after.me.inventory.find(i=>i.id===oldBoot.id).durability,oldBoot.max_durability);
 assert.equal(bagCount(before,part)-bagCount(after,part),cost);
 assert.equal(bagCount(before,"rags"),bagCount(after,"rags"));
 await repair.getByText(/Прочность восстановлена/).waitFor();
 console.log("REPAIR",width,oldBoot.durability,oldBoot.max_durability,oldBoot.repair_cost);
 await bench.locator(".workshop160-hotspot[data-station=tools]").click();
 const salvage=bench.getByRole("region",{name:"Разбор снаряжения"});
 await salvage.getByText(/Выбери ценную вещь/).waitFor();
 assert.equal(await salvage.locator('button[aria-pressed="true"]').count(),0);
 assert.equal(await salvage.getByRole("button",{name:/Реликвия рода/}).count(),0);
 assert.equal(await salvage.getByRole("button",{name:"На утиль",exact:true}).count(),0);
 await capture("rare-not-selected");
 await salvage.getByRole("button",{name:rare.name,exact:true}).click();
 await salvage.getByRole("button",{name:"На утиль",exact:true}).click();
 const warning=page.getByRole("dialog",{name:"Разобрать ценную вещь?",exact:true});
 await warning.getByText(/Редкий предмет восстановить нельзя/).waitFor();
 await capture("rare-confirm");
 const writesBefore=writes.length;
 await warning.getByRole("button",{name:"Отмена",exact:true}).click();
 assert.equal(writes.length,writesBefore);
 assert.ok((await states()).me.inventory.some(i=>i.id===rare.id));
 await salvage.getByRole("button",{name:"На утиль",exact:true}).click();
 const scrapAnswer=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/crafting/salvage"));
 await warning.getByRole("button",{name:"Разобрать редкую",exact:true}).click();
 const scrap=await scrapAnswer;assert.equal(scrap.status(),200,await scrap.text());
 assert.equal(scrap.request().postDataJSON().confirm_valuable,true);
 assert.ok(!(await states()).me.inventory.some(i=>i.id===rare.id));
 assert.ok((await states()).me.inventory.some(i=>i.id===protectedGear.id));
 console.log("SALVAGE",width,"no-default, protected, cancelled, confirmed");
 await bench.getByRole("button",{name:"Закрыть",exact:true}).click();
 await page.locator(".fixture.stairs").click();
 await page.locator(".fixture.hatch_stand").waitFor();
 const community=page.getByRole("dialog",{name:"Община",exact:true});
 await page.locator(".home .hut").click();
 await community.getByRole("button",{name:"Обмен",exact:true}).click();
 const trader=community.locator(".council097-duty");
 const riddleButton=trader.getByRole("button",{name:/Береста кованого тесака/});
 await riddleButton.waitFor();
 const prior=await states();
 const offer=prior.hut.peddler_stock.riddle_iron_cleaver;
 await capture("peddler");
 const tradeAnswer=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/hut/peddler/trade"));
 await riddleButton.click();
 const trade=await tradeAnswer;assert.equal(trade.status(),200,await trade.text());
 const paid=await states();
 assert.equal(paid.hut.peddler_stock.riddle_iron_cleaver.stock,offer.stock-1);
 assert.equal(bagCount(prior,offer.price_code)-bagCount(paid,offer.price_code),offer.price_qty);
 assert.equal(trade.request().postDataJSON().expected_day,prior.hut.day_number);
 assert.equal(trade.request().postDataJSON().expected_stock,offer.stock);
 const replay=await api.post("/hut/peddler/trade",{headers,data:trade.request().postDataJSON()});
 assert.equal(replay.status(),409);
 assert.equal((await states()).hut.peddler_stock.riddle_iron_cleaver.stock,offer.stock-1);
 await riddleButton.getByText(/Уже известно/).waitFor();assert.equal(await riddleButton.isEnabled(),false);
 await community.getByRole("button",{name:"Закрыть",exact:true}).click();
 await page.locator(".fixture.hatch_stand").click();await page.locator(".workshop button.workbench").waitFor();await page.locator(".workshop button.workbench").click();
 await bench.locator(".workshop160-hotspot[data-station=book]").click();
 await bench.locator(".bench-extra>summary").filter({hasText:/Береста/}).click();
 await bench.getByText("Береста: Береста кованого тесака",{exact:true}).waitFor();
 await bench.getByText("Береста: Береста старосты №1",{exact:true}).waitFor();
 await bench.getByText(/Морёный дуб держит рукоять/).waitFor();
 await layout();await capture("riddles");
 console.log("PEDDLER",width,"stock",offer.stock,"->",offer.stock-1,"debit",offer.price_qty,offer.price_code,"riddles",(await book()).riddles.length);
 assert.deepEqual(errors,[]);
 console.log("PASS",width);
} finally {await api.dispose();if(browser)await browser.close();}

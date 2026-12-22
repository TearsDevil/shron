/** Real signed mobile barter UI: only disposable PostgreSQL, no production. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";
const width=Number(process.argv[2]||390),height={320:568,390:844}[width];
assert.ok(height);
const port=Number(process.env.SHRON_UI096_PORT||58677);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port,bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_ui096");assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);assert.equal(process.env.APP_ENV,"development");
const clock=process.env.SHRON168_TEST_CLOCK;assert.ok(clock?.startsWith("/tmp/"));
const testDay=day=>{const date=new Date(Date.UTC(2026,11,8+2*(day-1),12));writeFileSync(clock,date.toISOString());};
testDay(43);
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700960000+width,first_name:"Ива"})});
init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try{
 assert.equal((await api.post('/__qa/peddler168/midnight')).status(),200);
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json(),headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/ui096_seed.py",snapshot.me.id,String(width)],{stdio:"pipe"});
 execFileSync("python",["-c",`
import asyncio,sys,time
from uuid import UUID
from sqlalchemy import select
from app.models.game import Character,Item,User
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import mire060
from app.domains.narrative import residents124
assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT" and engine.url.host=="127.0.0.1" and engine.url.database=="shron_ui096" and not engine.url.query
async def main():
 async with AsyncSessionLocal() as db:
  char=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(Character.id==UUID(sys.argv[1]),User.tg_id==1700960000+int(sys.argv[2])))
  assert char
  # Known Mire, existing elder endorsement; no production saves.
  raw=dict(char.narrative); raw["road_count"]=max(1,mire060.REGION["need"]);raw["road_flags"]=list(mire060.REGION.get("any",[]))
  raw[residents124.KEY]={"version":1,"people":{"elder":{"intro":"listen","accepted_at":0,"errand":"private","trusted":True}}}
  char.narrative=raw
  boots=await db.scalar(select(Item).where(Item.owner_char_id==char.id,Item.template_code=="bast_lapti"))
  boots.equipped_slot="BOOTS"
  await db.commit()
 await engine.dispose()
asyncio.run(main())
`,snapshot.me.id,String(width)],{stdio:"inherit"});
 const state=async()=>{const r=await api.get("/hut/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json();};
 let initial=await state();
 assert.equal(initial.hut.day_number,43);
 assert.equal(initial.hut.peddler_stock["160_firm_lapti"],undefined);
 assert.ok(initial.hut.peddler_stock.rusty_nails?.owned>=4);
 const folder=process.env.SHRON_UI096_PROOF;if(folder)mkdirSync(folder,{recursive:true});
 browser=await chromium.launch({executablePath:process.env.CHROME||"/usr/bin/chromium",args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"reduce",...(folder&&width===390&&process.env.SHRON168_RECORD==="1"?{recordVideo:{dir:folder,size:{width,height}}}:{})});
 const page=await ctx.newPage(),errors=[],writes=[];
 page.setDefaultTimeout(23000);page.on("pageerror",e=>errors.push(e.message));
 page.on("request",r=>{if(new URL(r.url()).origin===origin&&r.method()==="POST"&&r.url().endsWith("/hut/peddler/trade"))writes.push(r.postDataJSON());});
 await page.route("https://telegram.org/**",route=>route.fulfill({body:"",contentType:"application/javascript"}));
 await page.addInitScript(data=>{
   const mini={initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
   Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
   window.addEventListener("DOMContentLoaded",()=>{document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","12px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-bottom","21px")});
 },init.toString());
 const capture=async name=>{
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
   const invalid=await page.locator(".peddler168, .peddler168-detail, .world163-material-card[open]").evaluateAll(es=>es.filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>[e.className,e.scrollWidth,e.clientWidth]));
   assert.deepEqual(invalid,[]);
   if(folder){await page.screenshot({path:folder+"/"+width+"-"+name+".png",animations:"disabled"});if(width===390&&process.env.SHRON168_RECORD==="1")await page.waitForTimeout(1300);}
 };
 const openShop=async()=>{
   await page.locator(".home .hut").waitFor();await page.locator(".home .hut").click();
   await page.getByRole("dialog",{name:"Община",exact:true}).getByRole("button",{name:"Обмен",exact:true}).click();
   await page.getByRole("region",{name:"Лавка коробейника",exact:true}).waitFor();
 };
 const shop=page.getByRole("region",{name:"Лавка коробейника",exact:true});
 const detail=code=>shop.locator('[data-peddler168-detail="'+code+'"]');
 const pick=async code=>{await shop.locator('[data-peddler168-offer="'+code+'"]').click();await detail(code).waitFor();};
 const back=()=>shop.getByRole("button",{name:"‹ Все предложения",exact:true}).click();
 await page.goto(origin,{waitUntil:"domcontentloaded"});await openShop();await capture("01-lavka");
 // Verified shortfall on existing amber quote.
 const poor="bog_amber";assert.ok(initial.hut.peddler_stock[poor].owned<initial.hut.peddler_stock[poor].price_qty);
 await pick(poor);
 const bad=detail(poor);
 assert.equal(await bad.locator("[data-peddler168-shortage]").innerText(),String(initial.hut.peddler_stock[poor].price_qty-initial.hut.peddler_stock[poor].owned));
 assert.equal(await bad.locator("[data-peddler168-buy]").isEnabled(),false);
 await capture("02-nedostacha");
 await bad.locator("[data-peddler168-source]").click();
 const source=page.getByRole("dialog",{name:/^Материал:/});
 await source.getByText("Где добыть?",{exact:true}).waitFor();await source.locator(".material160-info").waitFor();
 await capture("03-istochnik");
 await source.getByRole("button",{name:"Назад к лавке",exact:true}).click();
 await bad.getByRole("button",{name:"Отслеживать материалы",exact:true}).click();
 await bad.getByRole("button",{name:"Не отслеживать",exact:true}).waitFor();
 assert.equal(writes.length,0);await capture("04-tracking");
 await back();await pick("rusty_nails");const good=detail("rusty_nails");
 const old=await state(),quote=old.hut.peddler_stock.rusty_nails;
 assert.equal(await good.locator("[data-peddler168-owned]").innerText(),String(quote.owned));
 await capture("05-tovar");
 await good.getByRole("button",{name:/Применение и источники: Ржавые гвозди/}).click();
 await source.getByRole("button",{name:"Назад к лавке",exact:true}).click();
 const response=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/hut/peddler/trade"));
 await good.locator("[data-peddler168-buy]").click();
 const purchase=await response;assert.equal(purchase.status(),200,await purchase.text());
 const paid=await state(),next=paid.hut.peddler_stock.rusty_nails;
 assert.equal(next.stock,quote.stock-1);assert.equal(next.owned,quote.owned-quote.price_qty);
 await good.getByText("Осталось: "+next.stock,{exact:true}).waitFor();
 await good.getByText(/По рукам/).waitFor();assert.equal(await good.locator("[data-peddler168-owned]").innerText(),String(next.owned));
 await capture("06-sdelka");assert.equal(writes.length,1);
 const replay=await api.post("/hut/peddler/trade",{headers,data:writes[0]});assert.equal(replay.status(),409);
 assert.equal((await state()).hut.peddler_stock.rusty_nails.stock,next.stock);
 await shop.locator(".peddler168-back").click();
 await shop.locator(".peddler168-filter summary").click();
 await shop.getByRole("button",{name:/^Редкости/}).click();await shop.getByText("В этом разделе сегодня ничего нет.",{exact:true}).waitFor();
 await capture("07-no-rare");
 // Clock moves FORWARD (test-only), snapshot sync re-stocks; rare appears.
 testDay(44);
 assert.equal((await api.post("/__qa/peddler168/midnight")).status(),200);
 // Real scheduler broadcast refreshes the open shop via the existing WS,
 // without closing the modal, reloading the page or adding polling.
 await shop.getByRole("button",{name:/Двойные ходовые лапти/}).waitFor({state:"visible",timeout:10000});
 await shop.locator(".peddler168-filter summary").click();
 await shop.getByRole("button",{name:/^Все товары/}).click();
 const current=await state(),rare=current.hut.peddler_stock["160_firm_lapti"];
 assert.equal(current.hut.day_number,44);assert.ok(rare?.rare&&!rare.locked_reason&&rare.item?.slot==="BOOTS",JSON.stringify(rare));
 await capture("08-rare");
 await pick("160_firm_lapti");
 const gear=detail("160_firm_lapti");
 await gear.getByRole("region",{name:"Сравнить с надетым",exact:true}).waitFor();
 await gear.getByRole("columnheader",{name:"В лавке",exact:true}).waitFor();
 await gear.getByText("Крепкие лапти",{exact:true}).waitFor();
 await gear.locator(".workshop161-stat-table").waitFor();
 await gear.locator(".workshop160-comparison").scrollIntoViewIfNeeded();
 await capture("09-comparison");
 const second=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/hut/peddler/trade"));
 await gear.locator("[data-peddler168-buy]").click();const bought=await second;assert.equal(bought.status(),200,await bought.text());
 const complete=await state();assert.equal(complete.hut.peddler_stock["160_firm_lapti"].stock,0);
 const reward=complete.me.inventory.find(i=>i.equipment160?.id==="160_firm_lapti");
 assert.ok(reward&&!reward.equipped_slot&&reward.durability===rare.item.durability);
 assert.equal(complete.hut.peddler_stock["160_firm_lapti"].owned,rare.owned-rare.price_qty);
 await gear.getByText("Раскупили. Выбери другой товар.",{exact:true}).waitFor();await capture("10-rare-paid");
 assert.deepEqual(errors,[]);await ctx.close();
 console.log("PASS",width,"day",initial.hut.day_number,"→",current.hut.day_number,"amber shortage",initial.hut.peddler_stock[poor].price_qty-initial.hut.peddler_stock[poor].owned,"nails stock",quote.stock,"→",next.stock,"payment",quote.owned,"→",next.owned,"rare",rare.stock,"→",complete.hut.peddler_stock["160_firm_lapti"].stock);
}finally{await api.dispose();if(browser) await browser.close();}

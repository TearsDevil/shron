/** Disposable UI fixture, not a natural route. Real API from an actual signed client. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {chromium,request} from "playwright-core";
const bot="123456:LOCAL_TEST_BOT",db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_ui096");assert.equal(db.search,"");
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58097);
const portable=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:portable?await portable.executablePath():process.env.CHROME,args:portable?portable.args.filter(x=>x!=="--single-process"):["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const api=await request.newContext({baseURL:origin});
try{
 for(const [width,height] of [[320,568],[390,844]]){
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700960000+width,first_name:"Ива"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const ar=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.equal(ar.status(),200,await ar.text());const login=await ar.json();
  execFileSync("python",["qa/ui096_seed.py",login.snapshot.me.id,String(width)]);
  const ctx=await browser.newContext({viewport:{width,height},deviceScaleFactor:1,isMobile:true,hasTouch:true});
  await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
  await ctx.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}}},init.toString());
  const page=await ctx.newPage(),errors=[];page.on("pageerror",e=>errors.push(e.message));page.setDefaultTimeout(18000);
  await page.goto(origin,{waitUntil:"domcontentloaded"});
  await page.locator(".fixture.hatch_stand").click();await page.locator(".workshop button.workbench").click();
  const bench=page.getByRole("dialog",{name:"Верстак"});
  const catalog=bench.locator(".equipment160-catalog");await catalog.locator("summary").click();
  const choice=catalog.getByRole("combobox",{name:"Особое изделие"});
  await choice.selectOption({value:"160_grip_club:"});
  const forge=catalog.getByRole("button",{name:"Смастерить особое изделие"});assert.ok(await forge.isEnabled());
  const proof=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/crafting/gear160"));
  await forge.click();const result=await proof;assert.equal(result.status(),200,await result.text());
  const item=(await result.json()).result.items[0];assert.equal(item.equipment160.id,"160_grip_club");assert.equal(item.display_rarity,"UNCOMMON");
  await catalog.getByText("В рюкзаке:",{exact:false}).first().waitFor();
  const frame=catalog.locator('img[src*="/160-rarity/uncommon.webp"]').first();await frame.scrollIntoViewIfNeeded();
  await page.waitForFunction(()=>[...document.images].some(i=>i.src.includes("/160-rarity/uncommon.webp")&&i.complete&&i.naturalWidth===256));
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
  assert.deepEqual(errors,[]);
  console.log("Published rarity frame and real equipment forge",width,height);
  await ctx.close();
 }
}finally{await api.dispose();await browser.close()}

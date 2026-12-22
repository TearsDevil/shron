/** Signed, actual game UI on the disposable local Ridge DB only. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";
const width=Number(process.argv[2]||390),height={320:568,390:844}[width],legacy=process.argv[3]==="legacy";
assert.ok(height);
const port=process.env.SHR163_SERVER_PORT||58471,origin="http://127.0.0.1:"+port,bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
const tg=1701630000+width+(legacy?1000:0);
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:"Ива"})});
init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
 assert.equal(auth.status(),200,await auth.text());const {snapshot,access_token}=await auth.json();const headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/ridge_gear163_seed.py",snapshot.me.id,String(tg),legacy?"legacy":"new"],{stdio:"pipe"});
 const get=async path=>{const r=await api.get(path,{headers});assert.ok(r.ok(),await r.text());return r.json();};
 if(!legacy){
  const v=await get("/v067/ridge");
  const r=await api.post("/v067/ridge/command",{headers,data:{revision:v.revision,action:"craft_cloak"}});assert.ok(r.ok(),await r.text());
 }
 const before=await get("/hut/snapshot");
 const cloak=before.me.inventory.find(i=>i.template_code==="ridge_wind_cloak");
 assert.ok(cloak);assert.equal(cloak.category,"ARMOR");
 if(legacy){
  assert.equal(cloak.equipped_slot,"CLOAK");assert.equal(cloak.quality_score,73);assert.equal(cloak.durability,37);
  const weapon=before.me.inventory.find(i=>i.template_code==="knotted_cudgel"&&!i.equipped_slot);
  const r=await api.post("/crafting/equip",{headers,data:{item_id:weapon.id,equip:true}});assert.ok(r.ok(),await r.text());
 }
 const binary=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
 browser=await chromium.launch({executablePath:binary?await binary.executablePath():process.env.CHROME,args:[...(binary?binary.args.filter(x=>x!=="--single-process"):[]),"--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const page=await browser.newPage({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const errors=[];page.on("pageerror",e=>errors.push(e.message));page.setDefaultTimeout(18000);
 await page.route("https://telegram.org/**",r=>r.fulfill({body:""}));await page.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await page.addInitScript(s=>{window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},init.toString());
 await page.goto(origin);
 await page.getByRole("button",{name:"Сумка",exact:true}).click();
 const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
 await bag.getByRole("button",{name:"Снаряжение",exact:true}).click();
 const button=bag.locator("[data-slot=CLOAK]");
 if(!legacy){
   await button.click();
   await bag.getByRole("button",{name:/Ветровая накидка ×1/}).click();
   const wait=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/crafting/equip"));
   await bag.getByRole("button",{name:/^Надеть(?: на плечи)?$/}).click();
   assert.equal((await wait).status(),200);
   await button.getByText("Накидка",{exact:true}).waitFor();
 }
 const end=await get("/hut/snapshot");
 assert.equal(end.me.inventory.find(i=>i.id===cloak.id).equipped_slot,"CLOAK");
 for(const slot of ["MAIN_HAND","BACK","BODY"])assert.ok(end.me.inventory.find(i=>i.equipped_slot===slot));
 assert.equal(end.me.inventory.find(i=>i.id===cloak.id).quality_score,cloak.quality_score);
 const folder=process.env.SHR163_RIDGE_PROOF;
 if(folder){mkdirSync(folder,{recursive:true});await button.scrollIntoViewIfNeeded();await page.screenshot({path:folder+"/"+width+"-"+(legacy?"legacy":"new")+".png",animations:"disabled"});}
 assert.deepEqual(errors,[]);
 console.log("PASS signed cloak "+(legacy?"legacy":"new")+" "+width);
}finally{await api.dispose();if(browser)await browser.close();}

/** Signed mobile smoke and disposable proof. Run against stock builds; no production URL. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";

const width=Number(process.argv[2]||390), height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHR163_SERVER_PORT||58473);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port, bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1701632000+width,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json();
 const headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/outcome163_seed.py",snapshot.me.id,String(width)],{stdio:"pipe",env:{...process.env,SHRON_161_ART_FIXTURE:"1"}});

 let state;
 async function snapshot030(){const r=await api.get("/v030/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json()}
 async function command(action){
   const r=await api.post("/v030/command",{headers,data:{revision:state.revision,action}});
   assert.ok(r.ok(),await r.text());state=await r.json();
 }
 state=await snapshot030();
 await command(width===320?"mire:brief:daring":"mire:brief:cautious");
 await command("depart:mire");await command("mire:approach");
 const before=state;
 const binary=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
 browser=await chromium.launch({executablePath:binary?await binary.executablePath():process.env.CHROME,args:[...(binary?binary.args.filter(x=>x!=="--single-process"):[]),"--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const page=await ctx.newPage(),errors=[],writes=[];
 page.setDefaultTimeout(25000);
 page.on("pageerror",error=>errors.push(error.message));
 page.on("request",r=>{if(new URL(r.url()).pathname==="/v030/command"&&r.method()==="POST")writes.push(r.postDataJSON())});
 await page.route("https://telegram.org/**",route=>route.fulfill({body:"",contentType:"application/javascript"}));
 await page.addInitScript(data=>{
   const mini={initData:data, platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
   Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
   window.addEventListener("DOMContentLoaded",()=>{const s=document.documentElement.style;s.setProperty("--tg-safe-area-inset-top","32px");s.setProperty("--tg-content-safe-area-inset-top","12px");s.setProperty("--tg-content-safe-area-inset-bottom","21px")});
 },init.toString());
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 await page.locator('[data-travel094-action="mire:force"]').click();
 const receipt=page.locator("[data-decision-result163]");
 await receipt.waitFor();
 state=await snapshot030();
 const result=state.edge.decisionResult163;
 assert.equal(result.title,before.edge.event.title);
 assert.equal(writes.length,1);
 assert.equal(await receipt.getAttribute("data-decision-result163"),result.id);
 assert.equal(await receipt.locator(".decision163-text").count(),1,"closed reader must not duplicate the result DOM");
 const folder=process.env.SHR163_OUTCOME_PROOF||"/tmp/shr163-travel-proof";mkdirSync(folder,{recursive:true});
 await page.screenshot({path:folder+"/"+width+"-receipt.png"});
 await receipt.getByRole("button",{name:"Прочитать итог полностью"}).click();
 const reader=page.getByRole("dialog",{name:"Полный итог решения"});
 await reader.waitFor();
 assert.equal(await reader.locator(".decision163-text").textContent(),await receipt.locator(".decision163-scroll .decision163-text").textContent());
 await page.screenshot({path:folder+"/"+width+"-reader.png"});
 await reader.getByRole("button",{name:"Закрыть итог решения"}).click();
 assert.equal(await receipt.locator(".decision163-text").count(),1);
 await page.reload({waitUntil:"domcontentloaded"});await receipt.waitFor();
 assert.equal(await receipt.getAttribute("data-decision-result163"),result.id);
 assert.equal(writes.length,1);
 assert.equal((await snapshot030()).revision,state.revision);
 await page.locator('[data-travel094-action="mire:return"]').click();
 await receipt.waitFor({state:"detached"});
 assert.equal(writes.length,2);
 assert.equal((await snapshot030()).edge,null);
 assert.deepEqual(errors,[]);
 console.log(JSON.stringify({width,title:result.title,id:result.id,changes:result.changes,writes:2,errors})); if(width===320){
   // Long, deterministic authored outcome in a separate old-save-compatible
   // checkpoint; no synthetic response or mock UI. Only this test actor is seeded.
   execFileSync("python",["qa/outcome163_seed.py",snapshot.me.id,String(width),"long"],{stdio:"pipe"});
   await page.reload({waitUntil:"domcontentloaded"});
   const expected=JSON.parse(readFileSync("game_data/expeditions_045.json","utf8")).events.find(e=>e.id==="EVT_045_AG_01").choices[0].outcomes[0].narrative;
   assert.ok(expected.length>160);
   await page.locator('[data-travel094-action="c1"]').click();await receipt.waitFor();
   const long=(await snapshot030()).edge.decisionResult163;assert.equal(long.text,expected);
   const scroll=receipt.locator('.decision163-scroll');assert.ok(await scroll.evaluate(e=>e.scrollHeight>e.clientHeight));
   await receipt.getByRole("button",{name:"Прочитать итог полностью"}).click();await reader.waitFor();
   assert.equal(await reader.locator('.decision163-text').textContent(),await scroll.locator('.decision163-text').textContent());
   const r=await reader.boundingBox();assert.ok(r&&r.x>=0&&r.x+r.width<=width+1);
   await page.screenshot({path:folder+"/320-long-reader.png"});
   await reader.getByRole("button",{name:"Закрыть итог решения"}).click();
   assert.equal((await snapshot030()).edge.decisionResult163.text,expected);
   console.log("Long authored graveyard result accessible",expected.length,"characters");
 }

 }finally{await browser?.close();await api.dispose()}

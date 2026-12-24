/** Signed local-only acceptance: fatal, jackpot and safe endings. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";
import {fileURLToPath} from "node:url";
import {inspectMemory196,memoryRequests196} from "./memory196.ui.mjs";

const width=390,height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHR196_SERVER_PORT||58474),bot="123456:LOCAL_TEST_BOT";
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port,db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1701963000+width,first_name:"Радогост"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
data.set("hash",createHmac("sha256",secret).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
const proof=process.env.SHR196_PROOF||"/tmp/shr196-memory-mobile";mkdirSync(proof,{recursive:true});
let browser;
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:data.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json();
 const headers={Authorization:"Bearer "+access_token};
 execFileSync("python",[fileURLToPath(new URL("./memory196_repeat_seed.py",import.meta.url)),snapshot.me.id,String(width)],{stdio:"pipe"});
 const get=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json()};
 let state=await get();
 const expectedTitle=width===320?"Мука по покойнику":"Снег в июле";
 const storyId=width===320?"ADV_164_09_FLOUR":"ADV_164_13_THAW";
 assert.equal(state.edge.adventure164.title,expectedTitle);
 const binary=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
 browser=await chromium.launch({executablePath:binary?await binary.executablePath():process.env.CHROME,args:[...(binary?binary.args.filter(x=>x!=="--single-process"):[]),"--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const page=await ctx.newPage(),errors=[],writes=[];
 const calls=memoryRequests196(page);
 page.setDefaultTimeout(25000);
 page.on("pageerror",error=>errors.push(error.message));
 page.on("request",r=>{if(new URL(r.url()).pathname==="/v030/command"&&r.method()==="POST")writes.push(r.postDataJSON())});
 await page.emulateMedia({reducedMotion:"reduce"});
 await page.route("https://telegram.org/**",route=>route.fulfill({body:"",contentType:"application/javascript"}));
 await page.addInitScript(init=>{
  const mini={initData:init,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
  Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
  window.addEventListener("DOMContentLoaded",()=>{let s=document.documentElement.style;s.setProperty("--tg-safe-area-inset-top","32px");s.setProperty("--tg-content-safe-area-inset-top","12px");s.setProperty("--tg-content-safe-area-inset-bottom","21px")});
 },data.toString());
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 const journey=page.locator('.travel094[data-adventure164]');
 const receipt=page.locator("[data-decision-result163]");
 const scene=page.locator('.travel094-view .event095'),deck=page.locator('.travel094-deck');
 await journey.waitFor();
 const cdp=await ctx.newCDPSession(page);
 const memory=async()=>{await cdp.send("HeapProfiler.collectGarbage");return {...await cdp.send("Memory.getDOMCounters"),...await cdp.send("Runtime.getHeapUsage")}};
 let beforeReload,afterReload;
 async function noHorizontal(locator){
  assert.ok(await locator.evaluate(e=>e.scrollWidth<=e.clientWidth+2),"horizontal overflow "+locator);
 }
 async function sceneChecks(stage){
  assert.equal(state.edge.adventure164.stage,stage);
  assert.ok([2,3].includes(state.edge.event.choices.length));
  assert.ok(!('stages' in state.edge.adventure164)&&!('endings' in state.edge.adventure164),"hidden graph sent to client");
  await journey.waitFor();
  await page.locator(`[data-adventure164-stage="${stage}"]`).waitFor();
  await page.locator('.travel094 .event095 figure img').evaluate(async img=>{await img.decode();if(!img.naturalWidth)throw Error("Missing illustration");});
  const choices=journey.locator('.travel094-actions button');
  assert.equal(await choices.count(),state.edge.event.choices.length);
  for(const [i,c] of state.edge.event.choices.entries()){
   const button=choices.nth(i);assert.equal(await button.getAttribute('data-travel094-action'),c.id);
   assert.ok((await button.innerText()).includes(c.label));
   assert.equal(await button.locator('.travel164-warning,.travel164-risk').count(),0);
   if(c.unavailable)assert.equal(await button.isDisabled(),true);
   await button.scrollIntoViewIfNeeded();
   const rect=await button.boundingBox();assert.ok(rect&&rect.height>=44&&rect.x>=-1&&rect.x+rect.width<=width+1,"action hit area outside viewport");
   await noHorizontal(button);
  }
  await deck.evaluate(e=>e.scrollTop=0);
  await noHorizontal(journey);await noHorizontal(deck);
  const r=await scene.boundingBox();assert.ok(r&&r.height>=100,"scene reader is obscured");
  await page.screenshot({path:`${proof}/${width}-${stage}.png`});
 }
 await sceneChecks("S01");
 assert.equal(calls.length,0);
 await inspectMemory196({page,api,headers,storyId,proof,label:"repeat-first",calls});

 async function act(id){
   const button=page.locator(`[data-travel094-action="${id}"]`).first();
   await button.waitFor();
   const response=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/v030/command"));
   await button.click();assert.ok((await response).ok());
   state=await get();
 }
 const first=state.edge.event.choices.find(x=>x.id.endsWith(":C01_A"));assert.ok(first);
 await act(first.id);assert.equal(state.edge.adventure164.stage,"S02");
 await act("retreat");assert.equal(state.edge.adventure164,undefined);
 await act("home");assert.ok(!state.edge);
 const returned=page.locator('dialog[data-return-outcome]');
 if(await returned.isVisible())await returned.getByRole("button",{name:"Закрыть",exact:true}).click();
 // Signed, ordinary departure command: no state edits or seeded memories.
 let r=await api.post("/v030/command",{headers,data:{revision:state.revision,action:"depart:road:6:0"}});
 assert.equal(r.status(),200,await r.text());state=await get();
 assert.equal(state.edge.adventureOffer164?.id,"side164:open:"+storyId);
 await page.reload({waitUntil:"domcontentloaded"});
 await act(state.edge.adventureOffer164.id);
 assert.equal(state.edge.adventure164.stage,"S02");
 assert.equal(state.edge.memoryStory196,storyId);
 const evidence=await inspectMemory196({page,api,headers,storyId,proof,label:"repeat",calls,repeated:true,expectedDecision:first.id});
 assert.ok(evidence.items.some(item=>item.decision_id===first.id));
 assert.deepEqual(errors,[]);
 console.log(JSON.stringify({repeat:true,stage:state.edge.adventure164.stage,items:evidence.items.length,errors}));
}finally{await browser?.close();await api.dispose();}

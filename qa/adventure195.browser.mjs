/** Signed local-only acceptance: fatal, jackpot and safe endings. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";

const width=Number(process.argv[2]||390),height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHR195_SERVER_PORT||58474),bot="123456:LOCAL_TEST_BOT";
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port,db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1701952000+width,first_name:"Радогост"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
data.set("hash",createHmac("sha256",secret).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
const proof=process.env.SHR195_PROOF||"/tmp/shr195-mobile";mkdirSync(proof,{recursive:true});
let browser;
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:data.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json();
 const headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/adventure195_seed.py",snapshot.me.id,String(width)],{stdio:"pipe"});
 const get=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json()};
 let state=await get();
 const expectedTitle=width===320?"Мука по покойнику":"Снег в июле";
 const storyId=width===320?"ADV_164_09_FLOUR":"ADV_164_13_THAW";
 assert.equal(state.edge.adventure164.title,expectedTitle);
 const binary=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
 browser=await chromium.launch({executablePath:binary?await binary.executablePath():process.env.CHROME,args:[...(binary?binary.args.filter(x=>x!=="--single-process"):[]),"--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const page=await ctx.newPage(),errors=[],writes=[],artRequests=[];
 page.setDefaultTimeout(25000);
 page.on("pageerror",error=>errors.push(error.message));
 page.on("request",r=>{if(r.url().includes("/195-adventures/"))artRequests.push(r.url());if(new URL(r.url()).pathname==="/v030/command"&&r.method()==="POST")writes.push(r.postDataJSON())});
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
  assert.ok(!artRequests.some(url=>url.includes("_END_")),"future finale requested");
  if(width!==320&&["S01","S04"].includes(stage)){
   const expected=stage==="S01"?"195_13_01_SUMMER_SNOW":"195_13_02_CUSTOMER";
   assert.ok(state.edge.adventure164.art165.src.endsWith(expected+".webp"));
   const image=page.locator('[data-art165-src$="'+expected+'.webp"]');await image.waitFor();await image.locator("img").evaluate(img=>img.decode());
   await image.getByRole("button",{name:"Увеличить иллюстрацию"}).click();
   const dialog=page.locator("dialog.art165-reader");await dialog.waitFor();
   assert.equal(await dialog.locator("img").evaluate(img=>img.naturalWidth),1344);
   await dialog.getByRole("button",{name:"Закрыть иллюстрацию"}).click();await dialog.waitFor({state:"detached"});
  }
  const choices=journey.locator('.travel094-actions button');
  assert.equal(await choices.count(),state.edge.event.choices.length);
  for(const [i,c] of state.edge.event.choices.entries()){
   const button=choices.nth(i);assert.equal(await button.getAttribute('data-travel094-action'),c.id);
   assert.ok((await button.innerText()).includes(c.label));
   assert.ok(!('warning' in c)&&!('risk' in c)&&!('requirements' in c));
   assert.equal(await button.locator('.travel164-warning,.travel164-risk').count(),0);
   assert.equal(await button.getAttribute('data-adventure164-warning'),null);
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
 const steps=width===320?[["S01","C01_A","S02"],["S02","C02_A","S04"],["S04","C04_A","S05"],["S05","C05_A","S06"],["S06","C06_A",null]]:
 [["S01","C01_A","S02"],["S02","C02_A","S04"],["S04","C04_A","S05"],["S05","C05_A","S06"],["S06","C06_A","S08"],["S08",width===390?"C08_A":"C08_B",null]];
 let writeCount=0;
 for(const [stage,choice,next] of steps){
  assert.equal(state.edge.adventure164.stage,stage);
  const option=state.edge.event.choices.find(x=>x.id.endsWith(":"+choice));assert.ok(option);
  const btn=page.locator(`[data-travel094-action="${option.id}"]`);assert.equal(await btn.isDisabled(),false);
  assert.equal(await btn.locator('.travel164-warning,.travel164-risk').count(),0);
  const rev=state.revision;
  const response=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith('/v030/command'));
  await btn.click();assert.ok((await response).ok());state=await get();assert.equal(state.revision,rev+1);writeCount++;
  if(next)await page.locator(`[data-adventure164-stage="${next}"]`).waitFor();
  await receipt.waitFor();const result=(state.edge||state.returnSummary).decisionResult163;
  assert.equal(await receipt.getAttribute('data-decision-result163'),result.id);
  assert.ok(result.text.length>20);
  await page.screenshot({path:`${proof}/${width}-${stage}-result.png`});
  if(stage==="S02"){
   beforeReload=await memory();
   await page.reload({waitUntil:"domcontentloaded"});await receipt.waitFor();
   afterReload=await memory();
   assert.equal((await get()).revision,state.revision);assert.equal(await receipt.getAttribute('data-decision-result163'),result.id);
   assert.equal(writes.length,writeCount);
  }
  if(next)await sceneChecks(next);
 }
 assert.equal(writes.length,steps.length);
 const current=await get();const known=current.chronicleBook.adventure164.find(r=>r.id===storyId);
 assert.equal(known.openedEndings,1);
 if(width===320){assert.equal(current.returnSummary.lifeOutcome153.severity,"death");assert.equal(current.sparks153.sparks,1);await page.locator('dialog[data-return-outcome="defeat"]').waitFor();}
 else {assert.equal(current.sparks153.sparks,width===390?3:2);assert.equal(known.ending.title,width===390?"Один день лета":"Оттепель");}
 const finalResult=(current.edge||current.returnSummary).decisionResult163;
 assert.equal(finalResult.endingId,width===320?"END_164_09_D":width===390?"END_164_13_J":"END_164_13_G");
 if(width!==402){
  const name=width===320?"195_09_END_FULL_PAYMENT":"195_13_END_ONE_SUMMER";
  assert.ok(finalResult.art165.src.endsWith(name+".webp"));
  const image=page.locator('[data-art165-src$="'+name+'.webp"]');await image.waitFor();await image.locator("img").evaluate(img=>img.decode());
  await image.getByRole("button",{name:"Увеличить иллюстрацию"}).click();
  const dialog=page.locator("dialog.art165-reader");await dialog.waitFor();
  assert.equal(await dialog.locator("img").evaluate(img=>img.naturalWidth),1344);
  await page.screenshot({path:`${proof}/${width}-final-zoom.png`});
  await dialog.getByRole("button",{name:"Закрыть иллюстрацию"}).click();await dialog.waitFor({state:"detached"});
  await page.reload({waitUntil:"domcontentloaded"});await image.waitFor();
  assert.equal((await get()).revision,current.revision);assert.equal(writes.length,steps.length);
 }else{assert.ok(!finalResult.art165);assert.ok(!artRequests.some(url=>url.includes("_END_")));}
 await page.screenshot({path:`${proof}/${width}-final.png`});
 assert.deepEqual(errors,[]);
 console.log(JSON.stringify({width,storyId,ending:known.ending.title,sparks:current.sparks153.sparks,writes:writes.length,errors,beforeReload,afterReload}));
}finally{
 await browser?.close();await api.dispose();
}

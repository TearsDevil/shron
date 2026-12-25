/** Signed local-only acceptance: four real choices, reader, reload, and journal. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";

const width=Number(process.argv[2]||390),height={320:568,390:844}[width];
assert.ok(height);
const port=Number(process.env.SHR164_SERVER_PORT||58474),bot="123456:LOCAL_TEST_BOT";
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port,db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1701642000+width,first_name:"Радогост"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
data.set("hash",createHmac("sha256",secret).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
const proof=process.env.SHR164_PROOF||"/tmp/shr164-mobile";mkdirSync(proof,{recursive:true});
const record=process.env.SHR164_RECORD==="1"&&width===390;
let browser,metric,recording=false;
const frames=[];
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:data.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json();
 const headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/adventure164_seed.py",snapshot.me.id,String(width)],{stdio:"pipe"});
 const get=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json()};
 let state=await get();
 const expectedTitle="За столом на одного больше";
 const storyId="ADV_164_01_EXTRA_SEAT";
 assert.equal(state.edge.adventure164.title,expectedTitle);
 const binary=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
 browser=await chromium.launch({executablePath:binary?await binary.executablePath():process.env.CHROME,args:[...(binary?binary.args.filter(x=>x!=="--single-process"):[]),"--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const page=await ctx.newPage(),errors=[],writes=[];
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
 if(record){
  metric=await ctx.newCDPSession(page);recording=true;
  metric.on("Page.screencastFrame",({data,sessionId,metadata})=>{
   void metric.send("Page.screencastFrameAck",{sessionId}).catch(()=>{});
   if(!recording||frames.length>=600)return;
   const t=metadata.timestamp||Date.now()/1000;
   if(frames.length&&t-frames.at(-1).time<.085)return;
   const path=`${proof}/frame-${frames.length}.jpg`;writeFileSync(path,Buffer.from(data,"base64"));frames.push({path,time:t});
  });
  await metric.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:390,maxHeight:844,everyNthFrame:2});
 }
 const hold=async()=>{if(record)await page.waitForTimeout(1000)};
 async function noHorizontal(locator){
  assert.ok(await locator.evaluate(e=>e.scrollWidth<=e.clientWidth+2),"horizontal overflow "+locator);
 }
 async function sceneChecks(stage){
  assert.equal(state.edge.adventure164.stage,stage);
  assert.equal(state.edge.event.choices.length,4);
  assert.ok(!('stages' in state.edge.adventure164)&&!('endings' in state.edge.adventure164),"hidden graph sent to client");
  await journey.waitFor();
  await page.locator(`[data-adventure164-stage="${stage}"]`).waitFor();
  await page.locator('.travel094 .event095 figure img').evaluate(async img=>{await img.decode();if(!img.naturalWidth)throw Error("Missing illustration");});
  const choices=journey.locator('.travel094-actions button');
  assert.equal(await choices.count(),4);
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
 const desc=page.getByRole("button",{name:"Прочитать описание события"});
 await desc.click();
 const reader=page.getByRole("dialog",{name:`Описание: ${state.edge.event.title}`});await reader.waitFor();
 assert.equal((await reader.locator('.event095-full p').first().textContent()),state.edge.event.description);
 await page.screenshot({path:`${proof}/${width}-description.png`});await hold();
 await reader.getByRole("button",{name:"Закрыть описание"}).click();
 const steps=[["S01","C01_B","S03"],["S03","C03_A","S04"],["S04","C04_C","S10"],["S10","C10_B",null]];
 for(const [stage,choice,next] of steps){
  assert.equal(state.edge.adventure164.stage,stage);
  const option=state.edge.event.choices.find(x=>x.id.endsWith(":"+choice)||x.id===choice);assert.ok(option,`choice ${choice} missing`);
  const button=page.locator(`[data-travel094-action="${option.id}"]`);assert.equal(await button.isDisabled(),false);
  const rev=state.revision;
  await hold();
  const response=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith('/v030/command'));
  await button.click();assert.ok((await response).ok());state=await get();assert.equal(state.revision,rev+1);
  if(next)await page.locator(`[data-adventure164-stage="${next}"]`).waitFor();
  await receipt.waitFor();assert.equal(await receipt.getAttribute('data-decision-result163'),state.edge.decisionResult163.id);
  const result=state.edge.decisionResult163;
  assert.ok(result.text.length>20);
  if(stage==="S01"){
   assert.ok(result.changes.some(change=>change.kind==="bag"&&change.code==="dry_branch"&&change.delta===-1),"real resource loss missing from decision receipt");
   await receipt.getByRole("button",{name:"Прочитать итог полностью"}).click();
   const full=page.getByRole("dialog",{name:"Полный итог решения"});await full.waitFor();
   assert.equal(await full.locator('.decision163-text').textContent(),await receipt.locator('.decision163-scroll .decision163-text').textContent());
   await page.screenshot({path:`${proof}/${width}-full-outcome.png`});await hold();
   await full.getByRole("button",{name:"Закрыть итог решения"}).click();
   assert.equal(writes.length,1,"reader made a game write");
  }
  await page.screenshot({path:`${proof}/${width}-${stage}-result.png`});await hold();
  if(stage==="S03"){
   await page.reload({waitUntil:"domcontentloaded"});await receipt.waitFor();
   const resumed=await get();assert.equal(resumed.revision,state.revision);assert.equal(resumed.edge.adventure164.stage,next);
   assert.equal(await receipt.getAttribute('data-decision-result163'),result.id);
   assert.equal(writes.length,2,"reload replayed a server command");
  }
  if(next){await sceneChecks(next);await hold()}
 }
 assert.equal(writes.length,4,"unexpected write while reading");
 const current=await get(),known=current.chronicleBook.adventure164;
 assert.equal(known.length,1);assert.equal(known[0].id,storyId);assert.equal(known[0].openedEndings,1);
 assert.equal(known[0].ending.title,"Чужой долг");assert.equal(known[0].decisions.length,4);
 await page.getByRole("button",{name:"Найденные записи"}).click();
 const book=page.getByRole("dialog",{name:"Летопись"}),entry=book.locator(`[data-adventure164-record="${storyId}"]`);
 await book.waitFor();await entry.waitFor();await entry.locator('summary').first().click();
 assert.ok(await entry.getByText('Последняя развязка · Чужой долг',{exact:true}).isVisible());
 assert.ok(await entry.getByText(`Открыто концовок 1/${known[0].totalEndings}`,{exact:true}).isVisible());
 assert.equal(await book.locator('[data-adventure164-record]').count(),1);
 assert.equal(await entry.locator('.chron164-decisions>li').count(),4);
 await noHorizontal(book);await noHorizontal(book.locator('.chronicle-pages'));
 await page.screenshot({path:`${proof}/${width}-chronicle.png`});await hold();
 assert.deepEqual(errors,[]);
 console.log(JSON.stringify({width,storyId,ending:known[0].ending.title,decisions:known[0].decisions.length,revision:current.revision,writes:writes.length,errors}));
}finally{
 if(recording){recording=false;await metric?.send("Page.stopScreencast").catch(()=>{});}
 await browser?.close();await api.dispose();
}
if(record){
 assert.ok(frames.length>=8,"Insufficient live frames for proof video");
 const tail=frames.at(-1),lines=[];
 for(const [i,frame] of frames.entries()){
  const duration=i+1<frames.length?Math.min(2,Math.max(.05,frames[i+1].time-frame.time)):1;
  lines.push(`file '${frame.path}'`,`duration ${duration.toFixed(3)}`);
 }
 lines.push(`file '${tail.path}'`);const input=`${proof}/frames.txt`;writeFileSync(input,lines.join('\n')+'\n');
 execFileSync("ffmpeg",["-y","-f","concat","-safe","0","-i",input,"-vf","fps=25,format=yuv420p","-c:v","libx264","-crf","24","-movflags","+faststart",`${proof}/story-390.mp4`],{stdio:"pipe"});
}

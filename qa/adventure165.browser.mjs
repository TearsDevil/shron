/** Signed local-only art acceptance: actual authored decisions, no production accounts. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";

const width=Number(process.argv[2]||390),height={320:568,390:844}[width];
assert.ok(height);
const port=Number(process.env.SHR165_SERVER_PORT||58475),bot="123456:LOCAL_TEST_BOT";
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port,db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(db.search,"");assert.equal(process.env.BOT_TOKEN,bot);assert.equal(process.env.APP_ENV,"development");
const proof=process.env.SHR165_PROOF||"/tmp/shr165-mobile";mkdirSync(proof,{recursive:true});
const record=process.env.SHR165_RECORD==="1"&&width===390;
const selectedStory=process.env.SHR165_ONLY_STORY?Number(process.env.SHR165_ONLY_STORY):null;
const selectedCase=process.env.SHR165_ONLY_CASE?Number(process.env.SHR165_ONLY_CASE):null;
assert.ok(selectedStory===null||[1,2].includes(selectedStory));assert.ok(selectedCase===null||[0,1].includes(selectedCase));
const binary=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:binary?await binary.executablePath():process.env.CHROME,args:[...(binary?binary.args.filter(x=>x!=="--single-process"):[]),"--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
const stories=[
 {num:1,id:"ADV_164_01_EXTRA_SEAT",paths:[
  [["S01","C01_B"],["S03","C03_A"],["S04","C04_C"],["S10","C10_A"]],
  [["S01","C01_A"],["S02","C02_C"],["S05","C05_C"],["S06","C06_A"],["S09","C09_A"]]
 ]},
 {num:2,id:"ADV_164_02_NAMING_WELL",paths:[
  [["S01","C01_A"],["S02","C02_D"],["S05","C05_B"],["S06","C06_A"],["S09","C09_D"]],
  [["S01","C01_B"],["S03","C03_C"],["S05","C05_B"],["S06","C06_D"],["S07","C07_B"]]
 ]}
];
const currentArt=story=>story===1?{
 S01:"FOREST_HUT",S02:"SUPPER",S03:"SUPPER",S04:"SUPPER",S05:"CELLAR",S06:"CELLAR",S10:"CELLAR",S09:"ESCAPE"}:{
 S01:"WELL",S02:"VOICE",S03:"ROPE",S05:"ROPE",S06:"SHADOW",S09:"SHADOW",S07:"DEPTH"};
let total=0;
try {
for(const story of stories)for(const [caseIndex,path] of story.paths.entries()){
 if(selectedStory!==null&&story.num!==selectedStory||selectedCase!==null&&caseIndex!==selectedCase)continue;
 const name=width+"-story"+story.num+"-"+caseIndex;
 const api=await request.newContext({baseURL:origin});
 const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1701652000+story.num*2000+caseIndex*1000+width,first_name:"Радогост"})});
 const secret=createHmac("sha256","WebAppData").update(bot).digest();
 data.set("hash",createHmac("sha256",secret).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 const auth=await api.post("/auth/telegram",{data:{init_data:data.toString()}});assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json(),headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/adventure165_seed.py",snapshot.me.id,String(width),String(story.num),String(caseIndex)],{stdio:"pipe"});
 const get=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json()};
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const page=await ctx.newPage(),errors=[],writes=[],artRequests=[],frames=[];
 let metric,recording=false;
 page.setDefaultTimeout(25000);
 page.on("pageerror",error=>errors.push(error.message));
 page.on("request",r=>{if(new URL(r.url()).pathname==="/v030/command"&&r.method()==="POST")writes.push(r.postDataJSON());if(r.url().includes("069-adventures/")&&r.url().endsWith(".webp"))artRequests.push(r.url())});
 await page.route("https://telegram.org/**",route=>route.fulfill({body:"",contentType:"application/javascript"}));
 await page.addInitScript(init=>{
  Object.defineProperty(navigator,"deviceMemory",{configurable:true,get:()=>8});Object.defineProperty(navigator,"hardwareConcurrency",{configurable:true,get:()=>8});
  const handlers=new Map();window.__shr165TelegramEvent=name=>{for(const fn of handlers.get(name)||[])fn()};window.__shr165HandlerCount=()=>[...handlers.values()].reduce((n,set)=>n+set.size,0);
  const mini={initData:init,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(name,fn){if(!handlers.has(name))handlers.set(name,new Set());handlers.get(name).add(fn)},offEvent(name,fn){handlers.get(name)?.delete(fn)}};
  Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
  window.addEventListener("DOMContentLoaded",()=>{let s=document.documentElement.style;s.setProperty("--tg-safe-area-inset-top","32px");s.setProperty("--tg-content-safe-area-inset-top","12px");s.setProperty("--tg-safe-area-inset-bottom","21px")});
 },data.toString());
 const hold=async()=>{if(record&&caseIndex===0)await page.waitForTimeout(650)};
 try{
  await page.goto(origin,{waitUntil:"domcontentloaded"});
  const journey=page.locator('.travel094[data-adventure164]'),receipt=page.locator("[data-decision-result163]");
  await journey.waitFor();
  if(record&&caseIndex===0){
   metric=await ctx.newCDPSession(page);recording=true;
   mkdirSync(proof+"/"+name,{recursive:true});
   metric.on("Page.screencastFrame",({data,sessionId,metadata})=>{
    void metric.send("Page.screencastFrameAck",{sessionId}).catch(()=>{});
    if(!recording||frames.length>=600)return;
    const t=metadata.timestamp||Date.now()/1000;
    if(frames.length&&t-frames.at(-1).time<.085)return;
    const p=proof+"/"+name+"/frame-"+frames.length+".jpg";writeFileSync(p,Buffer.from(data,"base64"));frames.push({path:p,time:t});
   });
   await metric.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:390,maxHeight:844,everyNthFrame:2});
  }
  let state=await get();const permitted=new Set();
  for(const [index,[stage,action]] of path.entries()){
   assert.equal(state.edge.adventure164.stage,stage);
   const meta=state.edge.adventure164.art165;permitted.add(meta.src.split("/").at(-1));
   assert.ok(meta.src.endsWith("_"+currentArt(story.num)[stage]+".webp"),JSON.stringify(meta));
   assert.equal(state.edge.event.choices.length,4);
   const scene=page.locator('.travel094[data-art165=scene] .event095[data-art165] .art165[data-art165-src]');
   await scene.waitFor();await page.locator('[data-adventure164-stage="'+stage+'"]').waitFor();
   await scene.locator('img').evaluate(async img=>{await img.decode();if(!img.naturalWidth)throw Error("Missing illustration")});
   assert.ok((await scene.getAttribute('data-art165-src')).includes(meta.src.split('/').at(-1)));
   const painting=await scene.locator("img").boundingBox();assert.ok(painting&&painting.width>=180&&painting.height>=85,"art is reduced to a thumbnail");
   assert.ok(await journey.evaluate(e=>e.scrollWidth<=e.clientWidth+2));
   assert.equal(await journey.locator('.travel094-actions button').count(),4);
   const spoiler=story.num===1?/_CELLAR|_SECRET/:/_SHADOW|_DEPTH|_MEDALLION/;
   if(index===0)assert.ok(!artRequests.some(s=>spoiler.test(s)),"Downloaded hidden future illustration");
   await page.screenshot({path:proof+"/"+name+"-"+stage+".png"});
   if(story.num===1&&caseIndex===0&&stage==="S10"){
    await scene.getByRole("button",{name:"Увеличить иллюстрацию"}).click();
    const cellarReader=page.locator("dialog.art165-reader[open]");await cellarReader.waitFor();
    await cellarReader.locator("img").evaluate(async img=>{await img.decode()});
    const fullArt=await cellarReader.locator("img").evaluate(img=>({width:img.naturalWidth,height:img.naturalHeight}));
    assert.deepEqual(fullArt,{width:1440,height:810});
    await page.screenshot({path:proof+"/"+name+"-cellar-full.png"});await hold();
    await cellarReader.getByRole("button",{name:"Закрыть иллюстрацию"}).click();
    await page.getByRole("button",{name:"Прочитать описание события"}).click();
    const textReader=page.getByRole("dialog",{name:"Описание: "+state.edge.event.title});await textReader.waitFor();
    assert.equal((await textReader.locator(".event095-full p").first().textContent()),state.edge.event.description);
    await textReader.getByRole("button",{name:"Закрыть описание"}).click();
    await textReader.waitFor({state:"hidden"});
   }
   if(index===0&&caseIndex===0){
    const originalWrites=writes.length;const artUrls=new Set(artRequests);
    await page.emulateMedia({reducedMotion:"no-preference"});
    await page.waitForFunction(()=>document.querySelector('.event095 .art165')?.getAttribute("data-art165-ready")==="true");
    assert.equal(await scene.getAttribute("data-art165-motion"),"full");
    assert.ok(await scene.locator("[data-art165-effect]").count()>0,"scene had no atmospheric effects");
    for(let i=0;i<5;i++){
      await scene.getByRole("button",{name:"Увеличить иллюстрацию"}).click();
      const dlg=page.locator("dialog.art165-reader[open]");await dlg.waitFor();
      await dlg.locator("img").evaluate(async img=>{await img.decode();if(!img.naturalWidth)throw Error("Missing enlarged art")});
      assert.ok(await dlg.evaluate(e=>e.scrollWidth<=e.clientWidth+2));
      if(i===0){await page.screenshot({path:proof+"/"+name+"-enlarged.png"});await hold()}
      await dlg.getByRole("button",{name:"Закрыть иллюстрацию"}).click();await dlg.waitFor({state:"hidden"});
    }
    assert.equal(writes.length,originalWrites,"enlargement wrote game command");
    assert.deepEqual(new Set(artRequests),artUrls,"enlargement requested unrelated art");
    assert.equal(await page.locator("dialog.art165-reader").count(),0,"enlargement leaked mounted dialogs");
    await page.emulateMedia({reducedMotion:"reduce"});
    await page.waitForFunction(()=>document.querySelector('.event095 .art165')?.getAttribute('data-art165-motion')!=="full");
    assert.equal(await scene.locator('[data-art165-effect]').count(),0);
    await page.emulateMedia({reducedMotion:"no-preference"});
    await page.evaluate(()=>window.__shr165TelegramEvent("deactivated"));
    await page.waitForFunction(()=>document.querySelector('.event095 .art165')?.getAttribute('data-art165-motion')==="paused");
    assert.equal(await scene.locator('[data-art165-effect]').count(),0);
    await page.evaluate(()=>window.__shr165TelegramEvent("activated"));
    await page.evaluate(()=>{Object.defineProperty(document,"visibilityState",{configurable:true,get:()=>"hidden"});Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});document.dispatchEvent(new Event("visibilitychange"))});
    await page.waitForFunction(()=>document.querySelector('.event095 .art165')?.getAttribute('data-art165-motion')==="paused");
    await page.evaluate(()=>{Object.defineProperty(document,"visibilityState",{configurable:true,get:()=>"visible"});Object.defineProperty(document,"hidden",{configurable:true,get:()=>false});document.dispatchEvent(new Event("visibilitychange"))});
    await page.reload({waitUntil:"domcontentloaded"});await journey.waitFor();await scene.waitFor();
    assert.equal((await get()).revision,state.revision,"reload wrote game state");
    if(story.num===1&&width===390){
      const initialHandlers=await page.evaluate(()=>window.__shr165HandlerCount());
      const initialRev=state.revision;
      for(let repeat=0;repeat<5;repeat++){
        await page.reload({waitUntil:"domcontentloaded"});await journey.waitFor();await scene.waitFor();
        await scene.locator("img").evaluate(async img=>{await img.decode()});
        const restored=await get();
        assert.equal(restored.revision,initialRev);assert.equal(restored.edge.adventure164.stage,stage);
        assert.equal(await scene.count(),1);
        assert.ok(await scene.locator("[data-art165-effect]").count()<=3);
        assert.ok(await page.evaluate(()=>window.__shr165HandlerCount())<=initialHandlers+2,"Telegram listeners accumulated");
      }
      assert.equal(writes.length,originalWrites,"reopening adventure wrote a game command");
      console.log("five actual adventure reopening checks passed");
    }
    if(story.num===1&&width===320){
      const pattern="**/069_01_01_FOREST_HUT.webp";
      await page.route(pattern,route=>route.abort());
      await page.reload({waitUntil:"domcontentloaded"});await journey.waitFor();await scene.waitFor();
      await page.waitForFunction(()=>document.querySelector('.event095 .art165')?.getAttribute("data-art165-fallback")==="true");
      await scene.locator("img").evaluate(async img=>{await img.decode();if(!img.naturalWidth)throw Error("Fallback unavailable")});
      assert.equal(await scene.locator('[data-art165-effect]').count(),0);
      assert.equal((await get()).revision,state.revision);
      await page.unroute(pattern);
      await page.reload({waitUntil:"domcontentloaded"});await journey.waitFor();await scene.waitFor();
    }
   }
   const opt=state.edge.event.choices.find(c=>c.id.endsWith(":"+action));assert.ok(opt&&!opt.unavailable,JSON.stringify(opt));
   const button=page.locator('[data-travel094-action="'+opt.id+'"]');assert.equal(await button.isDisabled(),false);
   await button.scrollIntoViewIfNeeded();const rect=await button.boundingBox();assert.ok(rect&&rect.height>=44&&rect.x>=-1&&rect.x+rect.width<=width+1);
   const rev=state.revision;await hold();
   const response=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/v030/command"));
   await button.click();assert.ok((await response).ok());state=await get();assert.equal(state.revision,rev+1);
   const outcome=state.edge?.decisionResult163||state.returnSummary?.decisionResult163;
   assert.ok(outcome?.text);if(outcome.art165)permitted.add(outcome.art165.src.split("/").at(-1));
   if(caseIndex===1&&story.num===1&&action==="C01_A")assert.ok(outcome.art165.src.endsWith("_BUCKLE.webp"));
   if(index<path.length-1){
    await receipt.waitFor();assert.equal(await receipt.getAttribute("data-decision-result163"),outcome.id);
    await hold();
   }
   if(index===1&&caseIndex===0){
    const committed=state.revision;await page.reload({waitUntil:"domcontentloaded"});
    await journey.waitFor();assert.equal((await get()).revision,committed,"reload re-applied decision");
   }
  }
  const known=state.chronicleBook.adventure164.find(x=>x.id===story.id);
  assert.equal(known.openedEndings,1);assert.equal(known.decisions.length,path.length);
  const out=state.edge?.decisionResult163||state.returnSummary?.decisionResult163;
  if(caseIndex===0){
   assert.ok(out.art165.src.endsWith(story.num===1?"_SECRET.webp":"_MEDALLION.webp"),JSON.stringify(out.art165));
   await page.locator('.travel094[data-art165=outcome] .art165').waitFor();
  }else{
   assert.ok(!out.art165?.src?.match(/_SECRET|_MEDALLION/));
   if(story.num===2)assert.ok(state.returnSummary,"fatal journey did not return");
  }
  assert.equal(writes.length,path.length);assert.deepEqual(errors,[]);assert.ok(artRequests.every(url=>permitted.has(new URL(url).pathname.split("/").at(-1))),"downloaded unconfirmed story art");
  await page.screenshot({path:proof+"/"+name+"-ending.png"});await hold();
  total+=path.length;
  console.log(JSON.stringify({width,story:story.num,caseIndex,ending:known.ending.title,writes:writes.length,artRequests:artRequests.length,errors}));
 }finally{
  if(recording){recording=false;await metric?.send("Page.stopScreencast").catch(()=>{})}
  if(frames.length>=8){
   const lines=[];
   for(const [i,f] of frames.entries())lines.push("file '"+f.path+"'","duration "+(i+1<frames.length?Math.min(2,Math.max(.05,frames[i+1].time-f.time)):1).toFixed(3));
   lines.push("file '"+frames.at(-1).path+"'");
   const input=proof+"/"+name+"/frames.txt";writeFileSync(input,lines.join("\n")+"\n");
   execFileSync("ffmpeg",["-y","-f","concat","-safe","0","-i",input,"-vf","fps=25,format=yuv420p","-c:v","libx264","-crf","24","-movflags","+faststart",proof+"/story"+story.num+"-390.mp4"],{stdio:"pipe"});
  }
  await ctx.close();await api.dispose();
 }
}
}finally{await browser.close()}
console.log("SHR165 signed mobile acceptance OK",width,total);

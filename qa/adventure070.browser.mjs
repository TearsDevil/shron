/** Signed local-only art acceptance: actual authored decisions, no production accounts. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";

const width=Number(process.argv[2]||390),height={320:568,390:844}[width];
assert.ok(height);
const port=Number(process.env.SHR070_SERVER_PORT||58475),bot="123456:LOCAL_TEST_BOT";
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port,db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(db.search,"");assert.equal(process.env.BOT_TOKEN,bot);assert.equal(process.env.APP_ENV,"development");
const proof=process.env.SHR070_PROOF||"/tmp/shr070-mobile";mkdirSync(proof,{recursive:true});
const record=process.env.SHR070_RECORD==="1"&&width===390;
const selectedStory=process.env.SHR070_ONLY_STORY?Number(process.env.SHR070_ONLY_STORY):null;
const selectedCase=process.env.SHR070_ONLY_CASE?Number(process.env.SHR070_ONLY_CASE):null;
assert.ok(selectedStory===null||[3,4,5,6,7,8].includes(selectedStory));assert.ok(selectedCase===null||[0,1].includes(selectedCase));
const binary=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:binary?await binary.executablePath():process.env.CHROME,args:[...(binary?binary.args.filter(x=>x!=="--single-process"):[]),"--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
const baseline=process.env.SHR070_BASELINE==="1";
const stories=[
{num:3,images:["070_03_01_PROCESSION","070_03_02_CONTRACT"]},
{num:4,images:["070_04_01_MERCHANT","070_04_02_GOODS"]},
{num:5,images:["070_05_01_CAMP","070_05_02_BOOTS"]},
{num:6,images:["070_06_01_APIARY","070_06_02_DIARY"]},
{num:7,images:["070_07_01_DOUBLE","070_07_02_MEMORY"]},
{num:8,images:["070_08_01_CROSSROADS","070_08_02_EVIDENCE"]},
];
let total=0;
try {
for(const story of stories)for(const [caseIndex,path] of [[0,[]]]){
 if(selectedStory!==null&&story.num!==selectedStory||selectedCase!==null&&caseIndex!==selectedCase)continue;
 const name=width+"-story"+story.num+"-"+caseIndex;
 const api=await request.newContext({baseURL:origin});
 const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1701796000+Math.trunc(Math.random()*1000000),first_name:"Радогост"})});
 const secret=createHmac("sha256","WebAppData").update(bot).digest();
 data.set("hash",createHmac("sha256",secret).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 const auth=await api.post("/auth/telegram",{data:{init_data:data.toString()}});assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json(),headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/adventure070_seed.py",snapshot.me.id,String(width),String(story.num),String(caseIndex),String(data.get("user")?JSON.parse(data.get("user")).id:0)],{stdio:"pipe"});
 const get=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json()};
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const page=await ctx.newPage(),errors=[],writes=[],artRequests=[],frames=[],assetErrors=[];
 page.on("response",r=>{if(r.url().includes(origin)&&r.status()>=400&&r.url().includes("/assets/"))assetErrors.push([r.status(),r.url()])});
 let metric,recording=false;
 page.setDefaultTimeout(25000);
 page.on("pageerror",error=>errors.push(error.message));
 page.on("request",r=>{if(new URL(r.url()).pathname==="/v030/command"&&r.method()==="POST")writes.push(r.postDataJSON());if(r.url().includes("070-adventures/")&&r.url().endsWith(".webp"))artRequests.push(r.url())});
 await page.route("https://telegram.org/**",route=>route.fulfill({body:"",contentType:"application/javascript"}));
 await page.addInitScript(init=>{
  Object.defineProperty(navigator,"deviceMemory",{configurable:true,get:()=>8});Object.defineProperty(navigator,"hardwareConcurrency",{configurable:true,get:()=>8});
  const handlers=new Map();window.__shr070TelegramEvent=name=>{for(const fn of handlers.get(name)||[])fn()};window.__shr070HandlerCount=()=>[...handlers.values()].reduce((n,set)=>n+set.size,0);
  const mini={initData:init,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(name,fn){if(!handlers.has(name))handlers.set(name,new Set());handlers.get(name).add(fn)},offEvent(name,fn){handlers.get(name)?.delete(fn)}};
  Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
  window.addEventListener("DOMContentLoaded",()=>{let s=document.documentElement.style;s.setProperty("--tg-safe-area-inset-top","32px");s.setProperty("--tg-content-safe-area-inset-top","12px");s.setProperty("--tg-safe-area-inset-bottom","21px")});
 },data.toString());
 const hold=async()=>{if(record&&caseIndex===0&&story.num===6)await page.waitForTimeout(650)};
 try{
  await page.goto(origin,{waitUntil:"domcontentloaded"});
  const journey=page.locator('.travel094[data-adventure164]'),receipt=page.locator("[data-decision-result163]");
  await journey.waitFor();
  if(record&&caseIndex===0&&story.num===6){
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
  let state=await get(),permitted=new Set();
  for(const [index,stage] of ["S01","S02"].entries()){
   assert.equal(state.edge.adventure164.stage,stage);
   const meta=state.edge.adventure164.art165;
   const filename=story.images[index]+".webp";
   if(!baseline){assert.ok(meta?.src?.endsWith(filename),JSON.stringify(meta));permitted.add(filename);}
   const scene=page.locator('.travel094[data-art165=scene] .event095[data-art165] .art165[data-art165-src]');
   await page.locator('[data-adventure164-stage="'+stage+'"]').waitFor();
   if(!baseline){
    await scene.waitFor();const image=scene.locator("img");
    await image.evaluate(async img=>{await img.decode();if(!img.naturalWidth)throw Error("Missing art")});
    assert.deepEqual(await image.evaluate(img=>[img.naturalWidth,img.naturalHeight]),[1344,756]);
    const painting=await image.boundingBox();assert.ok(painting&&painting.width>=180&&painting.height>=85,JSON.stringify(painting));
    assert.ok(await journey.evaluate(e=>e.scrollWidth<=e.clientWidth+2));
    assert.equal(await journey.locator('.travel094-actions button').count(),4);
    assert.ok(artRequests.every(url=>permitted.has(new URL(url).pathname.split("/").at(-1))),"future/unrelated art requested");
    await page.screenshot({path:proof+"/"+name+"-"+stage+".png"});await hold();
    await scene.getByRole("button",{name:"Увеличить иллюстрацию"}).click();
    const dlg=page.locator("dialog.art165-reader[open]");await dlg.waitFor();
    await dlg.locator("img").evaluate(async img=>await img.decode());
    assert.deepEqual(await dlg.locator("img").evaluate(img=>[img.naturalWidth,img.naturalHeight]),[1344,756]);
    assert.ok(await dlg.evaluate(e=>e.scrollWidth<=e.clientWidth+2));
    await page.screenshot({path:proof+"/"+name+"-"+stage+"-enlarged.png"});await hold();
    await dlg.getByRole("button",{name:"Закрыть иллюстрацию"}).click();await dlg.waitFor({state:"detached"});
    assert.equal((await get()).revision,state.revision);
    if(story.num===6||index===0){
      await page.waitForFunction(()=>document.querySelector('.event095 .art165')?.getAttribute("data-art165-ready")==="true");
      assert.ok(await scene.locator('[data-art165-effect]').count()>=1);
      if(story.num===6&&index===0)assert.equal(await scene.locator('[data-art165-effect=snow]').count(),1);
      await page.emulateMedia({reducedMotion:"reduce"});
      await page.waitForFunction(()=>document.querySelector('.event095 .art165')?.getAttribute("data-art165-motion")==="light");
      assert.equal(await scene.locator('[data-art165-effect]').count(),0);
      await page.emulateMedia({reducedMotion:"no-preference"});
      await page.evaluate(()=>window.__shr070TelegramEvent("deactivated"));
      await page.waitForFunction(()=>document.querySelector('.event095 .art165')?.getAttribute("data-art165-motion")==="paused");
      assert.equal(await scene.locator('[data-art165-effect]').count(),0);
      await page.evaluate(()=>window.__shr070TelegramEvent("activated"));
    }
   }else await page.screenshot({path:proof+"/"+name+"-"+stage+"-before.png"});
   if(index===0){
    const opt=state.edge.event.choices.find(c=>c.id.endsWith(":C01_A"));assert.ok(opt&&!opt.unavailable,JSON.stringify(opt));
    const btn=page.locator('[data-travel094-action="'+opt.id+'"]');await btn.scrollIntoViewIfNeeded();const box=await btn.boundingBox();assert.ok(box&&box.height>=44&&box.x>=-1&&box.x+box.width<=width+1);
    const rev=state.revision,pending=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/v030/command"));await btn.click();assert.ok((await pending).ok());
    state=await get();assert.equal(state.revision,rev+1);assert.equal(state.edge.adventure164.stage,"S02");assert.ok(state.edge.decisionResult163?.text);
    if(state.edge.decisionResult163?.art165)permitted.add(state.edge.decisionResult163.art165.src.split("/").at(-1));
    await receipt.waitFor();assert.equal(await receipt.getAttribute("data-decision-result163"),state.edge.decisionResult163.id);
    await receipt.getByRole("button",{name:"Прочитать итог полностью"}).click();
    const detail=page.getByRole("dialog",{name:"Полный итог решения"});await detail.waitFor();
    assert.ok((await detail.locator(".decision163-text").textContent()).trim().length>0);
    await detail.getByRole("button",{name:"Закрыть итог решения"}).click();await detail.waitFor({state:"hidden"});
    assert.equal((await get()).revision,state.revision);
   }else if(!baseline){
    const rev=state.revision,handlers=await page.evaluate(()=>window.__shr070HandlerCount());
    for(let i=0;i<(story.num===6&&width===390?5:1);i++){
      await page.reload({waitUntil:"domcontentloaded"});await journey.waitFor();await scene.waitFor();
      await scene.locator('img').evaluate(async img=>await img.decode());
      const same=await get();assert.equal(same.revision,rev);assert.equal(same.edge.adventure164.stage,"S02");assert.equal(same.edge.adventure164.art165.src,meta.src);
      assert.equal(await scene.count(),1);assert.ok(await page.evaluate(()=>window.__shr070HandlerCount())<=handlers+2);
    }
   }
  }
  assert.equal(writes.length,1);assert.deepEqual(errors,[]);assert.deepEqual(assetErrors,[]);
  assert.ok(artRequests.every(url=>permitted.has(new URL(url).pathname.split("/").at(-1))));
  total+=2;console.log(JSON.stringify({width,story:story.num,artRequests:artRequests.length,writes:writes.length,errors,assetErrors,baseline}));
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
console.log("SHR070 signed mobile acceptance OK",width,total);

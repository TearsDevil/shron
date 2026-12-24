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
{num:3,stage:"S05",choice:"C05_C",image:"070_03_03_BURIED_ALIVE"},
{num:4,stage:"S05",choice:"C05_C",image:"070_04_03_SOUL_DRAINED"},
{num:5,stage:"S07",choice:"C07_C",image:"070_05_03_FORGOTTEN"},
{num:6,stage:"S05",choice:"C05_D",image:"070_06_03_ETERNAL_WORK"},
{num:7,stage:"S04",choice:"C04_D",image:"070_07_03_BURIED_BY_SELF"},
{num:8,stage:"S09",choice:"C09_D",image:"070_08_03_CURSED_RING"}
];
let total=0;
try {
for(const story of stories)for(const [caseIndex,path] of [[1,[]]]){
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
 const hold=async()=>{if(record&&caseIndex===1&&story.num===8)await page.waitForTimeout(650)};
 try{
  await page.goto(origin,{waitUntil:"domcontentloaded"});
  const journey=page.locator('.travel094[data-adventure164]'),receipt=page.locator("[data-decision-result163]");
  await journey.waitFor();
  if(record&&caseIndex===1&&story.num===8){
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
  let state=await get();
  const target=story.image+".webp",isFinal=url=>/070_\d{2}_03_/.test(new URL(url).pathname.split("/").at(-1));
  assert.equal(state.edge.adventure164.stage,story.stage);
  await page.locator('[data-adventure164-stage="'+story.stage+'"]').waitFor();
  assert.ok(!state.edge.adventure164.art165?.src?.endsWith(target));
  assert.ok(!artRequests.some(isFinal));
  await page.screenshot({path:proof+"/"+name+"-before.png"});await hold();
  const opt=state.edge.event.choices.find(c=>c.id.endsWith(":"+story.choice));assert.ok(opt&&!opt.unavailable,JSON.stringify(opt));
  const btn=page.locator('[data-travel094-action="'+opt.id+'"]');await btn.scrollIntoViewIfNeeded();
  const rev=state.revision,pending=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/v030/command"));await btn.click();assert.ok((await pending).ok());
  const after=await get();assert.equal(after.revision,rev+1);
  const result=after.returnSummary?.decisionResult163;
  assert.ok(result?.art165?.src?.endsWith(target),JSON.stringify(after.returnSummary));
  assert.ok(result.text);assert.ok(result.changes?.length);
  assert.equal(after.returnSummary.lifeOutcome153?.severity,"death");assert.equal(after.returnSummary.lifeOutcome153?.lost_spark,true);
  const dialog=page.locator(".return-dialog[open]");await dialog.waitFor();
  const scene=dialog.locator("[data-decision-result163] .art165");await scene.waitFor();
  await scene.locator("img").evaluate(async img=>await img.decode());
  assert.deepEqual(await scene.locator("img").evaluate(img=>[img.naturalWidth,img.naturalHeight]),[1344,756]);
  assert.ok(await dialog.evaluate(e=>e.scrollWidth<=e.clientWidth+2));
  await page.screenshot({path:proof+"/"+name+"-finish.png"});await hold();
  await scene.getByRole("button",{name:"Увеличить иллюстрацию"}).click();
  const viewer=page.locator("dialog.art165-reader[open]");await viewer.waitFor();
  await viewer.locator("img").evaluate(async img=>await img.decode());
  await page.screenshot({path:proof+"/"+name+"-enlarged.png"});await hold();
  await viewer.getByRole("button",{name:"Закрыть иллюстрацию"}).click();await viewer.waitFor({state:"detached"});
  await page.reload({waitUntil:"domcontentloaded"});
  await dialog.waitFor();await scene.locator("img").evaluate(async img=>await img.decode());
  const same=await get();assert.equal(same.revision,after.revision);assert.deepEqual(same.returnSummary,after.returnSummary);
  assert.equal(writes.length,1);assert.deepEqual(errors,[]);assert.deepEqual(assetErrors,[]);
  assert.ok(artRequests.some(u=>u.endsWith(target)));assert.ok(artRequests.filter(isFinal).every(u=>u.endsWith(target)));
  total++;console.log(JSON.stringify({width,story:story.num,artRequests:artRequests.length,writes:writes.length,errors,assetErrors}));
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
console.log("SHR070 R2 finale mobile acceptance OK",width,total);

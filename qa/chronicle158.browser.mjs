import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const url=process.env.SHRON_CHRONICLE158_ORIGIN??"http://127.0.0.1:58458";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_coop157");
assert.equal(new URL(url).hostname,"127.0.0.1");
const proof=process.env.SHRON_CHRONICLE158_SHOTS;
if(proof)mkdirSync(proof,{recursive:true});
const portable=process.env.SHRON_PORTABLE_CHROME?(await import("@sparticuz/chromium")).default:null;
const browser=await chromium.launch({
 executablePath:portable?await portable.executablePath():process.env.CHROME??"/usr/bin/chromium",
 args:portable?portable.args.filter(x=>x!=="--single-process"):
   ["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader","--autoplay-policy=user-gesture-required"]});
const api=await request.newContext({baseURL:url}), contexts=[];
const initKey=createHmac("sha256","WebAppData").update(bot).digest();

function signature(id,name){
 const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:name})});
 signed.set("hash",createHmac("sha256",initKey).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 return signed.toString();
}
async function auth(init){
 const r=await api.post("/auth/telegram",{data:{init_data:init}});
 assert.equal(r.status(),200,await r.text());
 return r.json();
}
const headers=login=>({Authorization:"Bearer "+login.access_token});
async function client(login,init,width,height){
 const context=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,
  reducedMotion:"no-preference",serviceWorkers:"block",});
 contexts.push(context);
 await context.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await context.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await context.addInitScript(data=>{
  const handlers=new Map(), sockets=[], incoming=[];
  const Native=window.WebSocket;
  const chronicleListeners=new Set();
  const add=window.addEventListener.bind(window),remove=window.removeEventListener.bind(window);
  window.addEventListener=(name,fn,...args)=>{if(name==="shron:chronicle158:update")chronicleListeners.add(fn);return add(name,fn,...args)};
  window.removeEventListener=(name,fn,...args)=>{if(name==="shron:chronicle158:update")chronicleListeners.delete(fn);return remove(name,fn,...args)};
  window.__coopProof={sockets,incoming,counts(){return {chronicle:chronicleListeners.size,telegram:[...handlers.values()].reduce((sum,set)=>sum+set.size,0),sockets:sockets.filter(ws=>ws.readyState===0||ws.readyState===1).length}},emit(name){for(const fn of handlers.get(name)??[])fn();}};
  window.WebSocket=class extends Native {
   constructor(...args){super(...args);
    if(!new URL(args[0],location.href).pathname.startsWith("/ws/hut/"))return;
    sockets.push(this);this.addEventListener("message",event=>{
     try{incoming.push(JSON.parse(event.data).type)}catch{}
    });
   }
  };
  window.Telegram={WebApp:{initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},
   setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},
   onEvent(name,fn){if(!handlers.has(name))handlers.set(name,new Set());handlers.get(name).add(fn);},
   offEvent(name,fn){handlers.get(name)?.delete(fn);}}};
 },init);
 const page=await context.newPage();page.setDefaultTimeout(18000);
 const errors=[];page.on("pageerror",e=>errors.push(e.message));
 await page.goto(url,{waitUntil:"domcontentloaded"});
 await page.waitForFunction(()=>window.__coopProof.incoming.includes("HUT_SNAPSHOT"));
 return {login,context,page,errors,width,height};
}
const book=s=>s.page.locator('dialog.chron158-dialog[open]');
const tab=(s,name)=>book(s).locator('[data-chron158-tab="'+name+'"]');
const list=(s,type)=>book(s).locator('[data-chron158-entry]'+(type?'[data-kind="'+type+'"]':''));
const shot=async(s,name)=>{if(proof)await s.page.screenshot({path:join(proof,s.width+"-"+name+".png"),animations:process.env.SHRON_CHRONICLE162?"allow":"disabled"})};
try{
 const init=[[1701580011,"ТестА"],[1701580012,"ТестБ"],[1701580013,"ТестВ"]].map(([id,name])=>signature(id,name));
 const [a,b,c]=await Promise.all(init.map(auth));
 const ids=[a,b,c].map(x=>x.snapshot.me.id);
 const seed=(mode,n)=>execFileSync(process.env.PYTHON??"python",["qa/chronicle158_seed.py",mode,...ids.slice(0,n)]);
 await seed("init",3);
 const outside=await api.get("/chronicle158",{headers:headers(c)});
 assert.equal(outside.status(),200,await outside.text());
 assert.deepEqual((await outside.json()).entries,[]);
 const denied=await api.get("/chronicle158/profiles/"+ids[0],{headers:headers(c)});
 assert.equal(denied.status(),404);
 const A=await client(a,init[0],320,568),B=await client(b,init[1],390,844);
 for(const s of [A,B]){
  assert.equal(await s.page.evaluate(()=>performance.getEntriesByType("resource").filter(e=>e.name.includes("/chronicle158?")||e.name.includes("/art158/")||e.name.includes("/162-chronicle/")).length),0);
  await s.page.locator('.hearth .home [data-chron158-open]').click();
  await book(s).waitFor();
  await list(s,"return").waitFor();
  assert.equal(await list(s).count(),4);
  if(process.env.SHRON_CHRONICLE162_FAST)continue;
  const icon=list(s,"return").locator('img.chron158-sigil-art').first();
  await icon.scrollIntoViewIfNeeded();
  await icon.waitFor({state:"visible"});
  assert.match(await icon.getAttribute("src"),/\/assets\/by-content\/[0-9a-f]{24}\/assets\/art158\/return\.webp$/);
  assert.equal(await icon.evaluate(i=>i.naturalWidth),128);
  const seal=list(s,"return").locator("time img");
  await seal.waitFor({state:"visible"});
  assert.match(await seal.getAttribute("src"),/art158\/legend\.webp$/);

  for(const name of ["personal","history","great","fallen"]){
   const b=await tab(s,name).boundingBox();
   assert.ok(b&&b.width>=44&&b.height>=44&&b.x>=0&&b.x+b.width<=s.width+1,JSON.stringify(b));
  }
  assert.equal(await s.page.evaluate(()=>document.documentElement.scrollWidth),s.width);
  const trigger=book(s).locator('[data-chron158-filter-trigger]');
  const choices=book(s).getByRole('group',{name:'Род событий'});
  await trigger.tap();
  assert.equal(await trigger.getAttribute('aria-expanded'),'true');
  await choices.waitFor();
  assert.equal(await choices.locator('[data-chron158-filter-kind]').count(),12);
  const bounds=await choices.boundingBox();
  assert.ok(bounds&&bounds.x>=0&&bounds.x+bounds.width<=s.width);
  const targets=await choices.locator('button').evaluateAll(nodes=>nodes.map(node=>node.getBoundingClientRect().height));
  assert.ok(targets.every(height=>height>=44),JSON.stringify(targets));
  await shot(s,"filter-open");
  await trigger.focus();await s.page.keyboard.press("Tab");
  assert.equal(await choices.locator(':focus').getAttribute('data-chron158-filter-kind'),'');
  await s.page.keyboard.press("Escape");
  assert.equal(await trigger.getAttribute('aria-expanded'),'false');
  assert.ok(await book(s).isVisible());
  assert.equal(await trigger.evaluate(e=>document.activeElement===e),true);
  await trigger.tap();await choices.locator('[data-chron158-filter-kind="death"]').tap();
  await list(s,"death").waitFor();
  assert.equal(await list(s).count(),1);
  assert.match(await trigger.getAttribute("aria-label"),/Гибель/);
  await shot(s,"filter-death");
  await trigger.tap();await choices.locator('[data-chron158-filter-kind=""]').tap();
  await list(s,"return").waitFor();assert.equal(await list(s).count(),4);
 }
 const put=async()=>await api.post("/qa-chronicle158/rescue/"+ids[1],{headers:headers(a)});
 const one=await put();assert.equal(one.status(),200,await one.text());assert.equal((await one.json()).created,true);
 const replay=await put();assert.equal((await replay.json()).created,false);
 for(const s of [A,B]){
  await s.page.waitForFunction(()=>window.__coopProof.incoming.includes("chronicle158:update"));
  await list(s,"rescue").waitFor();assert.equal(await list(s,"rescue").count(),1);
  if(process.env.SHRON_CHRONICLE162_FAST)continue;
  await shot(s,"history");
  await tab(s,"great").click();
  await list(s,"boss").waitFor();assert.equal(await list(s).count(),3);
  assert.doesNotMatch(await book(s).innerText(),/Гатейник|ТестА|ТестБ/);
  await shot(s,"great");
  await tab(s,"fallen").click();
  await list(s,"death").waitFor();assert.equal(await list(s).count(),2);
  const filter=book(s).locator('[data-chron158-filter-trigger]');
  await filter.tap();
  assert.equal(await book(s).locator('[data-chron158-filter-kind]').count(),3);
  assert.equal(await book(s).locator('[data-chron158-filter-kind="boss"]').count(),0);
  await book(s).locator('[data-chron158-filter-kind="return"]').tap();
  await list(s,"return").waitFor();assert.equal(await list(s).count(),1);
  await filter.tap();await book(s).locator('[data-chron158-filter-kind=""]').tap();
  await list(s,"death").waitFor();assert.equal(await list(s).count(),2);
  await shot(s,"fallen");
  await book(s).getByRole("button",{name:"Публичный профиль: Мирослава",exact:true}).first().click();
  const profile=s.page.getByRole("dialog",{name:"Публичный профиль"});
  await profile.getByText("Героиня общины").waitFor();
  await profile.getByRole("button",{name:"Закрыть профиль"}).click();
  await tab(s,"personal").click();
  const personal=s.page.getByRole("dialog",{name:"Летопись",exact:true});
  await personal.waitFor();await shot(s,"personal");
  await personal.locator('[data-chron158-open]').click();
  await list(s,"rescue").waitFor();assert.equal(await list(s,"rescue").count(),1);
  if(s===B)await s.context.route("**/art158/return.webp",r=>r.abort());
  await s.page.reload({waitUntil:"domcontentloaded"});
  await s.page.locator('.hearth .home [data-chron158-open]').click();
  await list(s,"rescue").waitFor();assert.equal(await list(s,"rescue").count(),1);
  if(s===B){await list(s,"return").scrollIntoViewIfNeeded();await list(s,"return").locator("[data-art157a]").waitFor();}
  assert.deepEqual(s.errors,[]);
 }
 if(process.env.SHRON_CHRONICLE162){
  const startVideo=process.env.SHRON_CHRONICLE162_VIDEO?async s=>{
   const dir=process.env.SHRON_CHRONICLE162_VIDEO;mkdirSync(dir,{recursive:true});
   const cdp=await s.context.newCDPSession(s.page),frames=[];
   cdp.on("Page.screencastFrame",ev=>{
    const name=String(frames.length).padStart(5,"0")+".jpg";
    writeFileSync(join(dir,name),Buffer.from(ev.data,"base64"));
    frames.push({name,ts:ev.metadata.timestamp??Date.now()/1000});
    void cdp.send("Page.screencastFrameAck",{sessionId:ev.sessionId}).catch(()=>{});
   });
   await cdp.send("Page.startScreencast",{format:"jpeg",quality:87,maxWidth:390,maxHeight:844,everyNthFrame:1});
   return async()=>{await cdp.send("Page.stopScreencast");await cdp.detach();writeFileSync(join(dir,"frames.json"),JSON.stringify(frames));};
  }:async()=>async()=>{};
  // Know the bosses only on A for spoiler checks; B remains genuinely unaware.
  await seed("recognize162",1);
  const openButton=s=>s.page.locator('.hearth .home [data-chron158-open]');
  const closeBook=s=>book(s).getByRole("button",{name:"Закрыть летопись общины"});
  const details=s=>s.page.getByRole("dialog",{name:"Запись летописи",exact:true});
  const openDetail=async(s,entry)=>{
   await entry.locator('[data-chron162-open]').click();await details(s).waitFor();
   const bounds=await details(s).boundingBox();assert.ok(bounds&&bounds.x>=-1&&bounds.x+bounds.width<=s.width+1&&bounds.y>=-1&&bounds.y+bounds.height<=s.height+1,JSON.stringify(bounds));
   const sizes=await details(s).evaluate(e=>[e.scrollWidth,e.clientWidth]);assert.ok(sizes[0]<=sizes[1]+1,JSON.stringify(sizes));
  };
  // Record the known participant without changing the tested viewport.
  const stopVideo=await startVideo(A);
  try{
   for(const s of [A,B]){
    await book(s).locator('.chron162-candle img').waitFor({state:"visible"});
    const count=await s.page.evaluate(()=>window.__coopProof.counts());assert.equal(count.chronicle,1);
    assert.equal(await s.page.evaluate(()=>document.querySelectorAll('dialog.chron158-dialog [data-chron162-miniature]').length),0);
   }
   const live=await api.post("/qa-chronicle162/bellringer/"+ids[1],{headers:headers(a)});
   assert.equal(live.status(),200,await live.text());assert.equal((await live.json()).created,true);
   const replay=await api.post("/qa-chronicle162/bellringer/"+ids[1],{headers:headers(a)});assert.equal((await replay.json()).created,false);
   for(const s of [A,B]){
    await s.page.waitForFunction(()=>document.querySelectorAll('.chron158-dialog [data-kind="boss"]').length===2);
    assert.equal(await list(s,"boss").count(),2);
   }
   if(await book(A).getAttribute('data-chron162-motion')==='full'){
    await book(A).locator('[data-chron162-new-write]').waitFor();
    assert.equal(await book(A).locator('[data-chron162-new-write]').count(),1);
   }
   if(process.env.SHRON_CHRONICLE162_VIDEO)await A.page.waitForTimeout(1400);
   await openDetail(A,list(A,"boss").first());
   const bell=details(A).locator('[data-chron162-miniature="12_bellringer_silence"] > img');
   await bell.waitFor();await A.page.waitForFunction(()=>document.querySelector('[data-chron162-miniature] > img')?.naturalWidth===640);
   assert.match(await bell.getAttribute('src'),/\/assets\/by-content\/[0-9a-f]{24}\/assets\/162-chronicle\//);
   assert.equal(await details(A).locator('.chron162-detail-seal').count(),1);
   assert.ok(await details(A).getByRole("button",{name:"Публичный профиль: Мирослава"}).isVisible());
   await shot(A,"162-bellringer");if(process.env.SHRON_CHRONICLE162_VIDEO)await A.page.waitForTimeout(1200);
   await details(A).getByRole("button",{name:"Закрыть запись"}).click();
   await openDetail(A,list(A,"boss").last());
   await details(A).locator('[data-chron162-miniature="11_gatekeeper_fall"]').waitFor();
   await A.page.waitForFunction(()=>document.querySelector('[data-chron162-miniature] > img')?.naturalWidth===640);
   await shot(A,"162-gatekeeper");if(process.env.SHRON_CHRONICLE162_VIDEO)await A.page.waitForTimeout(1200);
   await details(A).getByRole("button",{name:"Закрыть запись"}).click();
   await openDetail(B,list(B,"boss").first());
   assert.equal(await details(B).locator('[data-chron162-miniature]').count(),0);
   await details(B).locator('[data-chron162-miniature-fallback]').waitFor();
   assert.doesNotMatch(await details(B).innerText(),/Звонарь|Гатейник/);
   await shot(B,"162-hidden-boss");await details(B).getByRole("button",{name:"Закрыть запись"}).click();
   for(const s of [A,B]){
    await openDetail(s,list(s,"rescue").first());
    await s.page.waitForFunction(()=>document.querySelector('[data-chron162-miniature="13_survivor_rescue"] > img')?.naturalWidth===640);
    await shot(s,"162-rescue");if(s===A&&process.env.SHRON_CHRONICLE162_VIDEO)await A.page.waitForTimeout(900);
    await details(s).getByRole("button",{name:"Публичный профиль: Мирослава"}).click();
    const profile=s.page.getByRole("dialog",{name:"Публичный профиль"});await profile.getByText("Героиня общины").waitFor();
    await profile.getByRole("button",{name:"Закрыть профиль"}).click();await details(s).getByRole("button",{name:"Закрыть запись"}).click();
     await s.page.evaluate(()=>window.__coopProof.emit('deactivated'));
    await s.page.waitForFunction(()=>document.querySelector('.chron158-dialog')?.getAttribute('data-chron162-motion')==='paused');
    await s.page.waitForFunction(()=>[...document.querySelector('.chron158-dialog').getAnimations({subtree:true})]
      .filter(a=>/^(chron162|chron158)-/.test(a.animationName??"")).every(a=>a.playState!=="running"));
    const paused=await s.page.evaluate(()=>[...document.querySelectorAll('.chron162-candle-glow,.chron162-candle-flame')].map(e=>getComputedStyle(e).animationPlayState));
    assert.deepEqual(paused,["paused","paused"]);
    await s.page.evaluate(()=>window.__coopProof.emit('activated'));
    await s.page.emulateMedia({reducedMotion:"reduce"});
    await s.page.waitForFunction(()=>document.querySelector('.chron158-dialog')?.getAttribute('data-chron162-motion')==='reduced');
    assert.equal(await book(s).locator('[data-chron162-new-write]').count(),0);
    await shot(s,"162-reduced");
    await s.page.emulateMedia({reducedMotion:"no-preference"});
    const normal=await s.page.evaluate(()=>window.__coopProof.counts());
    const memory=await s.context.newCDPSession(s.page),cycles=[];
    await memory.send("HeapProfiler.collectGarbage");
    const initialHeap=(await memory.send("Runtime.getHeapUsage")).usedSize;
    const initialDOM=await memory.send("Memory.getDOMCounters");
    for(let i=0;i<5;i++){
     await closeBook(s).click();await book(s).waitFor({state:"detached"});
     assert.equal(await s.page.evaluate(()=>window.__coopProof.counts().chronicle),0);
     assert.equal(await s.page.locator('.chron162-candle,.chron162-write,.chron162-detail').count(),0);
     const t=Date.now();await openButton(s).click();await list(s,"rescue").waitFor();
     const counts=await s.page.evaluate(()=>window.__coopProof.counts());assert.deepEqual(counts,normal);
     assert.equal(await s.page.locator('.chron162-candle').count(),1);
     assert.equal(await book(s).locator('[data-chron162-new-write]').count(),0);
     const ms=Date.now()-t;
     await memory.send("HeapProfiler.collectGarbage");
     const heap=(await memory.send("Runtime.getHeapUsage")).usedSize;
     const dom=await memory.send("Memory.getDOMCounters");
     cycles.push({ms,heap,dom,handlers:counts});
    }
    await memory.detach();
    console.log("SHR162 five cycles",s.width,JSON.stringify({initialHeap,initialDOM,cycles}));
    assert.ok(cycles.at(-1).dom.nodes<=cycles[0].dom.nodes+150,JSON.stringify(cycles));
    assert.ok(cycles.at(-1).heap<=cycles[0].heap+2_000_000,JSON.stringify(cycles));
    assert.deepEqual(s.errors,[]);
   }
   // B never requests boss artwork; forcing failed rescue asset in a fresh page retains the mark.
   const urls=await B.page.evaluate(()=>performance.getEntriesByType("resource").map(e=>e.name));assert.ok(!urls.some(x=>x.includes('11_gatekeeper_fall')||x.includes('12_bellringer_silence')));
   await B.context.route("**/assets/162-chronicle/13_survivor_rescue.webp",r=>r.abort());
   await openDetail(B,list(B,"rescue").first());
   await details(B).locator('[data-chron162-miniature-fallback]').waitFor();
   assert.ok(await details(B).locator('.chron162-detail-text').isVisible());
   await details(B).getByRole("button",{name:"Закрыть запись"}).click();
   assert.deepEqual(B.errors,[]);
   console.log("Chronicle 162: recognized vs redacted, actual socket update, art lazy, great detail, profile, five opens, Telegram pause, reduced mode.");
  }finally{await stopVideo();}
 }
 if(!process.env.SHRON_CHRONICLE162_FAST)console.log("Chronicle 158: two signed player sessions 320/390, same-hut WS, private cross-hut profile, 4 sections, accessible artistic filter, reopen and no duplicates");
}finally{
 for(const context of contexts)await context.close();
 await api.dispose();await browser.close();
}

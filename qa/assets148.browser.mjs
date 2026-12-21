import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {chromium,request} from "playwright-core";

// Run once from each checkout with its own Vite build, API process and disposable DB.
// No context.route/cache purge: reopen metrics retain true Chromium HTTP cache behavior.
const origin=new URL(process.env.SHRON148_ORIGIN??"http://127.0.0.1:58447").origin;
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(new URL(origin).hostname,"127.0.0.1");
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.BOT_TOKEN,bot);
assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin});
const bundled=process.env.SHRON148_SPARTICUZ==="1"?(await import("@sparticuz/chromium")).default:null;
const browser=await chromium.launch({executablePath:process.env.CHROME,args:bundled?.args??["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"],timeout:12000});
const results=[];
try {
 const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700940390,first_name:"Ива"})});
 const key=createHmac("sha256","WebAppData").update(bot).digest();
 signed.set("hash",createHmac("sha256",key).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 const auth=await api.post("/auth/telegram",{data:{init_data:signed.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const {snapshot}=await auth.json();
 execFileSync("python",["qa/journey094_seed.py",snapshot.me.id,"390","home"],{stdio:"pipe"});
 const ctx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 try {
  await ctx.addInitScript(data=>{
   performance.setResourceTimingBufferSize(4000);
   window.shronLong148=[];
   try{new PerformanceObserver(list=>{
    window.shronLong148.push(...list.getEntries().map(e=>[e.startTime,e.duration]));
    window.shronLong148=window.shronLong148.slice(-100);
   }).observe({type:"longtask",buffered:true});}catch{}
   window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
  },signed.toString());
  const page=await ctx.newPage();page.setDefaultTimeout(17000);
  const cdp=await ctx.newCDPSession(page);
  await cdp.send("Network.enable");
  // Same synthetic Telegram host and disabled off-origin fonts on both arms.
  // Request interception at the page level would disable HTTP caching.
  await cdp.send("Network.setBlockedURLs",{urls:["https://telegram.org/*","https://fonts.googleapis.com/*","https://fonts.gstatic.com/*"]});
  const requests=new Map();
  cdp.on("Network.requestWillBeSent",e=>{
   if(e.request.url.startsWith(origin+"/"))requests.set(e.requestId,{path:new URL(e.request.url).pathname,start:e.wallTime*1000});
  });
  cdp.on("Network.requestServedFromCache",e=>{const r=requests.get(e.requestId);if(r)r.cache=true;});
  cdp.on("Network.responseReceived",e=>{const r=requests.get(e.requestId);if(r)r.cache ||= e.response.fromDiskCache||e.response.fromServiceWorker;});
  cdp.on("Network.loadingFinished",e=>{const r=requests.get(e.requestId);if(r)r.bytes=e.encodedDataLength;});
  // Optional shared throttle; same settings for both builds.
  if(process.env.SHRON148_THROTTLE==="1")await cdp.send("Network.emulateNetworkConditions",{
   offline:false,latency:80,downloadThroughput:375000,uploadThroughput:125000,connectionType:"cellular4g"
  });
  const errors=[];
  page.on("pageerror",error=>errors.push(error.message));
  const map=page.getByRole("dialog",{name:"Живая карта долины"});
  const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
  const home=page.locator(".home .map").first();
  const mapControl=map.getByRole("button",{name:"Закрыть карту",exact:true});
  const travel=page.locator(".travel094");
  const frame=()=>page.evaluate(()=>new Promise((resolve,reject)=>{
    const kill=setTimeout(()=>reject(new Error("No visible animation frame")),4000);
    requestAnimationFrame(()=>requestAnimationFrame(()=>{clearTimeout(kill);resolve(performance.now());}));
  }));
  const decoded=async loc=>{
   await loc.waitFor({state:"visible"});
   await loc.evaluate(async node=>{await node.decode(); if(!node.naturalWidth)throw Error(node.currentSrc);});
  };
  const measure=async(label,action,visible,art=null,restore=null,cold=false)=>{
   const start=cold?0:await page.evaluate(()=>performance.now());
   const epoch=cold?Date.now():await page.evaluate(s=>performance.timeOrigin+s,start);
   try {
    await action();
    await visible.waitFor();
    const dom=await page.evaluate(()=>performance.now());
    if(art)await decoded(art);
    const paint=await frame();
    // Fixed equal settling window counts requests triggered during the transition;
    // measurement excludes subsequent close/reopen and independent API fixture traffic.
    await page.waitForTimeout(450);
    const samples=await page.evaluate(({origin,start})=>performance.getEntriesByType("resource")
     .filter(e=>e.startTime>=start&&e.name.startsWith(origin+"/"))
     .map(e=>({path:new URL(e.name).pathname,end:e.responseEnd,transfer:e.transferSize,body:e.encodedBodySize})),{origin,start});
    const assets=samples.filter(e=>/\.(webp|png|jpe?g|svg|js|css|mp3|ogg|woff2?)$/i.test(e.path));
    const wires=[...requests.values()].filter(r=>r.start>=epoch&&Number.isFinite(r.bytes)&&/\.(webp|png|jpe?g|svg|js|css|mp3|ogg|woff2?)$/i.test(r.path));
    const trace=await page.evaluate(start=>({
      marks:Object.fromEntries(performance.getEntriesByType("mark").filter(e=>e.startTime>=start&&/shron-(map|travel):/.test(e.name)).map(e=>[e.name,Math.round(e.startTime-start)])),
      longTasks:window.shronLong148.filter(([t])=>t>=start).map(([t,d])=>[Math.round(t-start),Math.round(d)]),
      sameMireNode:window.firstMire148?document.querySelector(".travel081-bg")===window.firstMire148.deref():null,
      parked:!!document.querySelector(".travel081-stage[hidden] .travel081-bg")
    }),start);
    results.push({label,...trace,cdpTransferredBytes:wires.reduce((sum,r)=>sum+r.bytes,0),cdpCompletedAssets:wires.length,
      cdpCacheResponses:wires.filter(r=>r.cache).length,domMs:Math.round(dom-start),decodedAndFrameMs:Math.round(paint-start),
      observedAssetEndMs:assets.length?Math.round(Math.max(...assets.map(x=>x.end))-start):null,
      transferBytes:assets.reduce((s,x)=>s+x.transfer,0),encodedBytes:assets.reduce((s,x)=>s+x.body,0),
      networkAssets:assets.filter(e=>e.transfer>0).length,
      zeroTransferWithBody:assets.filter(e=>e.transfer===0&&e.body>0).length,
      completedAssets:assets.length,windowAfterPaintMs:450,
      largest:assets.sort((a,b)=>b.transfer-a.transfer).slice(0,5).map(x=>[x.path,x.transfer])});
    if(restore)await restore().catch(error=>errors.push(label+" close: "+error.message.split("\n")[0]));
    return true;
   }catch(error){results.push({label,error:error.message.split("\n")[0]});return false;}
  };
  const closeMap=()=>map.getByRole("button",{name:"Закрыть карту",exact:true}).click();
  const closeBag=()=>bag.getByRole("button",{name:"Закрыть",exact:true}).click();
  await measure("cold-shell",()=>page.goto(origin,{waitUntil:"commit"}),home,null,null,true);
  await measure("map-first",()=>home.click(),mapControl,map.locator(".world079__ground"),closeMap);
  await measure("map-reopen",()=>home.click(),mapControl,map.locator(".world079__ground"),closeMap);
  for(const name of ["bag-first","bag-reopen"]){
   await measure(name,()=>page.locator(".home .bag").click(),bag.getByRole("button",{name:"Закрыть",exact:true}),null,closeBag);
   await bag.waitFor({state:"hidden"}).catch(error=>errors.push(name+" sync: "+error.message.split("\n")[0]));
  }
  const destinations=[["forest","overgrown_edge","depart-side"],["mire","REG_045_ROTTEN_MIRE","depart-road"]];
  if(process.env.SHRON148_EXTRA==="1")destinations.push(["mire-repeat","REG_045_ROTTEN_MIRE","depart-road"]);
  for(const [name,target,tag] of destinations){
   try {
    await home.click();
    await map.locator('.world093__point[data-area="'+target+'"]').click();
    const button=map.locator('[data-map-action="'+tag+'"]').first();
    const started=await measure(name+"-enter",()=>button.click(),travel.locator('[data-journey-action="home"]:enabled').first(),page.locator(".travel081-bg:visible").first());
    if(started&&name==="mire")
     await page.evaluate(()=>{window.firstMire148=new WeakRef(document.querySelector(".travel081-bg"));});
    if(started||(await travel.isVisible())){
     await measure(name+"-return",()=>travel.locator('[data-journey-action="home"]:visible').first().click(),home);
     const receipt=page.getByRole("dialog",{name:"Вернулся в схрон"});
     if(await receipt.isVisible()){await receipt.getByRole("button",{name:"Закрыть",exact:true}).click();await receipt.waitFor({state:"hidden"});}
    }else if(await map.isVisible())await closeMap();
   }catch(error){results.push({label:name,error:error.message.split("\n")[0]});}
  }
  if(process.env.SHRON148_EXTRA==="1")await measure("warm-shell-reload",()=>page.reload({waitUntil:"commit"}),home,null,null,true);
  console.log(JSON.stringify({version:process.env.SHRON148_LABEL??"unlabelled",viewport:"390x844",
   throttled:process.env.SHRON148_THROTTLE==="1",mockExternalTelegramAndFonts:true,
   caveat:"First panels are a fresh in-session open; reopens are the same Chromium page. Double RAF is not GPU paint. Resource totals exclude work outside the sample window.",
   results,errors},null,2));
  if(process.env.SHRON148_ENFORCE==="1"){
   assert.deepEqual(errors,[]);
   for(const name of ["cold-shell","map-first","map-reopen","bag-first","bag-reopen","mire-enter","mire-return","mire-repeat-enter","warm-shell-reload"]){
    const row=results.find(sample=>sample.label===name);
    assert.ok(row&&!row.error,JSON.stringify(row??{missing:name}));
   }
   assert.equal(results.find(row=>row.label==="mire-return")?.parked,true,"keep only the real backplate at home");
   assert.equal(results.find(row=>row.label==="mire-repeat-enter")?.sameMireNode,true,"reuse the exact same painted background node");
  }
 }finally{await ctx.close();}
}finally{await api.dispose();await browser.close();}

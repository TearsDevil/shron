/** Short performance samples on a signed throwaway local hero. Defaults: 390×844, 80 ms, 5 Mbit/s, 2× CPU. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {chromium,request} from "playwright-core";

const port=Number(process.env.SHRON_UI097_PORT||58097), width=Number(process.env.SHRON_PERF_WIDTH||390);
const height={320:568,390:844,402:874}[width];
assert.ok(height);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port, bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_ui097");
assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700970000+width,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const initial=await auth.json();
 if(!process.env.SHRON_PERF_ALREADY_SEEDED)
   execFileSync("python",["qa/ui097_seed.py",initial.snapshot.me.id,String(width)],{stdio:"pipe"});
 const session={Authorization:"Bearer "+initial.access_token};
 const read=async()=>{const r=await api.get("/hut/snapshot",{headers:session});assert.ok(r.ok());const s=await r.json();return JSON.stringify([s.me.hp,s.me.stamina,s.me.inventory,s.hut.shared_storage]);};
 const state=await read();
 browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--disable-gpu","--disable-webgl"]});
 const samples=[];
 for(let run=0;run<Number(process.env.SHRON_PERF_SAMPLES||3);run++){
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"reduce"});
  const page=await ctx.newPage(), cdp=await ctx.newCDPSession(page), requests=[], errors=[];
  page.setDefaultTimeout(25000);
  await cdp.send("Network.enable");
  // Playwright routing turns off the HTTP cache. Block only the external bridge via CDP instead.
  await cdp.send("Network.setBlockedURLs",{urls:["https://telegram.org/*"]});
  await cdp.send("Network.emulateNetworkConditions",{offline:false,latency:80,downloadThroughput:625000,uploadThroughput:312500});
  await cdp.send("Emulation.setCPUThrottlingRate",{rate:2});
  cdp.on("Network.responseReceivedExtraInfo",e=>requests.push([e.requestId,e.statusCode]));
  const paths=new Map();
  cdp.on("Network.requestWillBeSent",e=>{
    if(e.request.url.startsWith(origin+"/"))paths.set(e.requestId,new URL(e.request.url).pathname);
  });
  page.on("pageerror",error=>errors.push(error.message));
  await page.addInitScript(data=>{
   const mini={initData:data, platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
   Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
   window.addEventListener("DOMContentLoaded",()=>{
    document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");
    document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","12px");
    document.documentElement.style.setProperty("--tg-safe-area-inset-bottom","21px");
   });
  },init.toString());
  const record={};
  const bagButton=page.locator(".home .bag");
  const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
  const chest=page.getByRole("dialog",{name:"Общий ларь"});
  const bench=page.getByRole("dialog",{name:/^Верстак/});
  const mapClose=page.locator(".world079__top button");
  const close=async pane=>{await pane.getByRole("button",{name:"Закрыть",exact:true}).press("Enter");await pane.waitFor({state:"detached"});};
  const timed=async(name,trigger,locator)=>{
   const start=performance.now();
   await trigger();
   await locator.waitFor();
   record[name]=Math.round(performance.now()-start);
   console.error(name,record[name]);
  };
  await timed("boot",()=>page.goto(origin,{waitUntil:"domcontentloaded"}),bagButton);
  record.startup=await page.evaluate(()=>performance.getEntriesByType("resource")
    .filter(x=>x.initiatorType==="script"&&x.name.startsWith(location.origin))
    .reduce((a,x)=>a+x.encodedBodySize,0));
  for(let i=0;i<2;i++){
   await timed("bag"+i,()=>bagButton.press("Enter"),bag.locator(".pack-grid .pack-tile").first());await close(bag);
  }
  await timed("chest",()=>page.locator(".fixture.chest").press("Enter"),chest.getByRole("heading",{name:"Общий ларь"}));await close(chest);
  await timed("down",()=>page.locator(".fixture.hatch_stand").press("Enter"),page.locator(".workshop button.workbench"));
  await timed("bench",()=>page.locator(".workshop button.workbench").press("Enter"),bench.locator(".guild button").first());await close(bench);
  await timed("up",()=>page.locator(".workshop button.stairs").press("Enter"),page.locator(".home .map"));
  for(let i=0;i<3;i++){
   await timed("map"+i,()=>page.locator(".home .map").press("Enter"),mapClose);
   await page.locator(".world079__ground").evaluate(img=>img.decode());
   await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(resolve)));
   record["mapArt"+i]=await page.evaluate(()=>Math.round(performance.now()-performance.getEntriesByName("shron-map:open").at(-1).startTime));
   await mapClose.evaluate(el=>el.click());
   await mapClose.waitFor({state:"detached"});
   assert.equal(await page.locator(".world079 canvas").count(),0);
  }
  // HTTP reload (not the browser's force-refresh): same context, new document, normal cache semantics.
  const index=requests.length;
  await timed("warmBoot",()=>page.goto(origin,{waitUntil:"domcontentloaded"}),bagButton);
  record.warmCabinWire=requests.slice(index).filter(([id])=>/^\/assets\/(?:0511|0512|052|071)\//.test(paths.get(id)||"")).length;
  record.huntReads=[...paths.values()].filter(path=>path==="/v087/hunt").length;
  record.craftReads=[...paths.values()].filter(path=>path==="/crafting/book").length;
  assert.deepEqual(errors,[]);
  assert.equal(await read(),state,"inspection must not modify inventory, HP, stamina or storage");
  samples.push(record);
  console.error(JSON.stringify(record));
  await ctx.close();
 }
 console.log(JSON.stringify({width,height,latencyMs:80,downMbps:5,cpuSlowdown:2,mapRenderer:"static (WebGL disabled for timings)",samples},null,2));
}finally{await api.dispose();if(browser)await browser.close();}

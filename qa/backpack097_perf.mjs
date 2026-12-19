/** Measure a cold and repeated backpack open in fresh, signed loopback
 * Chromium contexts. The 390×844 mobile dimensions emulate a viewport,
 * not Safari/iPhone performance. Use a fresh shron_ui097 test DB per build.
 * See the safety checks in ui097_seed.py. Do not point at live user data. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {request,chromium} from "playwright-core";
const port=Number(process.env.SHRON_UI097_PORT||58097), origin="http://127.0.0.1:"+port, bot="123456:LOCAL_TEST_BOT";
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const trials=Number(process.argv[2]||5);
assert.ok(Number.isInteger(trials)&&trials>=1&&trials<=10);
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_ui097");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700970390,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
 assert.ok(auth.ok(),await auth.text());
 const {snapshot}=await auth.json();
 execFileSync("python",[fileURLToPath(new URL("./ui097_seed.py",import.meta.url)),snapshot.me.id,"390"]);
 browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--host-resolver-rules=MAP telegram.org ~NOTFOUND"]});
 for(const profile of ["local","mobile"]){
  for(let trial=1;trial<=trials;trial++){
   const ctx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"reduce"});
   try{
    const page=await ctx.newPage();
    await page.addInitScript(data=>{
     const mini={initData:data, platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
     Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
     window.addEventListener("DOMContentLoaded",()=>{const {style}=document.documentElement;style.setProperty("--tg-safe-area-inset-top","32px");style.setProperty("--tg-content-safe-area-inset-top","12px");style.setProperty("--tg-safe-area-inset-bottom","21px");});
    },init.toString());
    const cdp=await ctx.newCDPSession(page);
    if(profile==="mobile"){
     await cdp.send("Network.enable");
     await cdp.send("Network.emulateNetworkConditions",{offline:false,latency:120,downloadThroughput:200000,uploadThroughput:80000,connectionType:"cellular4g"});
     await cdp.send("Emulation.setCPUThrottlingRate",{rate:2});
    }
    await page.goto(origin,{waitUntil:"domcontentloaded"});
    const launcher=page.locator(".home .bag");
    await launcher.waitFor();
    await launcher.evaluate(el=>el.addEventListener("click",()=>performance.mark("bag-tap"),{once:true,capture:true}));
    for(const state of ["first","repeat"]){
     if(state==="repeat")await launcher.evaluate(el=>el.addEventListener("click",()=>performance.mark("bag-tap"),{once:true,capture:true}));
     await launcher.tap();
     const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
     await bag.locator(".pack-grid .pack-tile").first().waitFor();
     const metrics=await bag.evaluate(async el=>{
      const tap=performance.getEntriesByName("bag-tap").at(-1)?.startTime;
      const controls=performance.now();
      if(tap===undefined)throw Error("missing tap");
      const pane=el.getBoundingClientRect();
      const images=[...el.querySelectorAll("img")].filter(im=>{const b=(im.closest(".atlas-cell")??im).getBoundingClientRect();return b.width>0&&b.height>0&&b.top<Math.min(pane.bottom,innerHeight)&&b.bottom>Math.max(0,pane.top);});
      const errors=[];
      await Promise.all(images.map(im=>im.decode().catch(()=>errors.push(im.src))));
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      const done=performance.now();
      const byName=new Set(images.map(im=>im.currentSrc||im.src));
      const assets=performance.getEntriesByType("resource").filter(e=>e.startTime>=tap&&byName.has(e.name)).map(e=>[new URL(e.name).pathname,e.transferSize,Math.round(e.responseEnd-tap)]);
      const fetches=performance.getEntriesByType("resource").filter(e=>e.startTime>=tap&&e.initiatorType==="fetch"&&!new URL(e.name).pathname.startsWith("/v030")).map(e=>new URL(e.name).pathname);
      return {interactive:Math.round(controls-tap),complete:Math.round(done-tap),images:byName.size,assets,fetches,errors};
     });
     assert.equal(metrics.errors.length,0,JSON.stringify(metrics.errors));
     console.log(JSON.stringify({profile,trial,state,...metrics}));
     await bag.getByRole("button",{name:"Закрыть",exact:true}).click();
     await bag.waitFor({state:"detached"});
    }
   }finally{await ctx.close();}
  }
 }
}finally{await browser?.close();await api.dispose();}

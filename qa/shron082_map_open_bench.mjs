// Standalone signed browser benchmark. Requires local disposable backend and normal seeded hero.
// SHRON_MAP_BENCH_INIT_DATA is only for a local test bot. Do not pass real Telegram data.
import assert from "node:assert/strict";
import {chromium} from "playwright-core";

const origin=process.env.SHRON_MAP_BENCH_ORIGIN||"http://127.0.0.1:58077";
const u=new URL(origin);
assert.equal(u.protocol,"http:");assert.equal(u.hostname,"127.0.0.1");assert.ok(u.port);
assert.ok(!u.username&&!u.password&&!u.search&&!u.hash&&u.pathname==="/");
const initData=process.env.SHRON_MAP_BENCH_INIT_DATA;
assert.ok(initData,"provide locally signed init data for seeded household character");
assert.ok(process.env.CHROME,"provide local Chromium executable");
const [width,height]=String(process.env.SHRON_MAP_BENCH_VIEWPORT||"390x844").split("x").map(Number);
const passes=Math.max(1,Math.min(5,Number(process.env.SHRON_MAP_BENCH_PASSES||3)));
const idle=Number(process.env.SHRON_MAP_BENCH_IDLE_MS||0);
const requiredArt=process.env.SHRON_MAP_BENCH_PRIVATE!=="0";
const b=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
try{
 for(let pass=0;pass<passes;pass++){
 const ctx=await b.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 try{
  await ctx.route("https://telegram.org/**",route=>route.fulfill({body:""}));
  await ctx.route("https://fonts.googleapis.com/**",route=>route.fulfill({body:""}));
  await ctx.addInitScript(s=>{window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},initData);
  const page=await ctx.newPage(),errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  await page.goto(origin,{waitUntil:"domcontentloaded"});
  const mapButton=page.locator(".home .map");await mapButton.waitFor();
  if(idle>0)await page.waitForTimeout(idle);
  for(const kind of ["first","repeat"]){
   await page.evaluate(()=>{
    for(const n of ["open","shell","renderer","first-canvas","base-paint","ground-frame","landmarks","effects"])performance.clearMarks("shron-map:"+n);
    performance.mark("bench-map:tap-start");
   });
   await mapButton.tap();
   await page.locator(".world079__map").waitFor();
   await page.evaluate(()=>performance.mark("bench-map:visible"));
   const art=page.locator(requiredArt?".world079__map[data-render=private-art]":".world079__map[data-render=pixi],.world079__map[data-render=private-art]");
   await art.waitFor();await page.evaluate(()=>performance.mark("bench-map:art-ready"));
   if(kind==="first")await page.waitForTimeout(350);
   const times=await page.evaluate(()=>{
    const at=performance.getEntriesByName("bench-map:tap-start").at(-1).startTime;
    const relative=n=>{
     const mark=performance.getEntriesByName(n).at(-1);
     return mark?Math.round(mark.startTime-at):null;
    };
    const marks={};
    for(const n of ["open","shell","renderer","first-canvas","base-paint","ground-frame","landmarks","effects"])marks[n]=relative("shron-map:"+n);
    return {visibleMs:relative("bench-map:visible"),mapArtMs:relative("bench-map:art-ready"),marks,
     pictureRequests:performance.getEntriesByType("resource").filter(e=>e.name.includes("/assets/world078-private/")).map(e=>({file:e.name.split("/").at(-1),start:Math.round(e.startTime-at),finish:Math.round(e.responseEnd-at)}))};
   });
   await page.locator(".world079__map canvas").waitFor();
   assert.equal(await page.locator(".world079__map canvas").count(),1);
   console.log(JSON.stringify({pass,kind,width,height,idle,...times}));
   await page.getByRole("button",{name:"Закрыть карту"}).tap();
   await page.locator(".world079__map").waitFor({state:"detached"});
  }
  assert.deepEqual(errors,[]);
 }finally{await ctx.close();}
 }
}finally{await b.close();}

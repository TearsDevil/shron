/** Shared signed native 182 QA with isolated local database only. */
import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync,existsSync,statSync} from "node:fs";
import {join,resolve} from "node:path";
import {chromium,request} from "playwright-core";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(db.search,"");
export const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58448),bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
export const api=await request.newContext({baseURL:origin});
export const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
const contexts=[];
export const heights={320:568,375:812,390:844,402:874,430:932};
export async function makeActors(mode,presets){
 const actors=[];
 for(const preset of presets){
  const tg=1825000000+randomInt(1,900000),init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:"QA182"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const r=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(r.ok(),await r.text());const a=await r.json();
  actors.push({tg,preset,id:a.snapshot.me.id,init:init.toString(),headers:{Authorization:"Bearer "+a.access_token}});
 }
 if(mode!=="new")execFileSync("python",["qa/hero184_world_seed.py",mode,JSON.stringify(actors.map(({tg,preset,id})=>({tg,preset,id})))],{stdio:"pipe"});
 return actors;
}
export async function read(a,path="/v030/snapshot"){const r=await api.get(path,{headers:a.headers});assert.ok(r.ok(),await r.text());return r.json();}
export async function direct(a,action){const s=await read(a),r=await api.post("/v030/command",{headers:a.headers,data:{revision:s.revision,action}});assert.ok(r.ok(),await r.text());return r.json();}
export async function session(a,width,folder,record=false,baseline=false){
 mkdirSync(folder,{recursive:true});const ctx=await browser.newContext({viewport:{width,height:heights[width]},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"no-preference"});contexts.push(ctx);
 const baselineDist=process.env.SHR182_BASELINE_DIST;
 await ctx.route("**/*",r=>{
  const url=new URL(r.request().url());if(url.origin!==origin)return r.fulfill({body:""});
  if(baseline&&baselineDist&&r.request().method()==="GET"){
   let p=url.pathname==="/"?"/index.html":url.pathname;
   if(p.startsWith("/assets/by-content/"))p=p.replace(/^\/assets\/by-content\/[^/]+/,"");
   if(p==="/index.html"||p.startsWith("/assets/")){const file=resolve(baselineDist,"."+p);if(file.startsWith(resolve(baselineDist)+"/")&&existsSync(file)&&statSync(file).isFile())return r.fulfill({path:file});}
  }
  return r.continue();
 });
 await ctx.addInitScript(data=>{
  const handlers=new Map(),sockets=[];const Native=window.WebSocket;window.WebSocket=class extends Native{constructor(...args){super(...args);if(new URL(args[0],location.href).pathname.startsWith("/ws/hut/"))sockets.push(this)}};
  const bridge={initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(n,f){if(!handlers.has(n))handlers.set(n,new Set());handlers.get(n).add(f)},offEvent(n,f){handlers.get(n)?.delete(f)}};
  Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:bridge}),set(){}});
  let clears=0,created=0,closed=0,liveBytes=0;const sizes=new WeakMap(),poses=new Set(),quality=new Set(),cc=CanvasRenderingContext2D.prototype.clearRect,create=window.createImageBitmap,close=ImageBitmap.prototype.close;
  CanvasRenderingContext2D.prototype.clearRect=function(...args){if(this.canvas.matches?.(".hero179d-canvas"))clears++;return Reflect.apply(cc,this,args)};
  window.createImageBitmap=async(...args)=>{const b=await create(...args);created++;const size=b.width*b.height*4;sizes.set(b,size);liveBytes+=size;return b};
  ImageBitmap.prototype.close=function(){closed++;liveBytes-=sizes.get(this)||0;sizes.delete(this);return close.call(this)};
  const collect=()=>{for(const canvas of document.querySelectorAll(".hero179d-canvas[data-hero-pose]"))poses.add(canvas.dataset.heroPose);
   for(const hero of document.querySelectorAll('.travel182-origin [data-hero-render="skeletal179d"]'))if(hero.dataset.heroWorld==="moving")quality.add(hero.dataset.heroQuality)};
  new MutationObserver(collect).observe(document,{subtree:true,childList:true,attributes:true,attributeFilter:["data-hero-pose","data-hero-world","data-hero-quality","data-hero-render"]});
  window.__qa182={emit(n){bridge.isActive=n!=="deactivated";for(const f of [...handlers.get(n)??[]])f()},resetPoses(){poses.clear();quality.clear()},metrics:()=>({clears,created,closed,liveBytes,poses:[...poses],movingQuality:[...quality],listeners:[...handlers.values()].reduce((s,x)=>s+x.size,0),sockets:sockets.filter(x=>x.readyState===1).length,wsOpened:sockets.length,canvas:document.querySelectorAll(".hero179d-canvas").length,backing:[...document.querySelectorAll(".hero179d-canvas")].reduce((n,c)=>n+c.width*c.height*4,0)})};
  window.addEventListener("DOMContentLoaded",()=>{let s=document.documentElement.style;s.setProperty("--tg-safe-area-inset-top","32px");s.setProperty("--tg-content-safe-area-inset-top","12px");s.setProperty("--tg-content-safe-area-inset-bottom","21px")});
 },a.init);
 const page=await ctx.newPage(),errors=[],assets=[],urls=[],posts=[];page.setDefaultTimeout(20000);
 page.on("pageerror",e=>errors.push(e.message));
 page.on("request",r=>{if(new URL(r.url()).origin===origin){urls.push(r.url());if(r.method()==="POST")posts.push(new URL(r.url()).pathname)}});
 page.on("response",r=>{if(new URL(r.url()).origin===origin&&r.status()>=400&&(/\.(webp|png|jpg|json|js|css)(?:\?|$)/i.test(r.url())||r.status()>=500))assets.push([r.status(),r.url()])});
 const cdp=await ctx.newCDPSession(page);await cdp.send("Performance.enable");
 const out={...a,width,ctx,page,errors,assets,urls,posts};
 out.proof=async()=>({...await page.evaluate(()=>window.__qa182.metrics()),heap:(await cdp.send("Runtime.getHeapUsage")).usedSize});
 out.shot=async name=>{assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,"horizontal overflow");await page.screenshot({path:join(folder,a.preset+"-"+name+".png")});};
 out.record=async name=>{const frames=join(folder,name+"-frames");mkdirSync(frames,{recursive:true});let n=0;const times=[];cdp.on("Page.screencastFrame",f=>{const file=String(n++).padStart(6,"0")+".jpg";writeFileSync(join(frames,file),Buffer.from(f.data,"base64"));times.push({file,at:f.metadata.timestamp});writeFileSync(join(frames,"times.json"),JSON.stringify(times));cdp.send("Page.screencastFrameAck",{sessionId:f.sessionId}).catch(()=>{})});await cdp.send("Page.startScreencast",{format:"jpeg",quality:80,everyNthFrame:3})};
 out.stopRecord=()=>cdp.send("Page.stopScreencast").catch(()=>{});
 const start=performance.now();await page.goto(origin,{waitUntil:"domcontentloaded"});out.firstMs=Math.round(performance.now()-start);
 return out;
}
export async function command(a,type,trigger){const [r]=await Promise.all([a.page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v030/command"&&r.request().postDataJSON().action===type),trigger()]);assert.ok(r.ok(),await r.text());return r.json();}
export const localRig=a=>a.page.locator(".hearth-scene > .traveller:not(.neighbor) [data-hero-render=\"skeletal179d\"]");
export const travelRig=a=>a.page.locator(".travel182-origin [data-hero-render=\"skeletal179d\"]");
export async function ready(a,loc,gear=true,preset=a.preset){
 await loc.waitFor({state:"visible"});assert.equal(await loc.getAttribute("data-hero-preset"),preset);
 if(gear)await loc.evaluate(async e=>{const until=performance.now()+12000;while(performance.now()<until){const codes=(e.dataset.heroAccessories||"").split(",");if(e.dataset.heroCoat==="hide_coat"&&e.dataset.heroShoes==="marsh_boots"&&(e.dataset.heroEquipment||"").includes("ember_brand")&&(e.dataset.heroEquipment||"").includes("bark_buckler")&&["smith_hammer","amber_ward_talisman","forest_snare","rawhide_satchel","ridge_wind_cloak"].every(x=>codes.includes(x)))return;await new Promise(r=>setTimeout(r,100))}throw Error("gear not ready "+JSON.stringify(e.dataset))});
 assert.ok(!(await loc.getAttribute("data-hero-equipment")??"").includes("hunter_spear"),"bag-only spear leaked");
 const canvas=loc.locator(".hero179d-canvas");assert.equal(await canvas.count(),1);assert.ok(await canvas.evaluate(c=>c.width>0&&c.height>0));
 return await loc.evaluate(e=>({...e.dataset}));
}
export function noBoss(a){assert.ok(!a.urls.some(u=>/\/assets\/(?:live179|live151|live140)\//.test(u)||/leshy.*\.webp/.test(u)),"boss art loaded in world");}
export async function failureShots(folder){let n=0;for(const c of contexts)for(const p of c.pages())if(!p.isClosed())await p.screenshot({path:join(folder,"failure-"+n++ +".png")}).catch(()=>{})}
export async function closeAll(){for(const c of contexts)await c.close().catch(()=>{});await browser.close();await api.dispose();}

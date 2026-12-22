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
  window.__coopProof={sockets,incoming,emit(name){for(const fn of handlers.get(name)??[])fn();}};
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
const shot=async(s,name)=>{if(proof)await s.page.screenshot({path:join(proof,s.width+"-"+name+".png"),animations:"disabled"})};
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
  assert.equal(await s.page.evaluate(()=>performance.getEntriesByType("resource").filter(e=>e.name.includes("/chronicle158?")||e.name.includes("/art158/")).length),0);
  await s.page.locator('.hearth .home [data-chron158-open]').click();
  await book(s).waitFor();
  await list(s,"return").waitFor();
  assert.equal(await list(s).count(),4);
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
 console.log("Chronicle 158: two signed player sessions 320/390, same-hut WS, private cross-hut profile, 4 sections, accessible artistic filter, reopen and no duplicates");
}finally{
 for(const context of contexts)await context.close();
 await api.dispose();await browser.close();
}

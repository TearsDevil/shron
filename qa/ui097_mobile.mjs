/** Signed mobile smoke and disposable proof. Run against stock builds; no production URL. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";

const width=Number(process.argv[2]||390), height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHRON_UI097_PORT||58097);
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
 const {snapshot,access_token}=await auth.json();
 const headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/ui097_seed.py",snapshot.me.id,String(width)],{stdio:"pipe"});
 const states=async()=>{const r=await api.get("/hut/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json();};

 const compareState=s=>JSON.stringify([s.me.hp,s.me.stamina,s.me.inventory.map(x=>[x.template_code,x.quantity,x.durability,x.rarity,x.equipped_slot]).sort(),s.hut.shared_storage]);
 const opening=await states();
 const folder=process.env.SHRON_UI097_PROOF, frames=width===390&&process.env.SHRON_UI097_FRAMES;
 if(folder)mkdirSync(folder,{recursive:true});
 if(frames)mkdirSync(frames,{recursive:true});
 browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"reduce"});
 const page=await ctx.newPage(), errors=[], failed=[], writeRequests=[], records=[], controls=[];
 page.setDefaultTimeout(18000);
 page.on("pageerror",error=>errors.push(error.message));
 page.on("response",response=>{if(new URL(response.url()).origin===origin&&response.status()>=400&&(/\.(webp|png|jpg)(?:\?|$)/.test(response.url())||response.status()>=500))failed.push(response.status()+" "+response.url());});
 page.on("request",r=>{if(new URL(r.url()).origin===origin&&r.method()==="POST")writeRequests.push([new URL(r.url()).pathname,r.postDataJSON()])});
 // In Telegram the client owns the bridge. This isolated browser provides
 // that bridge via addInitScript, so do not execute the public bootstrap
 // alongside the stub (or require Telegram network access in CI).
 await page.route("https://telegram.org/**",route=>route.fulfill({body:"",contentType:"application/javascript"}));
 await page.addInitScript(data=>{
   const mini={initData:data, platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
   Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
   window.addEventListener("DOMContentLoaded",()=>{
     const style=document.documentElement.style;
     style.setProperty("--tg-safe-area-inset-top","32px");style.setProperty("--tg-content-safe-area-inset-top","12px");style.setProperty("--tg-safe-area-inset-bottom","21px");
   });
 },init.toString());
 const cdp=await ctx.newCDPSession(page);
 const collected=[];
 if(frames){
   cdp.on("Page.screencastFrame",frame=>{
     const file=String(collected.length).padStart(6,"0")+".jpg";
     writeFileSync(frames+"/"+file,Buffer.from(frame.data,"base64"));
     collected.push([file,frame.metadata.timestamp??Date.now()/1000]);
     cdp.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
   });
   await cdp.send("Page.startScreencast",{format:"jpeg",quality:75,everyNthFrame:2});
 }
 const capture=async (name,hold=1000)=>{
   if(folder)await page.screenshot({path:folder+"/"+width+"-"+name+".png",animations:"disabled",timeout:10000});
   if(frames)await page.waitForTimeout(hold);
 };
 const art=async pane=>{
   await pane.evaluate(async el=>await Promise.race([
     Promise.all([...el.querySelectorAll("img")].filter(im=>{const b=im.getBoundingClientRect();return b.width>0&&b.top<innerHeight&&b.bottom>0;}).map(im=>im.decode().catch(()=>{}))),
     new Promise(resolve=>setTimeout(resolve,300))
   ]));
 };
 const ready=async(pane,control)=>{await pane.waitFor();await control.waitFor();await art(pane);};
 const actionBox=async control=>{
   const box=await control.boundingBox();
   const accessible=!!box&&box.width>=40&&box.height>=40&&box.y>=44&&box.y+box.height<=height-21+2;
   controls.push([await control.getAttribute("aria-label"),box,accessible]);
   if(process.env.SHRON_UI097_CANDIDATE==="1")assert.ok(accessible,JSON.stringify(box));
 };
 const close=async pane=>{await pane.getByRole("button",{name:"Закрыть",exact:true}).click();await pane.waitFor({state:"detached"});};
 const mark=()=>performance.now();
 const record=async (screen,start,assets)=>{
  const urls=await page.evaluate(()=>performance.getEntriesByType("resource").filter(e=>e.initiatorType==="img"&&e.name.includes("/assets/")).map(e=>[e.name,e.startTime,e.transferSize]));
  records.push([screen,Math.round(performance.now()-start),urls.length-assets,urls.slice(assets).filter(a=>a[2]>500).length]);
  return urls.length;
 };
 let assets=0;
 const launcher=page.locator(".home .bag");
 const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
 const tile=bag.locator(".pack-grid .pack-tile").first();
 const gear=bag.getByRole("button",{name:"Снаряжение",exact:true});
 const open=async (button,pane,control)=>{await button.click();await ready(pane,control);};
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 await launcher.waitFor();
 assets=await page.evaluate(()=>performance.getEntriesByType("resource").filter(e=>e.initiatorType==="img"&&e.name.includes("/assets/")).length);
 let start=mark();
 await open(launcher,bag,tile);
 assets=await record("bag first",start,assets);
 await capture("bag",1000);
 await gear.click();await ready(bag,bag.locator(".kit [data-slot]").first());
 assert.equal(await bag.locator(".kit [data-slot]").count(),8);
 if(process.env.SHRON_UI097_CANDIDATE==="1"&&width===390){
   const portrait=bag.locator(".kit-hero097 img");
   assert.match(await portrait.getAttribute("src"),/portrait_m_wanderer\.png$/);
   await portrait.evaluate(img=>img.decode());
 }else{
   assert.equal(await bag.locator(".kit-silhouette").count(),1);
 }
 await capture("gear",1500);
 await close(bag);
 start=mark();
 await open(launcher,bag,tile);
 assets=await record("bag repeat",start,assets);
 await close(bag);

 const journal=page.getByRole("dialog",{name:"Летопись",exact:true});
 await open(page.locator(".home .book"),journal,journal.getByRole("button",{name:"Бестиарий",exact:true}));
 await actionBox(journal.getByRole("button",{name:"Закрыть",exact:true}));
 await capture("chronicle",1950);
 for(const label of ["Сюжетные главы","Записи","Нити судьбы","Завершённые истории"]){
   const tab=journal.getByRole("button",{name:label,exact:true});
   if(process.env.SHRON_UI097_CANDIDATE==="1")assert.equal(await tab.count(),1,label);
   if(await tab.count()===1){
     await tab.click();
     if(["Сюжетные главы","Нити судьбы"].includes(label))await capture(label==="Сюжетные главы"?"chronicle-chapters":"chronicle-threads",1100);
   }
 }
 assert.equal((await api.get("/v084/bestiary")).status(),401);
 const book=page.getByRole("dialog",{name:"Бестиарий",exact:true});
 const entry=book.locator(".b084-entry");
 await open(journal.getByRole("button",{name:"Бестиарий",exact:true}),book,entry);
 await actionBox(book.getByRole("button",{name:"Закрыть бестиарий",exact:true}));
 const bestiary=async()=>{const r=await api.get("/v084/bestiary",{headers});assert.equal(r.status(),200);return r.json();};
 const previous=await bestiary();
 assert.ok(previous.entries.some(row=>row.known));
 assert.ok(previous.entries.some(row=>!row.known));
 assert.equal(await entry.getAttribute("data-known"),"false");
 assert.equal(await entry.locator(".b084-portrait").count(),0);
 await capture("bestiary-unknown",1450);
 const next=book.getByRole("button",{name:"Следующая страница",exact:true});
 for(let i=0;i<previous.entries.length&&(await entry.getAttribute("data-known"))==="false";i++){
   assert.ok(await next.isEnabled());await next.click();
 }
 assert.equal(await entry.getAttribute("data-known"),"true");
 assert.match(await entry.innerText(),/Болотник/);
 await capture("bestiary",1850);
 await book.getByRole("button",{name:"Вернуться в летопись",exact:true}).click();
 await journal.waitFor();await close(journal);
 assert.deepEqual(await bestiary(),previous,"book cannot alter counters or reveal new entries");

 const community=page.getByRole("dialog",{name:"Община",exact:true});
 await open(page.locator(".home .hut"),community,community.getByRole("button",{name:"Запасы",exact:true}));
 await actionBox(community.getByRole("button",{name:"Закрыть",exact:true}));
 await capture("community",1850);
 const residents=community.getByRole("button",{name:/^Жители$/});
 if(await residents.count())await residents.click();
 const resident=community.locator(".kin button").first();
 if(await resident.count()){
   await resident.click();await community.locator(".kin-detail").waitFor();
   await capture("community-residents",1400);
 }
 await community.getByRole("button",{name:"Запасы",exact:true}).click();
 await community.locator(".stock").first().waitFor();
 await capture("community-stores",1750);
 await community.getByRole("button",{name:"Изба",exact:true}).click();
 const journalDetails=community.locator("details.chronicle-hut");
 await journalDetails.locator("summary").first().click();
 assert.notEqual(await journalDetails.getAttribute("open"),null);
 assert.match(await journalDetails.innerText(),/Дозор/);
 await journalDetails.scrollIntoViewIfNeeded();
 await capture("community-journal",1550);
 await close(community);
 assert.equal(compareState(await states()),compareState(opening),"inspection and tabs are read-only");
 assert.equal(writeRequests.filter(([path])=>path==="/hut/community").length,0,"view only, no community write");

 await page.locator(".fixture.hatch_stand").click();
 const benchButton=page.locator(".workshop button.workbench");
 const bench=page.getByRole("dialog",{name:/^Верстак/});
 await benchButton.waitFor();
 start=mark();await open(benchButton,bench,bench.locator(".guild button").first());
 await record("bench first",start,assets);
 await actionBox(bench.getByRole("button",{name:"Закрыть",exact:true}));
 await capture("bench",2000);
 await close(bench);
 assert.equal(compareState(await states()),compareState(opening),"viewing recipes does not craft or repair");
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 assert.deepEqual(errors,[]);
 assert.deepEqual(failed,[]);
 if(frames){
   await cdp.send("Page.stopScreencast");
   writeFileSync(frames+"/frames.json",JSON.stringify(collected));
 }
 console.log(JSON.stringify({width,height,measurements:records,controls,readOnly:true,bestiaryObserved:true}));
}finally{await api.dispose();if(browser)await browser.close();}

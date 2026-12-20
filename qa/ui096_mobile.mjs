/** Signed mobile smoke and disposable proof. Run against stock builds; no production URL. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";

const width=Number(process.argv[2]||390), height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHRON_UI096_PORT||58097);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port, bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_ui096");
assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700960000+width,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json();
 const headers={Authorization:"Bearer "+access_token};
 execFileSync("python",["qa/ui096_seed.py",snapshot.me.id,String(width)],{stdio:"pipe"});
 const states=async()=>{const r=await api.get("/hut/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json();};
 const bagCount=(s,code)=>s.me.inventory.filter(x=>x.template_code===code).reduce((n,x)=>n+x.quantity,0);
 const compareState=s=>JSON.stringify([s.me.hp,s.me.stamina,s.me.inventory.map(x=>[x.template_code,x.quantity,x.durability,x.rarity,x.equipped_slot]).sort(),s.hut.shared_storage]);
 const opening=await states();
 const folder=process.env.SHRON_UI096_PROOF, frames=width===390&&process.env.SHRON_UI096_FRAMES;
 if(folder)mkdirSync(folder,{recursive:true});
 if(frames)mkdirSync(frames,{recursive:true});
 browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"reduce"});
 const page=await ctx.newPage(), errors=[], failed=[], writeRequests=[], records=[];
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
   assert.ok(box&&box.width>=40&&box.height>=40&&box.y>=44&&box.y+box.height<=height-21+2,JSON.stringify(box));
 };
 const close=async pane=>{await pane.getByRole("button",{name:"Закрыть",exact:true}).click();await pane.waitFor({state:"detached"});};
 const mark=()=>performance.now();
 const record=async (screen,start,assets)=>{
  const urls=await page.evaluate(()=>performance.getEntriesByType("resource").filter(e=>e.initiatorType==="img"&&e.name.includes("/assets/")).map(e=>[e.name,e.startTime,e.transferSize]));
  records.push([screen,Math.round(performance.now()-start),urls.length-assets,urls.slice(assets).filter(a=>a[2]>500).length]);
  return urls.length;
 };
 let assets=0;
 const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
 const tile=bag.locator(".pack-grid .pack-tile");
 const gear=bag.getByRole("button",{name:"Снаряжение",exact:true});
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 await page.locator(".home .bag").waitFor();
 assets=await page.evaluate(()=>performance.getEntriesByType("resource").filter(e=>e.initiatorType==="img"&&e.name.includes("/assets/")).length);
 let start=mark();
 await page.locator(".home .bag").click();await ready(bag,tile.first());
 assets=await record("bag first",start,assets);
 await actionBox(bag.getByRole("button",{name:"Закрыть",exact:true}));
 await capture("bag",1700);
 await bag.getByRole("button",{name:/копьё/i}).first().click();
 await bag.locator(".inspect-item").waitFor();
 assert.ok(await bag.locator(".inspect-item").isVisible());
 await bag.locator(".inspect-item").scrollIntoViewIfNeeded();
 await capture("item",2000);
 if(await bag.getAttribute("class").then(s=>s.includes("ui096-inventory"))){
  await bag.getByRole("button",{name:"На утиль",exact:true}).click();
  const confirm=bag.getByRole("dialog",{name:"Разобрать вещь?"});
  await confirm.waitFor();
  await confirm.getByRole("button",{name:"Отмена",exact:true}).click();
  await confirm.waitFor({state:"detached"});
  assert.equal(compareState(await states()),compareState(opening),"cancelling salvage is read-only");
 }

 start=mark();await gear.click();await ready(bag,bag.locator(".kit [data-slot]").first());
 assets=await record("gear first",start,assets);
 assert.equal(await bag.locator(".kit [data-slot]").count(),8);
 await capture("gear",2000);
 await close(bag);
 start=mark();await page.locator(".home .bag").click();await ready(bag,tile.first());
 assets=await record("bag repeat",start,assets);
 start=mark();await gear.click();await ready(bag,bag.locator(".kit [data-slot]").first());
 assets=await record("gear repeat",start,assets);
 await close(bag);
 assert.equal(compareState(await states()),compareState(opening),"inspection and tabs are read-only");
 const chest=page.getByRole("dialog",{name:"Общий ларь",exact:true});
 start=mark();await page.locator(".fixture.chest").click();
 await ready(chest,chest.locator(".stock button").first());
 assets=await record("chest first",start,assets);
 await actionBox(chest.getByRole("button",{name:"Закрыть",exact:true}));
 await capture("chest",1850);
 await close(chest);
 start=mark();await page.locator(".fixture.chest").click();await ready(chest,chest.locator(".stock button").first());
 assets=await record("chest repeat",start,assets);
 assert.equal(compareState(await states()),compareState(opening),"chest read does not transfer");
 await chest.getByRole("button",{name:"Рюкзак",exact:true}).click();
 await chest.locator(".stock").getByRole("button",{name:/зола/i}).first().click();
 const confirmed=page.waitForResponse(r=>r.url().endsWith("/hut/community")&&r.request().method()==="POST");
 await chest.getByRole("button",{name:"Внести в ларь · 1 шт.",exact:true}).click();
 assert.equal((await confirmed).status(),200);
 const transferred=await states();
 assert.equal(bagCount(transferred,"ash_dust"),bagCount(opening,"ash_dust")-1);
 assert.equal(transferred.hut.shared_storage.ash_dust,opening.hut.shared_storage.ash_dust+1);
 assert.equal(writeRequests.filter(([path])=>path==="/hut/community").length,1);
 await close(chest);
 await page.locator(".fixture.hatch_stand").click();
 await page.locator(".workshop button.workbench").waitFor();
 const bench=page.getByRole("dialog",{name:/^Верстак/});
 start=mark();await page.locator(".workshop button.workbench").click();
 await ready(bench,bench.locator(".guild button").first());
 assets=await record("bench first",start,assets);
 await actionBox(bench.getByRole("button",{name:"Закрыть",exact:true}));
 await capture("bench",2100);
 await close(bench);
 start=mark();await page.locator(".workshop button.workbench").click();await ready(bench,bench.locator(".guild button").first());
 await record("bench repeat",start,assets);
 assert.equal(compareState(await states()),compareState(transferred),"viewing recipes does not craft or repair");
 if(process.env.SHRON_UI125==="1"){
   await bench.getByText("Припасы и трофеи",{exact:true}).click();
   await bench.getByRole("combobox",{name:"Способ приготовления"}).selectOption("washed_rag_wrap");
   const prepare=bench.getByRole("button",{name:"Приготовить",exact:true});
   await prepare.scrollIntoViewIfNeeded();
   await actionBox(prepare);
   await capture("provisions125");
   const making=page.waitForResponse(r=>r.url().endsWith("/crafting/provisions")&&r.request().method()==="POST");
   await prepare.click();
   assert.equal((await making).status(),200);
   await bench.getByText(/В рюкзаке: Лыковая повязка/).waitFor();
   const after=await states();
   assert.equal(bagCount(after,"field_wrap"),bagCount(transferred,"field_wrap")+1);
   assert.equal(bagCount(after,"rags"),bagCount(transferred,"rags")-2);
   await bench.getByRole("button",{name:/^Починка/}).click();
   await bench.getByText("Частичная починка",{exact:true}).click();
   const patch=bench.getByRole("button",{name:"Поставить заплату",exact:true});
   await patch.scrollIntoViewIfNeeded();
   await actionBox(patch);
   const patching=page.waitForResponse(r=>r.url().endsWith("/crafting/maintain")&&r.request().method()==="POST");
   await patch.click();
   assert.equal((await patching).status(),200);
   const patched=await states();
   assert.equal(patched.me.inventory.find(i=>i.template_code==="knotted_cudgel").durability,26);
   assert.equal(bagCount(patched,"wood_chips"),bagCount(after,"wood_chips")-2);
 }
 await close(bench);
 await page.reload({waitUntil:"domcontentloaded"});
 await page.locator(".workshop button.workbench").waitFor();
 assert.equal(bagCount(await states(),"ash_dust"),bagCount(transferred,"ash_dust"));
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 assert.deepEqual(errors,[]);
 assert.deepEqual(failed,[]);
 if(frames){
   await cdp.send("Page.stopScreencast");
   writeFileSync(frames+"/frames.json",JSON.stringify(collected));
 }
 console.log(JSON.stringify({width,height,measurements:records,readOnly:true,transferred:1}));
}finally{await api.dispose();if(browser)await browser.close();}

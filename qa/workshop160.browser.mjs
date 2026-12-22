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
 execFileSync("python",["qa/ui096_seed.py",snapshot.me.id,String(width)],{stdio:"pipe",env:{...process.env,SHRON_161_ART_FIXTURE:"1"}});
 const states=async()=>{const r=await api.get("/hut/snapshot",{headers});assert.ok(r.ok(),await r.text());return r.json();};
 const bagCount=(s,code)=>s.me.inventory.filter(x=>x.template_code===code).reduce((n,x)=>n+x.quantity,0);
 const compareState=s=>JSON.stringify([s.me.hp,s.me.stamina,s.me.inventory.map(x=>[x.template_code,x.quantity,x.durability,x.rarity,x.equipped_slot]).sort(),s.hut.shared_storage]);
 const opening=await states();
 const folder=process.env.SHRON_UI096_PROOF, frames=width===390&&process.env.SHRON_UI096_FRAMES;
 if(folder)mkdirSync(folder,{recursive:true});
 if(frames)mkdirSync(frames,{recursive:true});
 const binary=process.env.CHROME?null:(await import("@sparticuz/chromium")).default;
 browser=await chromium.launch({executablePath:binary?await binary.executablePath():process.env.CHROME,args:[...(binary?binary.args.filter(x=>x!=="--single-process"):[]),"--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"no-preference"});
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
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 await page.locator(".fixture.hatch_stand").waitFor();
 await page.locator(".fixture.hatch_stand").click();
 await page.locator(".workshop button.workbench").waitFor();
 const bench=page.getByRole("dialog",{name:/^Верстак/});
 const mark=Date.now();
 await page.locator(".workshop button.workbench").click();
 await bench.locator(".workshop160-scene").waitFor();
 await page.waitForFunction(()=>[...document.images].some(i=>i.src.includes("/160-workshop/room.webp")&&i.complete&&i.naturalWidth===756));
 await bench.locator(".workshop161-master-advice").waitFor();
 console.log("open",width,Date.now()-mark);
 assert.equal(await bench.locator(".guild button:visible, .inv080-recipes button:visible, .workshop160-book-tabs button:visible, .workshop160-modes button:visible").count(),0,"overview has no expanded catalogue");
 const layout=async()=>{
  const overflow=await bench.evaluate(el=>[el,...el.querySelectorAll(".inv081-bench-scroll,.workshop161-all-sections,.workshop161-recipe-filter,.workshop161-recipe-picker,.workshop160-recipe-detail,.workshop160-comparison,.workshop161-compare-items,.workshop161-master-advice")].filter(x=>x.getBoundingClientRect().width>0&&x.getBoundingClientRect().height>0&&x.scrollWidth>x.clientWidth+2).map(x=>[x.className,x.scrollWidth,x.clientWidth]));
  assert.deepEqual(overflow,[],"workshop elements overflow horizontally");
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 };
 await layout();
 await capture("workshop");
 const sectionDisclosure=bench.locator(".workshop161-all-sections>summary");
 await sectionDisclosure.click();
 const makeTab=bench.getByRole("button",{name:"Изготовить",exact:true});
 await makeTab.waitFor();
 assert.ok(await makeTab.evaluate(el=>{const box=el.getBoundingClientRect();const style=getComputedStyle(el);const range=document.createRange();range.selectNodeContents(el);return box.width>=44&&box.height>=44&&el.scrollWidth<=el.clientWidth+1&&range.getClientRects().length===1&&style.wordBreak!=="break-all"}),"craft tab has one unbroken, touchable word");
 await layout();
 await capture("sections");
 await sectionDisclosure.click();
 const advice=bench.getByRole("region",{name:"Совет мастера"});
 assert.match(await advice.innerText(),/брон/);
 await advice.getByRole("button",{name:"Надеть"}).click();
 const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
 const item=bag.getByRole("region",{name:"Карточка предмета"});
 await item.getByText(/Куртка ходока/).first().waitFor();
 const equipResponse=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/crafting/equip"));
 await item.getByRole("button",{name:"Надеть",exact:true}).click();
 assert.equal((await equipResponse).status(),200);
 assert.ok((await states()).me.inventory.some(x=>x.template_code==="hide_coat"&&x.equipped_slot==="BODY"));
 await bag.getByRole("button",{name:"Закрыть",exact:true}).click();
 await page.locator(".workshop button.workbench").click();
 await bench.locator(".workshop160-scene").waitFor();
 const initial=await states();
 const ready=bench.locator(".bench-submit").first();
 await bench.locator(".workshop160-hotspot[data-station=book]").click();
 await bench.locator(".workshop160-recipe-detail").scrollIntoViewIfNeeded();
 const nativeCompare=bench.locator("[data-comparison161]");
 assert.match(await nativeCompare.innerText(),/Сейчас[\s\S]*По рецепту[\s\S]*Прочность/);
 assert.match(await nativeCompare.innerText(),/Урон/);
 await layout();
 await ready.scrollIntoViewIfNeeded();
 console.log("CRAFT",await ready.textContent(),await ready.isEnabled());
 await capture("recipe");
 const signedBook=await api.get("/crafting/book",{headers});assert.equal(signedBook.status(),200);
 const preBook=await signedBook.json();
 const result=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().includes("/crafting/")&&!r.url().includes("/book"));
 await ready.click();
 const response=await result;
 console.log("CRAFT_RESPONSE",response.status(),response.url());
 assert.equal(response.status(),200);
 const made=(await response.json()).result.item;
 const forecast=preBook.catalog.find(r=>r.code===made.template_code&&r.slots.filter(Boolean).join(",")===(made.genetics.materials??[]).join(",")).preview161;
 assert.ok(forecast.rarities.includes(made.rarity));
 assert.ok(made.max_durability>=forecast.durability.minimum&&made.max_durability<=forecast.durability.maximum);
 for(const [key,value] of Object.entries(made.genetics.stats??{})){const b=forecast.stats[key];assert.ok(value>=b.minimum&&value<=b.maximum,key+" outside forecast");}
 await bench.locator(".workshop160-receipt").waitFor();
 await capture("result",2000);
 const final=await states();
 assert.notEqual(compareState(final),compareState(initial));
 await bench.locator(".workshop160-receipt-actions").getByRole("button",{name:"Создать ещё"}).click();
 const rareTab=bench.getByRole("button",{name:"Трофейные изделия",exact:true});
 await bench.locator(".workshop161-recipe-filter>summary").filter({hasText:"Книга ·"}).click();
 await rareTab.click();
 await bench.locator(".workshop160-gear .workshop160-recipe-detail").scrollIntoViewIfNeeded();
 const gearCompare=bench.locator("[data-comparison161]");
 assert.match(await gearCompare.innerText(),/Урон/);
 assert.match(await gearCompare.innerText(),/Экономия сил/);
 assert.match(await gearCompare.innerText(),/Необычный/);
 await layout();
 await capture("rare");
 const gearSubmit=bench.locator(".bench-submit").first();
 console.log("GEAR",await gearSubmit.textContent(),await gearSubmit.isEnabled());
 assert.ok(await gearSubmit.isEnabled());
 const rareReceipt=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/crafting/gear160"));
 await gearSubmit.click();
 const gearConfirm=bench.getByRole("dialog",{name:/^Изготовить/});
 if(await gearConfirm.count())await gearConfirm.getByRole("button").last().click();
 const gearResponse=await rareReceipt;
 assert.equal(gearResponse.status(),200,await gearResponse.text());
 await bench.locator(".workshop160-receipt").waitFor();
 await capture("rare-result");
 const gearState=await states();
 const forged=gearState.me.inventory.find(x=>x.equipment160?.id==="160_grip_club");assert.ok(forged);
 const wearResponse=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/crafting/equip"));
 await bench.locator(".workshop160-receipt-actions").getByRole("button",{name:"Надеть",exact:true}).click();
 assert.equal((await wearResponse).status(),200);
 await bench.locator(".workshop160-receipt-actions").getByText("Надето",{exact:true}).waitFor();
 assert.equal((await states()).me.inventory.find(x=>x.id===forged.id).equipped_slot,"MAIN_HAND");
 await layout();
 const shell=bench.locator(".workshop160-scene");
 await shell.scrollIntoViewIfNeeded();
 await capture("scene-again",1000);
 if(width===390){
  await bench.locator(".workshop160-receipt-actions").getByRole("button",{name:"Создать ещё"}).click();
  // Approved SHR-ART-068: exact variant IDs, verify both distinct real images.
  for(const [name,id] of [[/Дорожный кожаный поддоспешник/,"160_road_coat"],[/Куртка волчьей тропы/,"160_wolf_coat"]]){
   await bench.locator(".workshop160-gear .workshop161-recipe-picker>summary").click();
   await bench.locator(".workshop160-gear").getByRole("button",{name}).click();
   const asset=bench.locator(`.workshop160-recipe-detail .bench-product img[src*="/161-items/${id}.webp"]`);
   await asset.waitFor({state:"attached"});
   assert.equal(await asset.count(),1);
   assert.ok(await asset.evaluate(async img=>{await img.decode();return img.naturalWidth===256}));
   await capture(id);
  }
  await bench.locator(".workshop160-gear .workshop161-recipe-picker>summary").click();
  await bench.locator(".workshop160-gear").getByRole("button",{name:/Двойные ходовые лапти/}).click();
  const material=bench.locator('[data-material-source160="rawhide_strap"]');
  await material.locator("summary").click();
  await material.locator(".material160-info").waitFor();
  await page.waitForFunction(()=>!document.querySelector('[data-material-source160="rawhide_strap"]')?.textContent?.includes("Ищем в записях"));
  assert.ok((await material.innerText()).includes("Где добыть"));
  await layout();
  await capture("material",500);
  await bench.locator('[data-recipe-track160="gear:160_firm_lapti"]').click();
  await bench.getByRole("button",{name:"Закрыть",exact:true}).click();
  const goal=page.locator('[data-recipe-goal160="gear:160_firm_lapti"]');
  await goal.waitFor();
  assert.match(await goal.innerText(),/Сбор для рецепта/);
  await page.locator(".fixture.stairs").click();
  await page.locator(".fixture.hatch_stand").waitFor();
  await goal.waitFor();
  await goal.click();
  const target=page.locator('[data-material-goal160="true"][data-locked="false"]');
  await target.first().waitFor({state:"attached"});
  assert.equal(await page.locator('[data-material-goal160="true"][data-locked="true"]').count(),0);
  await capture("tracked-map",500);
 }
 assert.deepEqual(failed.filter(x=>x.includes("160-workshop/")||x.includes("160-rarity/")||x.includes("161-items/")),[]);

 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 assert.deepEqual(errors,[]);
 console.log("PASS",width);
 if(frames){await cdp.send("Page.stopScreencast");writeFileSync(frames+"/frames.json",JSON.stringify(collected));}
}finally{await api.dispose();if(browser)await browser.close();}

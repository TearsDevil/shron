/** Real signed independent Telegram sessions in a disposable local DB.
 * Verify physical navigation, shared unlock, actual crafting, chapter report,
 * mutual presence, re-entry and ten floor transitions on the current build.
 */
import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {join} from "node:path";
import {request,chromium} from "playwright-core";

const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58446),bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);assert.equal(process.env.APP_ENV,"development");assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin}),folder=process.env.SHRON_RECORD_176;
if(folder)mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const actors=[],timings=[],animationCounts=[],sceneCounts=[],domCounters=[],heapSamples=[];
const read=async a=>{const r=await api.get("/v030/snapshot",{headers:a.headers});assert.ok(r.ok(),await r.text());return r.json();};
const snapshot=async a=>{const r=await api.get("/hut/snapshot",{headers:a.headers});assert.ok(r.ok(),await r.text());return r.json();};
const qty=(s,code)=>s.me.inventory.filter(x=>x.template_code===code).reduce((n,i)=>n+i.quantity,0);
const obj=(a,id)=>a.page.locator('[data-floor176-object="'+id+'"] .floor176-hit');
const panel=(a,id)=>a.page.locator('[data-floor176-panel="'+id+'"]');
const ctl=(a,id)=>a.page.locator('[data-floor176-action="'+id+'"]');
const room=(a,id)=>a.page.locator('[data-room174="'+id+'"]');
const idle=async a=>{await a.page.locator("main[aria-busy=false]").waitFor();};
const close=async d=>{await d.getByRole("button",{name:"Закрыть",exact:true}).click();await d.waitFor({state:"detached"});};
const capture=async (a,name)=>{
  assert.equal(await a.page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  const bad=await a.page.locator(".floor176-window,.ui096-confirm[open],[data-floor-station176]").evaluateAll(es=>es.filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>[e.className,e.scrollWidth,e.clientWidth]));
  assert.deepEqual(bad,[]);
  if(folder){await a.page.screenshot({path:join(folder,a.width+"-"+name+".png")});await a.page.waitForTimeout(100);}
};
async function perform(a,action,element){
 const [response]=await Promise.all([
  a.page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v030/command"&&r.request().postDataJSON().action===action),
  element.click()
 ]);
 assert.ok(response.ok(),await response.text());const v=await response.json();await idle(a);return v;
}
async function down2(a){
  await perform(a,"floor172:mark",a.page.locator('[data-floor172-object="rune_door172"]'));
  await perform(a,"down2",a.page.locator('[data-floor172-action="down2"]'));
  await room(a,"butchery_2").waitFor();
}
async function down3(a){
  await perform(a,"floor174:inspect",a.page.locator('[data-floor174-object="lower_hatch174"]'));
  await perform(a,"down3",a.page.locator('[data-floor174-action="down3"]'));
  await room(a,"smeltery_3").waitFor();
}
async function approach4(a){
  await perform(a,"floor176:inspect",obj(a,"lower_hatch176"));
  await panel(a,"gate").waitFor();
}
async function down4(a){
  const start=performance.now();const r=await perform(a,"down4",ctl(a,"down4"));assert.equal(r.room,"herbalist_4");
  await room(a,"herbalist_4").waitFor();await room(a,"herbalist_4").locator(".layer").evaluate(img=>img.decode());
  timings.push({actor:a.width,action:"down4",ms:Math.round(performance.now()-start)});
}
async function up4(a,physical=false){
 const start=performance.now();const r=await perform(a,"up4",physical?obj(a,"up4"):a.page.locator("footer.home").getByRole("button",{name:"В плавильню",exact:true}));assert.equal(r.room,"smeltery_3");
 await room(a,"smeltery_3").waitFor();timings.push({actor:a.width,action:"up4",ms:Math.round(performance.now()-start)});
}
async function confirmAction(a,id,caption){
 await ctl(a,id).click();const confirm=a.page.getByRole("dialog",{name:caption+"?"});await confirm.waitFor();
 await capture(a,"confirm-"+id);
 return perform(a,"floor176:"+id,confirm.getByRole("button",{name:caption,exact:true}));
}
const station=a=>a.page.locator("[data-floor-station176]");
async function provision(a,id,output,count){
 const d=station(a);await d.waitFor();
 const alternate=d.getByRole("button",{name:"Особые рецепты"});await alternate.waitFor();await alternate.click();
 const select=d.getByRole("combobox",{name:"Способ приготовления"});
 await select.waitFor();await select.selectOption(id);
 const before=qty(await snapshot(a),output);
 const pending=a.page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/crafting/provisions"&&r.request().postDataJSON()?.recipe_id===id);
 await d.getByRole("button",{name:"Приготовить",exact:true}).click();
 const response=await pending;assert.ok(response.ok(),await response.text());await d.getByText(/В рюкзаке:/).waitFor();
 assert.equal(qty(await snapshot(a),output),before+count);
}
let recording;
try{
 for(const width of [390,320]){
  const tg=1760000000+randomInt(1,900000);
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:width===320?"Ива":"Яромир"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());
  const {snapshot,access_token}=await auth.json();actors.push({width,height:width===320?568:844,tg,init:init.toString(),id:snapshot.me.id,hut:snapshot.hut.id,headers:{Authorization:"Bearer "+access_token},errors:[],writes:[]});
 }
 const [a,b]=actors;execFileSync("python",["qa/floor176_seed.py",a.id,String(a.tg),b.id,String(b.tg)],{stdio:"pipe"});
 for(const x of actors)x.hut=(await snapshot(x)).hut.id;assert.equal(a.hut,b.hut);
 for(const x of actors){
  x.ctx=await browser.newContext({viewport:{width:x.width,height:x.height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  await x.ctx.route("**/*",route=>new URL(route.request().url()).origin===origin?route.continue():route.fulfill({body:""}));
  await x.ctx.addInitScript(data=>{
   const mini={initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
   Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
   window.addEventListener("DOMContentLoaded",()=>{document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","12px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-bottom","21px")});
  },x.init);
  x.page=await x.ctx.newPage();x.wsOpened=0;x.page.on("websocket",()=>x.wsOpened++);x.page.setDefaultTimeout(20000);x.page.on("pageerror",e=>x.errors.push(e.message));
  x.page.on("request",r=>{if(r.method()==="POST"&&r.url().startsWith(origin)&&r.url().includes("/command"))x.writes.push(r.postDataJSON());});
  if(folder&&x.width===390){
   const cd=await x.ctx.newCDPSession(x.page),framesDir=join(folder,"frames");mkdirSync(framesDir,{recursive:true});
   const frames=[];
   cd.on("Page.screencastFrame",frame=>{
    const file="frame-"+String(frames.length).padStart(6,"0")+".jpg";writeFileSync(join(framesDir,file),Buffer.from(frame.data,"base64"));frames.push({file,at:frame.metadata.timestamp});
    void cd.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
   });
   recording=async()=>{await cd.send("Page.stopScreencast");writeFileSync(join(framesDir,"timestamps.json"),JSON.stringify(frames));};
   await cd.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:x.width,maxHeight:x.height,everyNthFrame:2});
  }
  await x.page.goto(origin,{waitUntil:"domcontentloaded"});
  await x.page.locator("[data-campaign171-panel]").waitFor();
  const house=await snapshot(x),s=await read(x);
  assert.equal(house.hut.short_graveyard_176,true);
  assert.equal(s.herbalist176.eligible,true);assert.equal(s.herbalist176.briefed,false);
  await x.page.locator('button[data-resident124="elder"]').click();await panel(x,"elder").waitFor();
  await perform(x,"floor176:brief",ctl(x,"brief"));await capture(x,"01-brief");await close(panel(x,"elder"));
  await perform(x,"down",x.page.locator('[data-goal-fixture141="hatch_stand"]'));
  await room(x,"cellar_1").waitFor();await down2(x);await down3(x);await approach4(x);
  await perform(x,"floor176:mark",ctl(x,"mark"));await capture(x,"02-mark");
 }
 // Actual shared credit, no tradable coal.
 const emberBefore=qty(await snapshot(a),"eternal_ember"),creditBefore=qty(await snapshot(a),"dry_branch");
 if((await read(a)).herbalist176.cost.some(row=>row.code==="eternal_ember"&&row.missing>0)){
  await close(panel(a,"gate"));await perform(a,"floor174:station:forge174",a.page.locator('[data-floor174-object="forge174"]'));
  await panel(a,"credit").waitFor();const quote=(await read(a)).herbalist176;
  assert.ok(quote.canCredit&&quote.creditQuote);await confirmAction(a,"credit","Подготовить лечебный уголь");
  assert.equal(qty(await snapshot(a),"eternal_ember"),emberBefore);
  assert.equal(qty(await snapshot(a),"dry_branch"),creditBefore-3*quote.creditUnits);
  await close(panel(a,"credit"));await approach4(a);
 }
 const q=(await read(a)).herbalist176;assert.ok(q.canUnlock&&q.quote);
 const before=await snapshot(a),sums=Object.fromEntries(q.cost.map(row=>[row.code,qty(before,row.code)-row.fromOwn]));
 await confirmAction(a,"unlock","Открыть проход");
 await ctl(a,"down4").waitFor();await ctl(b,"down4").waitFor();
 const paid=await snapshot(a);for(const [code,n] of Object.entries(sums))assert.equal(qty(paid,code),n);
 for(const x of actors){await down4(x);assert.equal((await read(x)).herbalist176.visited,true);await capture(x,"03-cold");}
 // Genuine independent peer entities and movement.
 const rect=await room(a,"herbalist_4").boundingBox();
 const moved=await perform(a,"walk",{click:()=>room(a,"herbalist_4").click({position:{x:rect.width*280/540,y:rect.height*852/960}})});
 assert.ok(Math.abs(moved.position[0]-280)<5&&Math.abs(moved.position[1]-852)<5);
 for(const x of actors){
  const peer=x===a?b:a;
  await room(x,"herbalist_4").locator(".traveller:not(.neighbor) .foot-anchor").waitFor();
  await x.page.locator('[data-remote-character="'+peer.id+'"][data-remote-room="herbalist_4"]').waitFor();await capture(x,"04-two-players");
  await perform(x,"floor176:station:healer",obj(x,"healer"));await panel(x,"healer").waitFor();
  await perform(x,"floor176:survey",ctl(x,"survey"));await close(panel(x,"healer"));
  await perform(x,"floor176:station:cauldron",obj(x,"cauldron"));await panel(x,"cauldron").waitFor();
 }
 const fuelBefore=qty(await snapshot(a),"dry_branch"),peerFuel=qty(await snapshot(b),"dry_branch");
 await confirmAction(a,"restore","Разжечь котёл");
 assert.equal(qty(await snapshot(a),"dry_branch"),fuelBefore-1);
 await b.page.locator('[data-room176=herbalist_4][data-cauldron176-lit=true]').waitFor();
 await confirmAction(b,"restore","Проверить розжиг");assert.equal(qty(await snapshot(b),"dry_branch"),peerFuel);
 for(const x of actors){await close(panel(x,"cauldron"));await room(x,"herbalist_4").locator('.cauldron176-hot[data-show=true]').evaluate(img=>img.decode());await capture(x,"05-hot");}
 // Re-entry preserves location, physical room and peer.
 await b.page.reload({waitUntil:"domcontentloaded"});await room(b,"herbalist_4").waitFor();
 assert.ok((await read(b)).herbalist176.fired);
 await b.page.locator('[data-remote-character="'+a.id+'"][data-remote-room="herbalist_4"]').waitFor();await capture(b,"06-reconnect");
 // Authenticated recipe request and inventory, one operation at each station.
 await perform(a,"floor176:station:healer",obj(a,"healer"));await ctl(a,"healer-book").click();await provision(a,"washed_rag_wrap","field_wrap",1);await capture(a,"07-bandage");await close(station(a));
 await perform(b,"floor176:station:cauldron",obj(b,"cauldron"));await ctl(b,"cauldron-book").click();await provision(b,"charcoal_filter","antivenom",1);await capture(b,"07-decoction");await close(station(b));
 for(const x of actors)assert.equal((await read(x)).herbalist176.produced,true);
 // The treatment is the paid command, not a local animation. Fixture A carries an actual native heavy wound record.
 await perform(a,"floor176:station:healer",obj(a,"healer"));await panel(a,"healer").waitFor();
 const treatment=(await read(a)).herbalist176;assert.ok(treatment.canTreat&&treatment.treatmentQuote);
 const beforeSparks=(await read(a)).sparks153,sparksBefore=beforeSparks.sparks;
 const medicineBefore=await snapshot(a);
 await confirmAction(a,"treat","Обработать травму");
 assert.equal((await read(a)).herbalist176.canTreat,false);assert.equal((await read(a)).sparks153.sparks,sparksBefore);assert.equal((await read(a)).sparks153.heavyWoundUntil,beforeSparks.heavyWoundUntil-7200);
 const medicineAfter=await snapshot(a);for(const row of treatment.treatmentCost)assert.equal(qty(medicineAfter,row.code),qty(medicineBefore,row.code)-row.fromOwn);
 await capture(a,"08-treatment");await close(panel(a,"healer"));
 // Investigation in real room, alternate independent decisions.
 for(const [x,choice] of [[a,"trust"],[b,"question"]]){
  await perform(x,"floor176:station:shelf",obj(x,"shelf"));await panel(x,"shelf").waitFor();
  await perform(x,"floor176:archive",ctl(x,"archive"));await capture(x,"09-archive");await close(panel(x,"shelf"));
  await perform(x,"floor176:station:ledger",obj(x,"ledger"));await panel(x,"ledger").waitFor();
  await perform(x,"floor176:clue",ctl(x,"clue"));await capture(x,"10-clue");
  await perform(x,"floor176:decision:"+choice,ctl(x,choice));assert.equal((await read(x)).herbalist176.decision,choice);await close(panel(x,"ledger"));
 }
 const socketCount=a.wsOpened;
 const diagnostics=await a.ctx.newCDPSession(a.page);
 const sample=async()=>{
  const counts=await a.page.evaluate(()=>({animations:document.getAnimations().filter(animation=>animation.playState==="running").length,scenes:document.querySelectorAll(".hearth-scene").length}));
  sceneCounts.push(counts.scenes);assert.equal(counts.scenes,1);
  // Chromium-only counters sample real DOM/listener growth and retained heap.
  // Heap is a diagnostic (GC timing is nondeterministic), not an iPhone memory claim.
  const dom=await diagnostics.send("Memory.getDOMCounters").catch(()=>null);domCounters.push(dom);
  const heap=await diagnostics.send("Runtime.getHeapUsage").catch(()=>null);heapSamples.push(heap?.usedSize??null);
  return counts.animations;
 };
 animationCounts.push(await sample());
 for(let round=0;round<10;round++){
  await up4(a);await a.page.locator('[data-remote-character="'+b.id+'"]').waitFor({state:"detached"});
  await approach4(a);await down4(a);animationCounts.push(await sample());
 }
 await up4(a);
 assert.equal(a.wsOpened,socketCount,"floor transitions must not create new sockets");
 assert.ok(animationCounts.at(-1)<=animationCounts[0]+2,JSON.stringify(animationCounts));
 await up4(b,true);await diagnostics.detach();
 for(const x of actors){
  await perform(x,"up3",x.page.locator('[data-floor174-object="up3"]'));
  await perform(x,"up2",x.page.locator('[data-floor172-object="up2"]'));
  await perform(x,"up",x.page.locator('[data-goal-fixture141="stairs"]'));
  await x.page.locator('button[data-resident124="elder"]').click();await panel(x,"elder").waitFor();
  await perform(x,"floor176:report",ctl(x,"report"));assert.equal((await read(x)).herbalist176.reported,true);
  await capture(x,"11-report");await close(panel(x,"elder"));
  await x.page.locator("[data-campaign171-open]").click();
  const book=x.page.getByRole("dialog",{name:"Летопись"});await book.getByText(/Знахарский чулан/).first().waitFor();
  await capture(x,"12-book");await close(book);
 }
 for(const x of actors)assert.deepEqual(x.errors,[]);
 if(recording)await recording();
 console.log(JSON.stringify({pass:true,widths:[320,390],transitions:timings.length+6,mutualPresence:true,reconnect:true,productionOperations:2,treatment:true,personalDecisions:2,timings,animationCounts,sceneCounts,domCounters,heapSamples,wsBefore:socketCount,wsAfter:a.wsOpened}));
}catch(error){if(folder){for(const x of actors)if(x.page&&!x.page.isClosed())await x.page.screenshot({path:join(folder,x.width+"-failure.png")}).catch(()=>{});if(recording)await recording().catch(()=>{});}throw error;
}finally{await api.dispose();for(const x of actors)await x.ctx?.close();await browser.close();}
